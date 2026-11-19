#!/usr/bin/env python3
"""One-off: give the LMS history import listens the time LMS recorded for them (issue #268).

`scripts/migrate_lms_history.py` imported LMS's own `listen` table on 2026-07-23. Two things put
those listens at the wrong time:

* LMS stores `listen.date_time` in UTC without a zone, and the import read it as local time
  (`datetime.timestamp()` on a naive value). Every imported listen landed one hour (winter) or
  two hours (summer) early: the "stamp" of its real time.
* Bug report 039 then moved many of them to the second of an UPDATE (the import afternoon, or a
  later rematch miss), and `redistribute_imported_listen_times.py` gave the ones on a stamped
  second a sampled time of day on that wrong day.

This tool reads the LMS database the import read and pairs every listen of the import's source
with one LMS listen of the same user, one to one, in three passes:

1. a listen already on its LMS time stays (a second run finds nothing to do);
2. a listen on the stamp of an LMS listen goes to that listen's time;
3. any other listen takes the first unclaimed LMS listen of the same track: the same artist and
   title for an unmatched listen, the same library track (by file path) or title for a matched
   one, in id order, which is the order the import sent them in.

A listen that would land within SAME_PLAY_SECONDS of another listen of the same user and track
is a duplicate (the live relay stored the same play) and is deleted. A listen no LMS listen
pairs with stays where it is.

Dry run, apply, backup, rollback and the Wrapped tabs work exactly as in
`redistribute_imported_listen_times.py`, which this tool imports; its `--rollback` reads this
tool's backup too.

Usage, in the music-manager container, with both tools in one folder and /app on PYTHONPATH:

    python3 restore_lms_history_listen_times.py --lms-db /app/data/listen-times/lms.db
    python3 restore_lms_history_listen_times.py --lms-db ... --apply --backup /app/data/listen-times/b.jsonl
    python3 restore_lms_history_listen_times.py --rollback /app/data/listen-times/b.jsonl
"""

from __future__ import annotations

import argparse
import bisect
import os
import sqlite3
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from tools import redistribute_imported_listen_times as base
except ImportError:  # pragma: no cover - in the container both files sit in one folder
    import redistribute_imported_listen_times as base  # type: ignore[no-redef]

#: `source` the import gave the listens of the production LMS (`--source <file>:lms`).
IMPORT_SOURCE = 'lms-history-import-lms'
#: The zone of the machine that ran the import, which read LMS's UTC times as local ones.
IMPORT_TZ = 'Europe/Amsterdam'
#: Two listens of one user and one track this close together are the same play.
SAME_PLAY_SECONDS = base.SAME_PLAY_SECONDS
#: LMS's music mount and music-manager's mount of the same files.
LMS_MUSIC_ROOT = '/music/'
MM_MUSIC_ROOT = '/mnt/music/'

LMS_SQL = (
    'SELECT l.id, l.date_time, u.muma_id, t.name, t.artist_display_name, t.absolute_file_path '
    'FROM listen l JOIN track t ON t.id = l.track_id JOIN user u ON u.id = l.user_id'
)
USERS_SQL = 'SELECT id, username FROM users'
TITLES_SQL = (
    'SELECT t.id, t.title FROM library_tracks t JOIN (SELECT DISTINCT track_id FROM scrobble_listens) s '
    'ON s.track_id = t.id'
)
PATHS_SQL = 'SELECT file_path, track_id FROM library_media_files WHERE track_id IS NOT NULL'


def fold(text: str | None) -> str:
    """A title or artist as the comparison sees it: case-folded, outer spaces gone."""
    return (text or '').strip().casefold()


@dataclass(frozen=True)
class LmsListen:  # pylint: disable=too-many-instance-attributes  # one per column read
    """One row of LMS's `listen` table, with its real time and the time the import gave it."""

    id: int
    user: str
    at: int
    stamp: int
    artist: str
    title: str
    track_id: int | None  # the library track of its file, when music-manager still has the file

    @property
    def key(self) -> tuple[str, str, str]:
        """User, artist and title, for an unmatched listen."""
        return (self.user, fold(self.artist), fold(self.title))


def utc_epoch(date_time: str) -> int:
    """LMS's `date_time` ('2026-07-23T11:40:09.000', UTC) as Unix seconds."""
    return int(datetime.strptime(date_time.split('.')[0], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=UTC).timestamp())


def stamp_epoch(date_time: str, zone: ZoneInfo) -> int:
    """The Unix seconds the import made of the same text, reading it as wall-clock time in `zone`."""
    return int(datetime.strptime(date_time.split('.')[0], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=zone).timestamp())


