#!/usr/bin/env python3
"""One-off: give imported listens a believable time of day again (bug report 039).

Bug report 039 moved `listened_at` to the moment of any UPDATE until migrate_v33. Imported
listens took the worst of it: the ListenBrainz import of 2026-07-05 and the LMS history import
of 2026-07-23 left thousands of listens stamped on a handful of seconds of that night or
afternoon, and later rematch misses moved more of them to the second of the miss. Wrapped then
shows a spike at 03:00 and one very busy day.

The script sorts every listen of an imported source (`listenbrainz*`, `lms-history-import*`)
into one of three actions:

* `restore` -- an unmatched ListenBrainz listen keeps the listen ListenBrainz sent in its
  `data` column. When `$.listened_at` there differs from the stored time, the stored time goes
  back to it. That is the real time, not an estimate.
* `duplicate` -- a restored time, or an estimated window, already holds the same play
  (another listen of the same user within 5 seconds, or for a matched listen the same track
  from the later ListenBrainz import inside the window). The copy is deleted: it was counted
  twice.
* `estimate` -- an imported listen on a stamped second (three or more listens of one user in
  one second, which nobody plays) with no `data`. Its date is the date of a ListenBrainz
  listen restored from the same stamped second, when there is one, else its own date. Its time
  of day is drawn from the user's genuine listens on that weekday: live sources only, stamped
  seconds left out. A user with fewer than MIN_SAMPLE genuine listens on that weekday falls
  back to the user's whole week, then to every user on that weekday, then to every user.

The draw is seeded by the table and id, so a dry run and the apply that follows decide the
same. A second run finds nothing to do: a restored listen matches its `data`, and an
estimated one is no longer on a stamped second.

All times are read with UNIX_TIMESTAMP() and written with FROM_UNIXTIME() on a session pinned
to +00:00. The local day and hour use --tz, which must match `wrapped_server_tz`.

Usage, in the music-manager container (it has pymysql and the DB_* environment):

    python3 tools/redistribute_imported_listen_times.py                       # dry run
    python3 tools/redistribute_imported_listen_times.py --apply --backup /backup/listen-times.jsonl
    python3 tools/redistribute_imported_listen_times.py --rollback /backup/listen-times.jsonl

`--apply` writes every old value (and every deleted row whole) to the backup file before the
first write, then works in batches of BATCH, one transaction each. Both `--apply` and
`--rollback` delete the stored Wrapped tabs of the users they touched and of the Library tab,
so the next visit computes them again.
"""

from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import os
import random
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

LISTENS = 'scrobble_listens'
UNMATCHED = 'scrobble_unmatched_listens'
TABLES = (LISTENS, UNMATCHED)

#: Sources whose time came from an import, not from a live player.
IMPORTED_PREFIXES = ('listenbrainz', 'lms-history-import')
#: `source` of the later ListenBrainz import, which stored the real time.
REIMPORT_SOURCE = 'listenbrainz'
#: This many listens of one user in one second is a stamp, not listening.
STAMP_MIN = 3
#: A stored time this far from the `data` time has been moved.
MOVED_SECONDS = 5
#: Two listens of one user this close together are the same play.
SAME_PLAY_SECONDS = 5
#: Genuine listens a bucket needs before the sampler trusts it.
MIN_SAMPLE = 100
#: Spread around a sampled genuine time, so no two estimates copy one listen exactly.
JITTER_SECONDS = 10 * 60
#: A listen this soon after the previous one of the same user is a burst, not listening
#: (2026-09-14: 459 web player listens in eight minutes at 03:37), so it is no model.
MIN_GAP_SECONDS = 30
#: Margin around an estimate's window when looking for the same play from another import.
WINDOW_MARGIN_SECONDS = 600
BATCH = 500
DEFAULT_SEED = 'listen-times-2026-11'
DEFAULT_TZ = 'Europe/Amsterdam'
DAY = 86400

READ_SQL = {
    LISTENS: (
        'SELECT id, username, source, UNIX_TIMESTAMP(listened_at) AS at, track_id, '
        'NULL AS artist_name, NULL AS track_title, NULL AS original_at FROM scrobble_listens'
    ),
    UNMATCHED: (
        'SELECT id, username, source, UNIX_TIMESTAMP(listened_at) AS at, NULL AS track_id, '
        "artist_name, track_title, JSON_VALUE(data, '$.listened_at') AS original_at "
        'FROM scrobble_unmatched_listens'
    ),
}
UPDATE_SQL = 'UPDATE {table} SET listened_at = FROM_UNIXTIME(%s) WHERE id = %s AND listened_at = FROM_UNIXTIME(%s)'
SELECT_ROW_SQL = 'SELECT * FROM {table} WHERE id = %s'
DELETE_SQL = 'DELETE FROM {table} WHERE id = %s'
SNAPSHOT_SQL = "DELETE FROM wrapped_snapshots WHERE scope = 'library' OR username = %s"
DUPLICATE_ENTRY = 1062


