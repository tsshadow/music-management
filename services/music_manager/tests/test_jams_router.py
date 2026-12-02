"""The /api/jams routes: who may call what, the error bodies of the contract, and what a guest sees."""

import json
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

pytestmark = pytest.mark.mock_base('DatabaseConnector', 'Cache')


import services.music_manager.routers.users as users_router

users_router.run_lms_db_sync = lambda only_sources=None: None

from fastapi.testclient import TestClient
from starlette.requests import Request

from services.music_manager import database
from services.music_manager.jams import library, tokens
from services.music_manager.jams.state import utc_now
from services.music_manager.main import app
from services.music_manager.rate_limit import reset_limiters
from services.music_manager.routers import jams as router_module
from services.music_manager.routers.users import verify_api_key
from services.music_manager.tests.scripted_cursor import ScriptedCursor

JAM = 'J' * 22
GUEST_ID = 'G' * 22
SECRET = 'guest-secret'
HEADER = {'X-Jam-Guest': f'{GUEST_ID}.{SECRET}'}
USER = {'status': 'ok', 'type': 'user', 'user': {'id': 7, 'username': 'listener'}}


def session(**changes):
    now = utc_now()
    return {
        'id': JAM,
        'owner_user_id': 7,
        'status': 'active',
        'guest_playback': 1,
        'revision': 5,
        'host_device_id': 'device-1',
        'host_device_name': 'Pixel',
        'host_seen_at': now - timedelta(seconds=5),
        'playback_json': json.dumps({'status': 'playing', 'position_ms': 3000, 'reported_at': None}),
        'created_at': now,
        'ends_at': now + timedelta(hours=8),
        'ended_at': None,
        'ended_reason': None,
        **changes,
    }


def guest_row(**changes):
    return {
        'id': GUEST_ID,
        'jam_id': JAM,
        'nickname': 'Ann',
        'secret_hash': tokens.digest(SECRET),
        'joined_at': datetime(2026, 12, 2, 20, 0),
        'last_seen_at': utc_now(),
        'removed_at': None,
        **changes,
    }


QUEUE = [
    {
        'id': 31,
        'track_uid': 'uid-31',
        'lms_track_id': 'lms-31',
        'position': 0,
        'added_by_guest_id': None,
        'state': 'playing',
        'title': 'Now',
        'artist': 'Artist',
        'album': 'Album',
        'duration': 200,
        'cover_art': 'mf-31',
        'nickname': None,
    },
    {
        'id': 32,
        'track_uid': 'uid-32',
        'lms_track_id': 'lms-32',
        'position': 1,
        'added_by_guest_id': GUEST_ID,
        'state': 'queued',
        'title': 'Next',
        'artist': 'Artist',
        'album': 'Album',
        'duration': 180,
        'cover_art': 'mf-32',
        'nickname': 'Ann',
    },
]


def use_rules(rules, lastrowid=50):
    """Every connection the routes open gets a cursor that answers from `rules`."""
    cursor = ScriptedCursor(rules, lastrowid=lastrowid)
    conn = MagicMock()
    conn.cursor.return_value = cursor
    return patch.object(database, 'get_db_connection', return_value=conn), cursor


def jam_rules(jam=None, guest=None):
    return [
        ('FROM jam_sessions WHERE id = %s', None, jam or session()),
        ('FROM jam_guests WHERE id = %s', None, guest or guest_row()),
        ("q.state IN ('pending', 'queued', 'playing')", None, QUEUE),
        ('COUNT(*) AS n', None, {'n': 1}),
        ('SELECT pin FROM jam_invites', None, {'pin': '123456'}),
    ]


@pytest.fixture(autouse=True)
def fresh_limits():
    reset_limiters()
    yield
    reset_limiters()


@pytest.fixture
def owner():
    app.dependency_overrides[verify_api_key] = lambda: USER
    yield TestClient(app)
    app.dependency_overrides.pop(verify_api_key, None)


@pytest.fixture
def anonymous():
    return TestClient(app)


