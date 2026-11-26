"""The Spotify Web API calls the playlist export makes, with the user's own access token.

One process-wide pace (`PACE_SECONDS`) for every call, one token renewal on a 401, and a wait of
`Retry-After` on a 429. Endpoint paths follow the February 2026 Web API: `POST /me/playlists`,
`/playlists/{id}/items`, and at most 10 search results per request.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from typing import Any

import requests

from services.common.user_agent import build_user_agent
from services.common.version_helper import get_version
from services.music_manager.artist_image_fetcher.providers.base import parse_retry_after

logger = logging.getLogger('music-manager.spotify')

API_URL = 'https://api.spotify.com/v1'
#: Seconds between two calls of this process: three a second.
PACE_SECONDS = 1 / 3
#: The wait after a 429 without a usable Retry-After, and the most one 429 may make us wait.
DEFAULT_RETRY_AFTER = 30.0
MAX_RETRY_AFTER = 600.0
#: How many 429s in a row one call sits out before it gives up.
MAX_WAITS = 5
#: Spotify takes at most this many URIs per add or replace.
ITEMS_PER_REQUEST = 100
#: Spotify answers at most this many search results per request since February 2026.
SEARCH_LIMIT = 10
TIMEOUT = 10

_pace_lock = threading.Lock()
_last_call = [0.0]


class SpotifyUnavailable(Exception):
    """Spotify did not answer, or answered with an error that is not about this request."""


class SpotifyNotConnected(Exception):
    """The user has no usable Spotify sign-in: never connected, or the access was removed."""


TokenProvider = Callable[[bool], str]


def candidate_from_item(item: dict[str, Any]) -> dict[str, Any]:
    """A Spotify track object as the fields matching and the report use."""
    return {
        'id': item.get('id'),
        'title': item.get('name') or '',
        'artists': [a.get('name') or '' for a in item.get('artists') or [] if isinstance(a, dict)],
        'duration_ms': item.get('duration_ms'),
        'isrc': (item.get('external_ids') or {}).get('isrc'),
    }


class SpotifyClient:
    """Web API calls on behalf of one user, whose token `token_provider(force)` returns.

    `force=True` asks for a fresh token after a 401. `on_wait(seconds)` is told about every 429
    wait, so a job can say "Spotify vraagt om even te wachten".
    """

    def __init__(
        self,
        token_provider: TokenProvider,
        session: Any = requests,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        on_wait: Callable[[float], None] | None = None,
        pace: float = PACE_SECONDS,
    ) -> None:
        self.token_provider = token_provider
        self.session = session
        self.sleep = sleep
        self.clock = clock
        self.on_wait = on_wait
        self.pace = pace
        self.user_agent = build_user_agent('muma-spotify-export', get_version())

    def _wait_turn(self) -> None:
        """Keep this process's calls `pace` seconds apart."""
        with _pace_lock:
            delay = _last_call[0] + self.pace - self.clock()
            if delay > 0:
                self.sleep(delay)
            _last_call[0] = self.clock()

    def _send(self, method: str, path: str, token: str, **kwargs: Any) -> Any:
        self._wait_turn()
        headers = {'Authorization': f'Bearer {token}', 'User-Agent': self.user_agent}
        try:
            return self.session.request(method, f'{API_URL}{path}', headers=headers, timeout=TIMEOUT, **kwargs)
        except requests.RequestException as exc:
            raise SpotifyUnavailable(f'Spotify: {method} {path} failed: {type(exc).__name__}') from exc

    def request(self, method: str, path: str, **kwargs: Any) -> tuple[int, Any]:
        """`(status, body)` of one call; a 401 renews the token once, a 429 waits and retries.

        A 5xx or an unreachable Spotify raises SpotifyUnavailable; any other status is the
        caller's to judge (404 on a deleted playlist is an answer, not a failure).
        """
        token = self.token_provider(False)
        renewed = False
        waits = 0
        while True:
            response = self._send(method, path, token, **kwargs)
            status = response.status_code
            if status == 401 and not renewed:
                renewed = True
                token = self.token_provider(True)
                continue
            if status == 429 and waits < MAX_WAITS:
                waits += 1
                wait = parse_retry_after(response, DEFAULT_RETRY_AFTER, MAX_RETRY_AFTER)
                if self.on_wait:
                    self.on_wait(wait)
                self.sleep(wait)
                continue
            if status == 429 or status >= 500:
                raise SpotifyUnavailable(f'Spotify: {method} {path} answered {status}')
            if status == 401:
                raise SpotifyNotConnected('Spotify refused the renewed token')
            try:
                body = response.json() if response.content else None
            except ValueError:
                body = None
            return status, body

    def search_tracks(self, query: str, limit: int = SEARCH_LIMIT) -> list[dict[str, Any]]:
        """Tracks for a search query, as `candidate_from_item` dicts; none on a refused query."""
        status, body = self.request('GET', '/search', params={'q': query, 'type': 'track', 'limit': limit})
        if status != 200 or not isinstance(body, dict):
            return []
        items = (body.get('tracks') or {}).get('items') or []
        return [candidate_from_item(item) for item in items if isinstance(item, dict) and item.get('id')]

    def track(self, track_id: str) -> dict[str, Any] | None:
        """One track by id, or None when Spotify does not know it."""
        status, body = self.request('GET', f'/tracks/{track_id}')
        if status != 200 or not isinstance(body, dict) or not body.get('id'):
            return None
        return candidate_from_item(body)

    def me(self) -> dict[str, Any] | None:
        """The signed-in Spotify user (`id`, `display_name`), or None on a refusal."""
        status, body = self.request('GET', '/me')
        return body if status == 200 and isinstance(body, dict) else None

    def create_playlist(self, name: str, public: bool, description: str) -> dict[str, Any]:
        """A new playlist of the signed-in user; returns `{id, url}`."""
        status, body = self.request(
            'POST', '/me/playlists', json={'name': name, 'public': public, 'description': description}
        )
        if status not in (200, 201) or not isinstance(body, dict) or not body.get('id'):
            raise SpotifyUnavailable(f'Spotify: creating a playlist answered {status}')
        return {'id': body['id'], 'url': (body.get('external_urls') or {}).get('spotify') or playlist_url(body['id'])}

    def update_playlist(self, playlist_id: str, name: str, public: bool) -> bool:
        """Set name and visibility; False when the playlist is gone or no longer the user's."""
        status, _ = self.request('PUT', f'/playlists/{playlist_id}', json={'name': name, 'public': public})
        if status in (403, 404):
            return False
        if status not in (200, 201, 204):
            raise SpotifyUnavailable(f'Spotify: changing a playlist answered {status}')
        return True

    def replace_items(self, playlist_id: str, uris: list[str]) -> None:
        """Make `uris` the whole contents: a replace of the first 100, then adds of 100 each."""
        first, rest = uris[:ITEMS_PER_REQUEST], uris[ITEMS_PER_REQUEST:]
        status, _ = self.request('PUT', f'/playlists/{playlist_id}/items', json={'uris': first})
        if status not in (200, 201):
            raise SpotifyUnavailable(f'Spotify: replacing playlist items answered {status}')
        for start in range(0, len(rest), ITEMS_PER_REQUEST):
            chunk = rest[start : start + ITEMS_PER_REQUEST]
            status, _ = self.request('POST', f'/playlists/{playlist_id}/items', json={'uris': chunk})
            if status not in (200, 201):
                raise SpotifyUnavailable(f'Spotify: adding playlist items answered {status}')


def playlist_url(playlist_id: str) -> str:
    """The open.spotify.com address of a playlist."""
    return f'https://open.spotify.com/playlist/{playlist_id}'
