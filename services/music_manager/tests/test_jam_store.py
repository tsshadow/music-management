"""The jam writes: each one lands whole, inside one transaction, or not at all."""

import json
import unittest
from datetime import datetime, timedelta
from unittest.mock import MagicMock

import pytest

pytestmark = pytest.mark.mock_base('DatabaseConnector')

from services.music_manager.jams import store
from services.music_manager.jams.settings import JamSettings
from services.music_manager.tests.scripted_cursor import (
    ScriptedCursor,
    assert_atomic,
    assert_rolled_back,
    transaction_log,
)

NOW = datetime(2026, 12, 2, 20, 0, 0)
JAM = 'J' * 22
GUEST = {'id': 'G' * 22, 'jam_id': JAM, 'nickname': 'Ann'}
SETTINGS = JamSettings()
SESSION = {
    'id': JAM,
    'owner_user_id': 7,
    'status': 'active',
    'guest_playback': 1,
    'revision': 3,
    'host_device_id': 'device-1',
    'host_device_name': 'Pixel',
    'host_seen_at': NOW,
    'playback_json': json.dumps({'status': 'playing', 'position_ms': 0, 'reported_at': None}),
    'ended_reason': None,
}
SONG = {
    'lms_track_id': 'lms-9',
    'track_uid': 'uid-9',
    'title': 'Song',
    'artist': 'Artist',
    'album': 'Album',
    'duration': 201.4,
    'cover_art': 'mf-9',
}


def queue_row(occurrence, position, state='queued', guest=None):
    return {
        'id': occurrence,
        'track_uid': f'uid-{occurrence}',
        'position': position,
        'state': state,
        'added_by_guest_id': guest,
        'nickname': 'Ann' if guest else None,
    }


def connection(rules, lastrowid=40, fail_on=None):
    cursor = ScriptedCursor(rules, lastrowid=lastrowid)
    conn = MagicMock()
    conn.cursor.return_value = cursor
    log = transaction_log(conn, cursor, fail_on=fail_on)
    return conn, cursor, log


def session_rule(session=None):
    return ('FROM jam_sessions WHERE id = %s FOR UPDATE', None, dict(session or SESSION))


def add(conn, guest=GUEST, key='k-1', song=SONG, settings=SETTINGS):
    return store.command(
        conn,
        JAM,
        guest=guest,
        kind='add',
        idempotency_key=key,
        target_occurrence=None,
        song=song,
        settings=settings,
        now=NOW,
    )


class AddTest(unittest.TestCase):
    def test_an_add_inserts_the_pending_row_and_its_command_in_one_transaction(self):
        conn, cursor, log = connection([session_rule(), ('COUNT(*) AS n', None, {'n': 0})])
        seq = add(conn)
        self.assertEqual(seq, 40)
        assert_atomic(self, log, 'INSERT INTO jam_queue', 'INSERT INTO jam_commands', 'revision = revision + 1')
        (_sql, params) = cursor.statements_matching('INSERT INTO jam_commands')[0]
        payload = json.loads(params[4])
        self.assertEqual(payload['occurrence'], 40)
        self.assertEqual(payload['added_by'], 'Ann')
        self.assertEqual(payload['duration'], 201)
        queue_params = cursor.statements_matching('INSERT INTO jam_queue')[0][1]
        self.assertIn('pending', queue_params)

    def test_a_repeated_key_returns_the_first_seq_and_adds_nothing(self):
        conn, cursor, _log = connection(
            [session_rule(), ('FROM jam_commands WHERE jam_id = %s AND idempotency_key', None, {'seq': 12})]
        )
        self.assertEqual(add(conn), 12)
        self.assertEqual(cursor.statements_matching('INSERT INTO'), [])

    def test_a_guest_at_the_limit_gets_guest_limit_and_nothing_is_written(self):
        conn, cursor, log = connection([session_rule(), ('COUNT(*) AS n', None, {'n': 5})])
        with self.assertRaises(store.JamError) as caught:
            add(conn)
        self.assertEqual((caught.exception.status, caught.exception.detail), (409, 'guest_limit'))
        assert_rolled_back(self, log)
        self.assertEqual(cursor.statements_matching('INSERT INTO'), [])

    def test_the_owner_has_no_queue_limit(self):
        conn, _cursor, log = connection([session_rule(), ('COUNT(*) AS n', None, {'n': 99})])
        add(conn, guest=None)
        assert_atomic(self, log, 'INSERT INTO jam_queue')

    def test_a_song_already_in_the_queue_is_a_duplicate(self):
        conn, _cursor, _log = connection(
            [session_rule(), ('SELECT DISTINCT track_uid', None, [{'track_uid': 'uid-9'}])]
        )
        with self.assertRaises(store.JamError) as caught:
            add(conn)
        self.assertEqual(caught.exception.detail, 'duplicate')

    def test_duplicates_are_allowed_when_the_setting_is_off(self):
        conn, _cursor, log = connection([session_rule(), ('SELECT DISTINCT track_uid', None, [{'track_uid': 'uid-9'}])])
        add(conn, settings=JamSettings(refuse_duplicates=False))
        assert_atomic(self, log, 'INSERT INTO jam_queue')

    def test_a_song_lms_does_not_have_is_not_playable(self):
        conn, _cursor, _log = connection([session_rule()])
        with self.assertRaises(store.JamError) as caught:
            add(conn, song=None)
        self.assertEqual(caught.exception.detail, 'not_playable')

    def test_an_ended_jam_is_410(self):
        conn, _cursor, _log = connection([session_rule({**SESSION, 'status': 'ended'})])
        with self.assertRaises(store.JamError) as caught:
            add(conn)
        self.assertEqual(caught.exception.status, 410)

    def test_a_crash_after_the_queue_insert_leaves_nothing(self):
        conn, _cursor, log = connection([session_rule()], fail_on='INSERT INTO jam_commands')
        with self.assertRaises(RuntimeError):
            add(conn)
        assert_rolled_back(self, log)