@dataclass(frozen=True)
class Listen:  # pylint: disable=too-many-instance-attributes  # one per column read
    """One row of either listen table, its time as whole Unix seconds."""

    table: str
    id: int
    username: str
    source: str | None
    at: int
    track_id: int | None = None
    artist: str | None = None
    title: str | None = None
    original_at: int | None = None

    @property
    def user(self) -> str:
        """The account, compared case-insensitively like everywhere else."""
        return self.username.casefold()

    @property
    def imported(self) -> bool:
        """Whether the time came from an import."""
        return is_imported(self.source)

    @property
    def moved(self) -> bool:
        """Whether `data` holds a time other than the stored one."""
        return self.original_at is not None and abs(self.at - self.original_at) >= MOVED_SECONDS


@dataclass(frozen=True)
class Change:
    """What happens to one listen."""

    table: str
    id: int
    username: str
    action: str  # 'restore', 'estimate' or 'duplicate'
    old_at: int
    new_at: int | None  # None for a duplicate, which is deleted


def is_imported(source: str | None) -> bool:
    """Whether a `source` names an import rather than a live player."""
    return (source or '').lower().startswith(IMPORTED_PREFIXES)


def seeded(seed: str, *parts: object) -> random.Random:
    """A random generator that depends only on the seed and the parts, never on run order."""
    text = ':'.join([seed, *(str(p) for p in parts)])
    return random.Random(int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], 'big'))


def stamped_seconds(listens: Iterable[Listen]) -> set[tuple[str, int]]:
    """The (user, second) pairs that hold STAMP_MIN listens or more, over both tables."""
    counts = Counter((listen.user, listen.at) for listen in listens)
    return {key for key, n in counts.items() if n >= STAMP_MIN}


def genuine_listens(listens: Sequence[Listen], stamps: set[tuple[str, int]]) -> list[Listen]:
    """Live listens that model a day: not imported, not on a stamped second, not in a burst.

    A burst is a listen less than MIN_GAP_SECONDS after the previous listen of the same user,
    whatever its source.
    """
    previous: dict[str, int] = {}
    result = []
    for listen in sorted(listens, key=lambda li: (li.user, li.at)):
        last = previous.get(listen.user)
        previous[listen.user] = listen.at
        if listen.imported or (listen.user, listen.at) in stamps:
            continue
        if last is not None and listen.at - last < MIN_GAP_SECONDS:
            continue
        result.append(listen)
    return result


def local_time(epoch: int, zone: ZoneInfo) -> datetime:
    """A Unix time as a wall-clock time in `zone`."""
    return datetime.fromtimestamp(epoch, UTC).astimezone(zone)


def to_epoch(day: date, seconds_of_day: int, zone: ZoneInfo) -> int:
    """The Unix time of a wall-clock moment on `day` in `zone`; a DST change that day is honoured."""
    wall = datetime(day.year, day.month, day.day) + timedelta(seconds=seconds_of_day)
    return int(wall.replace(tzinfo=zone).timestamp())


@dataclass
class Distribution:
    """The genuine listens' seconds of the day, by user and weekday, with fallbacks."""

    by_user_day: dict[tuple[str, int], list[int]] = field(default_factory=lambda: defaultdict(list))
    by_user: dict[str, list[int]] = field(default_factory=lambda: defaultdict(list))
    by_day: dict[int, list[int]] = field(default_factory=lambda: defaultdict(list))
    everyone: list[int] = field(default_factory=list)

    @classmethod
    def build(cls, genuine: Iterable[Listen], zone: ZoneInfo) -> Distribution:
        """Bucket every genuine listen by its local weekday and second of the day."""
        dist = cls()
        for listen in genuine:
            local = local_time(listen.at, zone)
            second = local.hour * 3600 + local.minute * 60 + local.second
            weekday = local.weekday()
            dist.by_user_day[(listen.user, weekday)].append(second)
            dist.by_user[listen.user].append(second)
            dist.by_day[weekday].append(second)
            dist.everyone.append(second)
        return dist

    def bucket(self, user: str, weekday: int) -> tuple[str, Sequence[int]]:
        """The first bucket with MIN_SAMPLE listens, and its name; else everyone's."""
        for name, values in (
            ('user+weekday', self.by_user_day.get((user, weekday), [])),
            ('user', self.by_user.get(user, [])),
            ('weekday', self.by_day.get(weekday, [])),
        ):
            if len(values) >= MIN_SAMPLE:
                return name, values
        return 'everyone', self.everyone

    def sample(self, user: str, weekday: int, rng: random.Random) -> tuple[str, int]:
        """One second of the day: a genuine listen's, moved by up to JITTER_SECONDS."""
        name, values = self.bucket(user, weekday)
        if not values:
            raise ValueError('no genuine listens to sample from')
        base = values[rng.randrange(len(values))]
        second = base + rng.randint(-JITTER_SECONDS, JITTER_SECONDS)
        return name, min(max(second, 0), DAY - 1)


