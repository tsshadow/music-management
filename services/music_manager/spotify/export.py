"""The export job: read the list, match every track, then write the Spotify playlist.

A job lives in `job_store` (memory). Matching ends in phase `ready` with a report; the user can
correct matches, and `write` then creates or refills the Spotify playlist. A restart loses the job,
but every looked-up track is in `spotify_track_matches`, so a new export starts where it stopped.
"""

from __future__ import annotations

import logging
import threading
import uuid
from collections.abc import Callable
from datetime import datetime
from typing import Any

from services.music_manager.job_store import job_store
from services.music_manager.spotify import matching
from services.music_manager.spotify.client import (
    SpotifyClient,
    SpotifyNotConnected,
    SpotifyUnavailable,
    playlist_url,
)

logger = logging.getLogger('music-manager.spotify')

#: Phases in which a job is still busy.
RUNNING = frozenset({'collecting', 'matching', 'waiting', 'writing'})
DESCRIPTION = 'Exported from MuMa'

_user_jobs: dict[int, str] = {}
_user_jobs_lock = threading.Lock()


def new_job(user_id: int, source: str, ref: str, name: str, definition: str | None = None) -> tuple[str, bool]:
    """`(job_id, created)`: a new job for `user_id`, or the user's job that is still running."""
    with _user_jobs_lock:
        current = _user_jobs.get(user_id)
        state = job_store.state(current) if current else None
        if current and state and state.get('phase') in RUNNING:
            return current, False
        job_id = uuid.uuid4().hex
        job_store.jobs[job_id] = {
            'job_id': job_id,
            'user_id': user_id,
            'phase': 'matching',
            'progress': 0,
            'total': 0,
            'message': '',
            'source': source,
            'ref': ref,
            'name': name,
            'definition': definition,
        }
        _user_jobs[user_id] = job_id
        return job_id, True


def current_job(user_id: int) -> dict[str, Any] | None:
    """The user's running or last job, as long as the store keeps it."""
    job_id = _user_jobs.get(user_id)
    return job_store.state(job_id) if job_id else None


def public_state(state: dict[str, Any]) -> dict[str, Any]:
    """The job as the API shows it, without the user id.

    A `list` job shows its canonical definition as `ref`, the form the page has at hand; the
    hash stays internal to `spotify_playlist_exports`.
    """
    shown = {k: v for k, v in state.items() if k not in ('user_id', 'definition')}
    if state.get('source') == 'list' and state.get('definition'):
        shown['ref'] = state['definition']
    return shown