def all_keys(value):
    if isinstance(value, dict):
        for key, inner in value.items():
            yield key
            yield from all_keys(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from all_keys(inner)


# --- owner -------------------------------------------------------------------------------------


def test_the_system_key_gets_403():
    app.dependency_overrides[verify_api_key] = lambda: {'type': 'system'}
    try:
        response = TestClient(app).post('/api/jams', json={'device_id': 'device-1'})
    finally:
        app.dependency_overrides.pop(verify_api_key, None)
    assert response.status_code == 403


def test_a_start_answers_201_with_the_qr_url_and_the_occurrences(owner):
    patcher, cursor = use_rules(jam_rules())
    with patcher:
        response = owner.post(
            '/api/jams',
            json={'device_id': 'device-1', 'device_name': 'Pixel', 'queue': [{'title': 'Now'}], 'current_index': 0},
            headers={'Origin': 'https://music.example.com'},
        )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body['qr_url'].startswith('https://music.example.com/jam#t=')
    assert body['occurrences'] == [50]
    assert body['pin'] == '123456'
    assert cursor.statements_matching('INSERT INTO jam_sessions')


def test_a_second_start_is_409_already_active_with_the_jam_id(owner):
    patcher, _cursor = use_rules([("owner_user_id = %s AND status = 'active'", None, session())])
    with patcher:
        response = owner.post('/api/jams', json={'device_id': 'device-1'})
    assert response.status_code == 409
    assert response.json() == {'detail': 'already_active', 'jam_id': JAM}


def test_no_active_jam_is_204(owner):
    patcher, _cursor = use_rules([])
    with patcher:
        assert owner.get('/api/jams/active?device_id=device-1').status_code == 204


def test_the_active_jam_tells_the_host_device_it_is_the_host(owner):
    patcher, _cursor = use_rules([("owner_user_id = %s AND status = 'active'", None, session()), *jam_rules()])
    with patcher:
        body = owner.get('/api/jams/active?device_id=device-1').json()
    assert body['is_host_device'] is True
    assert body['guests'] == []


def test_another_users_jam_is_403(owner):
    patcher, _cursor = use_rules(jam_rules(jam=session(owner_user_id=8)))
    with patcher:
        assert owner.get(f'/api/jams/{JAM}/state').status_code == 403


def test_an_unknown_jam_is_404(owner):
    patcher, _cursor = use_rules([])
    with patcher:
        response = owner.get(f'/api/jams/{JAM}/state')
    assert response.status_code == 404
    assert response.json() == {'detail': 'not_found'}


def test_an_unchanged_revision_is_204(owner):
    patcher, _cursor = use_rules(jam_rules())
    with patcher:
        assert owner.get(f'/api/jams/{JAM}/state?since=5').status_code == 204
        assert owner.get(f'/api/jams/{JAM}/state?since=4').status_code == 200


def test_another_device_reading_host_commands_is_409(owner):
    patcher, _cursor = use_rules(jam_rules())
    with patcher:
        response = owner.get(f'/api/jams/{JAM}/host/commands?device_id=device-2')
    assert response.status_code == 409
    assert response.json() == {'detail': 'not_host_device'}


def test_host_commands_of_an_ended_jam_are_410(owner):
    patcher, _cursor = use_rules(jam_rules(jam=session(status='ended')))
    with patcher:
        assert owner.get(f'/api/jams/{JAM}/host/commands?device_id=device-1').status_code == 410


def test_the_host_gets_the_add_payload(owner):
    command = {
        'seq': 9,
        'guest_id': GUEST_ID,
        'kind': 'add',
        'target_occurrence': 33,
        'payload_json': json.dumps({'occurrence': 33, 'lms_track_id': 'lms-33', 'added_by': 'Ann'}),
        'created_at': datetime(2026, 12, 2, 20, 0),
        'nickname': 'Ann',
    }
    patcher, _cursor = use_rules([*jam_rules(), ('FROM jam_commands WHERE jam_id = %s AND seq > %s', None, [command])])
    with patcher:
        body = owner.get(f'/api/jams/{JAM}/host/commands?device_id=device-1&after=0').json()
    assert body['status'] == 'active'
    assert body['commands'][0]['seq'] == 9
    assert body['commands'][0]['kind'] == 'add'
    assert body['commands'][0]['song']['added_by'] == 'Ann'


def test_end_is_204(owner):
    patcher, cursor = use_rules(jam_rules())
    with patcher:
        assert owner.post(f'/api/jams/{JAM}/end').status_code == 204
    assert cursor.statements_matching("SET status = 'ended'")


# --- join --------------------------------------------------------------------------------------


@pytest.mark.parametrize('nickname', [None, '', '   ', 'x' * 33])
def test_a_bad_nickname_is_422(anonymous, nickname):
    assert anonymous.post('/api/jams/join', json={'pin': '123456', 'nickname': nickname}).status_code == 422


def test_a_join_without_pin_or_token_is_422(anonymous):
    assert anonymous.post('/api/jams/join', json={'nickname': 'Ann'}).status_code == 422


def test_a_wrong_pin_is_the_one_404_body_and_the_sixth_try_is_429(anonymous):
    patcher, _cursor = use_rules([])
    with patcher:
        for _ in range(5):
            response = anonymous.post('/api/jams/join', json={'pin': '000000', 'nickname': 'Ann'})
            assert response.status_code == 404
            assert response.json() == {'detail': 'not_found'}
        blocked = anonymous.post('/api/jams/join', json={'pin': '000000', 'nickname': 'Ann'})
    assert blocked.status_code == 429
    assert 'Retry-After' in blocked.headers


def test_a_join_gives_the_guest_id_and_secret_once(anonymous):
    patcher, cursor = use_rules([('WHERE i.active_pin = %s', None, {'jam_id': JAM}), *jam_rules()])
    with patcher:
        response = anonymous.post('/api/jams/join', json={'pin': '123456', 'nickname': '  Ann  '})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body['jam_id'] == JAM
    params = cursor.statements_matching('INSERT INTO jam_guests')[0][1]
    assert params[2] == 'Ann'
    assert tokens.matches(body['secret'], params[3])


def test_a_join_by_qr_token(anonymous):
    patcher, _cursor = use_rules([('WHERE i.token_hash = %s', None, {'jam_id': JAM}), *jam_rules()])
    with patcher:
        response = anonymous.post('/api/jams/join', json={'token': 'qr-token', 'nickname': 'Ann'})
    assert response.status_code == 200


# --- guests ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    'headers',
    [{}, {'X-Jam-Guest': 'garbage'}, {'X-Jam-Guest': f'{GUEST_ID}.wrong'}],
)
def test_a_missing_or_wrong_guest_credential_is_401(anonymous, headers):
    patcher, _cursor = use_rules(jam_rules())
    with patcher:
        assert anonymous.get(f'/api/jams/{JAM}/guest/state', headers=headers).status_code == 401


