"""The songs a guest may pick, and what the host device needs to play one.

A guest searches `library_tracks` with `form = 'track'` only (docs/designs/jam/functional.md:
songs only). The server resolves the LMS track id from the file path in `lms.db`, as
`services/music_manager/spotify/sources.py` does, and asks LMS for the Subsonic fields with the
system key. The cover also comes from LMS through music-manager: a guest never talks to LMS.
"""

from __future__ import annotations

import logging
import sqlite3
import threading
import time
from collections.abc import Callable
from typing import Any

import requests

from services.common.Helpers.LmsEndpoint import LmsNotConfigured, lms_base_url, redact_url, resolve_lms_api_key
from services.music_manager.library_paths import server_candidate_paths

logger = logging.getLogger('music-manager.jams')

SEARCH_LIMIT = 25
MIN_QUERY = 2
MAX_QUERY = 200
MAX_WORDS = 6
MAX_WORD_LENGTH = 64
MAX_OFFSET = 175
FACET_LIMIT = 300
FACET_TTL_SECONDS = 600
COVER_SIZE = 300
LMS_TIMEOUT = 5
CLIENT_NAME = 'muma-jam'
API_VERSION = '1.16.1'

_TRACK_SELECT = (
    'SELECT t.id, t.track_uid, t.title, COALESCE(NULLIF(t.display_artist, \'\'), a.name) AS artist, '
    't.duration_secs, t.form FROM library_tracks t LEFT JOIN library_artists a ON a.id = t.primary_artist_id '
)


def _escape(text: str) -> str:
    return text.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')


def _like(text: str) -> str:
    return f'%{_escape(text)}%'


def _like_prefix(text: str) -> str:
    return f'{_escape(text)}%'


def search_words(query: str) -> list[str]:
    """The words of a guest search: split on white space, at most MAX_WORDS of MAX_WORD_LENGTH."""
    return [word[:MAX_WORD_LENGTH] for word in query.split()][:MAX_WORDS]


def _filters(genre_id: int | None, label_id: int | None) -> tuple[str, list[Any]]:
    clauses = ''
    params: list[Any] = []
    if genre_id is not None:
        clauses += (
            'AND EXISTS (SELECT 1 FROM library_track_genres tg JOIN rules_genres g ON g.id = tg.genre_id '
            'WHERE tg.track_id = t.id AND (g.id = %s OR g.canonical_id = %s)) '
        )
        params += [genre_id, genre_id]
    if label_id is not None:
        clauses += 'AND EXISTS (SELECT 1 FROM library_track_labels tl WHERE tl.track_id = t.id AND tl.label_id = %s) '
        params.append(label_id)
    return clauses, params


