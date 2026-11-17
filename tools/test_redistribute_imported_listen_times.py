"""tools/redistribute_imported_listen_times.py: which listens move, where to, and the way back."""

import json
import os
import tempfile
import unittest
from contextlib import contextmanager
from datetime import UTC, date, datetime
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

from services.music_manager.tests.scripted_cursor import ScriptedCursor
from tools import redistribute_imported_listen_times as tool

ZONE = ZoneInfo('Europe/Amsterdam')
STAMP = int(datetime(2026, 7, 5, 0, 54, 5, tzinfo=UTC).timestamp())  # 02:54 in Amsterdam


def epoch(*parts):
    return int(datetime(*parts, tzinfo=UTC).timestamp())


def listen(table, ident, at, source='frontend', user='listener', **extra):
    return tool.Listen(table=table, id=ident, username=user, source=source, at=at, **extra)


def genuine_day(start_id=1000, hours=(8, 9, 10, 11), days=40):
    """Live listens at the given UTC hours on `days` consecutive days, one hour apart each."""
    rows = []
    ident = start_id
    for offset in range(days):
        for hour in hours:
            rows.append(listen(tool.LISTENS, ident, epoch(2026, 9, 1, hour) + offset * tool.DAY, track_id=1))
            ident += 1
    return rows


@contextmanager
def no_transaction(conn):
    yield conn


class RestoreTest(unittest.TestCase):
    def test_a_moved_unmatched_listen_gets_its_data_time_back(self):
        real = epoch(2025, 3, 1, 14, 0)
        rows = [listen(tool.UNMATCHED, 1, STAMP, 'listenbrainz_import', original_at=real, artist='A', title='T')]
        result = tool.plan(rows, ZONE)
        self.assertEqual(result.changes, [tool.Change(tool.UNMATCHED, 1, 'listener', 'restore', STAMP, real)])

    def test_a_listen_that_already_matches_its_data_stays(self):
        real = epoch(2025, 3, 1, 14, 0)
        rows = [listen(tool.UNMATCHED, 1, real + 2, 'listenbrainz_import', original_at=real)]
        self.assertEqual(tool.plan(rows, ZONE).changes, [])

    def test_a_restored_time_that_another_listen_holds_is_a_duplicate(self):
        real = epoch(2025, 3, 1, 14, 0)
        rows = [
            listen(tool.UNMATCHED, 1, STAMP, 'listenbrainz_import', original_at=real),
            listen(tool.UNMATCHED, 2, real, 'listenbrainz'),
        ]
        self.assertEqual(
            tool.plan(rows, ZONE).changes, [tool.Change(tool.UNMATCHED, 1, 'listener', 'duplicate', STAMP, None)]
        )

    def test_two_moved_copies_of_one_play_keep_one(self):
        real = epoch(2025, 3, 1, 14, 0)
        rows = [
            listen(tool.UNMATCHED, 1, STAMP, 'listenbrainz_import', original_at=real),
            listen(tool.UNMATCHED, 2, STAMP + 60, 'listenbrainz_import', original_at=real),
        ]
        actions = [c.action for c in tool.plan(rows, ZONE).changes]
        self.assertEqual(actions, ['restore', 'duplicate'])


