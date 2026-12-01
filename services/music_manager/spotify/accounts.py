"""The Spotify sign-in (Authorization Code with PKCE) and the tokens it gives.

The refresh token is stored in `user_spotify_accounts` and never leaves the process: not in an
API response, not in a log line. The access token lives one hour, in memory only, per user.
The sign-in's `state` and PKCE verifier are kept in memory for ten minutes; music-manager runs
one process, so the callback reaches the process that started the sign-in.
"""

from __future__ import annotations

import base64
import hashlib
import secrets
import threading
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import urlencode

import requests

from services.common.config_store import ConfigStore
from services.music_manager.spotify.client import SpotifyNotConnected, SpotifyUnavailable

AUTHORIZE_URL = 'https://accounts.spotify.com/authorize'
TOKEN_URL = 'https://accounts.spotify.com/api/token'
SCOPES = 'playlist-modify-private playlist-modify-public'
#: How long a started sign-in may take before its callback counts as expired.
STATE_LIFETIME = 600
#: Renew the access token this many seconds before Spotify says it expires.
TOKEN_REFRESH_MARGIN = 60
DEFAULT_TOKEN_LIFETIME = 3600
TIMEOUT = 10


def settings() -> tuple[str, str]:
    """`(client_id, redirect_uri)` from the config store; either may be empty."""
    store = ConfigStore()
    return (store.get('spotify_client_id') or '').strip(), (store.get('spotify_redirect_uri') or '').strip()


def code_challenge(verifier: str) -> str:
    """The S256 PKCE challenge of `verifier`: base64url of its SHA-256, without padding."""
    digest = hashlib.sha256(verifier.encode('ascii')).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b'=').decode('ascii')


def authorize_url(client_id: str, redirect_uri: str, state: str, challenge: str) -> str:
    """Spotify's sign-in page for this app, asking for both playlist scopes."""
    query = {
        'response_type': 'code',
        'client_id': client_id,
        'redirect_uri': redirect_uri,
        'scope': SCOPES,
        'state': state,
        'code_challenge_method': 'S256',
        'code_challenge': challenge,
    }
    return f'{AUTHORIZE_URL}?{urlencode(query)}'


class PendingSignIns:
    """Started sign-ins by `state`: who started it, the PKCE verifier and where to return."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._pending: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()
        self.clock = clock

    def start(self, user_id: int, return_to: str) -> tuple[str, str]:
        """A new `(state, verifier)` for `user_id`; expired entries are dropped on the way."""
        state = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(64)
        now = self.clock()
        with self._lock:
            self._pending = {k: v for k, v in self._pending.items() if v['expires'] > now}
            self._pending[state] = {
                'user_id': user_id,
                'verifier': verifier,
                'return_to': return_to,
                'expires': now + STATE_LIFETIME,
            }
        return state, verifier

    def take(self, state: str | None) -> dict[str, Any] | None:
        """The sign-in for `state`, once: a second callback with it, or a late one, gets None."""
        if not state:
            return None
        with self._lock:
            entry = self._pending.pop(state, None)
        if entry is None or entry['expires'] <= self.clock():
            return None
        return entry


pending_sign_ins = PendingSignIns()


def _token_request(data: dict[str, str], session: Any = requests) -> dict[str, Any]:
    """POST to Spotify's token endpoint; raises SpotifyNotConnected on `invalid_grant`."""
    try:
        response = session.post(TOKEN_URL, data=data, timeout=TIMEOUT)
    except requests.RequestException as exc:
        raise SpotifyUnavailable(f'Spotify: token request failed: {type(exc).__name__}') from exc
    try:
        body = response.json()
    except ValueError:
        body = {}
    if response.status_code == 400 and isinstance(body, dict) and body.get('error') == 'invalid_grant':
        raise SpotifyNotConnected('Spotify no longer accepts this sign-in')
    if response.status_code != 200 or not isinstance(body, dict) or not body.get('access_token'):
        raise SpotifyUnavailable(f'Spotify: token request answered {response.status_code}')
    return body


