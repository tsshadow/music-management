"""The jam tables: start, join, commands, host reports, owner actions and expiry.

Every write that touches more than one row runs in `transaction(conn)` and first locks the
`jam_sessions` row with `SELECT ... FOR UPDATE`, so two guests that add at the same time get two
positions and one revision each (docs/designs/jam/technical.md, Data Model).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import pymysql

from services.music_manager.database import transaction
from services.music_manager.jams import state as jam_state
from services.music_manager.jams import tokens
from services.music_manager.jams.settings import JamSettings

logger = logging.getLogger('music-manager.jams')

COMMAND_KINDS = ('play', 'pause', 'next', 'previous', 'add', 'remove')
PLAYBACK_KINDS = ('play', 'pause', 'next', 'previous')
APPLY_RESULTS = ('ok', 'stale', 'failed')
#: The most songs a start or a report may carry: the current one and 99 next.
MAX_WINDOW = 100
#: Ended jams are deleted after this many days.
KEEP_ENDED_DAYS = 7
PIN_TRIES = 20
#: `ended_reason` values.
ENDED_BY_HOST = 'ended'
ENDED_TIME_LIMIT = 'time_limit'
ENDED_HOST_OFFLINE = 'host_offline'

_SESSION_COLUMNS = (
    'id, owner_user_id, status, guest_playback, revision, host_device_id, host_device_name, host_seen_at, '
    'playback_json, created_at, ends_at, ended_at, ended_reason'
)
_QUEUE_COLUMNS = (
    'q.id, q.track_uid, q.lms_track_id, q.position, q.added_by_guest_id, q.state, q.title, q.artist, q.album, '
    'q.duration, q.cover_art, g.nickname'
)


class JamError(Exception):
    """A refusal with its HTTP status and the `detail` code of the contract."""

    def __init__(self, status: int, detail: str, **extra: Any) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail
        self.extra = extra


def not_found() -> JamError:
    """The one 404 body for a wrong PIN, an expired PIN, an ended jam and an unknown id."""
    return JamError(404, 'not_found')


def ended() -> JamError:
    """410 for a jam that has ended."""
    return JamError(410, 'ended')


def _clip(value: Any, length: int) -> str | None:
    if value is None:
        return None
    text = str(value)
    return text[:length] if text else None


def _duration(value: Any) -> int | None:
    try:
        return max(0, int(round(float(value))))
    except (TypeError, ValueError):
        return None


# --- reads -------------------------------------------------------------------------------------


def load_session(cursor: Any, jam_id: str, *, lock: bool = False) -> dict[str, Any] | None:
    """The `jam_sessions` row, locked for the transaction when `lock` is set."""
    if not tokens.is_id(jam_id):
        return None
    suffix = ' FOR UPDATE' if lock else ''
    cursor.execute(f'SELECT {_SESSION_COLUMNS} FROM jam_sessions WHERE id = %s{suffix}', (jam_id,))
    row = cursor.fetchone()
    return dict(row) if row else None


def active_session_of(cursor: Any, owner_user_id: int) -> dict[str, Any] | None:
    """The owner's active jam, if any."""
    cursor.execute(
        f"SELECT {_SESSION_COLUMNS} FROM jam_sessions WHERE owner_user_id = %s AND status = 'active'",
        (owner_user_id,),
    )
    row = cursor.fetchone()
    return dict(row) if row else None


def active_rows(cursor: Any, jam_id: str) -> list[dict[str, Any]]:
    """The pending, queued and playing rows of a jam, with the nickname of who added each."""
    cursor.execute(
        f'SELECT {_QUEUE_COLUMNS} FROM jam_queue q LEFT JOIN jam_guests g ON g.id = q.added_by_guest_id '
        "WHERE q.jam_id = %s AND q.state IN ('pending', 'queued', 'playing') ORDER BY q.position, q.id",
        (jam_id,),
    )
    return [dict(row) for row in cursor.fetchall()]