class PlaybackCommandTest(unittest.TestCase):
    def play(self, conn, guest=GUEST, kind='next'):
        return store.command(
            conn,
            JAM,
            guest=guest,
            kind=kind,
            idempotency_key='k-2',
            target_occurrence=None,
            song=None,
            settings=SETTINGS,
            now=NOW,
        )

    def test_a_guest_gets_playback_off_when_the_owner_forbids_it(self):
        conn, _cursor, log = connection([session_rule({**SESSION, 'guest_playback': 0})])
        with self.assertRaises(store.JamError) as caught:
            self.play(conn)
        self.assertEqual((caught.exception.status, caught.exception.detail), (403, 'playback_off'))
        assert_rolled_back(self, log)

    def test_the_owner_is_never_refused_with_playback_off(self):
        conn, cursor, _log = connection([session_rule({**SESSION, 'guest_playback': 0})])
        self.play(conn, guest=None, kind='pause')
        self.assertEqual(len(cursor.statements_matching('INSERT INTO jam_commands')), 1)

    def test_next_targets_the_current_song(self):
        rows = [queue_row(5, 0, 'playing'), queue_row(6, 1)]
        conn, cursor, _log = connection([session_rule(), ("q.state IN ('pending', 'queued', 'playing')", None, rows)])
        self.play(conn)
        params = cursor.statements_matching('INSERT INTO jam_commands')[0][1]
        self.assertEqual(params[2:4], ('next', 5))


class RemoveTest(unittest.TestCase):
    def remove(self, conn, guest=GUEST, target=7):
        return store.command(
            conn,
            JAM,
            guest=guest,
            kind='remove',
            idempotency_key='k-3',
            target_occurrence=target,
            song=None,
            settings=SETTINGS,
            now=NOW,
        )

    def test_removing_a_pending_add_cancels_it_on_the_server(self):
        conn, cursor, log = connection(
            [session_rule(), ('WHERE q.jam_id = %s AND q.id = %s', None, queue_row(7, 0, 'pending', GUEST['id']))]
        )
        self.remove(conn)
        assert_atomic(self, log, "SET state = 'removed'", "result = 'cancelled'", 'INSERT INTO jam_commands')
        params = cursor.statements_matching('INSERT INTO jam_commands')[0][1]
        self.assertEqual(params[-1], 'ok')

    def test_a_guest_cannot_remove_another_guests_song(self):
        conn, _cursor, _log = connection(
            [session_rule(), ('WHERE q.jam_id = %s AND q.id = %s', None, queue_row(7, 1, 'queued', 'X' * 22))]
        )
        with self.assertRaises(store.JamError) as caught:
            self.remove(conn)
        self.assertEqual((caught.exception.status, caught.exception.detail), (403, 'not_yours'))

    def test_the_owner_may_remove_any_queued_song(self):
        conn, cursor, _log = connection(
            [session_rule(), ('WHERE q.jam_id = %s AND q.id = %s', None, queue_row(7, 1, 'queued'))]
        )
        self.remove(conn, guest=None)
        params = cursor.statements_matching('INSERT INTO jam_commands')[0][1]
        self.assertIsNone(params[-1])

    def test_a_played_song_is_not_removable(self):
        conn, _cursor, _log = connection(
            [session_rule(), ('WHERE q.jam_id = %s AND q.id = %s', None, queue_row(7, 0, 'playing'))]
        )
        with self.assertRaises(store.JamError) as caught:
            self.remove(conn, guest=None)
        self.assertEqual(caught.exception.detail, 'not_removable')


