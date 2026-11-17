import json
import logging
import re
import time
from typing import Any
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from services.common.Helpers.LmsEndpoint import redact_url
from services.music_manager.database import get_db_connection, require_connection, transaction
from services.music_manager.lms_subsonic import fetch_candidate_tracks
from services.music_manager.rbac import has_permission, require_permission
from services.music_manager.routers.users import verify_api_key
from services.music_manager.thread_registry import run_forever

router = APIRouter(tags=['radio'])
logger = logging.getLogger('music-manager.radio')


def init_db(cursor):
    """Seed the one radio channel. The tables are declared in services/common/schema_tables.py."""
    # The single beta channel: genre NULL means "draw from the whole library".
    cursor.execute("INSERT IGNORE INTO radio_channels (slug, name, genre) VALUES ('main', 'MuMa Radio', NULL)")
    # "Radio" now means the live stations (issue #213). A name a curator chose stays.
    cursor.execute("UPDATE radio_channels SET name = 'MuMa Radio' WHERE slug = 'main' AND name = 'Radio'")


SCHEDULE_HORIZON_SECONDS = 600.0


def plan_entries(existing_end, now: float, candidates: list, horizon: float = SCHEDULE_HORIZON_SECONDS) -> list:
    """Lay candidates back-to-back on the timeline until `horizon` seconds past `now`.

    `existing_end` is the `ends_at` of the last scheduled entry, or None when the
    timeline is empty. If it lies in the past (the scheduler was down, or nobody
    listened for a while) we resume from `now` rather than replaying history.
    """
    cursor = now if existing_end is None else max(existing_end, now)
    entries = []
    for candidate in candidates:
        if cursor >= now + horizon:
            break
        entry = dict(candidate)
        entry['started_at'] = cursor
        entry['ends_at'] = cursor + candidate['duration_ms'] / 1000.0
        entries.append(entry)
        cursor = entry['ends_at']
    return entries


CANDIDATE_BATCH_SIZE = 20
HISTORY_RETENTION_SECONDS = 3600.0


def channel_filter(channel: dict) -> dict:
    """The filter a channel selects on, whichever column it was stored in."""
    raw = channel.get('filter_json')
    if raw:
        try:
            stored = json.loads(raw)
        except ValueError:
            logger.warning("Radio channel '%s': unreadable filter_json, ignoring it", channel.get('slug'))
            stored = None
        if isinstance(stored, dict):
            return stored
    genre = channel.get('genre')
    return {'genre': genre} if genre else {}


def pick_candidates(candidates: list, scheduled_track_ids) -> list:
    """Choose which candidates may go on the timeline, in the order they play.

    LMS already returns them randomised, so this only drops what is still on the
    timeline -- without it a twenty-track channel repeats itself inside the same
    ten-minute window. This is the seam for weighted selection later: the rating
    travels on the candidate, so a weighted version changes this function alone.
    """
    already = set(scheduled_track_ids or ())
    picked = []
    for candidate in candidates:
        track_id = candidate.get('track_id')
        if track_id in already:
            continue
        already.add(track_id)
        picked.append(candidate)
    return picked


def scheduled_track_ids(conn, channel_id: int, since: float) -> list:
    """Track ids on this channel's timeline that have not finished playing yet."""
    with conn.cursor() as cursor:
        cursor.execute(
            'SELECT track_id FROM radio_timeline WHERE channel_id = %s AND ends_at > %s',
            (channel_id, since),
        )
        return [row['track_id'] for row in (cursor.fetchall() or [])]


#: Channels whose candidate fetch is currently failing. The scheduler retries every
#: five seconds per channel, and every WARNING becomes an event and an ntfy alert: a
#: down LMS used to mean one alert per channel every five seconds, each carrying the
#: request URL -- Subsonic apiKey included.
_channels_in_outage: set[str] = set()


def _report_candidate_failure(slug: str, error: Exception) -> None:
    """Log a failed candidate fetch once per outage at WARNING, then at DEBUG."""
    message = redact_url(str(error))
    if slug in _channels_in_outage:
        logger.debug("Radio channel '%s': still cannot fetch candidates: %s", slug, message)
        return
    _channels_in_outage.add(slug)
    logger.warning(
        "Radio channel '%s': could not fetch candidates: %s (further failures are logged at DEBUG until it recovers)",
        slug,
        message,
    )


