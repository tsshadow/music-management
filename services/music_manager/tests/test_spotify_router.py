"""The /api/spotify routes: a person only, safe return paths, the callback outcomes."""

from unittest.mock import patch

import pytest

pytestmark = pytest.mark.mock_base('mutagen', 'markdown', 'pymysql', 'dbutils', 'DatabaseConnector')


import services.music_manager.routers.users as users_router

users_router.run_lms_db_sync = lambda only_sources=None: None

from fastapi.testclient import TestClient

from services.music_manager.main import app
from services.music_manager.routers import spotify as router_module
from services.music_manager.routers.users import verify_api_key
from services.music_manager.spotify import accounts

USER = {'status': 'ok', 'type': 'user', 'user': {'id': 7, 'username': 'listener', 'server_user_id': '5'}}


@pytest.fixture
def client():
    """A test client signed in as user 7."""
    app.dependency_overrides[verify_api_key] = lambda: USER
    yield TestClient(app)
    app.dependency_overrides.pop(verify_api_key, None)


def test_the_system_key_gets_403():
    app.dependency_overrides[verify_api_key] = lambda: {'type': 'system'}
    try:
        assert TestClient(app).get('/api/spotify/account').status_code == 403
    finally:
        app.dependency_overrides.pop(verify_api_key, None)


@pytest.mark.parametrize('value', ['https://evil.example/', '//evil.example/x', 'playlists', '/\\evil', ''])
def test_a_return_path_off_this_site_is_refused(value):
    assert router_module.safe_return_to(value) is None


def test_a_site_path_is_a_return_path():
    assert router_module.safe_return_to('/playlists/3?tab=x') == '/playlists/3?tab=x'


def test_connect_without_a_client_id_is_503(client):
    with patch.object(accounts, 'settings', return_value=('', '')):
        assert client.post('/api/spotify/connect', json={'return_to': '/'}).status_code == 503


def test_connect_gives_the_spotify_page(client):
    with patch.object(accounts, 'settings', return_value=('cid', 'https://example.com/cb')):
        response = client.post('/api/spotify/connect', json={'return_to': '/lineups'})
    assert response.status_code == 200
    assert response.json()['authorize_url'].startswith(accounts.AUTHORIZE_URL)


def test_an_unknown_state_is_expired():
    response = TestClient(app).get('/api/spotify/callback?state=nope&code=x', follow_redirects=False)
    assert response.status_code == 302
    assert response.headers['location'] == '/?spotify=expired'


def test_a_cancelled_sign_in_goes_back_with_cancelled():
    state, _ = accounts.pending_sign_ins.start(7, '/lineups')
    response = TestClient(app).get(f'/api/spotify/callback?state={state}&error=access_denied', follow_redirects=False)
    assert response.headers['location'] == '/lineups?spotify=cancelled'


def test_an_account_off_the_app_user_list_is_not_allowed():
    state, _ = accounts.pending_sign_ins.start(7, '/lineups')
    with (
        patch.object(accounts, 'settings', return_value=('cid', 'https://example.com/cb')),
        patch.object(accounts, 'exchange_code', return_value={'access_token': 'a', 'refresh_token': 'r'}),
        patch.object(router_module.SpotifyClient, 'request', return_value=(403, None)),
    ):
        response = TestClient(app).get(f'/api/spotify/callback?state={state}&code=c', follow_redirects=False)
    assert response.headers['location'] == '/lineups?spotify=not_allowed'


@pytest.mark.parametrize(
    ('value', 'expected'),
    [
        ('https://open.spotify.com/track/4uLU6hMCjMI75M1A2tKUQC?si=x', '4uLU6hMCjMI75M1A2tKUQC'),
        ('https://open.spotify.com/intl-nl/track/4uLU6hMCjMI75M1A2tKUQC', '4uLU6hMCjMI75M1A2tKUQC'),
        ('spotify:track:4uLU6hMCjMI75M1A2tKUQC', '4uLU6hMCjMI75M1A2tKUQC'),
        ('https://open.spotify.com/album/4uLU6hMCjMI75M1A2tKUQC', None),
        ('not a link', None),
    ],
)
def test_track_links(value, expected):
    assert router_module.parse_track_link(value) == expected


def test_a_list_without_tracks_is_400(client):
    body = {'source': 'list', 'definition': {'lineup': 'x'}, 'name': 'x', 'lms_track_ids': []}
    with (
        patch.object(router_module.accounts, 'load_account', return_value={'user_id': 7}),
        patch.object(router_module, 'get_db_connection'),
        patch.object(router_module, 'lms_db_targets', return_value=[('/tmp/lms.db', 'x')]),
    ):
        assert client.post('/api/spotify/exports', json=body).status_code == 400


def test_an_export_without_a_sign_in_is_409(client):
    with (
        patch.object(router_module.accounts, 'load_account', return_value=None),
        patch.object(router_module, 'get_db_connection'),
    ):
        response = client.post('/api/spotify/exports', json={'source': 'lms', 'ref': '1'})
    assert response.status_code == 409
    assert response.json()['detail'] == 'spotify_not_connected'


def test_another_users_job_is_404(client):
    router_module.job_store.jobs['someone-else'] = {'job_id': 'someone-else', 'user_id': 8, 'phase': 'ready'}
    assert client.get('/api/spotify/jobs/someone-else').status_code == 404
