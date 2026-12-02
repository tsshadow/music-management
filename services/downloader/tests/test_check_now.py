from unittest.mock import patch

from services.downloader import check_now
from services.downloader.check_requests import DONE, FAILED, SKIPPED, InMemoryCheckRequestStore


def _store_with(*accounts, source='soundcloud'):
    store = InMemoryCheckRequestStore()
    for account in accounts:
        store.enqueue(source, account)
    return store


def test_serve_runs_every_queued_request_of_its_sources():
    store = _store_with('a', 'b')
    store.enqueue('youtube', '@other')
    ran = []
    handled = check_now.serve(['soundcloud'], store, lambda source, account: ran.append((source, account)), lambda _: 0)
    assert handled == 2
    assert ran == [('soundcloud', 'a'), ('soundcloud', 'b')]
    assert store.latest('soundcloud')['a'].state == DONE
    assert store.latest('youtube')['@other'].state == 'queued'


def test_a_parked_source_skips_the_request_without_running_it():
    store = _store_with('a')
    ran = []
    check_now.serve(['soundcloud'], store, lambda *args: ran.append(args), lambda _: 600)
    request = store.latest('soundcloud')['a']
    assert ran == []
    assert request.state == SKIPPED
    assert request.detail == 'parked:600'


def test_a_failing_check_is_reported_and_the_next_one_runs():
    store = _store_with('a', 'b')
    ran = []

    def run(source, account):
        ran.append(account)
        if account == 'a':
            raise RuntimeError('boom')

    check_now.serve(['soundcloud'], store, run, lambda _: 0)
    assert ran == ['a', 'b']
    assert store.latest('soundcloud')['a'].state == FAILED
    assert store.latest('soundcloud')['a'].detail == 'boom'
    assert store.latest('soundcloud')['b'].state == DONE


def test_an_unreadable_backoff_does_not_block_the_check():
    store = _store_with('a')

    def broken(_source):
        raise RuntimeError('no database')

    check_now.serve(['soundcloud'], store, lambda *args: None, broken)
    assert store.latest('soundcloud')['a'].state == DONE


def test_serve_stops_when_the_store_cannot_be_read():
    class Broken:
        def claim(self, _sources):
            raise RuntimeError('down')

    assert check_now.serve(['soundcloud'], Broken(), lambda *args: None, lambda _: 0) == 0


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_wait_serving_polls_until_the_deadline():
    clock = Clock()
    store = InMemoryCheckRequestStore()
    waits = []

    def fake_wait(seconds):
        waits.append(seconds)
        clock.now += seconds
        if len(waits) == 1:
            store.enqueue('soundcloud', 'late')
        return False

    ran = []
    with (
        patch.object(check_now.shutdown, 'wait', fake_wait),
        patch.object(check_now, '_cooldown_remaining', lambda _: 0),
    ):
        stopped = check_now.wait_serving(40, ['soundcloud'], store, lambda s, a: ran.append(a), 15, clock)
    assert stopped is False
    assert waits == [15, 15, 10]
    assert ran == ['late']


def test_wait_serving_returns_at_once_on_shutdown():
    clock = Clock()
    with patch.object(check_now.shutdown, 'wait', lambda _seconds: True):
        assert check_now.wait_serving(900, ['soundcloud'], InMemoryCheckRequestStore(), lambda *a: None, 15, clock)