def report_row(position: int, entry: dict[str, Any], row: dict[str, Any] | None) -> dict[str, Any]:
    """One line of the report: the library track and what Spotify has for it."""
    if entry.get('missing'):
        return {
            'position': position,
            'track_uid': None,
            'artist': '',
            'title': entry.get('path') or '',
            'duration_secs': None,
            'source': 'other',
            'status': 'not_in_library',
            'method': None,
            'other_version': False,
            'confidence': None,
            'spotify_track_id': None,
            'spotify_title': None,
            'spotify_artists': None,
            'spotify_duration_ms': None,
            'candidates': [],
        }
    row = row or {}
    return {
        'position': position,
        'track_uid': entry['track_uid'],
        'artist': ', '.join(entry.get('artists') or []),
        'title': entry.get('title') or '',
        'duration_secs': entry.get('duration_secs'),
        'source': entry.get('source') or 'other',
        'status': row.get('status') or 'not_found',
        'method': row.get('method'),
        'other_version': bool(row.get('other_version')),
        'confidence': row.get('confidence'),
        'spotify_track_id': row.get('spotify_track_id'),
        'spotify_title': row.get('spotify_title'),
        'spotify_artists': row.get('spotify_artists'),
        'spotify_duration_ms': row.get('spotify_duration_ms'),
        'candidates': row.get('candidates') or [],
    }


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The report: counts per status and the rows."""
    counts = dict.fromkeys(('matched', 'review', 'not_found', 'skipped', 'rejected', 'not_in_library'), 0)
    for row in rows:
        counts[row['status']] = counts.get(row['status'], 0) + 1
    return {
        'total': len(rows),
        **counts,
        'other_version': sum(1 for r in rows if r['status'] == 'matched' and r['other_version']),
        'tracks': rows,
    }


def run_matching(
    job_id: str,
    entries: list[dict[str, Any]],
    connect: Callable[[], Any],
    client: SpotifyClient,
    read_isrc: Callable[[str], str | None] = matching.read_isrc,
    now: Callable[[], datetime] = datetime.now,
) -> None:
    """Match every entry, saving each new match at once; ends in `ready` or `failed`."""
    state = job_store.jobs[job_id]
    state.update(phase='matching', progress=0, total=len(entries), message='')

    def on_wait(seconds: float) -> None:
        state.update(phase='waiting', message=f'retry_after:{int(seconds)}')

    client.on_wait = on_wait
    rows: list[dict[str, Any]] = []
    conn = connect()
    if not conn:
        _fail(job_id, 'database_unavailable')
        return
    try:
        with conn.cursor() as cursor:
            uids = [e['track_uid'] for e in entries if not e.get('missing')]
            cached = matching.load_rows(cursor, uids)
            seen: dict[str, dict[str, Any]] = {}
            for position, entry in enumerate(entries, start=1):
                state['progress'] = position
                if entry.get('missing'):
                    rows.append(report_row(position, entry, None))
                    continue
                uid = entry['track_uid']
                row = seen.get(uid) or cached.get(uid)
                if row is None or not (uid in seen or matching.cached_row_holds(row, entry, now())):
                    row = matching.match_track(entry, client.search_tracks, read_isrc)
                    matching.save_row(cursor, row)
                    conn.commit()
                    if state.get('phase') == 'waiting':
                        state.update(phase='matching', message='')
                seen[uid] = row
                rows.append(report_row(position, entry, row))
    except SpotifyNotConnected:
        _fail(job_id, 'spotify_not_connected')
        return
    except SpotifyUnavailable as exc:
        logger.warning('Spotify export %s stopped: %s', job_id, exc)
        _fail(job_id, 'spotify_unavailable')
        return
    finally:
        conn.close()
    state.update(phase='ready', message='', report=summarize(rows))


def apply_decision(user_id: int, track_uid: str, row: dict[str, Any]) -> list[dict[str, Any]]:
    """Put a person's decision on every report line of `track_uid` in the user's ready job."""
    state = current_job(user_id)
    if not state or state.get('phase') != 'ready' or not state.get('report'):
        return []
    changed = []
    lines = state['report']['tracks']
    for index, line in enumerate(lines):
        if line['track_uid'] == track_uid:
            entry = {
                'track_uid': track_uid,
                'artists': [line['artist']] if line['artist'] else [],
                'title': line['title'],
                'duration_secs': line['duration_secs'],
                'source': line['source'],
            }
            updated = report_row(line['position'], entry, row)
            updated['artist'] = line['artist']
            lines[index] = updated
            changed.append(updated)
    state['report'] = summarize(lines)
    return changed


def run_write(
    job_id: str,
    name: str,
    public: bool,
    connect: Callable[[], Any],
    client: SpotifyClient,
) -> None:
    """Create or refill the user's Spotify playlist for this job's list; ends in `done` or `failed`."""
    state = job_store.jobs[job_id]
    report = state['report']
    uris = [
        f"spotify:track:{line['spotify_track_id']}"
        for line in report['tracks']
        if line['status'] == 'matched' and line.get('spotify_track_id')
    ]
    state.update(phase='writing', message='', progress=0, total=len(uris))
    conn = connect()
    if not conn:
        _fail(job_id, 'database_unavailable')
        return
    try:
        with conn.cursor() as cursor:
            existing = load_export(cursor, state['user_id'], state['source'], state['ref'])
            playlist_id = existing['spotify_playlist_id'] if existing else None
            url = playlist_url(playlist_id) if playlist_id else None
            if playlist_id and not client.update_playlist(playlist_id, name, public):
                playlist_id = None
            if not playlist_id:
                created = client.create_playlist(name, public, DESCRIPTION)
                playlist_id, url = created['id'], created['url']
            client.replace_items(playlist_id, uris)
            save_export(
                cursor,
                state['user_id'],
                state['source'],
                state['ref'],
                name,
                state.get('definition'),
                playlist_id,
                public,
                report['total'],
                len(uris),
            )
            conn.commit()
    except SpotifyNotConnected:
        _fail(job_id, 'spotify_not_connected', keep_report=True)
        return
    except SpotifyUnavailable as exc:
        logger.warning('Spotify export %s could not write: %s', job_id, exc)
        _fail(job_id, 'spotify_unavailable', keep_report=True)
        return
    finally:
        conn.close()
    state.update(phase='done', progress=len(uris), spotify_playlist_url=url or playlist_url(playlist_id))
    job_store.finish(job_id, state)


def _fail(job_id: str, message: str, keep_report: bool = False) -> None:
    state = job_store.jobs[job_id]
    if keep_report:
        state.update(phase='ready', message=message)
        return
    state.update(phase='failed', message=message)
    job_store.finish(job_id, state)


def load_export(cursor: Any, user_id: int, source: str, ref: str) -> dict[str, Any] | None:
    """The user's earlier export of this list, or None."""
    cursor.execute(
        'SELECT spotify_playlist_id, public, total, added, exported_at, source_name FROM spotify_playlist_exports '
        'WHERE user_id = %s AND source = %s AND source_ref = %s',
        (user_id, source, ref),
    )
    return cursor.fetchone()


def save_export(
    cursor: Any,
    user_id: int,
    source: str,
    ref: str,
    name: str,
    definition: str | None,
    playlist_id: str,
    public: bool,
    total: int,
    added: int,
) -> None:
    """Record or update the export of this list."""
    cursor.execute(
        'INSERT INTO spotify_playlist_exports (user_id, source, source_ref, source_name, definition, '
        'spotify_playlist_id, public, total, added, exported_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW()) '
        'ON DUPLICATE KEY UPDATE source_name = VALUES(source_name), definition = VALUES(definition), '
        'spotify_playlist_id = VALUES(spotify_playlist_id), public = VALUES(public), total = VALUES(total), '
        'added = VALUES(added), exported_at = NOW()',
        (user_id, source, ref, name[:255], definition, playlist_id, 1 if public else 0, total, added),
    )