def _report_candidate_recovery(slug: str) -> None:
    """Close an outage opened by `_report_candidate_failure`, saying so once."""
    if slug in _channels_in_outage:
        _channels_in_outage.discard(slug)
        logger.info("Radio channel '%s': candidate fetch recovered", slug)


def fill_channel(conn, channel: dict, now: float) -> int:
    """Top up one channel's timeline. Returns how many entries were inserted."""
    with conn.cursor() as cursor:
        cursor.execute(
            'SELECT MAX(ends_at) AS last_end FROM radio_timeline WHERE channel_id = %s',
            (channel['id'],),
        )
        row = cursor.fetchone() or {}
        existing_end = row.get('last_end')

    if existing_end is not None and existing_end >= now + SCHEDULE_HORIZON_SECONDS:
        return 0

    try:
        candidates = fetch_candidate_tracks(channel_filter(channel), size=CANDIDATE_BATCH_SIZE)
    except Exception as e:
        _report_candidate_failure(channel['slug'], e)
        return 0
    _report_candidate_recovery(channel['slug'])

    candidates = pick_candidates(candidates, scheduled_track_ids(conn, channel['id'], now))
    entries = plan_entries(existing_end, now, candidates)
    if not entries:
        return 0

    with conn.cursor() as cursor:
        for entry in entries:
            cursor.execute(
                'INSERT INTO radio_timeline'
                ' (channel_id, track_id, title, artist, album, cover_art, duration_ms, started_at, ends_at)'
                ' VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)',
                (
                    channel['id'],
                    entry['track_id'],
                    entry['title'],
                    entry['artist'],
                    entry['album'],
                    entry['cover_art'],
                    entry['duration_ms'],
                    entry['started_at'],
                    entry['ends_at'],
                ),
            )
        cursor.execute(
            'DELETE FROM radio_timeline WHERE channel_id = %s AND ends_at < %s',
            (channel['id'], now - HISTORY_RETENTION_SECONDS),
        )
    conn.commit()
    return len(entries)


def radio_tick() -> None:
    """One pass: fill every enabled channel's timeline ahead of now.

    Raises on a database failure; run_forever logs it and backs off. The error is
    re-raised with its message passed through `redact_url` and its original traceback
    suppressed: run_forever logs with `logger.exception`, and a request URL in the text
    -- Subsonic apiKey included -- would otherwise reach the events table and ntfy.
    """
    conn = get_db_connection()
    if not conn:
        return
    try:
        with conn.cursor() as cursor:
            cursor.execute('SELECT id, slug, genre, filter_json FROM radio_channels WHERE enabled = 1')
            channels = cursor.fetchall()
        for channel in channels:
            fill_channel(conn, channel, time.time())
    except Exception as e:
        raise RuntimeError(f'Radio scheduler iteration failed: {redact_url(str(e))}') from None
    finally:
        conn.close()


def run_radio_scheduler(interval: int = 5):
    """Background loop keeping every enabled channel's timeline filled ahead of now."""
    run_forever('radio', radio_tick, interval)


@router.get('/channels')
def list_channels(include_disabled: bool = False, auth: dict = Depends(verify_api_key)):
    """Every listener may see the channel line-up, filters included: the filter is
    what a player has to describe a channel with. A disabled channel is off the
    air, so only whoever may edit channels has any use for seeing it."""
    if include_disabled and not has_permission(auth, 'radio.manage'):
        raise HTTPException(status_code=403, detail='Missing permission: radio.manage')
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail='Database unavailable')
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'SELECT slug, name, genre, filter_json, enabled FROM radio_channels'
                + ('' if include_disabled else ' WHERE enabled = 1')
                + ' ORDER BY id'
            )
            channels = cursor.fetchall() or []
        return {
            'channels': [
                {
                    'slug': c['slug'],
                    'name': c['name'],
                    'genre': c['genre'],
                    'enabled': bool(c['enabled']),
                    'filter': channel_filter(c),
                }
                for c in channels
            ]
        }
    finally:
        conn.close()


SLUG_PATTERN = re.compile(r'^[a-z0-9][a-z0-9-]{0,63}$')
PREVIEW_PROBE_SIZE = 100
PREVIEW_SAMPLE_SIZE = 10


