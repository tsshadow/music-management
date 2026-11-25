"""tools/restore_lms_history_listen_times.py: which LMS listen each imported listen pairs with."""

import sqlite3
import unittest
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from tools import redistribute_imported_listen_times as base
from tools import restore_lms_history_listen_times as tool

ZONE = ZoneInfo('Europe/Amsterdam')
SOURCE = tool.IMPORT_SOURCE


def epoch(*parts):
    return int(datetime(*parts, tzinfo=UTC).timestamp())


def lms(ident, at, artist='Invicious', title='New School Flex', track_id=None):
    """An LMS listen at `at` (UTC), with the stamp the import made of it in summer: two hours early."""
    return tool.LmsListen(ident, 'listener', at, at - 7200, artist, title, track_id)


def unmatched(ident, at, artist='Invicious', title='New School Flex', source=SOURCE):
    return base.Listen(base.UNMATCHED, ident, 'listener', source, at, artist=artist, title=title)


def matched(ident, at, track_id, source=SOURCE):
    return base.Listen(base.LISTENS, ident, 'listener', source, at, track_id=track_id)


REAL = epoch(2026, 7, 23, 11, 40, 9)
LATER = epoch(2026, 9, 3, 14, 0, 0)


def changes(listens, lms_rows, titles=None):
    result, _ = tool.plan(listens, lms_rows, titles or {}, ZONE)
    return [(c.table, c.id, c.action, c.new_at) for c in result.changes]


class TimeTest(unittest.TestCase):
    def test_the_import_read_utc_as_amsterdam_time(self):
        self.assertEqual(tool.utc_epoch('2026-07-23T11:40:09.000'), REAL)
        self.assertEqual(tool.stamp_epoch('2026-07-23T11:40:09.000', ZONE), REAL - 7200)
        self.assertEqual(
            tool.stamp_epoch('2026-01-10T11:40:09.000', ZONE), tool.utc_epoch('2026-01-10T11:40:09') - 3600
        )

    def test_an_lms_path_becomes_the_music_manager_path(self):
        self.assertEqual(tool.mm_path('/music/EPs/a.mp3'), '/mnt/music/EPs/a.mp3')
        self.assertEqual(tool.mm_path('/elsewhere/a.mp3'), '/elsewhere/a.mp3')


class PairTest(unittest.TestCase):
    def test_a_listen_on_its_stamp_goes_to_the_lms_time(self):
        self.assertEqual(changes([unmatched(1, REAL - 7200)], [lms(9, REAL)]), [(base.UNMATCHED, 1, 'restore', REAL)])

    def test_a_listen_on_its_lms_time_stays(self):
        self.assertEqual(changes([unmatched(1, REAL)], [lms(9, REAL)]), [])

    def test_a_moved_listen_takes_the_first_lms_listen_of_its_track(self):
        rows = [unmatched(1, LATER), unmatched(2, LATER)]
        lms_rows = [lms(9, REAL), lms(10, REAL + 600)]
        self.assertEqual(
            changes(rows, lms_rows), [(base.UNMATCHED, 1, 'restore', REAL), (base.UNMATCHED, 2, 'restore', REAL + 600)]
        )

    def test_an_lms_listen_pairs_once(self):
        rows = [unmatched(1, REAL - 7200), unmatched(2, LATER)]
        self.assertEqual(changes(rows, [lms(9, REAL)]), [(base.UNMATCHED, 1, 'restore', REAL)])

    def test_another_track_on_the_same_stamp_does_not_pair(self):
        rows = [unmatched(1, REAL - 7200, title='Other')]
        self.assertEqual(changes(rows, [lms(9, REAL)]), [])

    def test_artist_and_title_compare_without_case(self):
        rows = [unmatched(1, LATER, artist='INVICIOUS', title='new school flex ')]
        self.assertEqual(changes(rows, [lms(9, REAL)]), [(base.UNMATCHED, 1, 'restore', REAL)])

    def test_a_matched_listen_pairs_by_its_file(self):
        rows = [matched(1, LATER, track_id=77)]
        lms_rows = [lms(9, REAL, title='Renamed since', track_id=77)]
        self.assertEqual(changes(rows, lms_rows), [(base.LISTENS, 1, 'restore', REAL)])

    def test_a_matched_listen_pairs_by_title_when_the_file_is_gone(self):
        rows = [matched(1, LATER, track_id=77)]
        self.assertEqual(changes(rows, [lms(9, REAL)], {77: 'new school flex'}), [(base.LISTENS, 1, 'restore', REAL)])

    def test_a_matched_listen_whose_title_changed_pairs_on_its_stamp(self):
        rows = [matched(1, REAL - 7200, track_id=77)]
        self.assertEqual(
            changes(rows, [lms(9, REAL, track_id=78)], {77: 'renamed'}), [(base.LISTENS, 1, 'restore', REAL)]
        )

    def test_a_changed_title_on_a_stamp_two_lms_listens_share_does_not_pair(self):
        rows = [matched(1, REAL - 7200, track_id=77)]
        lms_rows = [lms(9, REAL, title='A'), lms(10, REAL, title='B')]
        self.assertEqual(changes(rows, lms_rows, {77: 'renamed'}), [])

    def test_an_unmatched_listen_never_pairs_on_time_alone(self):
        rows = [unmatched(1, REAL - 7200, title='Other')]
        self.assertEqual(changes(rows, [lms(9, REAL)]), [])

    def test_a_listen_with_no_lms_listen_is_left_alone(self):
        result, pairing = tool.plan([unmatched(1, LATER)], [], {}, ZONE)
        self.assertEqual(result.changes, [])
        self.assertEqual([li.id for li in pairing.unpaired], [1])

    def test_other_sources_are_never_touched(self):
        rows = [unmatched(1, REAL - 7200, source='lms-history-import-lms_alpha')]
        self.assertEqual(changes(rows, [lms(9, REAL)]), [])

    def test_a_second_run_finds_nothing(self):
        rows = [unmatched(1, REAL - 7200), matched(2, LATER, track_id=77)]
        lms_rows = [lms(9, REAL), lms(10, REAL + 300, title='B', track_id=77)]
        result, _ = tool.plan(rows, lms_rows, {}, ZONE)
        after = result.after()
        self.assertEqual(tool.plan(after, lms_rows, {}, ZONE)[0].changes, [])

    def test_a_second_run_leaves_a_renamed_listen_on_its_lms_time(self):
        # Listen 2 is a duplicate of a live listen and goes; its LMS listen of track 77 is then
        # free, and must not draw renamed listen 1 off the time the first run gave it.
        day = 86400
        rows = [
            matched(1, REAL - 7200, track_id=77),
            matched(2, REAL + day - 7200, track_id=77),
            matched(3, REAL + day, track_id=77, source='listenbrainz'),
        ]
        lms_rows = [lms(9, REAL, track_id=78), lms(10, REAL + day, track_id=77)]
        titles = {77: 'renamed'}
        result, _ = tool.plan(rows, lms_rows, titles, ZONE)
        self.assertEqual([(c.id, c.action) for c in result.changes], [(1, 'restore'), (2, 'duplicate')])
        self.assertEqual(tool.plan(result.after(), lms_rows, titles, ZONE)[0].changes, [])