def test_a_removed_guest_is_401(anonymous):
    patcher, _cursor = use_rules(jam_rules(guest=guest_row(removed_at=datetime(2026, 12, 2))))
    with patcher:
        assert anonymous.get(f'/api/jams/{JAM}/guest/state', headers=HEADER).status_code == 401


def test_a_guest_of_another_jam_is_401(anonymous):
    patcher, _cursor = use_rules(jam_rules(guest=guest_row(jam_id='X' * 22)))
    with patcher:
        assert anonymous.get(f'/api/jams/{JAM}/guest/state', headers=HEADER).status_code == 401


def test_the_guest_key_is_not_an_api_key(anonymous):
    response = anonymous.get(f'/api/jams/{JAM}/state', headers=HEADER)
    assert response.status_code == 401


def test_a_guest_state_has_no_private_fields(anonymous):
    patcher, _cursor = use_rules(jam_rules())
    with patcher:
        response = anonymous.get(f'/api/jams/{JAM}/guest/state', headers=HEADER)
    assert response.status_code == 200
    body = response.json()
    forbidden = {'lms_track_id', 'cover_art', 'file_path', 'path', 'stream_url', 'owner_user_id', 'secret',
                 'secret_hash', 'host_device_id', 'pin', 'guests', 'qr_url'}  # fmt: skip
    assert not forbidden & set(all_keys(body))
    assert body['me'] == {'guest_id': GUEST_ID, 'nickname': 'Ann', 'queued': 1, 'limit': 5}
    assert body['queue'][0]['added_by'] == 'Ann'
    assert body['now_playing']['cover_url'] == f'/api/jams/{JAM}/guest/cover/31'