class ChannelFilter(BaseModel):
    """The filter a channel selects on. Every field is optional; all of them empty
    means the whole library, which is what the seeded `main` channel is."""

    label: str | None = None
    genre: str | None = None
    artist: str | None = None
    length: str | None = None
    year: str | None = None
    rating_min: int | None = None
    rating_max: int | None = None
    duration_min: int | None = None
    duration_max: int | None = None
    include_unrated: bool = False


class ChannelCreate(BaseModel):
    """The body of POST /channels: a new MuMa Radio channel with its slug, name and track filter."""

    slug: str
    name: str
    filter: ChannelFilter = ChannelFilter()


class ChannelUpdate(BaseModel):
    """The body of PUT /channels/{slug}: the fields to change; a field left out keeps its value."""

    name: str | None = None
    filter: ChannelFilter | None = None
    enabled: bool | None = None


class FilterPreview(BaseModel):
    """A track filter to preview, without saving a channel."""

    filter: ChannelFilter = ChannelFilter()


def _stored_filter(channel_filter_model: ChannelFilter) -> str:
    return json.dumps(channel_filter_model.model_dump(exclude_none=True))


def _require_db():
    """A pooled connection; no pool at all is a 503 (database.require_connection)."""
    return require_connection(get_db_connection())


@router.post('/channels', status_code=201)
def create_channel(body: ChannelCreate, _auth: dict = Depends(require_permission('radio.manage'))):
    """Create a MuMa Radio channel; 400 for a bad slug or an empty name, 409 when the slug is taken."""
    if not SLUG_PATTERN.match(body.slug):
        raise HTTPException(status_code=400, detail='Slug must be lowercase letters, digits and dashes')
    if not body.name.strip():
        raise HTTPException(status_code=400, detail='Name is required')
    conn = _require_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute('SELECT id FROM radio_channels WHERE slug = %s', (body.slug,))
            if cursor.fetchone():
                raise HTTPException(status_code=409, detail='A channel with that slug already exists')
            cursor.execute(
                'INSERT INTO radio_channels (slug, name, filter_json) VALUES (%s, %s, %s)',
                (body.slug, body.name.strip(), _stored_filter(body.filter)),
            )
        conn.commit()
        return {'slug': body.slug, 'name': body.name.strip(), 'filter': body.filter.model_dump(exclude_none=True)}
    finally:
        conn.close()


@router.put('/channels/{slug}')
def update_channel(slug: str, body: ChannelUpdate, _auth: dict = Depends(require_permission('radio.manage'))):
    """Change the name, filter or enabled state of a channel, and return the channel as stored; 404 if unknown."""
    conn = _require_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute('SELECT id FROM radio_channels WHERE slug = %s', (slug,))
            if not cursor.fetchone():
                raise HTTPException(status_code=404, detail='Unknown channel')

            assignments: list[str] = []
            params: list[Any] = []
            if body.name is not None:
                if not body.name.strip():
                    raise HTTPException(status_code=400, detail='Name is required')
                assignments.append('name = %s')
                params.append(body.name.strip())
            if body.filter is not None:
                # A channel edited here stops using the legacy genre column, so the
                # two can never disagree about what the channel plays.
                assignments.append('filter_json = %s')
                params.append(_stored_filter(body.filter))
                assignments.append('genre = NULL')
            if body.enabled is not None:
                assignments.append('enabled = %s')
                params.append(1 if body.enabled else 0)
            if not assignments:
                raise HTTPException(status_code=400, detail='Nothing to update')

            params.append(slug)
            cursor.execute(f"UPDATE radio_channels SET {', '.join(assignments)} WHERE slug = %s", tuple(params))
        conn.commit()

        with conn.cursor() as cursor:
            cursor.execute(
                'SELECT slug, name, genre, filter_json, enabled FROM radio_channels WHERE slug = %s', (slug,)
            )
            channel = cursor.fetchone()
        return {
            'slug': channel['slug'],
            'name': channel['name'],
            'enabled': bool(channel['enabled']),
            'filter': channel_filter(channel),
        }
    finally:
        conn.close()