def mm_path(lms_path: str) -> str:
    """LMS's absolute file path as music-manager stores it."""
    if lms_path.startswith(LMS_MUSIC_ROOT):
        return MM_MUSIC_ROOT + lms_path[len(LMS_MUSIC_ROOT) :]
    return lms_path


def read_lms(  # pylint: disable=too-many-arguments,too-many-positional-arguments
    lms_conn: sqlite3.Connection,
    usernames: dict[int, str],
    paths: dict[str, int],
    zone: ZoneInfo,
) -> list[LmsListen]:
    """Every LMS listen whose user is linked to a music-manager account."""
    result = []
    for row in lms_conn.execute(LMS_SQL):
        ident, date_time, muma_id, title, artist, path = row
        username = usernames.get(int(muma_id)) if muma_id is not None else None
        if username is None:
            continue
        result.append(
            LmsListen(
                id=int(ident),
                user=username.casefold(),
                at=utc_epoch(date_time),
                stamp=stamp_epoch(date_time, zone),
                artist=artist or '',
                title=title or '',
                track_id=paths.get(mm_path(path or '')),
            )
        )
    return result


class _Pool:
    """The LMS listens not yet paired, findable by time and by track."""

    def __init__(self, lms: Iterable[LmsListen]):
        self.claimed: set[int] = set()
        self.by_at: dict[tuple[str, int], list[LmsListen]] = defaultdict(list)
        self.by_stamp: dict[tuple[str, int], list[LmsListen]] = defaultdict(list)
        self.by_key: dict[tuple[str, str, str], list[LmsListen]] = defaultdict(list)
        self.by_track: dict[tuple[str, int], list[LmsListen]] = defaultdict(list)
        self.by_title: dict[tuple[str, str], list[LmsListen]] = defaultdict(list)
        for item in sorted(lms, key=lambda li: li.id):
            self.by_at[(item.user, item.at)].append(item)
            self.by_stamp[(item.user, item.stamp)].append(item)
            self.by_key[item.key].append(item)
            self.by_title[(item.user, fold(item.title))].append(item)
            if item.track_id is not None:
                self.by_track[(item.user, item.track_id)].append(item)

    def take(self, candidates: Iterable[LmsListen], fits) -> LmsListen | None:
        """Claim the first unclaimed candidate that `fits`."""
        for item in candidates:
            if item.id not in self.claimed and fits(item):
                self.claimed.add(item.id)
                return item
        return None


def _fits(listen: base.Listen, titles: dict[int, str]):
    """Whether an LMS listen is the same track as this music-manager listen."""

    def check(item: LmsListen) -> bool:
        if listen.table == base.UNMATCHED:
            return fold(listen.artist) == fold(item.artist) and fold(listen.title) == fold(item.title)
        if item.track_id is not None and item.track_id == listen.track_id:
            return True
        return listen.track_id is not None and titles.get(listen.track_id) == fold(item.title)

    return check


def _by_track(listen: base.Listen, pool: _Pool, titles: dict[int, str]) -> list[LmsListen]:
    """The LMS listens that may be the same track, oldest first."""
    if listen.table == base.UNMATCHED:
        return pool.by_key.get((listen.user, fold(listen.artist), fold(listen.title)), [])
    found = list(pool.by_track.get((listen.user, listen.track_id), [])) if listen.track_id is not None else []
    title = titles.get(listen.track_id) if listen.track_id is not None else None
    if title:
        found.extend(pool.by_title.get((listen.user, title), []))
    return sorted(set(found), key=lambda li: li.id)


class _Others:
    """Per user, the listens that are not the import's, sorted by time, for the same-play check."""

    def __init__(self, listens: Iterable[base.Listen], titles: dict[int, str]):
        self._titles = titles
        self.removed: set[tuple[str, int]] = set()
        self._times: dict[str, list[int]] = defaultdict(list)
        self._rows: dict[str, list[base.Listen]] = defaultdict(list)
        for listen in sorted(listens, key=lambda li: li.at):
            self._times[listen.user].append(listen.at)
            self._rows[listen.user].append(listen)

    def title(self, listen: base.Listen) -> str:
        """The listen's title as the comparison sees it."""
        if listen.table == base.UNMATCHED:
            return fold(listen.title)
        return self._titles.get(listen.track_id, '') if listen.track_id is not None else ''

    def holds(self, listen: base.Listen, at: int) -> base.Listen | None:
        """Another listen of the same user and track within SAME_PLAY_SECONDS of `at`, if there is one.

        A matched one wins over an unmatched one, so a matched copy is never the one given up.
        """
        times = self._times.get(listen.user, [])
        rows = self._rows.get(listen.user, [])
        title = self.title(listen)
        found = []
        index = bisect.bisect_left(times, at - SAME_PLAY_SECONDS)
        while index < len(times) and times[index] <= at + SAME_PLAY_SECONDS:
            other = rows[index]
            index += 1
            if (other.table, other.id) in self.removed:
                continue
            if (listen.track_id is not None and other.track_id == listen.track_id) or (
                title and self.title(other) == title
            ):
                found.append(other)
        return min(found, key=lambda li: li.table != base.LISTENS, default=None)


