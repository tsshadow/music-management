"""Requests to check one account now, from Beheer > Bronnen to the worker of its source.

The manager and the workers run in different containers and share only the database, so a
request is a row in ``downloads_check_requests``. The manager queues it; the worker of the
source claims it while it waits between rounds, runs that one account outside its schedule, and
writes the outcome back. See docs/designs/sources/technical.md.

States, in order: ``queued`` -> ``running`` -> ``done`` / ``failed`` / ``skipped``. A second
request for an account that is already queued or running returns the open one instead of adding
another, so a double click costs one check.
"""

from __future__ import annotations

import itertools
import threading
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

QUEUED = 'queued'
RUNNING = 'running'
DONE = 'done'
FAILED = 'failed'
SKIPPED = 'skipped'
OPEN_STATES = (QUEUED, RUNNING)

# A request still `running` after this long belongs to a worker that died mid-check (a deploy,
# an OOM kill). It no longer blocks a new request for the same account.
STALE_RUNNING_SECONDS = 6 * 3600

_DETAIL_MAX = 512


@dataclass(frozen=True)
class CheckRequest:
    """One request to check `account` of `source` now."""

    id: int
    source: str
    account: str
    state: str
    requested_at: datetime
    requested_by: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    detail: str | None = None

    @property
    def is_open(self) -> bool:
        """Whether the worker has yet to finish it."""
        return self.state in OPEN_STATES

    def as_dict(self) -> dict[str, Any]:
        """The JSON shape the API returns."""
        return {
            'id': self.id,
            'source': self.source,
            'account': self.account,
            'state': self.state,
            'requested_by': self.requested_by,
            'requested_at': self.requested_at.isoformat(),
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'finished_at': self.finished_at.isoformat() if self.finished_at else None,
            'detail': self.detail,
        }


def _clip(detail: str | None) -> str | None:
    if detail is None:
        return None
    return detail if len(detail) <= _DETAIL_MAX else detail[: _DETAIL_MAX - 1] + '…'


def _is_stale(request: CheckRequest, now: datetime) -> bool:
    started = request.started_at or request.requested_at
    return request.state == RUNNING and (now - started).total_seconds() > STALE_RUNNING_SECONDS


class InMemoryCheckRequestStore:
    """Keeps the requests in a list. Used by tests."""

    def __init__(self, now=datetime.now) -> None:
        self._rows: dict[int, CheckRequest] = {}
        self._ids = itertools.count(1)
        self._lock = threading.Lock()
        self._now = now

    def enqueue(self, source: str, account: str, requested_by: str | None = None) -> CheckRequest:
        """Queue a check, or return the open request for the same account."""
        with self._lock:
            now = self._now()
            for row in self._rows.values():
                if row.source == source and row.account == account and row.is_open and not _is_stale(row, now):
                    return row
            request = CheckRequest(next(self._ids), source, account, QUEUED, now, requested_by)
            self._rows[request.id] = request
            return request

    def claim(self, sources: Iterable[str]) -> CheckRequest | None:
        """Mark the oldest queued request of one of `sources` running and return it."""
        wanted = set(sources)
        with self._lock:
            queued = sorted(
                (row for row in self._rows.values() if row.state == QUEUED and row.source in wanted),
                key=lambda row: row.id,
            )
            if not queued:
                return None
            claimed = replace(queued[0], state=RUNNING, started_at=self._now())
            self._rows[claimed.id] = claimed
            return claimed

    def finish(self, request_id: int, state: str, detail: str | None = None) -> None:
        """Write the outcome of a claimed request."""
        with self._lock:
            row = self._rows[request_id]
            self._rows[request_id] = replace(row, state=state, finished_at=self._now(), detail=_clip(detail))

    def latest(self, source: str) -> dict[str, CheckRequest]:
        """The newest request per account of `source`."""
        with self._lock:
            newest: dict[str, CheckRequest] = {}
            for row in sorted(self._rows.values(), key=lambda row: row.id):
                if row.source == source:
                    newest[row.account] = row
            return newest


