"""The jam State and the queue maths behind it: what a guest sees, and how a host report maps."""

from datetime import datetime, timedelta

from services.music_manager.jams import state

NOW = datetime(2026, 12, 2, 20, 0, 0)
SESSION = {
    'id': 'J' * 22,
    'owner_user_id': 7,
    'status': 'active',
    'guest_playback': 1,
    'revision': 4,
    'host_device_id': 'device-1',
    'host_device_name': 'Pixel',
    'host_seen_at': NOW - timedelta(seconds=10),
    'playback_json': '{"status": "playing", "position_ms": 61000, "reported_at": "2026-12-02T19:59:50.000Z"}',
    'ended_reason': None,
}

#: Keys that must never reach a guest: paths, stream addresses, LMS ids, user ids, secrets.
FORBIDDEN = {
    'file_path',
    'path',
    'stream_url',
    'lms_track_id',
    'cover_art',
    'owner_user_id',
    'user_id',
    'secret',
    'secret_hash',
    'token',
    'token_hash',
    'host_device_id',
    'pin',
    'guests',
}


def row(occurrence, position, row_state='queued', guest=None, nickname=None, **extra):
    return {
        'id': occurrence,
        'track_uid': f'uid-{occurrence}',
        'lms_track_id': f'lms-{occurrence}',
        'position': position,
        'state': row_state,
        'added_by_guest_id': guest,
        'nickname': nickname,
        'title': f'Title {occurrence}',
        'artist': 'Artist',
        'duration': 200,
        'cover_art': f'mf-{occurrence}',
        **extra,
    }