def exchange_code(client_id: str, redirect_uri: str, code: str, verifier: str, session: Any = requests) -> dict:
    """The tokens for an authorization code (`access_token`, `refresh_token`, `expires_in`, `scope`)."""
    return _token_request(
        {
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': redirect_uri,
            'client_id': client_id,
            'code_verifier': verifier,
        },
        session,
    )


def refresh_access(client_id: str, refresh_token: str, session: Any = requests) -> dict:
    """A new access token (and maybe a new refresh token) for a stored refresh token."""
    return _token_request(
        {'grant_type': 'refresh_token', 'refresh_token': refresh_token, 'client_id': client_id}, session
    )


def load_account(cursor: Any, user_id: int) -> dict[str, Any] | None:
    """The stored sign-in of `user_id`, refresh token included, or None."""
    cursor.execute(
        'SELECT user_id, spotify_user_id, display_name, refresh_token, scopes FROM user_spotify_accounts '
        'WHERE user_id = %s',
        (user_id,),
    )
    return cursor.fetchone()


def save_account(
    cursor: Any, user_id: int, spotify_user_id: str, display_name: str | None, refresh_token: str, scopes: str
) -> None:
    """Store or replace the sign-in of `user_id`."""
    cursor.execute(
        'INSERT INTO user_spotify_accounts (user_id, spotify_user_id, display_name, refresh_token, scopes) '
        'VALUES (%s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE spotify_user_id = VALUES(spotify_user_id), '
        'display_name = VALUES(display_name), refresh_token = VALUES(refresh_token), scopes = VALUES(scopes)',
        (user_id, spotify_user_id, display_name, refresh_token, scopes),
    )


def save_refresh_token(cursor: Any, user_id: int, refresh_token: str) -> None:
    """Replace the stored refresh token after Spotify rotated it."""
    cursor.execute('UPDATE user_spotify_accounts SET refresh_token = %s WHERE user_id = %s', (refresh_token, user_id))


def delete_account(cursor: Any, user_id: int) -> None:
    """Forget the sign-in of `user_id`."""
    cursor.execute('DELETE FROM user_spotify_accounts WHERE user_id = %s', (user_id,))
    access_tokens.forget(user_id)


class AccessTokens:
    """Access tokens per user, in memory, renewed from the stored refresh token when due."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._tokens: dict[int, tuple[str, float]] = {}
        self._lock = threading.Lock()
        self.clock = clock

    def remember(self, user_id: int, token: str, expires_in: Any) -> None:
        """Keep `token` until `TOKEN_REFRESH_MARGIN` before it expires."""
        try:
            lifetime = float(expires_in)
        except (TypeError, ValueError):
            lifetime = DEFAULT_TOKEN_LIFETIME
        with self._lock:
            self._tokens[user_id] = (token, self.clock() + max(lifetime - TOKEN_REFRESH_MARGIN, 0))

    def forget(self, user_id: int) -> None:
        """Drop the cached token of `user_id`."""
        with self._lock:
            self._tokens.pop(user_id, None)

    def get(self, user_id: int, connect: Callable[[], Any], force: bool = False) -> str:
        """A valid access token for `user_id`; `connect()` opens a database connection when one is needed.

        A refresh answered `invalid_grant` deletes the stored sign-in and raises
        SpotifyNotConnected: the user removed MuMa's access on Spotify.
        """
        if not force:
            with self._lock:
                cached = self._tokens.get(user_id)
            if cached and self.clock() < cached[1]:
                return cached[0]
        client_id, _ = settings()
        conn = connect()
        if not conn:
            raise SpotifyUnavailable('No database connection')
        try:
            with conn.cursor() as cursor:
                account = load_account(cursor, user_id)
                if not account or not client_id:
                    raise SpotifyNotConnected('No Spotify sign-in')
                try:
                    body = refresh_access(client_id, account['refresh_token'])
                except SpotifyNotConnected:
                    delete_account(cursor, user_id)
                    conn.commit()
                    raise
                if body.get('refresh_token') and body['refresh_token'] != account['refresh_token']:
                    save_refresh_token(cursor, user_id, body['refresh_token'])
                    conn.commit()
        finally:
            conn.close()
        self.remember(user_id, body['access_token'], body.get('expires_in'))
        return body['access_token']


access_tokens = AccessTokens()
