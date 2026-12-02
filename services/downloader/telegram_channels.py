"""Which Telegram channels the Telegram worker follows.

The channels live in ``downloads_telegram_accounts``, managed in Beheer > Bronnen > Telegram.
Before that table existed they were the comma-separated ``telegram_accounts`` environment
variable. That variable is still read while the table has no channel at all, so an installation
keeps downloading until a curator has added its channels in the interface; one row in the table,
active or paused, ends the fallback.
"""

from __future__ import annotations

import logging


def env_channels(raw: str | None) -> list[str]:
    """The channels of the legacy comma-separated environment variable, in order, without blanks."""
    return [part.strip() for part in (raw or '').split(',') if part.strip()]


def _database_rows(connect=None) -> list[tuple[str, bool]]:
    """(name, active) for every row of downloads_telegram_accounts."""
    if connect is None:
        from services.common.Helpers.DatabaseConnector import DatabaseConnector
        from services.downloader.db_schema import ensure_once

        connection = DatabaseConnector().connect()
        ensure_once(connection)
    else:
        connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT name, active FROM downloads_telegram_accounts ORDER BY name')
            rows = cursor.fetchall()
        result = []
        for row in rows:
            name, active = (row['name'], row['active']) if isinstance(row, dict) else (row[0], row[1])
            result.append((name, bool(active) if active is not None else True))
        return result
    finally:
        connection.close()


def telegram_channels(env_value: str | None, load=None) -> list[str]:
    """The active channels from the database, or the environment variable while the table is empty.

    A database error falls back to the environment too: a worker that cannot read the table
    should keep doing what it did before the table existed.
    """
    try:
        rows = (load or _database_rows)()
    except Exception as exc:  # noqa: BLE001 - fall back rather than stop downloading
        logging.warning('Could not read the Telegram channels from the database: %s', exc)
        return env_channels(env_value)
    if not rows:
        return env_channels(env_value)
    return [name for name, active in rows if active]