class EstimateTest(unittest.TestCase):
    def stamped(self, n=3, start=1, source='lms-history-import-lms', **extra):
        return [listen(tool.LISTENS, start + i, STAMP, source, track_id=10 + i, **extra) for i in range(n)]

    def test_two_listens_on_one_second_are_not_a_stamp(self):
        rows = self.stamped(2) + genuine_day()
        self.assertEqual(tool.plan(rows, ZONE).changes, [])

    def test_a_stamped_import_gets_a_time_from_the_genuine_hours_on_its_own_day(self):
        rows = self.stamped(3) + genuine_day()
        result = tool.plan(rows, ZONE)
        self.assertEqual([c.action for c in result.changes], ['estimate'] * 3)
        for change in result.changes:
            moment = datetime.fromtimestamp(change.new_at, UTC)
            self.assertEqual(tool.local_time(change.new_at, ZONE).date(), date(2026, 7, 5))
            # Genuine listens sit at 08-11 UTC; ten minutes of jitter keeps the draw near them.
            self.assertTrue(7 <= moment.hour <= 12, moment)

    def test_the_estimates_of_a_day_keep_the_rows_order(self):
        rows = self.stamped(5) + genuine_day()
        changes = sorted(tool.plan(rows, ZONE).changes, key=lambda c: c.id)
        self.assertEqual([c.new_at for c in changes], sorted(c.new_at for c in changes))

    def test_the_draw_is_the_same_on_every_run(self):
        rows = self.stamped(4) + genuine_day()
        self.assertEqual(tool.plan(rows, ZONE).changes, tool.plan(list(reversed(rows)), ZONE).changes)

    def test_a_live_stamp_is_left_alone(self):
        rows = self.stamped(3, source='frontend') + genuine_day()
        self.assertEqual(tool.plan(rows, ZONE).changes, [])

    def test_a_matched_stamp_takes_the_day_of_a_restored_sibling(self):
        real = epoch(2025, 3, 1, 14, 0)
        siblings = [
            listen(tool.UNMATCHED, 100 + i, STAMP, 'listenbrainz_import', original_at=real + i * 300) for i in range(3)
        ]
        rows = self.stamped(1, source='listenbrainz_import') + siblings + genuine_day()
        estimate = [c for c in tool.plan(rows, ZONE).changes if c.action == 'estimate']
        self.assertEqual(len(estimate), 1)
        self.assertEqual(tool.local_time(estimate[0].new_at, ZONE).date(), date(2025, 3, 1))

    def test_a_matched_stamp_the_later_import_already_holds_is_a_duplicate(self):
        real = epoch(2025, 3, 1, 14, 0)
        siblings = [listen(tool.UNMATCHED, 100 + i, STAMP, 'listenbrainz_import', original_at=real) for i in range(3)]
        stamped = self.stamped(1, source='listenbrainz_import')
        copy = listen(tool.LISTENS, 500, real + 120, 'listenbrainz', track_id=stamped[0].track_id)
        rows = stamped + siblings + [copy] + genuine_day()
        change = next(c for c in tool.plan(rows, ZONE).changes if c.table == tool.LISTENS)
        self.assertEqual((change.id, change.action), (1, 'duplicate'))

    def test_an_estimate_never_lands_on_an_occupied_second(self):
        rows = self.stamped(3) + genuine_day()
        first = tool.plan(rows, ZONE).changes
        blocker = listen(tool.LISTENS, 999, first[0].new_at, 'mobile', track_id=99)
        changes = tool.plan(rows + [blocker], ZONE).changes
        self.assertNotIn(first[0].new_at, [c.new_at for c in changes])

    def test_without_genuine_listens_nothing_is_drawn(self):
        result = tool.plan(self.stamped(3), ZONE)
        self.assertEqual((result.changes, result.unsampled), ([], 3))


class DistributionTest(unittest.TestCase):
    def test_a_thin_user_falls_back_to_everyone_on_that_weekday(self):
        rows = genuine_day(hours=(8,), days=3)  # three listens: too few
        others = [
            listen(tool.LISTENS, 5000 + i, epoch(2026, 9, 7, 20) + i * 7 * tool.DAY, user='other')
            for i in range(tool.MIN_SAMPLE)
        ]
        dist = tool.Distribution.build(rows + others, ZONE)
        name, _ = dist.bucket('listener', 0)  # 2026-09-07 is a Monday
        self.assertEqual(name, 'weekday')

    def test_a_burst_is_no_model(self):
        burst = [listen(tool.LISTENS, i, STAMP + i) for i in range(1, 50)]
        genuine = tool.genuine_listens(burst, set())
        self.assertEqual([li.id for li in genuine], [1])

    def test_a_wall_clock_time_survives_the_dst_change(self):
        # 2026-03-29: clocks go from 02:00 to 03:00 in Amsterdam. 12:00 local is 10:00 UTC.
        self.assertEqual(tool.to_epoch(date(2026, 3, 29), 12 * 3600, ZONE), epoch(2026, 3, 29, 10))


class ReportTest(unittest.TestCase):
    def test_the_report_shows_the_hours_and_the_busiest_days(self):
        rows = [listen(tool.LISTENS, i, STAMP, 'lms-history-import-lms', track_id=i) for i in range(1, 4)]
        text = tool.plan(rows + genuine_day(), ZONE).describe()
        self.assertIn('estimate=3', text)
        self.assertIn('  02        3       0', text)
        self.assertIn('Busiest days', text)


class ReadTest(unittest.TestCase):
    def test_both_tables_are_read_with_the_data_time(self):
        cursor = ScriptedCursor(
            [
                (
                    'FROM scrobble_listens',
                    None,
                    [{'id': 1, 'username': 'listener', 'source': 'lms', 'at': 5, 'track_id': 7}],
                ),
                (
                    'FROM scrobble_unmatched_listens',
                    None,
                    [{'id': 2, 'username': 'listener', 'source': 'listenbrainz_import', 'at': 9, 'original_at': '3'}],
                ),
            ]
        )
        rows = tool.read(cursor)
        self.assertEqual(
            [(r.table, r.id, r.original_at) for r in rows], [(tool.LISTENS, 1, None), (tool.UNMATCHED, 2, 3)]
        )


class WriteTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, 'backup.jsonl')

    def conn_with(self, cursor):
        conn = MagicMock()
        conn.cursor.return_value = cursor
        return conn

    def test_the_backup_keeps_every_old_time_and_each_deleted_row_whole(self):
        cursor = ScriptedCursor(
            [
                (
                    'SELECT * FROM scrobble_unmatched_listens',
                    (2,),
                    {'id': 2, 'listened_at': datetime(2026, 7, 5, 0, 54, 5)},
                )
            ]
        )
        changes = [
            tool.Change(tool.LISTENS, 1, 'listener', 'estimate', 10, 20),
            tool.Change(tool.UNMATCHED, 2, 'listener', 'duplicate', 10, None),
        ]
        tool.write_backup(self.conn_with(cursor), changes, self.path)
        with open(self.path, encoding='utf-8') as handle:
            lines = [json.loads(line) for line in handle]
        self.assertEqual(lines[0]['old_at'], 10)
        self.assertEqual(lines[1]['row'], {'id': 2, 'listened_at': '2026-07-05 00:54:05'})

    def test_an_existing_backup_is_never_overwritten(self):
        with open(self.path, 'w', encoding='utf-8') as handle:
            handle.write('keep\n')
        with self.assertRaises(FileExistsError):
            tool.write_backup(self.conn_with(ScriptedCursor()), [], self.path)

    def test_apply_updates_only_a_row_still_at_its_old_time(self):
        cursor = ScriptedCursor()
        changes = [
            tool.Change(tool.LISTENS, 1, 'listener', 'estimate', 10, 20),
            tool.Change(tool.UNMATCHED, 2, 'listener', 'duplicate', 10, None),
        ]
        totals = tool.apply(self.conn_with(cursor), changes, no_transaction)
        self.assertEqual(totals, {'estimate': 1, 'duplicate': 1})
        update, delete = cursor.executed
        self.assertIn('WHERE id = %s AND listened_at = FROM_UNIXTIME(%s)', update[0])
        self.assertEqual(update[1], (20, 1, 10))
        self.assertEqual(delete, ('DELETE FROM scrobble_unmatched_listens WHERE id = %s', (2,)))

    def test_apply_counts_a_unique_collision_and_carries_on(self):
        cursor = MagicMock()
        cursor.__enter__.return_value = cursor
        cursor.execute.side_effect = [Exception(1062, 'Duplicate entry'), 1]
        changes = [
            tool.Change(tool.LISTENS, 1, 'listener', 'estimate', 10, 20),
            tool.Change(tool.LISTENS, 2, 'listener', 'estimate', 10, 30),
        ]
        totals = tool.apply(self.conn_with(cursor), changes, no_transaction)
        self.assertEqual(totals, {'collision': 1, 'estimate': 1})

    def test_rollback_puts_times_back_and_reinserts_deleted_rows(self):
        entries = [
            {'table': tool.LISTENS, 'id': 1, 'username': 'listener', 'action': 'estimate', 'old_at': 10, 'new_at': 20},
            {
                'table': tool.UNMATCHED,
                'id': 2,
                'username': 'listener',
                'action': 'duplicate',
                'old_at': 10,
                'new_at': None,
                'row': {'id': 2, 'username': 'listener'},
            },
        ]
        with open(self.path, 'w', encoding='utf-8') as handle:
            handle.writelines(json.dumps(e) + '\n' for e in entries)
        cursor = ScriptedCursor()
        totals, users = tool.rollback(self.conn_with(cursor), self.path, no_transaction)
        self.assertEqual((totals['time'], totals['row'], users), (1, 1, {'listener'}))
        self.assertEqual(cursor.executed[0][1], (10, 1, 20))
        self.assertEqual(
            cursor.executed[1],
            ('INSERT IGNORE INTO scrobble_unmatched_listens (`id`, `username`) VALUES (%s, %s)', (2, 'listener')),
        )

    def test_rollback_writes_nothing_when_the_backup_names_a_foreign_table_or_column(self):
        bad_entries = [
            {'table': 'users', 'id': 1, 'username': 'listener', 'action': 'estimate', 'old_at': 10, 'new_at': 20},
            {
                'table': tool.UNMATCHED,
                'id': 2,
                'username': 'listener',
                'action': 'duplicate',
                'old_at': 10,
                'new_at': None,
                'row': {'id`) VALUES (1); DROP TABLE users; --': 2},
            },
        ]
        for entry in bad_entries:
            with open(self.path, 'w', encoding='utf-8') as handle:
                handle.write(json.dumps(entry) + '\n')
            cursor = ScriptedCursor()
            with self.assertRaises(ValueError):
                tool.rollback(self.conn_with(cursor), self.path, no_transaction)
            self.assertEqual(cursor.executed, [])

    def test_the_wrapped_tabs_of_touched_users_and_the_library_go(self):
        cursor = ScriptedCursor()
        tool.drop_snapshots(self.conn_with(cursor), ['listener', 'listener'], no_transaction)
        self.assertEqual(cursor.executed, [(tool.SNAPSHOT_SQL, ('listener',))])


if __name__ == '__main__':
    unittest.main()