class StartAndJoinTest(unittest.TestCase):
    def start(self, conn, queue=None, current_index=0):
        return store.start(
            conn,
            7,
            device_id='device-1',
            device_name='Pixel',
            queue=queue if queue is not None else [{'title': 'A'}, {'title': 'B'}],
            current_index=current_index,
            guest_playback=True,
            settings=SETTINGS,
            now=NOW,
        )

    def test_a_start_writes_the_session_invite_and_queue_in_one_transaction(self):
        conn, cursor, log = connection([])
        started = self.start(conn)
        assert_atomic(self, log, 'INSERT INTO jam_sessions', 'INSERT INTO jam_invites', 'INSERT INTO jam_queue')
        self.assertEqual(len(started.jam_id), 22)
        self.assertEqual(started.occurrences, [40, 40])
        states = [params[5] for _sql, params in cursor.statements_matching('INSERT INTO jam_queue')]
        self.assertEqual(states, ['playing', 'queued'])
        session_params = cursor.statements_matching('INSERT INTO jam_sessions')[0][1]
        self.assertEqual(session_params[-1], NOW + timedelta(hours=8))

    def test_a_second_start_is_already_active_with_the_jam_id(self):
        conn, _cursor, log = connection([("owner_user_id = %s AND status = 'active'", None, dict(SESSION))])
        with self.assertRaises(store.JamError) as caught:
            self.start(conn)
        self.assertEqual(caught.exception.detail, 'already_active')
        self.assertEqual(caught.exception.extra, {'jam_id': JAM})
        self.assertNotIn('BEGIN', log)

    def test_a_current_index_outside_the_queue_is_422(self):
        conn, _cursor, _log = connection([])
        with self.assertRaises(store.JamError) as caught:
            self.start(conn, current_index=5)
        self.assertEqual(caught.exception.status, 422)

    def test_the_window_holds_at_most_100_songs_from_the_current_one(self):
        queue = [{'title': str(i)} for i in range(150)]
        self.assertEqual(len(store.window(queue, 10)), 100)
        self.assertEqual(store.window(queue, 10)[0], {'title': '10'})

    def join(self, conn, pin='123456'):
        return store.join(conn, pin=pin, token=None, nickname='Ann', settings=SETTINGS, now=NOW)

    def test_a_join_adds_the_guest_and_raises_the_revision(self):
        conn, cursor, log = connection([('WHERE i.active_pin = %s', None, {'jam_id': JAM}), session_rule()])
        jam_id, guest_id, secret = self.join(conn)
        self.assertEqual(jam_id, JAM)
        assert_atomic(self, log, 'INSERT INTO jam_guests', 'revision = revision + 1')
        params = cursor.statements_matching('INSERT INTO jam_guests')[0][1]
        self.assertEqual(params[0], guest_id)
        self.assertNotIn(secret, params)

    def test_a_wrong_pin_is_not_found(self):
        conn, _cursor, _log = connection([])
        with self.assertRaises(store.JamError) as caught:
            self.join(conn)
        self.assertEqual((caught.exception.status, caught.exception.detail), (404, 'not_found'))

    def test_a_malformed_pin_never_reaches_the_database(self):
        conn, cursor, _log = connection([])
        with self.assertRaises(store.JamError):
            self.join(conn, pin='12ab')
        self.assertEqual(cursor.executed, [])

    def test_a_full_jam_is_jam_full(self):
        guests = [{'id': str(i), 'nickname': 'x', 'joined_at': NOW} for i in range(20)]
        conn, _cursor, log = connection(
            [
                ('WHERE i.active_pin = %s', None, {'jam_id': JAM}),
                session_rule(),
                ('FROM jam_guests WHERE jam_id', None, guests),
            ]
        )
        with self.assertRaises(store.JamError) as caught:
            self.join(conn)
        self.assertEqual(caught.exception.detail, 'jam_full')
        assert_rolled_back(self, log)


