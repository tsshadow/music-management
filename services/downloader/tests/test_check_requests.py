from datetime import datetime, timedelta

from services.downloader.check_requests import (
    DONE,
    QUEUED,
    RUNNING,
    STALE_RUNNING_SECONDS,
    CheckRequest,
    DatabaseCheckRequestStore,
    InMemoryCheckRequestStore,
)


class Clock:
    def __init__(self):
        self.now = datetime(2026, 12, 2, 12, 0, 0)

    def __call__(self):
        return self.now


def test_a_new_request_is_queued():
    store = InMemoryCheckRequestStore()
    request = store.enqueue('soundcloud', 'brainimpact', 'curator')
    assert request.state == QUEUED
    assert request.requested_by == 'curator'


def test_a_second_click_returns_the_open_request():
    store = InMemoryCheckRequestStore()
    first = store.enqueue('soundcloud', 'brainimpact')
    second = store.enqueue('soundcloud', 'brainimpact')
    assert second.id == first.id


def test_a_finished_request_does_not_block_a_new_one():
    store = InMemoryCheckRequestStore()
    first = store.enqueue('soundcloud', 'brainimpact')
    store.claim(['soundcloud'])
    store.finish(first.id, DONE)
    assert store.enqueue('soundcloud', 'brainimpact').id != first.id


def test_a_request_running_for_hours_no_longer_blocks_a_new_one():
    clock = Clock()
    store = InMemoryCheckRequestStore(now=clock)
    first = store.enqueue('soundcloud', 'brainimpact')
    store.claim(['soundcloud'])
    clock.now += timedelta(seconds=STALE_RUNNING_SECONDS + 1)
    assert store.enqueue('soundcloud', 'brainimpact').id != first.id


def test_claim_takes_the_oldest_request_of_its_own_sources_only():
    store = InMemoryCheckRequestStore()
    store.enqueue('youtube', '@qdance')
    older = store.enqueue('soundcloud', 'a')
    store.enqueue('soundcloud', 'b')
    claimed = store.claim(['soundcloud'])
    assert claimed.id == older.id
    assert claimed.state == RUNNING
    assert claimed.started_at is not None


def test_claim_returns_none_when_nothing_is_queued():
    store = InMemoryCheckRequestStore()
    store.enqueue('youtube', '@qdance')
    assert store.claim(['telegram']) is None


def test_latest_keeps_the_newest_request_per_account():
    store = InMemoryCheckRequestStore()
    first = store.enqueue('soundcloud', 'a')
    store.claim(['soundcloud'])
    store.finish(first.id, DONE, 'ok')
    second = store.enqueue('soundcloud', 'a')
    latest = store.latest('soundcloud')
    assert latest['a'].id == second.id


def test_a_long_detail_is_clipped():
    store = InMemoryCheckRequestStore()
    request = store.enqueue('soundcloud', 'a')
    store.claim(['soundcloud'])
    store.finish(request.id, DONE, 'x' * 2000)
    assert len(store.latest('soundcloud')['a'].detail) == 512


def test_as_dict_has_iso_timestamps():
    request = CheckRequest(1, 'soundcloud', 'a', QUEUED, datetime(2026, 12, 2, 12, 0, 0))
    body = request.as_dict()
    assert body['requested_at'] == '2026-12-02T12:00:00'
    assert body['finished_at'] is None


class FakeCursor:
    def __init__(self, select_rows, rowcounts):
        self.statements = []
        self._select_rows = list(select_rows)
        self._rowcounts = list(rowcounts)
        self.rowcount = 0
        self.lastrowid = 7

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, sql, params=None):
        self.statements.append((sql, params))
        if sql.startswith('UPDATE'):
            self.rowcount = self._rowcounts.pop(0)

    def fetchall(self):
        return self._select_rows.pop(0)

    def fetchone(self):
        rows = self._select_rows.pop(0)
        return rows[0] if rows else None


class FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor
        self.commits = 0

    def cursor(self):
        return self._cursor

    def commit(self):
        self.commits += 1

    def close(self):
        pass


ROW = (3, 'soundcloud', 'b', RUNNING, datetime(2026, 12, 2), None, datetime(2026, 12, 2), None, None)


def test_claim_tries_the_next_row_when_another_worker_took_the_first():
    cursor = FakeCursor([[(2,), (3,)], [ROW]], rowcounts=[0, 1])
    store = DatabaseCheckRequestStore(connect=lambda: FakeConnection(cursor))
    claimed = store.claim(['soundcloud'])
    assert claimed.id == 3
    updates = [params for sql, params in cursor.statements if sql.startswith('UPDATE')]
    assert [params[1] for params in updates] == [2, 3]


def test_enqueue_returns_the_open_row_without_inserting():
    cursor = FakeCursor([[ROW]], rowcounts=[])
    store = DatabaseCheckRequestStore(connect=lambda: FakeConnection(cursor))
    assert store.enqueue('soundcloud', 'b').id == 3
    assert not any(sql.startswith('INSERT') for sql, _ in cursor.statements)