def active_guests(cursor: Any, jam_id: str) -> list[dict[str, Any]]:
    """The guests that have not left and were not removed, in the order they joined."""
    cursor.execute(
        'SELECT id, nickname, joined_at FROM jam_guests WHERE jam_id = %s AND removed_at IS NULL ORDER BY joined_at, id',
        (jam_id,),
    )
    return [dict(row) for row in cursor.fetchall()]


def active_pin(cursor: Any, jam_id: str) -> str | None:
    """The PIN of the invite that still works."""
    cursor.execute(
        'SELECT pin FROM jam_invites WHERE jam_id = %s AND revoked_at IS NULL ORDER BY id DESC LIMIT 1', (jam_id,)
    )
    row = cursor.fetchone()
    return row['pin'] if row else None


def load_guest(cursor: Any, guest_id: str) -> dict[str, Any] | None:
    """A `jam_guests` row by id."""
    cursor.execute(
        'SELECT id, jam_id, nickname, secret_hash, joined_at, last_seen_at, removed_at FROM jam_guests WHERE id = %s',
        (guest_id,),
    )
    row = cursor.fetchone()
    return dict(row) if row else None


def touch_guest(cursor: Any, guest: Mapping[str, Any], now: datetime) -> None:
    """Record that the guest polled, at most once a minute."""
    seen = guest.get('last_seen_at')
    if isinstance(seen, datetime) and (now - seen).total_seconds() < 60:
        return
    cursor.execute('UPDATE jam_guests SET last_seen_at = %s WHERE id = %s', (now, guest['id']))


def guest_queued(cursor: Any, jam_id: str, guest_id: str) -> int:
    """Songs of this guest that have not played: pending or queued."""
    cursor.execute(
        "SELECT COUNT(*) AS n FROM jam_queue WHERE jam_id = %s AND added_by_guest_id = %s AND state IN ('pending', 'queued')",
        (jam_id, guest_id),
    )
    row = cursor.fetchone()
    return int(row['n']) if row else 0