class DuplicateTest(unittest.TestCase):
    def test_the_same_play_from_the_live_relay_makes_it_a_duplicate(self):
        rows = [unmatched(1, REAL - 7200), unmatched(2, REAL + 2, source='listenbrainz')]
        self.assertEqual(changes(rows, [lms(9, REAL)]), [(base.UNMATCHED, 1, 'duplicate', None)])

    def test_a_matched_live_listen_of_the_same_track_makes_it_a_duplicate(self):
        rows = [matched(1, REAL - 7200, track_id=77), matched(2, REAL, track_id=77, source='listenbrainz')]
        self.assertEqual(changes(rows, [lms(9, REAL, track_id=77)]), [(base.LISTENS, 1, 'duplicate', None)])

    def test_a_matched_import_keeps_its_match_over_an_unmatched_copy(self):
        rows = [
            matched(1, REAL - 7200, track_id=77),
            unmatched(2, REAL + 1, source='listenbrainz'),
        ]
        self.assertEqual(
            changes(rows, [lms(9, REAL, track_id=77)], {77: 'new school flex'}),
            [(base.UNMATCHED, 2, 'duplicate', None), (base.LISTENS, 1, 'restore', REAL)],
        )

    def test_a_matched_copy_wins_over_an_unmatched_one_nearby(self):
        rows = [
            matched(1, REAL - 7200, track_id=77),
            unmatched(2, REAL, source='listenbrainz'),
            matched(3, REAL + 2, track_id=77, source='listenbrainz_import'),
        ]
        self.assertEqual(
            changes(rows, [lms(9, REAL, track_id=77)], {77: 'new school flex'}), [(base.LISTENS, 1, 'duplicate', None)]
        )

    def test_another_track_at_the_same_moment_is_no_duplicate(self):
        rows = [unmatched(1, REAL - 7200), unmatched(2, REAL + 1, title='Other', source='listenbrainz')]
        self.assertEqual(changes(rows, [lms(9, REAL)]), [(base.UNMATCHED, 1, 'restore', REAL)])


class ReadLmsTest(unittest.TestCase):
    def test_reads_linked_users_with_their_track(self):
        conn = sqlite3.connect(':memory:')
        conn.executescript(
            """
            CREATE TABLE user (id INTEGER, login_name TEXT, muma_id INTEGER);
            CREATE TABLE track (id INTEGER, name TEXT, artist_display_name TEXT, absolute_file_path TEXT);
            CREATE TABLE listen (id INTEGER, date_time TEXT, track_id INTEGER, user_id INTEGER);
            INSERT INTO user VALUES (1, 'listener', 1), (20, 'other', NULL);
            INSERT INTO track VALUES (5, 'New School Flex', 'Invicious', '/music/a.mp3');
            INSERT INTO listen VALUES (9, '2026-07-23T11:40:09.000', 5, 1), (10, '2026-07-23T12:00:00.000', 5, 20);
            """
        )
        rows = tool.read_lms(conn, {1: 'Listener'}, {'/mnt/music/a.mp3': 77}, ZONE)
        self.assertEqual(rows, [tool.LmsListen(9, 'listener', REAL, REAL - 7200, 'Invicious', 'New School Flex', 77)])

    def test_describe_names_the_passes_and_the_leftovers(self):
        result, pairing = tool.plan(
            [unmatched(1, REAL - 7200), unmatched(2, LATER, title='X')], [lms(9, REAL)], {}, ZONE
        )
        text = tool.describe(result, pairing)
        self.assertIn("Paired: {'on its stamp': 1}", text)
        self.assertIn('Import listens with no LMS listen (left alone): 1', text)
        self.assertIn('Changes: 1', text)


if __name__ == '__main__':
    unittest.main()
