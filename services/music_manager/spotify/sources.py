"""The tracks of the list to export, in order, as library tracks.

Three sources: an LMS playlist (`lms`, read from `lms.db`), a dynamic playlist (`dynamic`, the
same query its page runs), and a song list of the web player such as a festival lineup (`list`:
the frontend runs the list's query and posts the LMS track ids). LMS ids and paths become library
tracks through `library_media_files.file_path`.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from typing import Any

from services.music_manager.library_paths import local_path

#: The most tracks one export takes; Spotify allows 10,000 per playlist.
MAX_TRACKS = 10_000
#: LMS `tracklist.type` of a user playlist, and `visibility` of a public one.
LMS_PLAYLIST_TYPE = 0
LMS_PUBLIC = 1
#: Keys of a list definition that only page through it.
PAGING_KEYS = frozenset({'offset', 'count'})


class SourceNotFound(LookupError):
    """The playlist does not exist."""


class SourceForbidden(PermissionError):
    """The playlist exists but is another user's private one."""


def canonical_definition(definition: dict[str, Any]) -> str:
    """A list's query as JSON with sorted keys, without paging and empty values."""
    cleaned = {str(k): v for k, v in definition.items() if k not in PAGING_KEYS and v is not None and v != ''}
    return json.dumps(cleaned, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def definition_ref(definition: dict[str, Any]) -> str:
    """The export row's `source_ref` of a list: SHA-256 of its canonical definition."""
    return hashlib.sha256(canonical_definition(definition).encode('utf-8')).hexdigest()


def _connect_lms(lms_db: str) -> sqlite3.Connection:
    connection = sqlite3.connect(f'file:{lms_db}?mode=ro', uri=True, timeout=5)
    connection.row_factory = sqlite3.Row
    return connection


def lms_playlist_paths(lms_db: str, playlist_id: int, server_user_id: str | None) -> tuple[str, list[str]]:
    """`(name, paths)` of an LMS playlist, entries in LMS order.

    Readable when it is the user's own (`users.server_user_id`) or public.
    """
    connection = _connect_lms(lms_db)
    try:
        row = connection.execute(
            'SELECT id, name, user_id, visibility FROM tracklist WHERE id = ? AND type = ?',
            (playlist_id, LMS_PLAYLIST_TYPE),
        ).fetchone()
        if row is None:
            raise SourceNotFound(playlist_id)
        own = server_user_id is not None and str(row['user_id']) == str(server_user_id)
        if not own and row['visibility'] != LMS_PUBLIC:
            raise SourceForbidden(playlist_id)
        paths = [
            r['absolute_file_path']
            for r in connection.execute(
                'SELECT t.absolute_file_path FROM tracklist_entry e JOIN track t ON t.id = e.track_id '
                'WHERE e.tracklist_id = ? ORDER BY e.id LIMIT ?',
                (playlist_id, MAX_TRACKS),
            )
        ]
        return row['name'], paths
    finally:
        connection.close()


def lms_track_paths(lms_db: str, track_ids: list[str]) -> list[str | None]:
    """The file path of each LMS track id, in the given order; None for an unknown id."""
    connection = _connect_lms(lms_db)
    try:
        found: dict[str, str] = {}
        unique = list(dict.fromkeys(str(i) for i in track_ids))
        for start in range(0, len(unique), 500):
            chunk = unique[start : start + 500]
            placeholders = ', '.join(['?'] * len(chunk))
            for r in connection.execute(
                f'SELECT id, absolute_file_path FROM track WHERE id IN ({placeholders})', tuple(chunk)
            ):
                found[str(r['id'])] = r['absolute_file_path']
        return [found.get(str(i)) for i in track_ids]
    finally:
        connection.close()


def library_root_source(path: str, eps_root: str | None) -> str:
    """Where a file came from, by its folder: `label`, `soundcloud`, `youtube` or `other`."""
    lowered = path.lower()
    if '/soundcloud/' in lowered:
        return 'soundcloud'
    if '/youtube/' in lowered:
        return 'youtube'
    if eps_root and path.startswith(eps_root.rstrip('/') + '/'):
        return 'label'
    return 'other'


_TRACK_COLUMNS = 't.id, t.track_uid, t.title, t.duration_secs, t.form, pa.name AS primary_artist'


def tracks_by_paths(cursor: Any, paths: list[str | None], eps_root: str | None) -> list[dict[str, Any]]:
    """One entry per path, in order: the library track, or `{'missing': True}` for a file the
    library does not hold."""
    local = [local_path(p) if p else None for p in paths]
    by_path: dict[str, dict[str, Any]] = {}
    unique = list(dict.fromkeys(p for p in local if p))
    for start in range(0, len(unique), 500):
        chunk = unique[start : start + 500]
        placeholders = ', '.join(['%s'] * len(chunk))
        cursor.execute(
            f'SELECT m.file_path, {_TRACK_COLUMNS} FROM library_media_files m '
            'JOIN library_tracks t ON t.id = m.track_id '
            'LEFT JOIN library_artists pa ON pa.id = t.primary_artist_id '
            f'WHERE m.file_path IN ({placeholders})',
            tuple(chunk),
        )
        for row in cursor.fetchall():
            by_path[row['file_path']] = dict(row)
    _attach_artists(cursor, list(by_path.values()))
    entries = []
    for original, path in zip(paths, local, strict=True):
        row = by_path.get(path) if path else None
        if row is None:
            entries.append({'missing': True, 'path': original})
        else:
            entries.append(_entry(row, row['file_path'], eps_root))
    return entries


def tracks_by_ids(cursor: Any, track_ids: list[int], eps_root: str | None) -> list[dict[str, Any]]:
    """Library tracks by `library_tracks.id`, in order, each with one of its files."""
    by_id: dict[int, dict[str, Any]] = {}
    unique = list(dict.fromkeys(track_ids))
    for start in range(0, len(unique), 500):
        chunk = unique[start : start + 500]
        placeholders = ', '.join(['%s'] * len(chunk))
        cursor.execute(
            f'SELECT {_TRACK_COLUMNS}, (SELECT MIN(m.file_path) FROM library_media_files m '
            'WHERE m.track_id = t.id) AS file_path FROM library_tracks t '
            'LEFT JOIN library_artists pa ON pa.id = t.primary_artist_id '
            f'WHERE t.id IN ({placeholders})',
            tuple(chunk),
        )
        for row in cursor.fetchall():
            by_id[row['id']] = dict(row)
    _attach_artists(cursor, list(by_id.values()))
    return [
        _entry(by_id[i], by_id[i].get('file_path'), eps_root) if i in by_id else {'missing': True, 'path': None}
        for i in track_ids
    ]


def _attach_artists(cursor: Any, rows: list[dict[str, Any]]) -> None:
    """Set `artists` on each row: primary and featured credits in order, else the primary artist."""
    ids = list({row['id'] for row in rows})
    credits: dict[int, list[str]] = {}
    for start in range(0, len(ids), 500):
        chunk = ids[start : start + 500]
        placeholders = ', '.join(['%s'] * len(chunk))
        cursor.execute(
            'SELECT ta.track_id, a.name FROM library_track_artists ta JOIN library_artists a ON a.id = ta.artist_id '
            f"WHERE ta.track_id IN ({placeholders}) AND ta.role IN ('primary', 'featuring') "
            "ORDER BY ta.track_id, ta.role = 'featuring', ta.position",
            tuple(chunk),
        )
        for row in cursor.fetchall():
            credits.setdefault(row['track_id'], []).append(row['name'])
    for row in rows:
        names = credits.get(row['id']) or ([row['primary_artist']] if row.get('primary_artist') else [])
        row['artists'] = list(dict.fromkeys(names))


def _entry(row: dict[str, Any], path: str | None, eps_root: str | None) -> dict[str, Any]:
    return {
        'track_id': row['id'],
        'track_uid': row['track_uid'],
        'title': row.get('title') or '',
        'artists': row.get('artists') or [],
        'duration_secs': row.get('duration_secs'),
        'form': row.get('form') or 'track',
        'path': path,
        'source': library_root_source(path or '', eps_root),
    }
