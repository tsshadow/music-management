"""The accounts each download source follows: read what a curator pasted, and store it.

One account is one row in Beheer > Bronnen. For YouTube that row can stand for two table rows,
the audio and the video form of the same channel (`downloads_youtube_accounts` is keyed on
name and download_type); `modes` says which forms exist. SoundCloud and Telegram have one form.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

from services.music_manager.database import get_db_connection, transaction

# The minimum duration a new YouTube form gets. Video rows are event channels, where the floor
# keeps trailers and teasers out. Same values as POST /api/youtube.
YOUTUBE_DEFAULT_MIN_DURATION = {'audio': 60, 'video': 1200}
YOUTUBE_MODES = ('audio', 'video')

# A YouTube channel id: UC followed by 22 characters.
_YOUTUBE_CHANNEL_ID = re.compile(r'^UC[0-9A-Za-z_-]{22}$')
# The tabs a pasted channel URL may end in; the downloader adds /videos itself.
_YOUTUBE_TABS = {'videos', 'featured', 'streams', 'shorts', 'playlists', 'about', 'live', 'community', 'releases'}
_YOUTUBE_PREFIXES = {'channel', 'c', 'user'}
_SOUNDCLOUD_NAME = re.compile(r'^[a-z0-9_-]+$', re.IGNORECASE)
_TELEGRAM_NAME = re.compile(r'^[A-Za-z][A-Za-z0-9_]{3,63}$')
# Pages of soundcloud.com that are not an account.
_SOUNDCLOUD_RESERVED = {'discover', 'search', 'stream', 'you', 'upload', 'charts', 'pages', 'tags', 'stations'}


class AccountNotFound(Exception):
    """The account is not followed by that source."""


def _url_parts(text: str, hosts: tuple[str, ...]) -> list[str] | None:
    """The path segments of `text` when it is a URL on one of `hosts`, else None."""
    candidate = text if '://' in text else f'https://{text}'
    parsed = urlparse(candidate)
    host = (parsed.hostname or '').lower()
    if host.startswith('www.') or host.startswith('m.'):
        host = host.split('.', 1)[1]
    if host not in hosts:
        return None
    return [part for part in parsed.path.split('/') if part]


def parse_youtube(text: str) -> str | None:
    """The stored name of a YouTube channel: `@handle`, `channel/UC…`, `c/name` or `user/name`."""
    text = text.strip()
    if text.startswith('@') and '/' not in text and len(text) > 1:
        return text
    if _YOUTUBE_CHANNEL_ID.match(text):
        return f'channel/{text}'
    parts = _url_parts(text, ('youtube.com',))
    if parts is None:
        if re.fullmatch(r'(channel|c|user)/[^/\s]+', text):
            return text
        return None
    if parts and parts[-1].lower() in _YOUTUBE_TABS:
        parts = parts[:-1]
    if len(parts) == 1 and parts[0].startswith('@') and len(parts[0]) > 1:
        return parts[0]
    if len(parts) == 2 and parts[0].lower() in _YOUTUBE_PREFIXES:
        return f'{parts[0].lower()}/{parts[1]}'
    return None


def parse_soundcloud(text: str) -> str | None:
    """The slug of a SoundCloud account, from its profile URL (any sub-page) or the bare slug."""
    text = text.strip()
    parts = _url_parts(text, ('soundcloud.com',)) if ('.' in text or '/' in text) else [text]
    if not parts:
        return None
    slug = parts[0]
    if slug.lower() in _SOUNDCLOUD_RESERVED or not _SOUNDCLOUD_NAME.match(slug):
        return None
    return slug.lower()


def parse_telegram(text: str) -> str | None:
    """The public name of a Telegram channel, from `t.me/<name>`, `@name` or the bare name."""
    text = text.strip()
    if text.startswith('@'):
        text = text[1:]
    parts = _url_parts(text, ('t.me', 'telegram.me')) if ('.' in text or '/' in text) else [text]
    if not parts:
        return None
    name = parts[1] if parts[0] == 's' and len(parts) > 1 else parts[0]
    return name if _TELEGRAM_NAME.match(name) else None


PARSERS = {'youtube': parse_youtube, 'soundcloud': parse_soundcloud, 'telegram': parse_telegram}

# Fixed statements per source: the table name is never built from a request.
_INSERT_ACCOUNT = {
    'soundcloud': 'INSERT IGNORE INTO downloads_soundcloud_accounts (name, active) VALUES (%s, 1)',
    'telegram': 'INSERT IGNORE INTO downloads_telegram_accounts (name, active) VALUES (%s, 1)',
}
_SET_ACTIVE = {
    'youtube': 'UPDATE downloads_youtube_accounts SET active = %s WHERE name = %s',
    'soundcloud': 'UPDATE downloads_soundcloud_accounts SET active = %s WHERE name = %s',
    'telegram': 'UPDATE downloads_telegram_accounts SET active = %s WHERE name = %s',
}
_DELETE_ACCOUNT = {
    'youtube': 'DELETE FROM downloads_youtube_accounts WHERE name = %s',
    'soundcloud': 'DELETE FROM downloads_soundcloud_accounts WHERE name = %s',
    'telegram': 'DELETE FROM downloads_telegram_accounts WHERE name = %s',
}


def parse_input(source: str, text: str) -> tuple[list[str], list[str]]:
    """Split pasted text into account names and the lines that are not one.

    Lines, commas and spaces separate entries. A name that appears twice is kept once.
    """
    parser = PARSERS[source]
    names: list[str] = []
    invalid: list[str] = []
    for entry in re.split(r'[\s,]+', text or ''):
        if not entry:
            continue
        name = parser(entry)
        if name is None:
            invalid.append(entry)
        elif name not in names:
            names.append(name)
    return names, invalid


@dataclass
class Account:
    """One followed account, as Beheer > Bronnen shows it."""

    name: str
    active: bool = True
    # YouTube only: the forms the channel is followed in, with their minimum duration.
    modes: dict[str, int] = field(default_factory=dict)
    soundcloud_id: int | None = None
    added_at: Any = None

    def as_dict(self) -> dict[str, Any]:
        """The fields of the account that the API returns as they are."""
        return {
            'name': self.name,
            'active': self.active,
            'modes': sorted(self.modes),
            'min_duration': dict(self.modes) or None,
            'soundcloud_id': self.soundcloud_id,
        }


def _connection():
    connection = get_db_connection()
    if connection is None:
        raise RuntimeError('no database connection')
    return connection


def _active(value) -> bool:
    return True if value is None else bool(value)


class AccountStore:
    """Reads and writes the account tables of every source. Module level in the router, so tests swap it."""

    def accounts(self, source: str) -> list[Account]:
        """Every account of `source`, active and paused, by name."""
        connection = _connection()
        try:
            with connection.cursor() as cursor:
                if source == 'youtube':
                    cursor.execute(
                        'SELECT name, download_type, active, min_duration FROM downloads_youtube_accounts ORDER BY name'
                    )
                    accounts: dict[str, Account] = {}
                    for row in cursor.fetchall():
                        account = accounts.setdefault(row['name'], Account(row['name'], active=False))
                        mode = row['download_type'] or 'audio'
                        account.modes[mode] = int(row['min_duration'] or YOUTUBE_DEFAULT_MIN_DURATION[mode])
                        # A channel counts as active when one of its forms is.
                        account.active = account.active or _active(row['active'])
                    return list(accounts.values())
                if source == 'soundcloud':
                    cursor.execute(
                        'SELECT name, soundcloud_id, active FROM downloads_soundcloud_accounts ORDER BY name'
                    )
                    return [
                        Account(
                            row['name'],
                            active=_active(row['active']),
                            soundcloud_id=int(row['soundcloud_id']) if row['soundcloud_id'] is not None else None,
                        )
                        for row in cursor.fetchall()
                    ]
                cursor.execute('SELECT name, active, added_at FROM downloads_telegram_accounts ORDER BY name')
                return [
                    Account(row['name'], active=_active(row['active']), added_at=row['added_at'])
                    for row in cursor.fetchall()
                ]
        finally:
            connection.close()

    def add(self, source: str, names: list[str], modes: tuple[str, ...] = ('audio',)) -> tuple[list[str], list[str]]:
        """Follow `names`; return (added, already followed). An existing YouTube channel gains the missing modes."""
        existing = {account.name: account for account in self.accounts(source)}
        added: list[str] = []
        known: list[str] = []
        connection = _connection()
        try:
            with transaction(connection), connection.cursor() as cursor:
                for name in names:
                    current = existing.get(name)
                    if source == 'youtube':
                        missing = [mode for mode in modes if not current or mode not in current.modes]
                        if not missing:
                            known.append(name)
                            continue
                        for mode in missing:
                            cursor.execute(
                                'INSERT INTO downloads_youtube_accounts (name, download_type, min_duration, active) '
                                'VALUES (%s, %s, %s, 1) ON DUPLICATE KEY UPDATE name = name',
                                (name, mode, YOUTUBE_DEFAULT_MIN_DURATION[mode]),
                            )
                        added.append(name)
                        continue
                    if current:
                        known.append(name)
                        continue
                    cursor.execute(_INSERT_ACCOUNT[source], (name,))
                    added.append(name)
        finally:
            connection.close()
        return added, known

    def update(
        self,
        source: str,
        name: str,
        active: bool | None = None,
        modes: list[str] | None = None,
        min_duration: dict[str, int] | None = None,
    ) -> Account:
        """Pause or resume an account, and for YouTube change its forms and minimum durations."""
        current = {account.name: account for account in self.accounts(source)}.get(name)
        if current is None:
            raise AccountNotFound(name)
        connection = _connection()
        try:
            with transaction(connection), connection.cursor() as cursor:
                if source == 'youtube':
                    wanted = set(modes) if modes is not None else set(current.modes)
                    for mode in sorted(wanted - set(current.modes)):
                        cursor.execute(
                            'INSERT INTO downloads_youtube_accounts (name, download_type, min_duration, active) '
                            'VALUES (%s, %s, %s, %s)',
                            (name, mode, YOUTUBE_DEFAULT_MIN_DURATION[mode], 1 if current.active else 0),
                        )
                    for mode in sorted(set(current.modes) - wanted):
                        cursor.execute(
                            'DELETE FROM downloads_youtube_accounts WHERE name = %s AND download_type = %s',
                            (name, mode),
                        )
                    for mode, seconds in (min_duration or {}).items():
                        if mode in wanted:
                            cursor.execute(
                                'UPDATE downloads_youtube_accounts SET min_duration = %s '
                                'WHERE name = %s AND download_type = %s',
                                (int(seconds), name, mode),
                            )
                if active is not None:
                    cursor.execute(_SET_ACTIVE[source], (1 if active else 0, name))
        finally:
            connection.close()
        return {account.name: account for account in self.accounts(source)}[name]

    def delete(self, source: str, name: str) -> bool:
        """Stop following an account, in every form. False when it was not followed."""
        statement = _DELETE_ACCOUNT[source]
        connection = _connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(statement, (name,))
                return bool(cursor.rowcount)
        finally:
            connection.close()