def search(
    cursor: Any,
    query: str,
    genre_id: int | None = None,
    label_id: int | None = None,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """At most SEARCH_LIMIT songs from `offset`; songs only (docs/designs/jam-guest-browser/).

    Every word of `query` must be in the title or the artist. Without words the newest songs come
    first; with words, a title or artist that starts with the whole text, then one that contains it.
    """
    words = search_words(query)
    sql = _TRACK_SELECT + "WHERE t.form = 'track' AND t.track_uid IS NOT NULL "
    params: list[Any] = []
    for word in words:
        pattern = _like(word)
        sql += 'AND (t.title LIKE %s OR t.display_artist LIKE %s OR a.name LIKE %s) '
        params += [pattern, pattern, pattern]
    clauses, filter_params = _filters(genre_id, label_id)
    sql += clauses
    params += filter_params
    if words:
        whole = ' '.join(words)
        prefix = _like_prefix(whole)
        contains = _like(whole)
        sql += (
            'ORDER BY CASE WHEN t.title LIKE %s OR t.display_artist LIKE %s OR a.name LIKE %s THEN 0 '
            'WHEN t.title LIKE %s OR t.display_artist LIKE %s OR a.name LIKE %s THEN 1 ELSE 2 END, '
            't.title, t.id '
        )
        params += [prefix, prefix, prefix, contains, contains, contains]
    else:
        sql += 'ORDER BY t.created_at DESC, t.id DESC '
    sql += 'LIMIT %s OFFSET %s'
    params += [SEARCH_LIMIT, max(0, min(offset, MAX_OFFSET))]
    cursor.execute(sql, tuple(params))
    return [dict(row) for row in cursor.fetchall()]


def next_offset(offset: int, found: int) -> int | None:
    """The offset of the next page, or None when this page was not full or the next one is past MAX_OFFSET."""
    following = offset + SEARCH_LIMIT
    return following if found >= SEARCH_LIMIT and following <= MAX_OFFSET else None


Facets = dict[str, list[dict[str, Any]]]


class _FacetCache:
    """The last facets read and when (monotonic seconds); one per process."""

    def __init__(self) -> None:
        self.at: float | None = None
        self.value: Facets = {}


_facet_cache = _FacetCache()
_facet_lock = threading.Lock()


def _read_facets(cursor: Any) -> Facets:
    cursor.execute(
        'SELECT c.id, c.name, COUNT(DISTINCT t.id) AS count FROM library_track_genres tg '
        'JOIN rules_genres g ON g.id = tg.genre_id '
        'JOIN rules_genres c ON c.id = COALESCE(g.canonical_id, g.id) '
        "JOIN library_tracks t ON t.id = tg.track_id AND t.form = 'track' AND t.track_uid IS NOT NULL "
        "WHERE c.state <> 'black' AND g.state <> 'black' "
        'GROUP BY c.id, c.name ORDER BY count DESC, c.name LIMIT %s',
        (FACET_LIMIT,),
    )
    genres = [{'id': int(r['id']), 'name': r['name'], 'count': int(r['count'])} for r in cursor.fetchall()]
    cursor.execute(
        'SELECT l.id, l.name, COUNT(*) AS count FROM library_track_labels tl '
        'JOIN library_labels l ON l.id = tl.label_id '
        "JOIN library_tracks t ON t.id = tl.track_id AND t.form = 'track' AND t.track_uid IS NOT NULL "
        'GROUP BY l.id, l.name ORDER BY count DESC, l.name LIMIT %s',
        (FACET_LIMIT,),
    )
    labels = [{'id': int(r['id']), 'name': r['name'], 'count': int(r['count'])} for r in cursor.fetchall()]
    return {'genres': genres, 'labels': labels}


def facets(cursor: Any, clock: Callable[[], float] = time.monotonic) -> Facets:
    """The genres and labels that have songs, with counts, read at most once per FACET_TTL_SECONDS."""
    with _facet_lock:
        now = clock()
        if _facet_cache.at is not None and now - _facet_cache.at < FACET_TTL_SECONDS:
            return _facet_cache.value
        value = _read_facets(cursor)
        _facet_cache.at, _facet_cache.value = now, value
        return value


def clear_facet_cache() -> None:
    """Forget the cached facets (tests)."""
    with _facet_lock:
        _facet_cache.at, _facet_cache.value = None, {}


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


def subsonic_track_id(lms_row_id: Any) -> str:
    """The Subsonic id of an LMS track row: LMS answers `tr-<id>`, never the bare row id."""
    return f'tr-{lms_row_id}'


def lms_track_ids(file_path: str | None, targets: Callable[[], list[tuple[str, str]]] = _default_targets) -> list[str]:
    """The Subsonic ids of the file, one per `lms.db` that has it, in the order of `targets`."""
    if not file_path:
        return []
    candidates = server_candidate_paths(file_path)
    found: list[str] = []
    for path, _source in targets():
        try:
            connection = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=5)
        except sqlite3.Error:
            continue
        try:
            for candidate in candidates:
                row = connection.execute('SELECT id FROM track WHERE absolute_file_path = ?', (candidate,)).fetchone()
                if row:
                    subsonic_id = subsonic_track_id(row[0])
                    if subsonic_id not in found:
                        found.append(subsonic_id)
                    break
        except sqlite3.Error as exc:
            logger.warning('jam: reading %s failed: %s', path, exc)
        finally:
            connection.close()
    return found


def _confirmed_song(file_path: str | None) -> tuple[str, dict[str, Any]] | None:
    """The first Subsonic id of the file that the LMS this process talks to knows, with its song.

    With more than one `lms.db` the directory order decides which comes first, and an id of another
    server makes the host device fail on `stream`. When LMS confirms none (unreachable, or not
    configured), the first id is used with no song, as before.
    """
    ids = lms_track_ids(file_path)
    if not ids:
        return None
    for subsonic_id in ids:
        song = lms_song(subsonic_id)
        if song:
            return subsonic_id, song
    return ids[0], {}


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
    confirmed = _confirmed_song(found.get('file_path'))
    if not confirmed:
        return None
    lms_id, subsonic = confirmed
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
    confirmed = _confirmed_song(found.get('file_path')) if found else None
    if not confirmed:
        return None
    cover = confirmed[1].get('coverArt')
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
