"""The songs a guest may pick, and what the host device needs to play one.

A guest searches `library_tracks` with `form = 'track'` only (docs/designs/jam/functional.md:
songs only). The server resolves the LMS track id from the file path in `lms.db`, as
`services/music_manager/spotify/sources.py` does, and asks LMS for the Subsonic fields with the
system key. The cover also comes from LMS through music-manager: a guest never talks to LMS.
"""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Callable
from typing import Any

import requests

from services.common.Helpers.LmsEndpoint import LmsNotConfigured, lms_base_url, redact_url, resolve_lms_api_key
from services.music_manager.library_paths import server_candidate_paths

logger = logging.getLogger('music-manager.jams')

SEARCH_LIMIT = 25
MIN_QUERY = 2
COVER_SIZE = 300
LMS_TIMEOUT = 5
CLIENT_NAME = 'muma-jam'
API_VERSION = '1.16.1'

_TRACK_SELECT = (
    'SELECT t.id, t.track_uid, t.title, COALESCE(NULLIF(t.display_artist, \'\'), a.name) AS artist, '
    't.duration_secs, t.form FROM library_tracks t LEFT JOIN library_artists a ON a.id = t.primary_artist_id '
)


def _like(text: str) -> str:
    escaped = text.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
    return f'%{escaped}%'


def search(cursor: Any, query: str) -> list[dict[str, Any]]:
    """At most SEARCH_LIMIT songs whose title or artist contains `query`; songs only."""
    pattern = _like(query.strip())
    cursor.execute(
        _TRACK_SELECT + "WHERE t.form = 'track' AND t.track_uid IS NOT NULL "
        'AND (t.title LIKE %s OR t.display_artist LIKE %s OR a.name LIKE %s) '
        'ORDER BY t.title, t.id LIMIT %s',
        (pattern, pattern, pattern, SEARCH_LIMIT),
    )
    return [dict(row) for row in cursor.fetchall()]


def track(cursor: Any, track_uid: str) -> dict[str, Any] | None:
    """The song with this track_uid and the path of one of its files, or None.

    A row with another form than `track` counts as not there: a guest adds songs only.
    """
    cursor.execute(_TRACK_SELECT + "WHERE t.track_uid = %s AND t.form = 'track'", (track_uid,))
    row = cursor.fetchone()
    if not row:
        return None
    found = dict(row)
    cursor.execute('SELECT file_path FROM library_media_files WHERE track_id = %s ORDER BY id LIMIT 1', (found['id'],))
    media = cursor.fetchone()
    found['file_path'] = media['file_path'] if media else None
    return found


def _default_targets() -> list[tuple[str, str]]:
    from services.music_manager.routers.users import lms_db_targets  # pylint: disable=import-outside-toplevel

    return lms_db_targets()


def lms_track_id(file_path: str | None, targets: Callable[[], list[tuple[str, str]]] = _default_targets) -> str | None:
    """The LMS track id of the file, from the first `lms.db` that has it, else None."""
    if not file_path:
        return None
    candidates = server_candidate_paths(file_path)
    for path, _source in targets():
        try:
            connection = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=5)
        except sqlite3.Error:
            continue
        try:
            for candidate in candidates:
                row = connection.execute('SELECT id FROM track WHERE absolute_file_path = ?', (candidate,)).fetchone()
                if row:
                    return str(row[0])
        except sqlite3.Error as exc:
            logger.warning('jam: reading %s failed: %s', path, exc)
        finally:
            connection.close()
    return None


def _params(**extra: Any) -> dict[str, Any]:
    return {'apiKey': resolve_lms_api_key(), 'v': API_VERSION, 'c': CLIENT_NAME, **extra}


def lms_song(lms_id: str) -> dict[str, Any] | None:
    """LMS's Subsonic `song` for this id (title, artist, album, duration, coverArt), or None."""
    try:
        response = requests.get(
            f'{lms_base_url()}/rest/getSong.view', params=_params(id=lms_id, f='json'), timeout=LMS_TIMEOUT
        )
        body = response.json().get('subsonic-response', {})
    except LmsNotConfigured:
        return None
    except (requests.RequestException, ValueError) as exc:
        logger.warning('jam: getSong failed: %s', redact_url(str(exc)))
        return None
    found = body.get('song') if body.get('status') == 'ok' else None
    return found if isinstance(found, dict) else None


def playable_song(cursor: Any, track_uid: str) -> dict[str, Any] | None:
    """What the host device needs to play this library song, or None when LMS lacks it."""
    found = track(cursor, track_uid)
    if not found:
        return None
    lms_id = lms_track_id(found.get('file_path'))
    if not lms_id:
        return None
    subsonic = lms_song(lms_id) or {}
    return {
        'lms_track_id': lms_id,
        'track_uid': found['track_uid'],
        'title': subsonic.get('title') or found.get('title') or '',
        'artist': subsonic.get('artist') or found.get('artist') or '',
        'album': subsonic.get('album') or '',
        'duration': subsonic.get('duration') or found.get('duration_secs'),
        'cover_art': subsonic.get('coverArt'),
    }


def cover_art_of_track(cursor: Any, track_uid: str) -> str | None:
    """The Subsonic coverArt id of a library song, through its LMS track."""
    found = track(cursor, track_uid)
    lms_id = lms_track_id(found.get('file_path')) if found else None
    if not lms_id:
        return None
    song = lms_song(lms_id)
    cover = song.get('coverArt') if song else None
    return str(cover) if cover else None


def fetch_cover(cover_art: str) -> tuple[bytes, str] | None:
    """`(image bytes, content type)` from LMS getCoverArt, or None."""
    try:
        response = requests.get(
            f'{lms_base_url()}/rest/getCoverArt.view',
            params=_params(id=cover_art, size=COVER_SIZE),
            timeout=LMS_TIMEOUT,
        )
    except LmsNotConfigured:
        return None
    except requests.RequestException as exc:
        logger.warning('jam: getCoverArt failed: %s', redact_url(str(exc)))
        return None
    content_type = response.headers.get('content-type', '')
    if response.status_code != 200 or not content_type.startswith('image/'):
        return None
    return response.content, content_type
