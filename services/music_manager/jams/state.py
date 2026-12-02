"""The State answer of a jam and the queue maths behind it, with no database access.

A guest or a controller sees songs, never a path, a stream URL, an LMS id or a user id
(docs/designs/jam/technical.md, Shared Shapes). Everything here works on rows already read.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote

#: The most songs the state lists after the current one.
MAX_QUEUE = 100
#: The host counts as online while its last report is younger than this.
HOST_ONLINE_SECONDS = 30
#: A pending add that the host applied but did not report in its window is kept at the end.
OUTSIDE_WINDOW = 1_000_000
PLAYBACK_STATUSES = ('playing', 'paused', 'stopped')
ACTIVE_STATES = ('pending', 'queued', 'playing')


def utc_now() -> datetime:
    """Now in UTC, without a time zone, as the jam tables store it."""
    return datetime.now(UTC).replace(tzinfo=None)


def iso(moment: datetime | None) -> str | None:
    """A stored UTC time as ISO 8601 with a Z, milliseconds included."""
    if moment is None:
        return None
    return moment.strftime('%Y-%m-%dT%H:%M:%S.') + f'{moment.microsecond // 1000:03d}Z'


def guest_cover_url(jam_id: str, occurrence: int) -> str:
    """The cover of a song in the jam queue, through music-manager."""
    return f'/api/jams/{jam_id}/guest/cover/{occurrence}'


def track_cover_url(jam_id: str, track_uid: str) -> str:
    """The cover of a search result, through music-manager."""
    return f'/api/jams/{jam_id}/guest/cover/t/{quote(track_uid, safe="")}'


def song(jam_id: str, row: Mapping[str, Any]) -> dict[str, Any]:
    """One `jam_queue` row (with the adder's `nickname`) as a Song."""
    duration = row.get('duration')
    return {
        'occurrence': int(row['id']),
        'track_uid': row.get('track_uid'),
        'title': row.get('title') or '',
        'artist': row.get('artist') or '',
        'duration': int(duration) if duration is not None else None,
        'cover_url': guest_cover_url(jam_id, int(row['id'])),
        'added_by': row.get('nickname') if row.get('added_by_guest_id') else None,
        'pending': row.get('state') == 'pending',
    }


def ordered(rows: Iterable[Mapping[str, Any]]) -> tuple[Mapping[str, Any] | None, list[Mapping[str, Any]]]:
    """`(now playing, next songs)` from the active rows of one jam.

    A pending add goes where the host device will put it: after the current song and after the
    guest songs already queued in front of the rest of the host queue (Spotify's order). Two
    pending adds keep the order the server got them in.
    """
    playing: Mapping[str, Any] | None = None
    queued: list[Mapping[str, Any]] = []
    pending: list[Mapping[str, Any]] = []
    for row in rows:
        state = row.get('state')
        if state == 'playing' and playing is None:
            playing = row
        elif state in ('queued', 'playing'):
            queued.append(row)
        elif state == 'pending':
            pending.append(row)
    queued.sort(key=lambda r: (int(r.get('position') or 0), int(r['id'])))
    pending.sort(key=lambda r: int(r['id']))
    guest_run = 0
    while guest_run < len(queued) and queued[guest_run].get('added_by_guest_id'):
        guest_run += 1
    return playing, (queued[:guest_run] + pending + queued[guest_run:])[:MAX_QUEUE]


def signature(rows: Iterable[Mapping[str, Any]], status: str | None) -> tuple[Any, ...]:
    """What a guest sees of the queue and the status; a change raises the revision."""
    playing, queue = ordered(rows)
    return (
        int(playing['id']) if playing else None,
        tuple((int(r['id']), r.get('state') == 'pending') for r in queue),
        status,
    )


def playback(session: Mapping[str, Any]) -> dict[str, Any]:
    """The last reported playback of the host device, or `stopped` before the first report."""
    stored: Any = session.get('playback_json')
    if isinstance(stored, (str, bytes)):
        try:
            stored = json.loads(stored)
        except ValueError:
            stored = None
    if not isinstance(stored, dict):
        stored = {}
    status = stored.get('status') if stored.get('status') in PLAYBACK_STATUSES else 'stopped'
    try:
        position = max(0, int(stored.get('position_ms') or 0))
    except (TypeError, ValueError):
        position = 0
    return {'status': status, 'position_ms': position, 'reported_at': stored.get('reported_at')}


def host_online(session: Mapping[str, Any], now: datetime) -> bool:
    """Whether the host device reported within HOST_ONLINE_SECONDS."""
    seen = session.get('host_seen_at')
    return (
        session.get('status') == 'active'
        and isinstance(seen, datetime)
        and (now - seen).total_seconds() <= HOST_ONLINE_SECONDS
    )


def build(
    session: Mapping[str, Any],
    rows: Sequence[Mapping[str, Any]],
    now: datetime,
    *,
    me: Mapping[str, Any] | None = None,
    guests: Sequence[Mapping[str, Any]] | None = None,
    pin: str | None = None,
) -> dict[str, Any]:
    """The State of one jam. `me` makes it a guest's state, `guests` an owner's."""
    jam_id = str(session['id'])
    playing, queue = ordered(rows)
    state: dict[str, Any] = {
        'jam_id': jam_id,
        'revision': int(session.get('revision') or 0),
        'status': session.get('status') or 'ended',
        'ended_reason': session.get('ended_reason'),
        'guest_playback': bool(session.get('guest_playback')),
        'host_online': host_online(session, now),
        'host_device_name': session.get('host_device_name'),
        'playback': playback(session),
        'now_playing': song(jam_id, playing) if playing else None,
        'queue': [song(jam_id, row) for row in queue],
    }
    if me is not None:
        state['me'] = dict(me)
        # Which songs this guest added: the page offers Remove on those. By id, never by
        # nickname, because two guests may pick the same name.
        mine = {int(row['id']) for row in rows if row.get('added_by_guest_id') == me.get('guest_id')}
        for item in ([state['now_playing']] if state['now_playing'] else []) + state['queue']:
            item['mine'] = item['occurrence'] in mine
    if guests is not None:
        state['guests'] = [
            {'guest_id': g['id'], 'nickname': g['nickname'], 'joined_at': iso(g.get('joined_at'))} for g in guests
        ]
        state['pin'] = pin
        state['qr_url'] = None
    return state


@dataclass
class ReportPlan:
    """What one host report changes in `jam_queue`.

    `keep`: (occurrence, position, state) of rows that stay. `insert`: (window index, item) of
    songs the server has not seen, which get a new occurrence. `finish`: occurrence -> `played`
    or `removed` for rows that left the window. `window`: per reported item, its occurrence, or
    None where `insert` gives it one.
    """

    keep: list[tuple[int, int, str]] = field(default_factory=list)
    insert: list[tuple[int, Mapping[str, Any]]] = field(default_factory=list)
    finish: dict[int, str] = field(default_factory=dict)
    window: list[int | None] = field(default_factory=list)


def plan_report(
    known: Mapping[int, Mapping[str, Any]],
    items: Sequence[Mapping[str, Any]],
    add_results: Mapping[int, str],
) -> ReportPlan:
    """Map a reported window (the current song first) onto the rows of the jam.

    `known` holds the jam's active rows and any row the report names, by occurrence.
    `add_results` maps the occurrence of an applied `add` to its result. An occurrence that
    is not in this jam, or that the report repeats, counts as a new song.
    """
    plan = ReportPlan()
    seen: set[int] = set()
    for index, item in enumerate(items):
        occurrence = item.get('occurrence')
        if isinstance(occurrence, int) and occurrence in known and occurrence not in seen:
            seen.add(occurrence)
            plan.keep.append((occurrence, index, 'playing' if index == 0 else 'queued'))
            plan.window.append(occurrence)
        else:
            plan.insert.append((index, item))
            plan.window.append(None)

    current = items[0].get('occurrence') if items else None
    current_row = known.get(current) if isinstance(current, int) else None
    current_position = (
        int(current_row.get('position') or 0)
        if current_row is not None and current_row.get('state') in ('playing', 'queued')
        else None
    )
    extra = 0
    for occurrence, row in sorted(known.items()):
        if occurrence in seen:
            continue
        state = row.get('state')
        if state == 'pending':
            result = add_results.get(occurrence)
            if result is None:
                continue
            if result == 'ok':
                plan.keep.append((occurrence, OUTSIDE_WINDOW + extra, 'queued'))
                extra += 1
            else:
                plan.finish[occurrence] = 'removed'
        elif state == 'playing':
            plan.finish[occurrence] = 'played'
        elif state == 'queued' and int(row.get('position') or 0) >= OUTSIDE_WINDOW:
            continue
        elif state == 'queued':
            behind = current_position is not None and int(row.get('position') or 0) < current_position
            plan.finish[occurrence] = 'played' if behind else 'removed'
    return plan