@dataclass
class Plan:
    """Every change a run would make, and what the operator needs to judge it."""

    changes: list[Change]
    listens: list[Listen]
    zone: ZoneInfo
    buckets: Counter = field(default_factory=Counter)
    unsampled: int = 0

    def after(self) -> list[Listen]:
        """The listens as they would be after the apply; duplicates gone."""
        by_key = {(c.table, c.id): c for c in self.changes}
        result = []
        for listen in self.listens:
            change = by_key.get((listen.table, listen.id))
            if change is None:
                result.append(listen)
            elif change.new_at is not None:
                result.append(Listen(**{**listen.__dict__, 'at': change.new_at}))
        return result

    def users(self) -> set[str]:
        """The accounts whose listens change, as stored."""
        return {c.username for c in self.changes}

    def describe(self) -> str:
        """Counts, hour histograms before and after, and the busiest days."""
        lines = []
        actions = Counter(c.action for c in self.changes)
        by_table = Counter((c.table, c.action) for c in self.changes)
        lines.append(f'Zone: {self.zone.key}')
        lines.append(
            f'Changes: {len(self.changes)}  restore={actions["restore"]}  '
            f'estimate={actions["estimate"]}  duplicate={actions["duplicate"]}'
        )
        for (table, action), n in sorted(by_table.items()):
            lines.append(f'  {table:28} {action:10} {n}')
        if self.buckets:
            lines.append(f'Estimates drawn from: {dict(sorted(self.buckets.items()))}')
        if self.unsampled:
            lines.append(f'Left alone, no genuine listens to sample from: {self.unsampled}')
        lines.extend(self._user_lines())
        after = self.after()
        lines.append('')
        lines.append('Imported listens per local hour (before -> after), genuine listens for comparison:')
        lines.extend(hour_table(self.listens, after, self.zone))
        lines.append('')
        lines.append('Busiest days, all listens (before):')
        lines.extend(busiest_days(self.listens, self.zone))
        lines.append('Busiest days, all listens (after):')
        lines.extend(busiest_days(after, self.zone))
        return '\n'.join(lines)

    def _user_lines(self) -> list[str]:
        per_user: dict[str, Counter] = defaultdict(Counter)
        span: dict[str, list[int]] = defaultdict(list)
        for listen in self.listens:
            per_user[listen.username]['imported' if listen.imported else 'genuine'] += 1
            span[listen.username].append(listen.at)
        lines = ['Listens per user (both tables):']
        for name in sorted(per_user, key=lambda n: -sum(per_user[n].values())):
            first = datetime.fromtimestamp(min(span[name]), UTC).date()
            last = datetime.fromtimestamp(max(span[name]), UTC).date()
            counts = per_user[name]
            lines.append(f'  {name}: imported={counts["imported"]} genuine={counts["genuine"]} ({first} .. {last})')
        return lines


def hour_table(before: Sequence[Listen], after: Sequence[Listen], zone: ZoneInfo) -> list[str]:
    """One line per local hour: imported before, imported after, genuine, with a bar for after."""

    def hours(listens: Iterable[Listen]) -> Counter:
        return Counter(local_time(listen.at, zone).hour for listen in listens)

    old = hours(listen for listen in before if listen.imported)
    new = hours(listen for listen in after if listen.imported)
    real = hours(listen for listen in before if not listen.imported)
    peak = max([*old.values(), *new.values(), 1])
    lines = ['  hour  before   after  genuine']
    for hour in range(24):
        marks = '#' * round(40 * new[hour] / peak)
        lines.append(f'  {hour:02d}  {old[hour]:7d} {new[hour]:7d} {real[hour]:8d}  {marks}')
    return lines