def test_a_guest_of_an_ended_jam_gets_410_but_may_still_leave(anonymous):
    patcher, cursor = use_rules(jam_rules(jam=session(status='ended', ended_reason='ended')))
    with patcher:
        assert anonymous.get(f'/api/jams/{JAM}/guest/state', headers=HEADER).status_code == 410
        assert anonymous.post(f'/api/jams/{JAM}/guest/leave', headers=HEADER).status_code == 204
    assert cursor.statements_matching('UPDATE jam_guests SET removed_at')


def test_a_search_needs_two_characters(anonymous):
    patcher, _cursor = use_rules(jam_rules())
    with patcher:
        assert anonymous.get(f'/api/jams/{JAM}/guest/search?q=a', headers=HEADER).status_code == 422


def test_a_search_lists_songs_only_and_marks_what_is_queued(anonymous):
    found = [
        {'id': 1, 'track_uid': 'uid-32', 'title': 'Next', 'artist': 'Artist', 'duration_secs': 180.4, 'form': 'track'},
        {'id': 2, 'track_uid': 'uid/40', 'title': 'Other', 'artist': 'Artist', 'duration_secs': None, 'form': 'track'},
    ]
    patcher, cursor = use_rules(
        [
            *jam_rules(),
            ('FROM library_tracks t', None, found),
            ('SELECT DISTINCT track_uid', None, [{'track_uid': 'uid-32'}]),
        ]
    )
    with patcher:
        response = anonymous.get(f'/api/jams/{JAM}/guest/search?q=ne', headers=HEADER)
    assert response.status_code == 200
    results = response.json()['results']
    assert [r['in_queue'] for r in results] == [True, False]
    assert results[0]['duration'] == 180
    assert results[1]['cover_url'] == f'/api/jams/{JAM}/guest/cover/t/uid%2F40'
    assert "t.form = 'track'" in cursor.statements_matching('FROM library_tracks t')[0][0]


def test_a_search_without_text_browses_with_filters_and_pages(anonymous):
    found = [{'id': n, 'track_uid': f'uid-{n}', 'title': 'T', 'artist': 'A', 'duration_secs': 1} for n in range(25)]
    patcher, cursor = use_rules([*jam_rules(), ('FROM library_tracks t', None, found)])
    with patcher:
        response = anonymous.get(f'/api/jams/{JAM}/guest/search?genre_id=4&label_id=9&offset=25', headers=HEADER)
    assert response.status_code == 200, response.text
    assert response.json()['next_offset'] == 50
    sql, params = cursor.statements_matching('FROM library_tracks t')[0]
    assert 'ORDER BY t.created_at DESC' in sql
    assert params == (4, 4, 9, library.SEARCH_LIMIT, 25)


def test_a_search_refuses_an_offset_past_the_cap(anonymous):
    patcher, _cursor = use_rules(jam_rules())
    with patcher:
        response = anonymous.get(f'/api/jams/{JAM}/guest/search?offset=1000', headers=HEADER)
    assert response.status_code == 422


def test_a_guest_gets_the_genre_and_label_facets(anonymous):
    library.clear_facet_cache()
    patcher, _cursor = use_rules(
        [
            *jam_rules(),
            ('FROM library_track_genres', None, [{'id': 4, 'name': 'Hardstyle', 'count': 12}]),
            ('FROM library_track_labels', None, [{'id': 9, 'name': 'Scantraxx', 'count': 5}]),
        ]
    )
    with patcher:
        response = anonymous.get(f'/api/jams/{JAM}/guest/facets', headers=HEADER)
    library.clear_facet_cache()
    assert response.status_code == 200, response.text
    assert response.json()['genres'] == [{'id': 4, 'name': 'Hardstyle', 'count': 12}]
    assert response.json()['labels'][0]['name'] == 'Scantraxx'