@router.delete('/channels/{slug}')
def delete_channel(slug: str, _auth: dict = Depends(require_permission('radio.manage'))):
    """Delete a radio channel and its timeline, in one transaction.

    Under the pool's autocommit a failure between the two DELETEs left a channel
    that still plays but has lost its history, so both land or neither does
    (docs/bug-reports/113-parent-child-deletes-without-transaction.md).
    """
    conn = _require_db()
    try:
        with transaction(conn), conn.cursor() as cursor:
            cursor.execute('SELECT id FROM radio_channels WHERE slug = %s', (slug,))
            channel = cursor.fetchone()
            if not channel:
                raise HTTPException(status_code=404, detail='Unknown channel')
            # The timeline goes with it; nothing would ever read those rows again.
            cursor.execute('DELETE FROM radio_timeline WHERE channel_id = %s', (channel['id'],))
            cursor.execute('DELETE FROM radio_channels WHERE id = %s', (channel['id'],))
        return {'deleted': slug}
    finally:
        conn.close()


@router.post('/channels/preview')
def preview_filter(body: FilterPreview, _auth: dict = Depends(require_permission('radio.manage'))):
    """What a filter would play, so a channel can be judged before it is saved."""
    try:
        matches = fetch_candidate_tracks(body.filter.model_dump(exclude_none=True), size=PREVIEW_PROBE_SIZE)
    except Exception as e:
        # The error carries the request URL, apiKey included; neither the log nor the
        # browser gets that.
        message = redact_url(str(e))
        logger.warning('Radio filter preview failed: %s', message)
        raise HTTPException(status_code=502, detail=f'LMS could not answer this filter: {message}') from e
    return {
        'matched': len(matches),
        # LMS was asked for a bounded number, so a full response means "at least".
        'truncated': len(matches) >= PREVIEW_PROBE_SIZE,
        'sample': matches[:PREVIEW_SAMPLE_SIZE],
    }


STATION_COLUMNS = 'slug, name, stream_url, sort_order, enabled'


class StationCreate(BaseModel):
    """A live station, as Beheer adds it (docs/designs/live-radio-stations/technical.md)."""

    slug: str
    name: str
    stream_url: str
    sort_order: int = 0
    enabled: bool = True


class StationUpdate(BaseModel):
    """The fields of a station to change. A field left out stays as it is."""

    name: str | None = None
    stream_url: str | None = None
    sort_order: int | None = None
    enabled: bool | None = None


def valid_stream_url(url: str) -> bool:
    """Whether a device can play this address: `https` with a host.

    Android refuses cleartext and a browser blocks it as mixed content. The server itself never
    opens the address, so this check is about what a listener gets and not about what the server
    may reach.
    """
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return parts.scheme == 'https' and bool(parts.hostname) and len(url) <= 1024


def _station_row(row: dict) -> dict:
    """A `radio_stations` row as the API sends it."""
    return {
        'slug': row['slug'],
        'name': row['name'],
        'stream_url': row['stream_url'],
        'sort_order': row['sort_order'],
        'enabled': bool(row['enabled']),
    }


@router.get('/stations')
def list_stations(include_disabled: bool = False, auth: dict = Depends(verify_api_key)):
    """The live stations a listener can choose. A disabled one only shows for who may edit it."""
    if include_disabled and not has_permission(auth, 'radio.manage'):
        raise HTTPException(status_code=403, detail='Missing permission: radio.manage')
    conn = _require_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f'SELECT {STATION_COLUMNS} FROM radio_stations'
                + ('' if include_disabled else ' WHERE enabled = 1')
                + ' ORDER BY sort_order, name'
            )
            return {'stations': [_station_row(row) for row in cursor.fetchall() or []]}
    finally:
        conn.close()


@router.post('/stations', status_code=201)
def create_station(body: StationCreate, _auth: dict = Depends(require_permission('radio.manage'))):
    """Add a live station."""
    if not SLUG_PATTERN.match(body.slug):
        raise HTTPException(status_code=400, detail='Slug must be lowercase letters, digits and dashes')
    if not body.name.strip():
        raise HTTPException(status_code=400, detail='Name is required')
    if not valid_stream_url(body.stream_url):
        raise HTTPException(status_code=400, detail='The stream address must start with https://')
    conn = _require_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute('SELECT id FROM radio_stations WHERE slug = %s', (body.slug,))
            if cursor.fetchone():
                raise HTTPException(status_code=409, detail='A station with that slug already exists')
            cursor.execute(
                'INSERT INTO radio_stations (slug, name, stream_url, sort_order, enabled) VALUES (%s, %s, %s, %s, %s)',
                (body.slug, body.name.strip(), body.stream_url, body.sort_order, 1 if body.enabled else 0),
            )
        conn.commit()
        return {
            'slug': body.slug,
            'name': body.name.strip(),
            'stream_url': body.stream_url,
            'sort_order': body.sort_order,
            'enabled': body.enabled,
        }
    finally:
        conn.close()