def busiest_days(listens: Iterable[Listen], zone: ZoneInfo, top: int = 5) -> list[str]:
    """The `top` local days with the most listens."""
    days = Counter(local_time(listen.at, zone).date() for listen in listens)
    return [f'  {day}  {n}' for day, n in days.most_common(top)]


class _Times:
    """Per user, the sorted Unix times of listens that stay where they are, for the same-play check."""

    def __init__(self, listens: Iterable[Listen]):
        self._times: dict[str, list[int]] = defaultdict(list)
        for listen in listens:
            self._times[listen.user].append(listen.at)
        for values in self._times.values():
            values.sort()

    def near(self, user: str, at: int, seconds: int = SAME_PLAY_SECONDS) -> bool:
        """Whether a listen of `user` lies within `seconds` of `at`."""
        values = self._times.get(user, [])
        index = bisect.bisect_left(values, at - seconds)
        return index < len(values) and values[index] <= at + seconds

    def add(self, user: str, at: int) -> None:
        """Count a listen that has just been given this time."""
        bisect.insort(self._times[user], at)


def plan(listens: Sequence[Listen], zone: ZoneInfo, seed: str = DEFAULT_SEED) -> Plan:  # pylint: disable=too-many-locals
    """Decide every change; touches no database."""
    stamps = stamped_seconds(listens)
    restores = sorted((li for li in listens if li.table == UNMATCHED and li.moved), key=lambda li: li.id)
    estimates = sorted(
        (li for li in listens if li.imported and (li.user, li.at) in stamps and li.original_at is None),
        key=lambda li: (li.table, li.id),
    )
    moving = {(li.table, li.id) for li in (*restores, *estimates)}
    staying = [li for li in listens if (li.table, li.id) not in moving]
    genuine = genuine_listens(listens, stamps)
    result = Plan(changes=[], listens=list(listens), zone=zone)

    # Restore first: those times are known, and an estimate must not land on one.
    times = _Times(staying)
    siblings: dict[tuple[str, int], list[int]] = defaultdict(list)
    for listen in restores:
        assert listen.original_at is not None
        siblings[(listen.user, listen.at)].append(listen.original_at)
        if times.near(listen.user, listen.original_at):
            result.changes.append(Change(listen.table, listen.id, listen.username, 'duplicate', listen.at, None))
            continue
        times.add(listen.user, listen.original_at)
        result.changes.append(
            Change(listen.table, listen.id, listen.username, 'restore', listen.at, listen.original_at)
        )

    _estimate(result, estimates, staying, siblings, times, Distribution.build(genuine, zone), seed)
    return result


def _estimate(  # pylint: disable=too-many-arguments,too-many-positional-arguments,too-many-locals
    result: Plan,
    estimates: Sequence[Listen],
    staying: Sequence[Listen],
    siblings: dict[tuple[str, int], list[int]],
    times: _Times,
    dist: Distribution,
    seed: str,
) -> None:
    """Give every stamped listen a day (its siblings' or its own) and a sampled time of day."""
    zone = result.zone
    reimported: dict[tuple[str, int], list[int]] = defaultdict(list)
    for listen in staying:
        if listen.table == LISTENS and listen.track_id is not None and listen.source == REIMPORT_SOURCE:
            reimported[(listen.user, listen.track_id)].append(listen.at)
    groups: dict[tuple[str, date], list[Listen]] = defaultdict(list)
    for listen in estimates:
        known = siblings.get((listen.user, listen.at))
        if known:
            if listen.track_id is not None and _same_play(listen, known, reimported):
                result.changes.append(Change(listen.table, listen.id, listen.username, 'duplicate', listen.at, None))
                continue
            anchor = known[seeded(seed, listen.table, listen.id).randrange(len(known))]
            day = local_time(anchor, zone).date()
        else:
            day = local_time(listen.at, zone).date()
        groups[(listen.user, day)].append(listen)

    for (user, day), members in sorted(groups.items()):
        rng = seeded(seed, user, day.isoformat())
        try:
            drawn = [dist.sample(user, day.weekday(), rng) for _ in members]
        except ValueError:
            result.unsampled += len(members)
            continue
        # The import kept its rows in order; keep the day's listens in id order too.
        drawn.sort(key=lambda pair: pair[1])
        for listen, (bucket, second) in zip(sorted(members, key=lambda li: (li.table, li.id)), drawn, strict=True):
            at = to_epoch(day, second, zone)
            while times.near(listen.user, at, 0):
                at += 1
            times.add(listen.user, at)
            result.buckets[bucket] += 1
            result.changes.append(Change(listen.table, listen.id, listen.username, 'estimate', listen.at, at))