def all_keys(value):
    if isinstance(value, dict):
        for key, inner in value.items():
            yield key
            yield from all_keys(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from all_keys(inner)


def test_a_pending_add_goes_after_the_guest_songs_in_front_of_the_host_queue():
    rows = [
        row(1, 0, 'playing'),
        row(2, 1, guest='g1', nickname='Ann'),
        row(3, 2),
        row(4, 0, 'pending', guest='g2', nickname='Bob'),
    ]
    playing, queue = state.ordered(rows)
    assert playing['id'] == 1
    assert [r['id'] for r in queue] == [2, 4, 3]


def test_two_pending_adds_keep_the_order_the_server_got_them():
    rows = [row(1, 0, 'playing'), row(9, 0, 'pending', guest='g'), row(8, 0, 'pending', guest='g')]
    _playing, queue = state.ordered(rows)
    assert [r['id'] for r in queue] == [8, 9]


def test_the_queue_lists_at_most_100_songs():
    rows = [row(1, 0, 'playing')] + [row(i, i) for i in range(2, 150)]
    _playing, queue = state.ordered(rows)
    assert len(queue) == state.MAX_QUEUE


def test_the_signature_changes_with_the_queue_and_the_status_only():
    rows = [row(1, 0, 'playing'), row(2, 1)]
    assert state.signature(rows, 'playing') == state.signature([dict(r) for r in rows], 'playing')
    assert state.signature(rows, 'playing') != state.signature(rows, 'paused')
    assert state.signature(rows, 'playing') != state.signature(rows[:1], 'playing')


def test_a_guest_state_has_songs_and_me_and_nothing_private():
    rows = [row(1, 0, 'playing'), row(2, 1, guest='g1', nickname='Ann'), row(3, 0, 'pending', guest='g1')]
    built = state.build(SESSION, rows, NOW, me={'guest_id': 'g1', 'nickname': 'Ann', 'queued': 2, 'limit': 5})
    assert not FORBIDDEN & set(all_keys(built))
    assert built['now_playing']['occurrence'] == 1
    assert built['queue'][0]['added_by'] == 'Ann'
    assert built['queue'][1]['pending'] is True
    assert built['queue'][0]['cover_url'] == f'/api/jams/{SESSION["id"]}/guest/cover/2'
    assert built['host_online'] is True
    assert built['playback'] == {'status': 'playing', 'position_ms': 61000, 'reported_at': '2026-12-02T19:59:50.000Z'}
    assert built['me']['limit'] == 5


def test_a_guest_state_marks_the_songs_of_that_guest_by_id_not_by_nickname():
    rows = [row(1, 0, 'playing'), row(2, 1, guest='g1', nickname='Ann'), row(3, 2, guest='g2', nickname='Ann')]
    built = state.build(SESSION, rows, NOW, me={'guest_id': 'g1', 'nickname': 'Ann', 'queued': 1, 'limit': 5})
    assert [s['mine'] for s in built['queue']] == [True, False]
    assert built['now_playing']['mine'] is False
    owner = state.build(SESSION, rows, NOW, guests=[])
    assert 'mine' not in owner['queue'][0]


def test_an_owner_state_has_the_guests_the_pin_and_an_empty_qr_url():
    guests = [{'id': 'g1', 'nickname': 'Ann', 'joined_at': NOW}]
    built = state.build(SESSION, [], NOW, guests=guests, pin='123456')
    assert built['guests'] == [{'guest_id': 'g1', 'nickname': 'Ann', 'joined_at': '2026-12-02T20:00:00.000Z'}]
    assert built['pin'] == '123456'
    assert built['qr_url'] is None
    assert 'me' not in built


def test_the_host_is_offline_after_30_seconds_without_a_report():
    assert not state.host_online({**SESSION, 'host_seen_at': NOW - timedelta(seconds=31)}, NOW)
    assert not state.host_online({**SESSION, 'status': 'ended'}, NOW)


def test_a_broken_playback_reads_as_stopped():
    assert state.playback({'playback_json': 'not json'})['status'] == 'stopped'
    assert state.playback({'playback_json': '{"status": "dancing", "position_ms": -4}'}) == {
        'status': 'stopped',
        'position_ms': 0,
        'reported_at': None,
    }


def test_a_search_cover_url_quotes_the_track_uid():
    assert state.track_cover_url('j', 'a/b c') == '/api/jams/j/guest/cover/t/a%2Fb%20c'


def test_a_report_keeps_known_songs_and_inserts_new_ones():
    known = {1: row(1, 0, 'playing'), 2: row(2, 1)}
    plan = state.plan_report(known, [{'occurrence': 1}, {'occurrence': 2}, {'title': 'new'}], {})
    assert plan.keep == [(1, 0, 'playing'), (2, 1, 'queued')]
    assert plan.insert == [(2, {'title': 'new'})]
    assert plan.window == [1, 2, None]
    assert plan.finish == {}


def test_a_report_on_the_next_song_marks_the_old_one_played():
    known = {1: row(1, 0, 'playing'), 2: row(2, 1), 3: row(3, 2)}
    plan = state.plan_report(known, [{'occurrence': 2}, {'occurrence': 3}], {})
    assert plan.finish == {1: 'played'}
    assert (2, 0, 'playing') in plan.keep


def test_a_song_that_left_the_window_ahead_of_the_current_one_was_removed():
    known = {1: row(1, 0, 'playing'), 2: row(2, 1), 3: row(3, 2)}
    plan = state.plan_report(known, [{'occurrence': 1}, {'occurrence': 3}], {})
    assert plan.finish == {2: 'removed'}


def test_a_skipped_song_behind_the_current_one_was_played():
    known = {1: row(1, 0, 'playing'), 2: row(2, 1), 3: row(3, 2)}
    plan = state.plan_report(known, [{'occurrence': 3}], {})
    assert plan.finish == {1: 'played', 2: 'played'}


def test_a_pending_add_waits_until_the_host_reports_its_result():
    known = {1: row(1, 0, 'playing'), 5: row(5, 0, 'pending', guest='g')}
    assert state.plan_report(known, [{'occurrence': 1}], {}).finish == {}
    applied = state.plan_report(known, [{'occurrence': 1}], {5: 'ok'})
    assert (5, state.OUTSIDE_WINDOW, 'queued') in applied.keep
    failed = state.plan_report(known, [{'occurrence': 1}], {5: 'failed'})
    assert failed.finish == {5: 'removed'}


def test_a_pending_add_in_the_window_becomes_queued():
    known = {1: row(1, 0, 'playing'), 5: row(5, 0, 'pending', guest='g')}
    plan = state.plan_report(known, [{'occurrence': 1}, {'occurrence': 5}], {5: 'ok'})
    assert (5, 1, 'queued') in plan.keep


def test_a_repeated_or_foreign_occurrence_counts_as_new():
    known = {1: row(1, 0, 'playing')}
    plan = state.plan_report(known, [{'occurrence': 1}, {'occurrence': 1}, {'occurrence': 77}], {})
    assert [index for index, _item in plan.insert] == [1, 2]