@dataclass
class Pairing:
    """How the import's listens were paired, for the dry run's report."""

    passes: Counter
    unpaired: list[base.Listen]
    lms_left: int
    duplicate_of: Counter  # the source of the listen each duplicate repeats


def _pair(
    targets: Sequence[base.Listen], pool: _Pool, titles: dict[int, str]
) -> tuple[dict[tuple[str, int], LmsListen], Counter]:
    """Pair each listen with one LMS listen, pass by pass; return the pairs and a count per pass."""
    passes: Counter = Counter()
    paired: dict[tuple[str, int], LmsListen] = {}

    def claim(listen: base.Listen, candidates: Iterable[LmsListen], name: str) -> None:
        found = pool.take(candidates, _fits(listen, titles))
        if found is not None:
            paired[(listen.table, listen.id)] = found
            passes[name] += 1

    def lone(listen: base.Listen, index: dict, name: str) -> None:
        # A matched listen whose library title changed since, on the time of exactly one LMS listen
        # that nothing else claimed. The time is to the second, so it alone is enough.
        if (listen.table, listen.id) in paired or listen.table != base.LISTENS:
            return
        free = [li for li in index.get((listen.user, listen.at), []) if li.id not in pool.claimed]
        if len(free) == 1:
            pool.claimed.add(free[0].id)
            paired[(listen.table, listen.id)] = free[0]
            passes[name] += 1

    for name, index in (('on its LMS time', pool.by_at), ('on its stamp', pool.by_stamp)):
        for listen in targets:
            if (listen.table, listen.id) not in paired:
                claim(listen, index.get((listen.user, listen.at), []), name)
    # Before the track pass: a renamed listen the last run put on its LMS time stays there, or a
    # second run pairs it with another play of its track (issue #268).
    for listen in targets:
        lone(listen, pool.by_at, 'on its LMS time, title changed')
    for listen in targets:
        if (listen.table, listen.id) not in paired:
            claim(listen, _by_track(listen, pool, titles), 'by track')
    for listen in targets:
        lone(listen, pool.by_stamp, 'on its stamp, title changed')
    return paired, passes


def plan(  # pylint: disable=too-many-locals
    listens: Sequence[base.Listen],
    lms: Sequence[LmsListen],
    titles: dict[int, str],
    zone: ZoneInfo,
    source: str = IMPORT_SOURCE,
) -> tuple[base.Plan, Pairing]:
    """Decide every change; touches no database."""
    targets = sorted((li for li in listens if li.source == source), key=lambda li: (li.table, li.id))
    others = _Others((li for li in listens if li.source != source), titles)
    pool = _Pool(lms)
    paired, passes = _pair(targets, pool, titles)
    result = base.Plan(changes=[], listens=list(listens), zone=zone)
    duplicate_of: Counter = Counter()
    for listen in targets:
        found = paired.get((listen.table, listen.id))
        if found is None or found.at == listen.at:
            continue
        other = others.holds(listen, found.at)
        if other is not None and not (listen.table == base.LISTENS and other.table == base.UNMATCHED):
            duplicate_of[f'{other.source} in {other.table}'] += 1
            result.changes.append(base.Change(listen.table, listen.id, listen.username, 'duplicate', listen.at, None))
            continue
        if other is not None:
            # The import matched this play to a library track and the other copy did not: keep the
            # match, and the other copy goes instead.
            duplicate_of[f'{other.source} in {other.table}, kept the match'] += 1
            others.removed.add((other.table, other.id))
            result.changes.append(base.Change(other.table, other.id, other.username, 'duplicate', other.at, None))
        result.changes.append(base.Change(listen.table, listen.id, listen.username, 'restore', listen.at, found.at))
    unpaired = [li for li in targets if (li.table, li.id) not in paired]
    return result, Pairing(passes, unpaired, len(lms) - len(pool.claimed), duplicate_of)