def owner_state(cursor: Any, session: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    """The State the owner gets: with the guests and the PIN."""
    jam_id = str(session['id'])
    return jam_state.build(
        session,
        active_rows(cursor, jam_id),
        now,
        guests=active_guests(cursor, jam_id),
        pin=active_pin(cursor, jam_id) if session.get('status') == 'active' else None,
    )


def guest_state(
    cursor: Any, session: Mapping[str, Any], guest: Mapping[str, Any], settings: JamSettings, now: datetime
) -> dict[str, Any]:
    """The State a guest gets: with `me`, without the guests and the PIN."""
    jam_id = str(session['id'])
    me = {
        'guest_id': guest['id'],
        'nickname': guest['nickname'],
        'queued': guest_queued(cursor, jam_id, str(guest['id'])),
        'limit': settings.guest_queue_limit,
    }
    return jam_state.build(session, active_rows(cursor, jam_id), now, me=me)


def queued_track_uids(cursor: Any, jam_id: str) -> set[str]:
    """The track_uids that are pending, queued or playing in the jam."""
    cursor.execute(
        "SELECT DISTINCT track_uid FROM jam_queue WHERE jam_id = %s AND state IN ('pending', 'queued', 'playing') "
        'AND track_uid IS NOT NULL',
        (jam_id,),
    )
    return {row['track_uid'] for row in cursor.fetchall()}


def queue_row(cursor: Any, jam_id: str, occurrence: int) -> dict[str, Any] | None:
    """One `jam_queue` row of the jam."""
    cursor.execute(
        f'SELECT {_QUEUE_COLUMNS} FROM jam_queue q LEFT JOIN jam_guests g ON g.id = q.added_by_guest_id '
        'WHERE q.jam_id = %s AND q.id = %s',
        (jam_id, occurrence),
    )
    row = cursor.fetchone()
    return dict(row) if row else None


# --- writes ------------------------------------------------------------------------------------


def _bump(cursor: Any, jam_id: str) -> None:
    cursor.execute('UPDATE jam_sessions SET revision = revision + 1 WHERE id = %s', (jam_id,))


def _insert_row(
    cursor: Any,
    jam_id: str,
    item: Mapping[str, Any],
    position: int,
    state: str,
    now: datetime,
    guest_id: str | None = None,
) -> int:
    """Insert one song into `jam_queue` and return its occurrence id."""
    cursor.execute(
        'INSERT INTO jam_queue (jam_id, track_uid, lms_track_id, position, added_by_guest_id, state, title, '
        'artist, album, duration, cover_art, added_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)',
        (
            jam_id,
            _clip(item.get('track_uid'), 255),
            _clip(item.get('lms_track_id'), 64),
            position,
            guest_id,
            state,
            _clip(item.get('title'), 512),
            _clip(item.get('artist'), 512),
            _clip(item.get('album'), 512),
            _duration(item.get('duration')),
            _clip(item.get('cover_art'), 128),
            now,
        ),
    )
    return int(cursor.lastrowid)


def _new_invite(cursor: Any, jam_id: str, now: datetime) -> tuple[str, str]:
    """Insert an invite with a PIN no other working invite has; return `(pin, token)`."""
    token = tokens.new_token()
    for _ in range(PIN_TRIES):
        pin = tokens.new_pin()
        cursor.execute('SELECT id FROM jam_invites WHERE active_pin = %s', (pin,))
        if cursor.fetchone():
            continue
        try:
            cursor.execute(
                'INSERT INTO jam_invites (jam_id, pin, token_hash, created_at) VALUES (%s, %s, %s, %s)',
                (jam_id, pin, tokens.digest(token), now),
            )
        except pymysql.err.IntegrityError:
            continue
        return pin, token
    raise JamError(503, 'no_free_pin')


def _revoke_invites(cursor: Any, jam_id: str, now: datetime) -> None:
    cursor.execute('UPDATE jam_invites SET revoked_at = %s WHERE jam_id = %s AND revoked_at IS NULL', (now, jam_id))


def window(queue: Sequence[Mapping[str, Any]], current_index: int) -> list[Mapping[str, Any]]:
    """The current song and at most 99 next ones of a host queue."""
    if not queue:
        return []
    if current_index < 0 or current_index >= len(queue):
        raise JamError(422, 'current_index out of range')
    return list(queue[current_index : current_index + MAX_WINDOW])


@dataclass
class Started:
    """A new jam: its id, the QR token (given out once) and the occurrence of each queue item."""

    jam_id: str
    token: str
    occurrences: list[int]


def start(
    conn: Any,
    owner_user_id: int,
    *,
    device_id: str,
    device_name: str | None,
    queue: Sequence[Mapping[str, Any]],
    current_index: int,
    guest_playback: bool,
    settings: JamSettings,
    now: datetime,
) -> Started:
    """Start a jam for the owner, with the window of the host queue; 409 when one is active."""
    items = window(queue, current_index)
    jam_id = tokens.new_id()
    with conn.cursor() as cursor:
        existing = active_session_of(cursor, owner_user_id)
        if existing:
            raise JamError(409, 'already_active', jam_id=existing['id'])
        try:
            with transaction(conn):
                cursor.execute(
                    'INSERT INTO jam_sessions (id, owner_user_id, status, guest_playback, revision, host_device_id, '
                    'host_device_name, host_seen_at, playback_json, created_at, ends_at) '
                    "VALUES (%s, %s, 'active', %s, 1, %s, %s, %s, %s, %s, %s)",
                    (
                        jam_id,
                        owner_user_id,
                        1 if guest_playback else 0,
                        device_id[:64],
                        _clip(device_name, 128),
                        now,
                        json.dumps({'status': 'stopped', 'position_ms': 0, 'reported_at': None}),
                        now,
                        now + timedelta(hours=settings.max_hours),
                    ),
                )
                _pin, token = _new_invite(cursor, jam_id, now)
                occurrences = [
                    _insert_row(cursor, jam_id, item, index, 'playing' if index == 0 else 'queued', now)
                    for index, item in enumerate(items)
                ]
        except pymysql.err.IntegrityError as exc:
            # Two starts at once: the unique key on (owner, active) lets one through.
            existing = active_session_of(cursor, owner_user_id)
            if existing:
                raise JamError(409, 'already_active', jam_id=existing['id']) from exc
            raise
    return Started(jam_id, token, occurrences)


def find_invite(cursor: Any, pin: str | None, token: str | None) -> dict[str, Any] | None:
    """The working invite of an active jam for this PIN or token, else None."""
    if pin is not None:
        if not tokens.is_pin(pin):
            return None
        cursor.execute(
            "SELECT i.jam_id FROM jam_invites i JOIN jam_sessions s ON s.id = i.jam_id "
            "WHERE i.active_pin = %s AND s.status = 'active'",
            (pin,),
        )
    elif token:
        cursor.execute(
            "SELECT i.jam_id FROM jam_invites i JOIN jam_sessions s ON s.id = i.jam_id "
            "WHERE i.token_hash = %s AND i.revoked_at IS NULL AND s.status = 'active'",
            (tokens.digest(token),),
        )
    else:
        return None
    row = cursor.fetchone()
    return dict(row) if row else None


def join(
    conn: Any, *, pin: str | None, token: str | None, nickname: str, settings: JamSettings, now: datetime
) -> tuple[str, str, str]:
    """Add a guest to the jam of this PIN or token: `(jam_id, guest_id, secret)`."""
    with conn.cursor() as cursor:
        invite = find_invite(cursor, pin, token)
        if not invite:
            raise not_found()
        jam_id = str(invite['jam_id'])
        with transaction(conn):
            session = load_session(cursor, jam_id, lock=True)
            if not session or session['status'] != 'active':
                raise not_found()
            if len(active_guests(cursor, jam_id)) >= settings.max_guests:
                raise JamError(409, 'jam_full')
            guest_id = tokens.new_id()
            secret = tokens.new_secret()
            cursor.execute(
                'INSERT INTO jam_guests (id, jam_id, nickname, secret_hash, joined_at, last_seen_at) '
                'VALUES (%s, %s, %s, %s, %s, %s)',
                (guest_id, jam_id, nickname, tokens.digest(secret), now, now),
            )
            _bump(cursor, jam_id)
    return jam_id, guest_id, secret


def existing_command(cursor: Any, jam_id: str, idempotency_key: str) -> int | None:
    """The seq of the command this key already made, if any."""
    cursor.execute('SELECT seq FROM jam_commands WHERE jam_id = %s AND idempotency_key = %s', (jam_id, idempotency_key))
    row = cursor.fetchone()
    return int(row['seq']) if row else None


def _insert_command(
    cursor: Any,
    jam_id: str,
    guest_id: str | None,
    kind: str,
    target: int | None,
    payload: Mapping[str, Any] | None,
    key: str,
    now: datetime,
    *,
    applied_result: str | None = None,
) -> int:
    cursor.execute(
        'INSERT INTO jam_commands (jam_id, guest_id, kind, target_occurrence, payload_json, idempotency_key, '
        'created_at, applied_at, result) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)',
        (
            jam_id,
            guest_id,
            kind,
            target,
            json.dumps(payload) if payload is not None else None,
            key,
            now,
            now if applied_result else None,
            applied_result,
        ),
    )
    return int(cursor.lastrowid)


def command(
    conn: Any,
    jam_id: str,
    *,
    guest: Mapping[str, Any] | None,
    kind: str,
    idempotency_key: str,
    target_occurrence: int | None,
    song: Mapping[str, Any] | None,
    settings: JamSettings,
    now: datetime,
) -> int:
    """Queue one command for the host device and return its seq.

    `guest` is None for the owner, who is never refused with `playback_off` and may remove any
    song that has not played. `song` is the resolved library song of an `add`. A repeated
    idempotency key returns the first seq and adds nothing.
    """
    if kind not in COMMAND_KINDS:
        raise JamError(422, 'unknown kind')
    guest_id = str(guest['id']) if guest else None
    with conn.cursor() as cursor, transaction(conn):
        session = load_session(cursor, jam_id, lock=True)
        if not session:
            raise not_found()
        if session['status'] != 'active':
            raise ended()
        first = existing_command(cursor, jam_id, idempotency_key)
        if first is not None:
            return first
        if guest is not None and kind in PLAYBACK_KINDS and not session.get('guest_playback'):
            raise JamError(403, 'playback_off')
        if kind == 'add':
            seq = _add(cursor, jam_id, guest, song, idempotency_key, settings, now)
        elif kind == 'remove':
            seq = _remove(cursor, jam_id, guest_id, target_occurrence, idempotency_key, now)
        else:
            target = target_occurrence
            if kind in ('next', 'previous') and target is None:
                playing, _queue = jam_state.ordered(active_rows(cursor, jam_id))
                target = int(playing['id']) if playing else None
            if kind in ('play', 'pause'):
                target = None
            seq = _insert_command(cursor, jam_id, guest_id, kind, target, None, idempotency_key, now)
        _bump(cursor, jam_id)
    return seq


def _add(
    cursor: Any,
    jam_id: str,
    guest: Mapping[str, Any] | None,
    song: Mapping[str, Any] | None,
    key: str,
    settings: JamSettings,
    now: datetime,
) -> int:
    if not song:
        raise JamError(409, 'not_playable')
    if settings.refuse_duplicates and song.get('track_uid') in queued_track_uids(cursor, jam_id):
        raise JamError(409, 'duplicate')
    guest_id = str(guest['id']) if guest else None
    if (
        guest_id
        and settings.guest_queue_limit > 0
        and guest_queued(cursor, jam_id, guest_id) >= settings.guest_queue_limit
    ):
        raise JamError(409, 'guest_limit')
    occurrence = _insert_row(cursor, jam_id, song, 0, 'pending', now, guest_id)
    payload = {
        'occurrence': occurrence,
        'lms_track_id': song.get('lms_track_id'),
        'track_uid': song.get('track_uid'),
        'title': song.get('title'),
        'artist': song.get('artist'),
        'album': song.get('album'),
        'duration': _duration(song.get('duration')),
        'cover_art': song.get('cover_art'),
        'added_by': guest['nickname'] if guest else None,
    }
    return _insert_command(cursor, jam_id, guest_id, 'add', occurrence, payload, key, now)


def _remove(cursor: Any, jam_id: str, guest_id: str | None, target: int | None, key: str, now: datetime) -> int:
    if target is None:
        raise JamError(422, 'target_occurrence is required')
    row = queue_row(cursor, jam_id, target)
    if not row or row['state'] not in ('pending', 'queued'):
        raise JamError(409, 'not_removable')
    if guest_id is not None and row.get('added_by_guest_id') != guest_id:
        raise JamError(403, 'not_yours')
    if row['state'] == 'pending':
        # The host device has not seen the add yet: cancel it here, and it never will.
        cursor.execute("UPDATE jam_queue SET state = 'removed' WHERE id = %s", (target,))
        cursor.execute(
            "UPDATE jam_commands SET applied_at = %s, result = 'cancelled' "
            "WHERE jam_id = %s AND kind = 'add' AND target_occurrence = %s AND applied_at IS NULL",
            (now, jam_id, target),
        )
        return _insert_command(cursor, jam_id, guest_id, 'remove', target, None, key, now, applied_result='ok')
    return _insert_command(cursor, jam_id, guest_id, 'remove', target, None, key, now)


def host_commands(cursor: Any, jam_id: str, after: int) -> list[dict[str, Any]]:
    """The commands the host device has not applied, after `after`, oldest first."""
    cursor.execute(
        'SELECT seq, kind, target_occurrence, payload_json FROM jam_commands '
        'WHERE jam_id = %s AND seq > %s AND applied_at IS NULL ORDER BY seq LIMIT 100',
        (jam_id, after),
    )
    commands = []
    for row in cursor.fetchall():
        kind = row['kind']
        entry: dict[str, Any] = {
            'seq': int(row['seq']),
            'kind': kind,
            'target_occurrence': (
                int(row['target_occurrence'])
                if kind in ('next', 'previous', 'remove') and row['target_occurrence'] is not None
                else None
            ),
        }
        if kind == 'add':
            payload = row.get('payload_json')
            entry['song'] = json.loads(payload) if isinstance(payload, (str, bytes)) else payload
        commands.append(entry)
    return commands


def report(
    conn: Any,
    jam_id: str,
    *,
    device_id: str,
    applied: Sequence[Mapping[str, Any]],
    queue_offset: int,
    queue: Sequence[Mapping[str, Any]],
    status: str,
    position_ms: int,
    now: datetime,
) -> tuple[int, list[int]]:
    """Store a host report; return `(revision, occurrence per queue item)`.

    The revision goes up only when the queue, the current song or the status changed; a
    heartbeat only moves `host_seen_at` and the position.
    """
    items = list(queue[:MAX_WINDOW])
    with conn.cursor() as cursor, transaction(conn):
        session = load_session(cursor, jam_id, lock=True)
        if not session:
            raise not_found()
        if session['status'] != 'active':
            raise ended()
        if session.get('host_device_id') != device_id:
            raise JamError(409, 'not_host_device')
        before_rows = active_rows(cursor, jam_id)
        before = jam_state.signature(before_rows, jam_state.playback(session)['status'])

        add_results: dict[int, str] = {}
        for entry in applied:
            cursor.execute(
                'UPDATE jam_commands SET applied_at = %s, result = %s WHERE jam_id = %s AND seq = %s AND applied_at IS NULL',
                (now, entry['result'], jam_id, int(entry['seq'])),
            )
        seqs = [int(entry['seq']) for entry in applied]
        if seqs:
            placeholders = ', '.join(['%s'] * len(seqs))
            cursor.execute(
                f"SELECT target_occurrence, result FROM jam_commands WHERE jam_id = %s AND kind = 'add' "
                f'AND seq IN ({placeholders})',
                (jam_id, *seqs),
            )
            for row in cursor.fetchall():
                if row['target_occurrence'] is not None and row['result']:
                    add_results[int(row['target_occurrence'])] = str(row['result'])

        known: dict[int, Mapping[str, Any]] = {int(row['id']): row for row in before_rows}
        named = sorted({o for o in (i.get('occurrence') for i in items) if isinstance(o, int) and o not in known})
        if named:
            placeholders = ', '.join(['%s'] * len(named))
            cursor.execute(
                f'SELECT {_QUEUE_COLUMNS} FROM jam_queue q LEFT JOIN jam_guests g ON g.id = q.added_by_guest_id '
                f'WHERE q.jam_id = %s AND q.id IN ({placeholders})',
                (jam_id, *named),
            )
            for row in cursor.fetchall():
                known[int(row['id'])] = dict(row)

        plan = jam_state.plan_report(known, items, add_results)
        occurrences = list(plan.window)
        for index, item in plan.insert:
            occurrences[index] = _insert_row(cursor, jam_id, item, index, 'playing' if index == 0 else 'queued', now)
        for occurrence, position, new_state in plan.keep:
            old = known[occurrence]
            if int(old.get('position') or 0) != position or old.get('state') != new_state:
                cursor.execute(
                    'UPDATE jam_queue SET position = %s, state = %s WHERE id = %s', (position, new_state, occurrence)
                )
        for occurrence, final in plan.finish.items():
            cursor.execute('UPDATE jam_queue SET state = %s WHERE id = %s', (final, occurrence))

        after = jam_state.signature(active_rows(cursor, jam_id), status)
        playback = {'status': status, 'position_ms': position_ms, 'reported_at': jam_state.iso(now)}
        playback['queue_offset'] = queue_offset
        changed = before != after
        cursor.execute(
            'UPDATE jam_sessions SET host_seen_at = %s, playback_json = %s'
            + (', revision = revision + 1' if changed else '')
            + ' WHERE id = %s',
            (now, json.dumps(playback), jam_id),
        )
        revision = int(session.get('revision') or 0) + (1 if changed else 0)
    return revision, [int(o) for o in occurrences if o is not None]


def set_guest_playback(conn: Any, jam_id: str, allowed: bool) -> None:
    """Allow or forbid playback control for guests; 410 when the jam ended."""
    with conn.cursor() as cursor, transaction(conn):
        session = load_session(cursor, jam_id, lock=True)
        if not session:
            raise not_found()
        if session['status'] != 'active':
            raise ended()
        cursor.execute(
            'UPDATE jam_sessions SET guest_playback = %s, revision = revision + 1 WHERE id = %s',
            (1 if allowed else 0, jam_id),
        )


def new_invite(conn: Any, jam_id: str, now: datetime) -> tuple[str, str]:
    """Revoke the old PIN and QR token and make new ones: `(pin, token)`."""
    with conn.cursor() as cursor, transaction(conn):
        session = load_session(cursor, jam_id, lock=True)
        if not session:
            raise not_found()
        if session['status'] != 'active':
            raise ended()
        _revoke_invites(cursor, jam_id, now)
        invite = _new_invite(cursor, jam_id, now)
        _bump(cursor, jam_id)
    return invite


def remove_guest(conn: Any, jam_id: str, guest_id: str, now: datetime, *, ended_ok: bool = False) -> None:
    """Take a guest out of the jam: their secret stops working. 404 for a guest of another jam."""
    with conn.cursor() as cursor, transaction(conn):
        session = load_session(cursor, jam_id, lock=True)
        if not session:
            raise not_found()
        if session['status'] != 'active' and not ended_ok:
            raise ended()
        cursor.execute(
            'UPDATE jam_guests SET removed_at = %s WHERE id = %s AND jam_id = %s AND removed_at IS NULL',
            (now, guest_id, jam_id),
        )
        if not cursor.rowcount:
            guest = load_guest(cursor, guest_id) if tokens.is_id(guest_id) else None
            if not guest or guest['jam_id'] != jam_id:
                raise not_found()
            return
        if session['status'] == 'active':
            _bump(cursor, jam_id)


def end(conn: Any, jam_id: str, now: datetime, reason: str = ENDED_BY_HOST) -> None:
    """End a jam and revoke its invites; nothing happens when it already ended."""
    with conn.cursor() as cursor, transaction(conn):
        session = load_session(cursor, jam_id, lock=True)
        if not session:
            raise not_found()
        if session['status'] != 'active':
            return
        cursor.execute(
            "UPDATE jam_sessions SET status = 'ended', ended_at = %s, ended_reason = %s, revision = revision + 1 "
            'WHERE id = %s',
            (now, reason, jam_id),
        )
        _revoke_invites(cursor, jam_id, now)


def expire(conn: Any, settings: JamSettings, now: datetime) -> tuple[int, int]:
    """End jams past `ends_at` or without a host report for too long; delete old ended ones.

    Returns `(ended, deleted)`.
    """
    offline_before = now - timedelta(minutes=settings.host_timeout_minutes)
    with conn.cursor() as cursor, transaction(conn):
        count = cursor.execute(
            "UPDATE jam_sessions SET status = 'ended', ended_at = %s, ended_reason = %s, revision = revision + 1 "
            "WHERE status = 'active' AND ends_at <= %s",
            (now, ENDED_TIME_LIMIT, now),
        )
        count = int(count or 0)
        count += int(
            cursor.execute(
                "UPDATE jam_sessions SET status = 'ended', ended_at = %s, ended_reason = %s, "
                "revision = revision + 1 WHERE status = 'active' AND COALESCE(host_seen_at, created_at) < %s",
                (now, ENDED_HOST_OFFLINE, offline_before),
            )
            or 0
        )
        cursor.execute(
            "UPDATE jam_invites i JOIN jam_sessions s ON s.id = i.jam_id SET i.revoked_at = %s "
            "WHERE s.status = 'ended' AND i.revoked_at IS NULL",
            (now,),
        )
        deleted = int(
            cursor.execute(
                "DELETE FROM jam_sessions WHERE status = 'ended' AND ended_at < %s",
                (now - timedelta(days=KEEP_ENDED_DAYS),),
            )
            or 0
        )
    return count, deleted
