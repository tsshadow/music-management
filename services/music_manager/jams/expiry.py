"""The `jam-expiry` loop: every 30 s, end jams past `ends_at` or without their host device.

A jam ends when it ran `jam_max_hours`, or when the host device reported nothing for
`jam_host_timeout_minutes`. Ended jams are deleted after seven days, their guests, queue and
commands with them (docs/designs/jam/technical.md, Data Model).
"""

from __future__ import annotations

import logging

from services.music_manager import database
from services.music_manager.jams import settings, store
from services.music_manager.jams.state import utc_now
from services.music_manager.thread_registry import run_forever

logger = logging.getLogger('music-manager.jams')

THREAD_NAME = 'jam-expiry'
INTERVAL_SECONDS = 30


def expire_once() -> tuple[int, int]:
    """One pass: `(jams ended, jams deleted)`. Raises on a database failure."""
    conn = database.get_db_connection()
    if not conn:
        return 0, 0
    try:
        ended, deleted = store.expire(conn, settings.current(), utc_now())
    finally:
        conn.close()
    if ended or deleted:
        logger.info('jam-expiry ended %d jam(s), deleted %d old one(s)', ended, deleted)
    return ended, deleted


def run_jam_expiry() -> None:
    """The `jam-expiry` thread, through `run_forever`."""

    def tick() -> None:
        """One expiry pass."""
        expire_once()

    run_forever(THREAD_NAME, tick, INTERVAL_SECONDS)