def describe(result: base.Plan, pairing: Pairing) -> str:
    """The redistribute tool's report, with how the listens were paired in front of it."""
    lines = [f'Paired: {dict(sorted(pairing.passes.items()))}']
    lines.append(f'Import listens with no LMS listen (left alone): {len(pairing.unpaired)}')
    lines.append(f'LMS listens with no import listen: {pairing.lms_left}')
    if pairing.duplicate_of:
        lines.append(f'Duplicates repeat a listen from: {dict(pairing.duplicate_of.most_common())}')
    for listen in pairing.unpaired[:10]:
        when = datetime.fromtimestamp(listen.at, UTC).strftime('%Y-%m-%d %H:%M:%S')
        lines.append(f'  {listen.table} {listen.id} {when} {listen.artist or ""} - {listen.title or listen.track_id}')
    return '\n'.join(lines) + '\n' + result.describe()


def _read_muma(conn) -> tuple[list[base.Listen], dict[int, str], dict[int, str], dict[str, int]]:  # pragma: no cover
    """Both listen tables, the accounts, the titles of listened tracks and every file's track."""
    with conn.cursor() as cursor:
        listens = base.read(cursor)
        cursor.execute(USERS_SQL)
        usernames = {int(row['id']): row['username'] for row in cursor.fetchall()}
        cursor.execute(TITLES_SQL)
        titles = {int(row['id']): fold(row['title']) for row in cursor.fetchall()}
        cursor.execute(PATHS_SQL)
        paths = {row['file_path']: int(row['track_id']) for row in cursor.fetchall()}
    return listens, usernames, titles, paths


def _open_lms(path: str) -> sqlite3.Connection:  # pragma: no cover - production only
    """The LMS database strictly read-only: the file is a backup and must not change."""
    return sqlite3.connect(f'file:{os.path.abspath(path)}?mode=ro&immutable=1', uri=True)


def run(conn, args: argparse.Namespace) -> int:  # pragma: no cover - thin CLI over tested functions
    """Dry run, apply or rollback on an open connection."""
    from services.music_manager.database import transaction  # pylint: disable=import-outside-toplevel

    if args.rollback:
        totals, users = base.rollback(conn, args.rollback, transaction)
        print(f'Rolled back: {dict(totals)}')
        print(f'Wrapped tabs dropped: {base.drop_snapshots(conn, users, transaction)}')
        return 0
    if not args.lms_db:
        print('--lms-db is required for a dry run or an apply', file=sys.stderr)
        return 2
    listens, usernames, titles, paths = _read_muma(conn)
    lms_conn = _open_lms(args.lms_db)
    try:
        lms = read_lms(lms_conn, usernames, paths, ZoneInfo(args.import_tz))
    finally:
        lms_conn.close()
    result, pairing = plan(listens, lms, titles, ZoneInfo(args.tz), args.source)
    print(describe(result, pairing))
    if not args.apply:
        print('\nDry run: nothing written. Add --apply --backup FILE to write.')
        return 0
    if not args.backup:
        print('--apply needs --backup FILE', file=sys.stderr)
        return 2
    if not result.changes:
        print('Nothing to do.')
        return 0
    base.write_backup(conn, result.changes, args.backup)
    print(f'\nBackup written: {args.backup} ({len(result.changes)} lines)')
    print(f'Applied: {dict(base.apply(conn, result.changes, transaction))}')
    print(f'Wrapped tabs dropped: {base.drop_snapshots(conn, result.users(), transaction)}')
    print(f'Undo with: python3 restore_lms_history_listen_times.py --rollback {args.backup}')
    return 0


def main(argv: list[str] | None = None) -> int:  # pragma: no cover - thin CLI over tested functions
    """Parse the arguments and run."""
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n\n', 1)[0])
    parser.add_argument('--lms-db', help='the LMS database the import read (opened read-only)')
    parser.add_argument('--apply', action='store_true', help='write the changes (needs --backup)')
    parser.add_argument('--backup', help='new JSON-lines file for the old values (with --apply)')
    parser.add_argument('--rollback', metavar='BACKUP', help='put the listens in this backup file back')
    parser.add_argument(
        '--source', default=IMPORT_SOURCE, help=f'source of the imported listens (default {IMPORT_SOURCE})'
    )
    parser.add_argument(
        '--import-tz', default=IMPORT_TZ, help=f'zone the import read LMS times in (default {IMPORT_TZ})'
    )
    parser.add_argument('--tz', default=None, help='local zone for the report (default: wrapped_server_tz)')
    args = parser.parse_args(argv)
    args.tz = args.tz or base._zone_name()  # pylint: disable=protected-access
    conn = base._connection()  # pylint: disable=protected-access
    try:
        return run(conn, args)
    finally:
        conn.close()


if __name__ == '__main__':  # pragma: no cover
    sys.exit(main())
