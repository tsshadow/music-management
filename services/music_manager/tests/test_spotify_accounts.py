"""The Spotify sign-in: PKCE challenge, one-time state, access token renewal."""

from unittest.mock import patch

import pytest

from services.music_manager.spotify import accounts
from services.music_manager.spotify.client import SpotifyNotConnected
from services.music_manager.tests.scripted_cursor import ScriptedCursor


class FakeConnection:
    """A connection that hands out one scripted cursor."""

    def __init__(self, cursor):
        self._cursor = cursor
        self.commits = 0

    def cursor(self):
        return self._cursor

    def commit(self):
        self.commits += 1

    def close(self):
        pass


def test_the_code_challenge_is_base64url_sha256_without_padding():
    challenge = accounts.code_challenge('verifier-one')
    assert len(challenge) == 43
    assert '=' not in challenge and '+' not in challenge and '/' not in challenge
    assert challenge != accounts.code_challenge('verifier-two')


def test_the_authorize_url_asks_for_both_playlist_scopes():
    url = accounts.authorize_url('cid', 'https://example.com/muma/api/spotify/callback', 'st', 'ch')
    assert url.startswith(accounts.AUTHORIZE_URL)
    assert 'scope=playlist-modify-private+playlist-modify-public' in url
    assert 'code_challenge_method=S256' in url


def test_a_state_works_once():
    pending = accounts.PendingSignIns(clock=lambda: 0.0)
    state, _verifier = pending.start(7, '/playlists')
    assert pending.take(state)['user_id'] == 7
    assert pending.take(state) is None


def test_a_late_callback_is_expired():
    now = [0.0]
    pending = accounts.PendingSignIns(clock=lambda: now[0])
    state, _verifier = pending.start(7, '/')
    now[0] = accounts.STATE_LIFETIME + 1
    assert pending.take(state) is None


def test_a_cached_access_token_needs_no_database():
    tokens = accounts.AccessTokens(clock=lambda: 0.0)
    tokens.remember(7, 'tok', 3600)
    assert tokens.get(7, connect=lambda: pytest.fail('no database needed')) == 'tok'


def test_a_rotated_refresh_token_is_stored():
    cursor = ScriptedCursor([('FROM user_spotify_accounts', None, {'refresh_token': 'r1', 'user_id': 7})])
    tokens = accounts.AccessTokens(clock=lambda: 0.0)
    with (
        patch.object(accounts, 'settings', return_value=('cid', 'uri')),
        patch.object(accounts, 'refresh_access', return_value={'access_token': 'a2', 'refresh_token': 'r2'}),
    ):
        assert tokens.get(7, connect=lambda: FakeConnection(cursor)) == 'a2'
    assert any('UPDATE user_spotify_accounts' in sql and params == ('r2', 7) for sql, params in cursor.executed)


def test_a_revoked_sign_in_is_deleted():
    cursor = ScriptedCursor([('FROM user_spotify_accounts', None, {'refresh_token': 'r1', 'user_id': 7})])
    tokens = accounts.AccessTokens(clock=lambda: 0.0)
    with (
        patch.object(accounts, 'settings', return_value=('cid', 'uri')),
        patch.object(accounts, 'refresh_access', side_effect=SpotifyNotConnected('revoked')),
        pytest.raises(SpotifyNotConnected),
    ):
        tokens.get(7, connect=lambda: FakeConnection(cursor))
    assert any(sql.startswith('DELETE FROM user_spotify_accounts') for sql, _ in cursor.executed)


class FakeTokenResponse:
    """A token endpoint answer."""

    def __init__(self, status, body):
        self.status_code = status
        self._body = body

    def json(self):
        return self._body


def test_invalid_grant_means_not_connected():
    class Session:
        def post(self, *_args, **_kwargs):
            return FakeTokenResponse(400, {'error': 'invalid_grant'})

    with pytest.raises(SpotifyNotConnected):
        accounts.refresh_access('cid', 'r1', session=Session())