@router.put('/stations/{slug}')
def update_station(slug: str, body: StationUpdate, _auth: dict = Depends(require_permission('radio.manage'))):
    """Change a live station: its name, its address, its place in the list, or whether it is on."""
    assignments: list[str] = []
    params: list[Any] = []
    if body.name is not None:
        if not body.name.strip():
            raise HTTPException(status_code=400, detail='Name is required')
        assignments.append('name = %s')
        params.append(body.name.strip())
    if body.stream_url is not None:
        if not valid_stream_url(body.stream_url):
            raise HTTPException(status_code=400, detail='The stream address must start with https://')
        assignments.append('stream_url = %s')
        params.append(body.stream_url)
    if body.sort_order is not None:
        assignments.append('sort_order = %s')
        params.append(body.sort_order)
    if body.enabled is not None:
        assignments.append('enabled = %s')
        params.append(1 if body.enabled else 0)
    if not assignments:
        raise HTTPException(status_code=400, detail='Nothing to update')

    conn = _require_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute('SELECT id FROM radio_stations WHERE slug = %s', (slug,))
            if not cursor.fetchone():
                raise HTTPException(status_code=404, detail='Unknown station')
            params.append(slug)
            cursor.execute(f"UPDATE radio_stations SET {', '.join(assignments)} WHERE slug = %s", tuple(params))
        conn.commit()
        with conn.cursor() as cursor:
            cursor.execute(f'SELECT {STATION_COLUMNS} FROM radio_stations WHERE slug = %s', (slug,))
            return _station_row(cursor.fetchone())
    finally:
        conn.close()


@router.delete('/stations/{slug}')
def delete_station(slug: str, _auth: dict = Depends(require_permission('radio.manage'))):
    """Remove a live station. The seed does not bring it back: it only fills an empty table."""
    conn = _require_db()
    try:
        with conn.cursor() as cursor:
            cursor.execute('DELETE FROM radio_stations WHERE slug = %s', (slug,))
            if not cursor.rowcount:
                raise HTTPException(status_code=404, detail='Unknown station')
        conn.commit()
        return {'deleted': slug}
    finally:
        conn.close()


ENTRY_COLUMNS = 'track_id, title, artist, album, cover_art, duration_ms, started_at, ends_at'


@router.get('/time')
def server_time(_auth: dict = Depends(verify_api_key)):
    """Deliberately DB-free: clients call this repeatedly to measure clock offset."""
    return {'server_time': time.time()}


@router.get('/{slug}/state')
def get_channel_state(slug: str, _auth: dict = Depends(verify_api_key)):
    """The server time, the channel, and the entries playing now and next; 404 for an unknown or disabled channel."""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail='Database unavailable')
    try:
        now = time.time()
        with conn.cursor() as cursor:
            cursor.execute(
                'SELECT id, slug, name, genre FROM radio_channels WHERE slug = %s AND enabled = 1',
                (slug,),
            )
            channel = cursor.fetchone()
            if not channel:
                raise HTTPException(status_code=404, detail='Unknown channel')

            cursor.execute(
                f'SELECT {ENTRY_COLUMNS} FROM radio_timeline'
                ' WHERE channel_id = %s AND started_at <= %s AND ends_at > %s'
                ' ORDER BY started_at DESC LIMIT 1',
                (channel['id'], now, now),
            )
            current = cursor.fetchone()

            cursor.execute(
                f'SELECT {ENTRY_COLUMNS} FROM radio_timeline'
                ' WHERE channel_id = %s AND started_at > %s'
                ' ORDER BY started_at ASC LIMIT 1',
                (channel['id'], now),
            )
            nxt = cursor.fetchone()

        return {
            'server_time': now,
            'channel': {'slug': channel['slug'], 'name': channel['name'], 'genre': channel['genre']},
            'current': current,
            'next': nxt,
        }
    finally:
        conn.close()