class DatabaseCheckRequestStore:
    """Keeps the requests in ``downloads_check_requests``."""

    _COLUMNS = 'id, source, account, state, requested_at, requested_by, started_at, finished_at, detail'
    _SELECT_BY_ID = (
        'SELECT id, source, account, state, requested_at, requested_by, started_at, finished_at, detail '
        'FROM downloads_check_requests WHERE id = %s'
    )

    def __init__(self, connect=None) -> None:
        self._connect_override = connect

    def _connect(self):
        if self._connect_override is not None:
            return self._connect_override()
        from services.common.Helpers.DatabaseConnector import DatabaseConnector
        from services.downloader.db_schema import ensure_once

        connection = DatabaseConnector().connect()
        ensure_once(connection)
        return connection

    @staticmethod
    def _row(values) -> CheckRequest:
        if isinstance(values, dict):
            values = [
                values[key]
                for key in (
                    'id',
                    'source',
                    'account',
                    'state',
                    'requested_at',
                    'requested_by',
                    'started_at',
                    'finished_at',
                    'detail',
                )
            ]
        rid, source, account, state, requested_at, requested_by, started_at, finished_at, detail = values
        return CheckRequest(
            int(rid), source, account, state, requested_at, requested_by, started_at, finished_at, detail
        )

    def enqueue(self, source: str, account: str, requested_by: str | None = None) -> CheckRequest:
        """Queue a check, or return the open request for the same account."""
        connection = self._connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    f'SELECT {self._COLUMNS} FROM downloads_check_requests '
                    "WHERE source = %s AND account = %s AND (state = 'queued' OR (state = 'running' "
                    'AND COALESCE(started_at, requested_at) > NOW() - INTERVAL %s SECOND)) '
                    'ORDER BY id DESC LIMIT 1',
                    (source, account, STALE_RUNNING_SECONDS),
                )
                existing = cursor.fetchone()
                if existing:
                    return self._row(existing)
                cursor.execute(
                    'INSERT INTO downloads_check_requests (source, account, state, requested_by) '
                    'VALUES (%s, %s, %s, %s)',
                    (source, account, QUEUED, requested_by),
                )
                new_id = cursor.lastrowid
                cursor.execute(self._SELECT_BY_ID, (new_id,))
                row = cursor.fetchone()
            connection.commit()
            return self._row(row)
        finally:
            connection.close()

    def claim(self, sources: Iterable[str]) -> CheckRequest | None:
        """Mark the oldest queued request of one of `sources` running and return it.

        The UPDATE only takes a row that is still queued, so two workers of the same source
        cannot both run it: the one whose UPDATE changes nothing tries the next row.
        """
        wanted = sorted(set(sources))
        if not wanted:
            return None
        placeholders = ', '.join(['%s'] * len(wanted))
        connection = self._connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    f'SELECT id FROM downloads_check_requests WHERE state = %s AND source IN ({placeholders}) '
                    'ORDER BY id LIMIT 5',
                    (QUEUED, *wanted),
                )
                candidates = [row['id'] if isinstance(row, dict) else row[0] for row in cursor.fetchall()]
                for candidate in candidates:
                    cursor.execute(
                        'UPDATE downloads_check_requests SET state = %s, started_at = NOW() WHERE id = %s AND state = %s',
                        (RUNNING, candidate, QUEUED),
                    )
                    if cursor.rowcount:
                        cursor.execute(self._SELECT_BY_ID, (candidate,))
                        row = cursor.fetchone()
                        connection.commit()
                        return self._row(row)
            connection.commit()
            return None
        finally:
            connection.close()

    def finish(self, request_id: int, state: str, detail: str | None = None) -> None:
        """Write the outcome of a claimed request."""
        connection = self._connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    'UPDATE downloads_check_requests SET state = %s, finished_at = NOW(), detail = %s WHERE id = %s',
                    (state, _clip(detail), request_id),
                )
            connection.commit()
        finally:
            connection.close()

    def latest(self, source: str) -> dict[str, CheckRequest]:
        """The newest request per account of `source`, from the last 7 days."""
        connection = self._connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    f'SELECT {self._COLUMNS} FROM downloads_check_requests r '
                    'WHERE r.source = %s AND r.requested_at > NOW() - INTERVAL 7 DAY '
                    'AND r.id = (SELECT MAX(id) FROM downloads_check_requests x '
                    '            WHERE x.source = r.source AND x.account = r.account)',
                    (source,),
                )
                return {request.account: request for request in map(self._row, cursor.fetchall())}
        finally:
            connection.close()