def _same_play(listen: Listen, known: Sequence[int], reimported: dict[tuple[str, int], list[int]]) -> bool:
    """Whether the later ListenBrainz import holds this track inside the window the siblings span.

    Each of its listens is claimed once, so two stamped copies never both point at one play.
    """
    low, high = min(known) - WINDOW_MARGIN_SECONDS, max(known) + WINDOW_MARGIN_SECONDS
    assert listen.track_id is not None
    candidates = reimported.get((listen.user, listen.track_id), [])
    for index, at in enumerate(candidates):
        if low <= at <= high:
            del candidates[index]
            return True
    return False


def read(cursor) -> list[Listen]:
    """Every listen of both tables."""
    listens = []
    for table in TABLES:
        cursor.execute(READ_SQL[table])
        for row in cursor.fetchall() or []:
            original = row.get('original_at')
            listens.append(
                Listen(
                    table=table,
                    id=int(row['id']),
                    username=row['username'],
                    source=row.get('source'),
                    at=int(row['at']),
                    track_id=row.get('track_id'),
                    artist=row.get('artist_name'),
                    title=row.get('track_title'),
                    original_at=int(float(original)) if original not in (None, '') else None,
                )
            )
    return listens


def _jsonable(row: dict) -> dict:
    """A database row with its datetimes as text MariaDB reads back."""
    return {k: (v.strftime('%Y-%m-%d %H:%M:%S') if isinstance(v, datetime) else v) for k, v in row.items()}


def write_backup(conn, changes: Sequence[Change], path: str) -> None:
    """Every change, with each deleted row in full, to a JSON-lines file; flushed to disk."""
    with open(path, 'x', encoding='utf-8') as handle:
        with conn.cursor() as cursor:
            for change in changes:
                entry = change.__dict__.copy()
                if change.new_at is None:
                    cursor.execute(SELECT_ROW_SQL.format(table=change.table), (change.id,))
                    entry['row'] = _jsonable(cursor.fetchone() or {})
                handle.write(json.dumps(entry, ensure_ascii=False) + '\n')
        handle.flush()
        os.fsync(handle.fileno())


def _is_duplicate(exc: BaseException) -> bool:
    """Whether a write failed on a UNIQUE key (MariaDB 1062)."""
    args: tuple = tuple(getattr(exc, 'args', ()))
    return len(args) > 0 and args[0] == DUPLICATE_ENTRY


def apply(conn, changes: Sequence[Change], transaction) -> Counter:
    """Write the changes in batches, one transaction each. A UNIQUE collision is skipped and counted."""
    totals: Counter = Counter()
    for start in range(0, len(changes), BATCH):
        with transaction(conn), conn.cursor() as cursor:
            for change in changes[start : start + BATCH]:
                try:
                    if change.new_at is None:
                        cursor.execute(DELETE_SQL.format(table=change.table), (change.id,))
                    else:
                        cursor.execute(UPDATE_SQL.format(table=change.table), (change.new_at, change.id, change.old_at))
                except Exception as exc:  # pylint: disable=broad-except  # only 1062 is expected
                    if not _is_duplicate(exc):
                        raise
                    totals['collision'] += 1
                    continue
                totals[change.action if cursor.rowcount else 'changed_since_read'] += 1
    return totals


def _backup_table(entry: dict) -> str:
    """The table a backup entry names, if it is one of the two this tool writes; else ValueError."""
    table = entry.get('table')
    if table not in (LISTENS, UNMATCHED):
        raise ValueError(f'backup entry names an unknown table: {table!r}')
    return str(table)


def _backup_columns(row: dict) -> list[str]:
    """The column names of a deleted row from a backup, if each is a plain identifier; else ValueError."""
    for column in row:
        if not (isinstance(column, str) and column.isidentifier() and column.isascii()):
            raise ValueError(f'backup row has an unexpected column name: {column!r}')
    return list(row)