class ReportTest(unittest.TestCase):
    def report(self, conn, queue, status='playing', applied=()):
        return store.report(
            conn,
            JAM,
            device_id='device-1',
            applied=list(applied),
            queue_offset=0,
            queue=queue,
            status=status,
            position_ms=1000,
            now=NOW,
        )

    def test_a_heartbeat_moves_the_position_but_not_the_revision(self):
        rows = [queue_row(5, 0, 'playing'), queue_row(6, 1)]
        conn, cursor, log = connection([session_rule(), ("q.state IN ('pending', 'queued', 'playing')", None, rows)])
        revision, occurrences = self.report(conn, [{'occurrence': 5}, {'occurrence': 6}])
        self.assertEqual((revision, occurrences), (3, [5, 6]))
        update = cursor.statements_matching('UPDATE jam_sessions SET host_seen_at')[0][0]
        self.assertNotIn('revision', update)
        assert_atomic(self, log, 'UPDATE jam_sessions SET host_seen_at')

    def test_a_new_status_raises_the_revision(self):
        rows = [queue_row(5, 0, 'playing')]
        conn, cursor, _log = connection([session_rule(), ("q.state IN ('pending', 'queued', 'playing')", None, rows)])
        revision, _occurrences = self.report(conn, [{'occurrence': 5}], status='paused')
        self.assertEqual(revision, 4)
        update = cursor.statements_matching('UPDATE jam_sessions SET host_seen_at')[0][0]
        self.assertIn('revision = revision + 1', update)

    def test_applied_commands_are_marked(self):
        conn, cursor, _log = connection([session_rule()])
        self.report(conn, [], applied=[{'seq': 12, 'result': 'ok'}])
        params = cursor.statements_matching('UPDATE jam_commands SET applied_at')[0][1]
        self.assertEqual(params, (NOW, 'ok', JAM, 12))

    def test_another_device_is_not_the_host(self):
        conn, _cursor, _log = connection([session_rule()])
        with self.assertRaises(store.JamError) as caught:
            store.report(
                conn,
                JAM,
                device_id='device-2',
                applied=[],
                queue_offset=0,
                queue=[],
                status='playing',
                position_ms=0,
                now=NOW,
            )
        self.assertEqual(caught.exception.detail, 'not_host_device')


class EndAndExpireTest(unittest.TestCase):
    def test_end_marks_the_jam_and_revokes_its_invites_together(self):
        conn, cursor, log = connection([session_rule()])
        store.end(conn, JAM, NOW)
        assert_atomic(self, log, "SET status = 'ended'", 'UPDATE jam_invites SET revoked_at')
        self.assertIn('ended', cursor.statements_matching("SET status = 'ended'")[0][1])

    def test_ending_an_ended_jam_changes_nothing(self):
        conn, cursor, _log = connection([session_rule({**SESSION, 'status': 'ended'})])
        store.end(conn, JAM, NOW)
        self.assertEqual([sql for sql, _params in cursor.executed if sql.startswith('UPDATE')], [])

    def test_expire_ends_on_time_and_on_a_silent_host_and_deletes_after_seven_days(self):
        conn, cursor, log = connection([])
        store.expire(conn, JamSettings(host_timeout_minutes=5), NOW)
        assert_atomic(self, log, 'ends_at <= %s', 'COALESCE(host_seen_at, created_at) < %s', 'DELETE FROM jam_sessions')
        offline = cursor.statements_matching('COALESCE(host_seen_at')[0][1]
        self.assertEqual(offline, (NOW, 'host_offline', NOW - timedelta(minutes=5)))
        deleted = cursor.statements_matching('DELETE FROM jam_sessions')[0][1]
        self.assertEqual(deleted, (NOW - timedelta(days=7),))

    def test_removing_a_guest_of_another_jam_is_not_found(self):
        cursor = ScriptedCursor(
            [session_rule(), ('FROM jam_guests WHERE id = %s', None, {**GUEST, 'jam_id': 'X' * 22})], rowcount=0
        )
        conn = MagicMock()
        conn.cursor.return_value = cursor
        with self.assertRaises(store.JamError) as caught:
            store.remove_guest(conn, JAM, GUEST['id'], NOW)
        self.assertEqual(caught.exception.status, 404)
