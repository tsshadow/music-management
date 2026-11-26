"""The Spotify client: token renewal on 401, Retry-After on 429, item batches of 100."""

import pytest

from services.music_manager.spotify.client import (
    SpotifyClient,
    SpotifyNotConnected,
    SpotifyUnavailable,
    candidate_from_item,
)


class FakeResponse:
    """A requests response with a status, headers and a JSON body."""

    def __init__(self, status, body=None, headers=None):
        self.status_code = status
        self._body = body
        self.headers = headers or {}
        self.content = b'x' if body is not None else b''

    def json(self):
        return self._body


class FakeSession:
    """Answers each request with the next response and records what was sent."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, url, headers=None, timeout=None, **kwargs):
        self.calls.append((method, url, headers['Authorization'], kwargs))
        return self.responses.pop(0)


def make_client(session, tokens=None):
    """A client without pace or real sleeps; records the waits."""
    tokens = tokens or {False: 'old', True: 'new'}
    client = SpotifyClient(lambda force: tokens[force], session=session, sleep=lambda _s: None, pace=0)
    client.waits = []
    client.on_wait = client.waits.append
    return client


def test_a_401_renews_the_token_once():
    session = FakeSession(FakeResponse(401), FakeResponse(200, {'id': 'me'}))
    assert make_client(session).me() == {'id': 'me'}
    assert [call[2] for call in session.calls] == ['Bearer old', 'Bearer new']


def test_a_second_401_means_not_connected():
    session = FakeSession(FakeResponse(401), FakeResponse(401))
    with pytest.raises(SpotifyNotConnected):
        make_client(session).me()


def test_a_429_waits_retry_after_and_tries_again():
    session = FakeSession(FakeResponse(429, headers={'Retry-After': '7'}), FakeResponse(200, {'id': 'me'}))
    client = make_client(session)
    assert client.me() == {'id': 'me'}
    assert client.waits == [7.0]


def test_a_server_error_raises_unavailable():
    with pytest.raises(SpotifyUnavailable):
        make_client(FakeSession(FakeResponse(502))).me()


def test_replace_items_sends_the_first_100_then_adds_the_rest():
    uris = [f'spotify:track:{i:022d}' for i in range(250)]
    session = FakeSession(*[FakeResponse(201, {'snapshot_id': 's'}) for _ in range(3)])
    make_client(session).replace_items('p' * 22, uris)
    assert [(c[0], len(c[3]['json']['uris'])) for c in session.calls] == [('PUT', 100), ('POST', 100), ('POST', 50)]


def test_a_gone_playlist_is_not_an_error():
    assert make_client(FakeSession(FakeResponse(404, {}))).update_playlist('p' * 22, 'Name', False) is False


def test_search_results_become_candidates():
    item = {
        'id': 'a' * 22,
        'name': 'Song',
        'artists': [{'name': 'A'}, {'name': 'B'}],
        'duration_ms': 1000,
        'external_ids': {'isrc': 'X'},
    }
    session = FakeSession(FakeResponse(200, {'tracks': {'items': [item]}}))
    assert make_client(session).search_tracks('q') == [candidate_from_item(item)]
    assert session.calls[0][3]['params'] == {'q': 'q', 'type': 'track', 'limit': 10}