def rollback(conn, path: str, transaction) -> tuple[Counter, set[str]]:
    """Put every listen in a backup file back: times first, then the deleted rows."""
    with open(path, encoding='utf-8') as handle:
        entries = [json.loads(line) for line in handle if line.strip()]
    for entry in entries:  # the file comes from outside the process: check every name before any write
        _backup_table(entry)
        _backup_columns(entry.get('row') or {})
    totals: Counter = Counter()
    with transaction(conn), conn.cursor() as cursor:
        for entry in entries:
            if entry['new_at'] is not None:
                cursor.execute(
                    UPDATE_SQL.format(table=_backup_table(entry)), (entry['old_at'], entry['id'], entry['new_at'])
                )
                totals['time'] += cursor.rowcount or 0
        for entry in entries:
            row = entry.get('row')
            if entry['new_at'] is None and row:
                columns = ', '.join(f'`{c}`' for c in _backup_columns(row))
                marks = ', '.join(['%s'] * len(row))
                cursor.execute(
                    f'INSERT IGNORE INTO {_backup_table(entry)} ({columns}) VALUES ({marks})', tuple(row.values())
                )
                totals['row'] += cursor.rowcount or 0
    return totals, {entry['username'] for entry in entries}


def drop_snapshots(conn, users: Iterable[str], transaction) -> int:
    """Delete the stored Wrapped tabs of these users and the Library tab; they are computed again."""
    removed = 0
    with transaction(conn), conn.cursor() as cursor:
        for user in sorted(set(users)) or ['']:
            cursor.execute(SNAPSHOT_SQL, (user,))
            removed += cursor.rowcount or 0
    return removed


def _zone_name() -> str:  # pragma: no cover - reads production configuration
    try:
        from services.common.config_store import ConfigStore  # pylint: disable=import-outside-toplevel

        return ConfigStore().get('wrapped_server_tz') or DEFAULT_TZ
    except Exception:  # pylint: disable=broad-except  # outside the container: the default
        return DEFAULT_TZ


def _connection():  # pragma: no cover - production only
    import pymysql  # pylint: disable=import-outside-toplevel

    conn = pymysql.connect(
        host=os.getenv('DB_HOST', 'db'),
        port=int(os.getenv('DB_PORT', '3306')),
        user=os.getenv('DB_USER', 'music-management'),
        password=os.getenv('DB_PASS', ''),
        database=os.getenv('DB_DB', 'music-management'),
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )
    with conn.cursor() as cursor:
        cursor.execute("SET time_zone = '+00:00'")
    return conn


def run(conn, args: argparse.Namespace) -> int:  # pragma: no cover - thin CLI over tested functions
    """Dry run, apply or rollback on an open connection."""
    from services.music_manager.database import transaction  # pylint: disable=import-outside-toplevel

    if args.rollback:
        totals, users = rollback(conn, args.rollback, transaction)
        print(f'Rolled back: {dict(totals)}')
        print(f'Wrapped tabs dropped: {drop_snapshots(conn, users, transaction)}')
        return 0
    with conn.cursor() as cursor:
        listens = read(cursor)
    result = plan(listens, ZoneInfo(args.tz), args.seed)
    print(result.describe())
    if not args.apply:
        print('\nDry run: nothing written. Add --apply --backup FILE to write.')
        return 0
    if not args.backup:
        print('--apply needs --backup FILE', file=sys.stderr)
        return 2
    if not result.changes:
        print('Nothing to do.')
        return 0
    write_backup(conn, result.changes, args.backup)
    print(f'\nBackup written: {args.backup} ({len(result.changes)} lines)')
    print(f'Applied: {dict(apply(conn, result.changes, transaction))}')
    print(f'Wrapped tabs dropped: {drop_snapshots(conn, result.users(), transaction)}')
    print(f'Undo with: python3 tools/redistribute_imported_listen_times.py --rollback {args.backup}')
    return 0


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - thin CLI over tested functions
    """Parse the arguments and run."""
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n\n', 1)[0])
    parser.add_argument('--apply', action='store_true', help='write the changes (needs --backup)')
    parser.add_argument('--backup', help='new JSON-lines file for the old values (with --apply)')
    parser.add_argument('--rollback', metavar='BACKUP', help='put the listens in this backup file back')
    parser.add_argument('--tz', default=None, help='local zone for days and hours (default: wrapped_server_tz)')
    parser.add_argument('--seed', default=DEFAULT_SEED, help='seed for the draw; keep it between dry run and apply')
    args = parser.parse_args(argv)
    args.tz = args.tz or _zone_name()
    conn = _connection()
    try:
        return run(conn, args)
    finally:
        conn.close()


if __name__ == '__main__':  # pragma: no cover
    sys.exit(main())