def test_the_facets_need_a_guest(anonymous):
    patcher, _cursor = use_rules(jam_rules())
    with patcher:
        assert anonymous.get(f'/api/jams/{JAM}/guest/facets').status_code == 401


def test_an_add_of_a_song_lms_lacks_is_409_not_playable(anonymous):
    patcher, _cursor = use_rules(jam_rules())
    with patcher, patch.object(library, 'playable_song', return_value=None):
        response = anonymous.post(
            f'/api/jams/{JAM}/guest/commands',
            json={'idempotency_key': 'k-1', 'kind': 'add', 'track_uid': 'uid-9'},
            headers=HEADER,
        )
    assert response.status_code == 409
    assert response.json() == {'detail': 'not_playable'}


def test_a_guest_add_is_202_with_its_seq(anonymous):
    song = {
        'lms_track_id': 'lms-9',
        'track_uid': 'uid-9',
        'title': 'Song',
        'artist': 'A',
        'album': '',
        'duration': 99,
        'cover_art': None,
    }
    patcher, cursor = use_rules(jam_rules(), lastrowid=77)
    with patcher, patch.object(library, 'playable_song', return_value=song):
        response = anonymous.post(
            f'/api/jams/{JAM}/guest/commands',
            json={'idempotency_key': 'k-1', 'kind': 'add', 'track_uid': 'uid-9'},
            headers=HEADER,
        )
    assert response.status_code == 202, response.text
    assert response.json() == {'seq': 77}
    assert cursor.statements_matching('INSERT INTO jam_commands')


def test_the_eleventh_add_in_a_minute_is_429(anonymous):
    patcher, _cursor = use_rules(
        [*jam_rules(), ('FROM jam_commands WHERE jam_id = %s AND idempotency_key', None, {'seq': 1})]
    )
    with patcher:
        codes = [
            anonymous.post(
                f'/api/jams/{JAM}/guest/commands',
                json={'idempotency_key': f'k-{i}', 'kind': 'add', 'track_uid': 'uid-9'},
                headers=HEADER,
            ).status_code
            for i in range(11)
        ]
    assert codes == [202] * 10 + [429]


def test_a_guest_playback_command_when_forbidden_is_403(anonymous):
    patcher, _cursor = use_rules(jam_rules(jam=session(guest_playback=0)))
    with patcher:
        response = anonymous.post(
            f'/api/jams/{JAM}/guest/commands', json={'idempotency_key': 'k-1', 'kind': 'next'}, headers=HEADER
        )
    assert response.status_code == 403
    assert response.json() == {'detail': 'playback_off'}


def test_a_cover_takes_the_credential_as_a_query_parameter(anonymous):
    patcher, _cursor = use_rules([*jam_rules(), ('WHERE q.jam_id = %s AND q.id = %s', None, QUEUE[0])])
    with patcher, patch.object(library, 'fetch_cover', return_value=(b'png', 'image/png')) as fetch:
        response = anonymous.get(f'/api/jams/{JAM}/guest/cover/31?g={GUEST_ID}.{SECRET}')
    assert response.status_code == 200
    assert response.content == b'png'
    fetch.assert_called_once_with('mf-31')


def test_a_cover_without_art_is_404(anonymous):
    patcher, _cursor = use_rules(jam_rules())
    with patcher:
        assert anonymous.get(f'/api/jams/{JAM}/guest/cover/99', headers=HEADER).status_code == 404


# --- helpers -----------------------------------------------------------------------------------


def request_with(headers):
    return Request({'type': 'http', 'headers': [(k.lower().encode(), v.encode()) for k, v in headers.items()]})


@pytest.mark.parametrize('origin', ['javascript:alert(1)', 'https://user@evil.example', ''])
def test_an_unusable_origin_gives_a_relative_qr_url(origin):
    with patch.object(router_module.ConfigStore, 'get', return_value=None):
        assert router_module.qr_url(request_with({'Origin': origin}), 'tok') == '/jam#t=tok'


def test_the_qr_url_uses_the_origin():
    assert router_module.qr_url(request_with({'Origin': 'https://music.example.com/'}), 'tok') == (
        'https://music.example.com/jam#t=tok'
    )
