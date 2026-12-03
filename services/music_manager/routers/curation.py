"""Edit pages for one artist, one label or one genre.

The distinction this router exists to hold up: **curation** decides whether a genre
exists at all (that is `/api/rules/genres` in management.py, and the Genre Curation
tab), while **editing** changes what else is true about something already accepted.
A rejected genre therefore has no hierarchy to edit — it is not part of the library —
and `PUT /genres/{name}/parents` says so with a 403 rather than quietly storing a rule
that will never fire.

Everything here is keyed by name rather than id. That is not a compromise: the rule
tables themselves are keyed by name (`rules_artist_genres.artist_name`,
`rules_subgenre_hierarchy.subgenre`), the artist id in the web player's URL comes from
LMS and has nothing to do with `library_artists.id`, and `name` is UNIQUE on both
`library_artists` and `library_labels`.
"""

import logging
import uuid
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel

from services.common.config_store import ConfigStore as Settings
from services.common.Helpers.RescanInvalidator import invalidate_quietly
from services.music_manager import catalog_series
from services.music_manager import curation_rules as rules
from services.music_manager.database import get_db_connection, require_connection, transaction
from services.music_manager.feeds.hierarchy import MAX_DEPTH, find_cycles
from services.music_manager.job_store import job_store
from services.music_manager.rbac import require_permission
from services.music_manager.routers.tagger import tagger_manager

router = APIRouter(tags=['curation'])
logger = logging.getLogger('music-manager.curation')

READ = Depends(require_permission('music.read'))
WRITE = Depends(require_permission('rules.manage'))

#: Fallback for the retag ceiling, used when the setting cannot be read.
#:
#: The ceiling exists because a rule on a prolific artist can match thousands of
#: files: the job holds the tagger lock for the whole batch, so the ordinary tagging
#: round waits on it, and there is no way to watch it fail halfway. Past the ceiling
#: the page asks for a full tagger run instead. It is configurable (Management ->
#: Configuratie, `max_retag_files`) because the right number depends on the library
#: and on how long you are willing to stall tagging.
MAX_RETAG_FILES_DEFAULT = 2000


def _max_retag_files() -> int:
    """The configured ceiling, or the default when the value is unusable.

    Read per request rather than cached, so changing it in the config page takes
    effect on the next retag instead of on the next restart. A malformed value falls
    back rather than raising: a typo in a setting must not turn every retag into a
    500.
    """
    value = Settings().get('max_retag_files', MAX_RETAG_FILES_DEFAULT)
    # Deliberately narrow about what counts as a number. `int()` accepts more than it
    # should -- a bool converts, and so does anything defining __int__ -- so the type
    # is checked before the conversion rather than after it.
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        return MAX_RETAG_FILES_DEFAULT
    try:
        ceiling = int(value)
    except (TypeError, ValueError):
        return MAX_RETAG_FILES_DEFAULT
    # Zero or negative would refuse every retag, which is not a setting anyone means.
    return ceiling if ceiling > 0 else MAX_RETAG_FILES_DEFAULT


class MbidRequest(BaseModel):
    """The body of a MusicBrainz id change; None or empty clears the id."""

    mbid: str | None = None


class ExternalIdRequest(BaseModel):
    """The body of an external id change: the source, the id there, an optional link and whether it is checked."""

    source: str
    external_id: str
    external_url: str | None = None
    verified: bool = True


class AliasRequest(BaseModel):
    """The body of POST /artists/{name}/aliases: one other spelling of the artist."""

    alias: str


class GenreRuleRequest(BaseModel):
    """The body of a genre rule: the id of the approved genre to file the tracks under."""

    genre_id: int


class ParentLabelRequest(BaseModel):
    """The body of PUT /labels/{name}/parent: the parent label id, or None to clear it."""

    parent_label_id: int | None = None


class CatidRequest(BaseModel):
    """The body of POST /labels/{name}/catids: one catalogue number prefix."""

    catid: str


class ParentGenresRequest(BaseModel):
    """The body of PUT /genres/{name}/parents: the full list of parent genre names."""

    parents: list[str] = []


class HardnessRequest(BaseModel):
    """The body of PUT /genres/{name}/hardness: 0-100, or None to clear it."""

    hardness: int | None = None


class RetagRequest(BaseModel):
    """The body of POST /retag: an artist or a label, by name, whose files to retag."""

    scope: Literal['artist', 'label']
    name: str


def _connect():
    """A pooled connection; no pool at all is a 503 (database.require_connection)."""
    return require_connection(get_db_connection())


# Delete-then-insert rather than ON DUPLICATE KEY UPDATE, because the two tables do
# not agree on what is unique. `artist_external_ids` is UNIQUE (artist_id, source,
# external_id) in production but PRIMARY KEY (artist_id, source) when built from
# db_init, so an upsert keyed on the pair would update in one table shape and add a
# second row in the other -- and the page would then show the same source twice.
#
# Written out per table rather than as one helper taking a table name. The names
# would be literals either way, but a function that interpolates an identifier into
# SQL is the shape that turns into an injection the first time someone passes it a
# variable, and semgrep is right to refuse it.


def _store_artist_external_id(
    cursor, artist_id: int, source: str, external_id: str, external_url, verified: bool
) -> None:
    """Replace the external id an artist carries for one source."""
    cursor.execute('DELETE FROM artist_external_ids WHERE artist_id = %s AND source = %s', (artist_id, source))
    cursor.execute(
        '''
        INSERT INTO artist_external_ids (artist_id, source, external_id, external_url, verified)
        VALUES (%s, %s, %s, %s, %s)
    ''',
        (artist_id, source, external_id, external_url, 1 if verified else 0),
    )


def _store_label_external_id(
    cursor, label_id: int, source: str, external_id: str, external_url, verified: bool
) -> None:
    """Replace the external id a label carries for one source."""
    cursor.execute('DELETE FROM label_external_ids WHERE label_id = %s AND source = %s', (label_id, source))
    cursor.execute(
        '''
        INSERT INTO label_external_ids (label_id, source, external_id, external_url, verified)
        VALUES (%s, %s, %s, %s, %s)
    ''',
        (label_id, source, external_id, external_url, 1 if verified else 0),
    )


# --------------------------------------------------------------------------- artists


@router.get('/artists/{name}')
def get_artist(name: str, _auth: dict = READ):
    """Everything the artist edit page shows, in one call.

    A name the library has never seen is not an error: `rules_artist_genres` is free
    text, so a rule may legitimately be written before the first matching file arrives.
    The page gets a row of nulls and says so.
    """
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            artist = rules.find_artist(cursor, name)
            artist_id = artist['id'] if artist else None
            external_ids: list = []
            aliases: list = []
            if artist_id:
                cursor.execute(
                    '''
                    SELECT source, external_id, external_url, verified
                    FROM artist_external_ids WHERE artist_id = %s ORDER BY source
                ''',
                    (artist_id,),
                )
                external_ids = list(cursor.fetchall())
                cursor.execute(
                    'SELECT alias FROM library_artist_aliases WHERE artist_id = %s ORDER BY alias', (artist_id,)
                )
                aliases = [row['alias'] for row in cursor.fetchall()]
            return {
                'name': artist['name'] if artist else name,
                'artist_id': artist_id,
                'mbid': artist.get('mbid') if artist else None,
                'sort_name': artist.get('sort_name') if artist else None,
                'in_library': artist is not None,
                'external_ids': external_ids,
                'aliases': aliases,
                'genre_rules': rules.artist_genre_rules(cursor, name),
                'track_count': rules.artist_track_count(cursor, name),
            }
    finally:
        conn.close()


def _require_artist(cursor, name: str) -> dict:
    artist = rules.find_artist(cursor, name)
    if not artist:
        raise HTTPException(status_code=404, detail='Unknown artist')
    return artist


@router.put('/artists/{name}/mbid')
def set_artist_mbid(name: str, request: MbidRequest, _auth: dict = WRITE):
    """Store an MBID on the artist, and mirror it into artist_external_ids.

    An MBID can live in two places, and two places can disagree. Writing both here
    means the pair is only ever set together.
    """
    mbid = rules.parse_mbid(request.mbid)
    conn = _connect()
    try:
        with transaction(conn), conn.cursor() as cursor:
            artist = _require_artist(cursor, name)
            cursor.execute('UPDATE library_artists SET mbid = %s WHERE id = %s', (mbid, artist['id']))
            if mbid:
                _store_artist_external_id(
                    cursor, artist['id'], rules.MUSICBRAINZ, mbid, f'https://musicbrainz.org/artist/{mbid}', True
                )
            else:
                cursor.execute(
                    'DELETE FROM artist_external_ids WHERE artist_id = %s AND source = %s',
                    (artist['id'], rules.MUSICBRAINZ),
                )
            return {'status': 'ok', 'mbid': mbid}
    finally:
        conn.close()


@router.put('/artists/{name}/external-ids')
def set_artist_external_id(name: str, request: ExternalIdRequest, _auth: dict = WRITE):
    """Store an id of the artist at an external source (Deezer, MusicBrainz, ...); 404 for an unknown artist."""
    source = request.source.strip().lower()
    external_id = request.external_id.strip()
    if not source or not external_id:
        raise HTTPException(status_code=400, detail='Both source and external_id are required')
    if source == rules.MUSICBRAINZ:
        rules.parse_mbid(external_id)
    conn = _connect()
    try:
        with transaction(conn), conn.cursor() as cursor:
            artist = _require_artist(cursor, name)
            _store_artist_external_id(cursor, artist['id'], source, external_id, request.external_url, request.verified)
            return {'status': 'ok'}
    finally:
        conn.close()


@router.delete('/artists/{name}/external-ids/{source}')
def delete_artist_external_id(name: str, source: str, _auth: dict = WRITE):
    """Remove the artist's id at one external source; 404 for an unknown artist."""
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            artist = _require_artist(cursor, name)
            cursor.execute(
                'DELETE FROM artist_external_ids WHERE artist_id = %s AND source = %s',
                (artist['id'], source.strip().lower()),
            )
            conn.commit()
            return {'status': 'ok'}
    finally:
        conn.close()


@router.post('/artists/{name}/aliases')
def add_artist_alias(name: str, request: AliasRequest, _auth: dict = WRITE):
    """Add another spelling of the artist; 400 for an empty alias or the name itself, 404 for an unknown artist."""
    alias = request.alias.strip()
    if not alias:
        raise HTTPException(status_code=400, detail='An alias cannot be empty')
    if alias.lower() == name.strip().lower():
        raise HTTPException(status_code=400, detail='An artist is not an alias of itself')
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            artist = _require_artist(cursor, name)
            cursor.execute(
                '''
                INSERT INTO library_artist_aliases (artist_id, alias) VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE alias = VALUES(alias)
            ''',
                (artist['id'], alias),
            )
            conn.commit()
            return {'status': 'ok'}
    finally:
        conn.close()


@router.delete('/artists/{name}/aliases/{alias}')
def delete_artist_alias(name: str, alias: str, _auth: dict = WRITE):
    """Remove one spelling of the artist; 404 for an unknown artist."""
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            artist = _require_artist(cursor, name)
            cursor.execute(
                'DELETE FROM library_artist_aliases WHERE artist_id = %s AND alias = %s', (artist['id'], alias)
            )
            conn.commit()
            return {'status': 'ok'}
    finally:
        conn.close()


@router.post('/artists/{name}/genres')
def add_artist_genre(name: str, request: GenreRuleRequest, _auth: dict = WRITE):
    """File every track by this artist under a genre, from the next tagger pass on.

    Three things have to happen for that to be true, and for a long time only the second
    did. The rule is written; the helper is refreshed so this process stops answering
    from the map it preloaded at startup; and the files the rule touches are marked for
    rescan, or the tagger has no reason to look at them again and the rule sits unapplied
    behind whatever else the walk happens to reach. The reply carries both counts: how
    many tracks the rule matches, and how many files were actually queued.
    """
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            rules.require_white_genre(cursor, request.genre_id)
            rules.add_artist_genre_rule(cursor, name, request.genre_id, rules.actor_name(_auth))
            affected = rules.artist_track_count(cursor, name)
            conn.commit()
    finally:
        conn.close()
    rules.refresh(rules.ARTIST_GENRE_HELPER)
    marked = invalidate_quietly(name, 'artist_genre_rule')
    return {'status': 'ok', 'affected_tracks': affected, 'marked_for_retag': marked}


@router.delete('/artists/{name}/genres/{genre_id}')
def delete_artist_genre(name: str, genre_id: int, _auth: dict = WRITE):
    """Remove one artist genre rule and mark the artist's files for a retag; the reply gives both counts."""
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            rules.remove_artist_genre_rule(cursor, name, genre_id)
            affected = rules.artist_track_count(cursor, name)
            conn.commit()
    finally:
        conn.close()
    rules.refresh(rules.ARTIST_GENRE_HELPER)
    marked = invalidate_quietly(name, 'artist_genre_rule')
    return {'status': 'ok', 'affected_tracks': affected, 'marked_for_retag': marked}


# ---------------------------------------------------------------------------- labels


#: One page of the label list at most. The list is a few thousand rows; the page pages.
LABEL_PAGE_MAX = 500


@router.get('/labels')
def list_labels(q: str | None = None, limit: int = 200, offset: int = 0, _auth: dict = READ):
    """Every label the library holds, most tracks first, with what the tagger knows about it.

    The Management overview of labels: how many tracks carry it, how many catalogue-id
    prefixes and genre rules point at it, and its parent. The row is the way into
    the edit page; nothing is edited here.
    """
    limit = max(1, min(int(limit), LABEL_PAGE_MAX))
    offset = max(0, int(offset))
    where = ''
    params: list = []
    if q:
        where = ' WHERE l.name LIKE %s'
        params.append(f'%{q}%')
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            cursor.execute(f'SELECT COUNT(*) AS total FROM library_labels l{where}', params)
            total = cursor.fetchone()['total']
            cursor.execute(
                f'''
                SELECT l.id, l.name, l.mbid, p.name AS parent_name,
                       COALESCE(tc.track_count, 0) AS track_count,
                       (SELECT COUNT(*) FROM rules_catid_label c WHERE c.label = l.name) AS catid_count,
                       (SELECT COUNT(*) FROM rules_label_genres g WHERE g.label_name = l.name) AS genre_count
                FROM library_labels l
                LEFT JOIN library_labels p ON p.id = l.parent_label_id
                LEFT JOIN (
                    SELECT label_id, COUNT(DISTINCT track_id) AS track_count
                    FROM library_track_labels GROUP BY label_id
                ) tc ON tc.label_id = l.id
                {where}
                ORDER BY track_count DESC, l.name
                LIMIT %s OFFSET %s
                ''',
                params + [limit, offset],
            )
            return {'total': total, 'rows': list(cursor.fetchall()), 'limit': limit, 'offset': offset}
    finally:
        conn.close()


@router.get('/labels/{name}')
def get_label(name: str, _auth: dict = READ):
    """Everything the label edit page shows; a label the library has not seen gets nulls, not a 404."""
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            label = rules.find_label(cursor, name)
            label_id = label['id'] if label else None
            external_ids: list = []
            parent_name = None
            if label_id:
                cursor.execute(
                    '''
                    SELECT source, external_id, external_url, verified
                    FROM label_external_ids WHERE label_id = %s ORDER BY source
                ''',
                    (label_id,),
                )
                external_ids = list(cursor.fetchall())
                assert label is not None  # label_id came from it
                if label.get('parent_label_id'):
                    cursor.execute('SELECT name FROM library_labels WHERE id = %s', (label['parent_label_id'],))
                    parent = cursor.fetchone()
                    parent_name = parent['name'] if parent else None
            cursor.execute('SELECT catid FROM rules_catid_label WHERE label = %s ORDER BY catid', (name,))
            catids = [row['catid'] for row in cursor.fetchall()]
            return {
                'name': label['name'] if label else name,
                'label_id': label_id,
                'mbid': label.get('mbid') if label else None,
                'parent_label_id': label.get('parent_label_id') if label else None,
                'parent_label_name': parent_name,
                'in_library': label is not None,
                'external_ids': external_ids,
                'catids': catids,
                'genre_rules': rules.label_genre_rules(cursor, name),
                'track_count': rules.label_track_count(cursor, name),
            }
    finally:
        conn.close()


def _require_label(cursor, name: str) -> dict:
    label = rules.find_label(cursor, name)
    if not label:
        raise HTTPException(status_code=404, detail='Unknown label')
    return label


def _like_prefix(prefix: str) -> str:
    """`prefix` as a LIKE pattern matching everything under it, with its wildcards escaped.

    A label name may carry `_` (`__Free&None`) or, in principle, `%`; unescaped they
    would widen the match to other labels' folders.
    """
    escaped = prefix.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
    return escaped + '%'


@router.get('/labels/{name}/catalog')
def get_label_catalog(name: str, _auth: dict = READ):
    """How complete the label's catalogue is, read off the release folders it has on disk.

    Two queries feed one answer. The label link (`library_track_labels`) is what the
    scanner wrote, and it lags the disk: half the EPs tree has no link yet after a
    skipped rescan, and the page's whole point is what is *on disk*. So every file
    under `<eps root>/<label>/` is read by path as well, and the two sets are merged
    by path. The join still matters for the files whose folder is named differently
    from the label; the path query is what makes the count honest.

    Computed on demand: there is no catalogue-number column to index, and one label
    is a few thousand files at most, so a cache would only add a way for the page to
    lag the disk. See docs/designs/label-catalog-coverage/.
    """
    settings = Settings()
    eps_root = str(settings.eps_folder_path or '')
    delimiter = str(settings.delimiter or '/')
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            label = _require_label(cursor, name)
            cursor.execute(
                '''
                SELECT mf.file_path
                FROM library_track_labels tl
                JOIN library_media_files mf ON mf.track_id = tl.track_id
                WHERE tl.label_id = %s
                ''',
                (label['id'],),
            )
            paths = {row['file_path'] for row in cursor.fetchall()}
            if eps_root:
                folder = eps_root.rstrip(delimiter) + delimiter + label['name'] + delimiter
                cursor.execute(
                    'SELECT mf.file_path FROM library_media_files mf WHERE mf.file_path LIKE %s',
                    (_like_prefix(folder),),
                )
                paths.update(row['file_path'] for row in cursor.fetchall())
    finally:
        conn.close()
    catalog = catalog_series.build_catalog(sorted(paths), eps_root, delimiter)
    return {'name': label['name'], **catalog}


@router.put('/labels/{name}/mbid')
def set_label_mbid(name: str, request: MbidRequest, _auth: dict = WRITE):
    """Set or clear the MusicBrainz id of a label, and its MusicBrainz external id with it; 404 for an unknown label."""
    mbid = rules.parse_mbid(request.mbid)
    conn = _connect()
    try:
        with transaction(conn), conn.cursor() as cursor:
            label = _require_label(cursor, name)
            cursor.execute('UPDATE library_labels SET mbid = %s WHERE id = %s', (mbid, label['id']))
            if mbid:
                _store_label_external_id(
                    cursor, label['id'], rules.MUSICBRAINZ, mbid, f'https://musicbrainz.org/label/{mbid}', True
                )
            else:
                cursor.execute(
                    'DELETE FROM label_external_ids WHERE label_id = %s AND source = %s',
                    (label['id'], rules.MUSICBRAINZ),
                )
            return {'status': 'ok', 'mbid': mbid}
    finally:
        conn.close()


@router.put('/labels/{name}/parent')
def set_label_parent(name: str, request: ParentLabelRequest, _auth: dict = WRITE):
    """File this label under a parent label, or clear the relation.

    Stored and displayed; nothing reads it yet. The tagger rule that lets a sublabel
    inherit its parent's genres is deliberately later work — the model lands first so
    the relations can be entered.
    """
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            label = _require_label(cursor, name)
            parent_id = request.parent_label_id
            if parent_id is not None:
                if parent_id == label['id']:
                    raise HTTPException(status_code=400, detail='A label cannot be its own parent')
                cursor.execute('SELECT id, parent_label_id FROM library_labels WHERE id = %s', (parent_id,))
                parent = cursor.fetchone()
                if not parent:
                    raise HTTPException(status_code=400, detail='Unknown parent label')
                # One level of cycle is the one a person actually creates by hand:
                # filing A under B while B is already filed under A.
                if parent.get('parent_label_id') == label['id']:
                    raise HTTPException(status_code=400, detail='That label is already filed under this one')
            cursor.execute('UPDATE library_labels SET parent_label_id = %s WHERE id = %s', (parent_id, label['id']))
            conn.commit()
            return {'status': 'ok'}
    finally:
        conn.close()


@router.put('/labels/{name}/external-ids')
def set_label_external_id(name: str, request: ExternalIdRequest, _auth: dict = WRITE):
    """Store an id of the label at an external source (Discogs, MusicBrainz, ...); 404 for an unknown label."""
    source = request.source.strip().lower()
    external_id = request.external_id.strip()
    if not source or not external_id:
        raise HTTPException(status_code=400, detail='Both source and external_id are required')
    if source == rules.MUSICBRAINZ:
        rules.parse_mbid(external_id)
    conn = _connect()
    try:
        with transaction(conn), conn.cursor() as cursor:
            label = _require_label(cursor, name)
            _store_label_external_id(cursor, label['id'], source, external_id, request.external_url, request.verified)
            return {'status': 'ok'}
    finally:
        conn.close()


@router.delete('/labels/{name}/external-ids/{source}')
def delete_label_external_id(name: str, source: str, _auth: dict = WRITE):
    """Remove the label's id at one external source; 404 for an unknown label."""
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            label = _require_label(cursor, name)
            cursor.execute(
                'DELETE FROM label_external_ids WHERE label_id = %s AND source = %s',
                (label['id'], source.strip().lower()),
            )
            conn.commit()
            return {'status': 'ok'}
    finally:
        conn.close()


@router.post('/labels/{name}/catids')
def add_label_catid(name: str, request: CatidRequest, _auth: dict = WRITE):
    """Map a catalogue-number prefix onto this label.

    Upper-cased on the way in: catalogue numbers are written both ways in the wild and
    the importer matches them case-sensitively.
    """
    catid = request.catid.strip().upper()
    if not catid:
        raise HTTPException(status_code=400, detail='A catalogue prefix cannot be empty')
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            label = _require_label(cursor, name)
            cursor.execute(
                '''
                INSERT INTO rules_catid_label (catid, label) VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE label = VALUES(label)
            ''',
                (catid, label['name']),
            )
            conn.commit()
            return {'status': 'ok'}
    finally:
        conn.close()


@router.delete('/labels/{name}/catids/{catid}')
def delete_label_catid(name: str, catid: str, _auth: dict = WRITE):
    """Remove one catalogue number prefix from the label."""
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                'DELETE FROM rules_catid_label WHERE catid = %s AND label = %s', (catid.strip().upper(), name)
            )
            conn.commit()
            return {'status': 'ok'}
    finally:
        conn.close()


@router.post('/labels/{name}/genres')
def add_label_genre(name: str, request: GenreRuleRequest, _auth: dict = WRITE):
    """File every track of this label under a genre, and mark its files for a retag; the reply gives both counts."""
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            rules.require_white_genre(cursor, request.genre_id)
            rules.add_label_genre_rule(cursor, name, request.genre_id, rules.actor_name(_auth))
            affected = rules.label_track_count(cursor, name)
            conn.commit()
    finally:
        conn.close()
    rules.refresh(rules.LABEL_GENRE_HELPER)
    marked = invalidate_quietly(name, 'label_genre_rule')
    return {'status': 'ok', 'affected_tracks': affected, 'marked_for_retag': marked}


@router.delete('/labels/{name}/genres/{genre_id}')
def delete_label_genre(name: str, genre_id: int, _auth: dict = WRITE):
    """Remove one label genre rule and mark the label's files for a retag; the reply gives both counts."""
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            rules.remove_label_genre_rule(cursor, name, genre_id)
            affected = rules.label_track_count(cursor, name)
            conn.commit()
    finally:
        conn.close()
    rules.refresh(rules.LABEL_GENRE_HELPER)
    marked = invalidate_quietly(name, 'label_genre_rule')
    return {'status': 'ok', 'affected_tracks': affected, 'marked_for_retag': marked}


# ---------------------------------------------------------------------------- genres


#: One overview request never returns more than this; the approved list is a few hundred.
GENRE_PAGE_MAX = 1000


@router.get('/genres')
def list_genres(q: str | None = None, limit: int = 500, offset: int = 0, _auth: dict = READ):
    """Every approved genre, most tracks first, with what the tagger knows about it.

    The Management overview of genres: how many tracks carry it, its hardness, the
    genres it rolls up into, and how many artist and label rules point at it. The
    row is the way into the edit page; nothing is edited here. Only approved
    genres: whether a genre exists at all is the curation queue's question.
    """
    limit = max(1, min(int(limit), GENRE_PAGE_MAX))
    offset = max(0, int(offset))
    where = "WHERE g.state = 'white'"
    params: list = []
    if q:
        where += ' AND g.name LIKE %s'
        params.append(f'%{q}%')
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            cursor.execute(f'SELECT COUNT(*) AS total FROM rules_genres g {where}', params)
            total = cursor.fetchone()['total']
            cursor.execute(
                f'''
                SELECT g.id, g.name, g.hardness, g.occurrences,
                       COALESCE(tc.track_count, 0) AS track_count,
                       (SELECT COUNT(*) FROM rules_artist_genres r WHERE r.genre_id = g.id) AS artist_rule_count,
                       (SELECT COUNT(*) FROM rules_label_genres r WHERE r.genre_id = g.id) AS label_rule_count,
                       (SELECT GROUP_CONCAT(h.genre ORDER BY h.genre SEPARATOR ';')
                        FROM rules_subgenre_hierarchy h WHERE LOWER(h.subgenre) = LOWER(g.name)) AS parents
                FROM rules_genres g
                LEFT JOIN (
                    SELECT genre_id, COUNT(DISTINCT track_id) AS track_count
                    FROM library_track_genres GROUP BY genre_id
                ) tc ON tc.genre_id = g.id
                {where}
                ORDER BY track_count DESC, g.name
                LIMIT %s OFFSET %s
                ''',
                params + [limit, offset],
            )
            rows = []
            for row in cursor.fetchall():
                row = dict(row)
                row['parents'] = [part for part in (row.get('parents') or '').split(';') if part]
                rows.append(row)
            return {'total': total, 'rows': rows, 'limit': limit, 'offset': offset}
    finally:
        conn.close()


def _genre_graph(cursor) -> tuple[dict[str, set[str]], dict[str, str]]:
    """The whole subgenre graph, keyed case-insensitively, plus a display name per key.

    The table is small (one row per parent edge) and every question asked of it here
    -- "would this close a cycle", "what is below this genre", "which cycles exist"
    -- walks it transitively, so one read beats a query per hop.
    """
    cursor.execute('SELECT subgenre, genre FROM rules_subgenre_hierarchy')
    parents: dict[str, set[str]] = {}
    names: dict[str, str] = {}
    for row in cursor.fetchall():
        child, parent = row['subgenre'], row['genre']
        parents.setdefault(child.lower(), set()).add(parent.lower())
        names.setdefault(child.lower(), child)
        names.setdefault(parent.lower(), parent)
    return parents, names


def _closes_cycle(subject: str, parent: str, parents: dict[str, set[str]]) -> bool:
    """Whether filing `subject` under `parent` would make `subject` its own ancestor.

    Walks up from the proposed parent. The subject's current parent edges are left
    out, because the write replaces them. Bounded by `MAX_DEPTH` and a seen set, so a
    cycle already in the table (from before this check existed) cannot hang the
    request.
    """
    subject, parent = subject.lower(), parent.lower()
    seen = {parent}
    frontier = {parent}
    for _ in range(MAX_DEPTH):
        if subject in frontier:
            return True
        frontier = {p for child in frontier if child != subject for p in parents.get(child, set())} - seen
        if not frontier:
            return False
        seen |= frontier
    return subject in frontier


def _descendants(genre: str, parents: dict[str, set[str]], names: dict[str, str]) -> list[str]:
    """Every genre below `genre`, at any depth, by display name -- the ones that may
    not become its parent. Bounded like every other walk of this graph."""
    children: dict[str, set[str]] = {}
    for child, ps in parents.items():
        for p in ps:
            children.setdefault(p, set()).add(child)
    key = genre.lower()
    seen = {key}
    frontier = {key}
    for _ in range(MAX_DEPTH):
        frontier = {c for p in frontier for c in children.get(p, set())} - seen
        if not frontier:
            break
        seen |= frontier
    return sorted(names.get(k, k) for k in seen - {key})


@router.get('/genre-hierarchy/cycles')
def get_genre_hierarchy_cycles(_auth: dict = READ):
    """Read-only integrity check: every cycle in `rules_subgenre_hierarchy`.

    The edit page refuses new cycles, but one stored before that check existed stays
    until a curator removes a parent in Management; SQL cannot pick which edge is the
    wrong one. The feeds cope (they log the cycle and choose deterministically), so
    this is where an operator finds out what to fix.
    """
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            parents, names = _genre_graph(cursor)
    finally:
        conn.close()
    cycles = [[names.get(k, k) for k in cycle] for cycle in find_cycles(parents)]
    return {'count': len(cycles), 'cycles': cycles}


@router.get('/genres/{name}')
def get_genre(name: str, _auth: dict = READ):
    """Where this genre sits in the hierarchy, and whether it may be edited at all.

    A rejected genre still reads back, carrying `editable: false` and its correction
    (`canonical_targets`), so the page can offer the curation decision in place.
    """
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            genre = rules.find_genre_by_name(cursor, name)
            if not genre:
                raise HTTPException(status_code=404, detail='Unknown genre')
            cursor.execute(
                'SELECT genre FROM rules_subgenre_hierarchy WHERE LOWER(subgenre) = LOWER(%s) ORDER BY genre',
                (genre['name'],),
            )
            parents = [row['genre'] for row in cursor.fetchall()]
            cursor.execute(
                'SELECT subgenre FROM rules_subgenre_hierarchy WHERE LOWER(genre) = LOWER(%s) ORDER BY subgenre',
                (genre['name'],),
            )
            children = [row['subgenre'] for row in cursor.fetchall()]
            # The correction, so the page can say what the tagger writes instead
            # before a curator approves the name and clears it.
            cursor.execute(
                'SELECT t.id, t.name FROM rules_genre_expansions e '
                'JOIN rules_genres t ON t.id = e.target_id '
                'WHERE e.genre_id = %s ORDER BY e.position, t.name',
                (genre['id'],),
            )
            canonical_targets = [{'id': row['id'], 'name': row['name']} for row in cursor.fetchall()]
            graph, names = _genre_graph(cursor)
            return {
                'name': genre['name'],
                'genre_id': genre['id'],
                'state': genre['state'],
                'editable': genre['state'] == rules.WHITE,
                'occurrences': genre.get('occurrences'),
                'hardness': genre.get('hardness'),
                'parents': parents,
                'children': children,
                'descendants': _descendants(genre['name'], graph, names),
                'canonical_targets': canonical_targets,
            }
    finally:
        conn.close()


@router.put('/genres/{name}/parents')
def set_genre_parents(name: str, request: ParentGenresRequest, _auth: dict = WRITE):
    """Replace the genres this one rolls up into. 'Industrial Hardcore' -> 'Hardcore'.

    Replaces rather than merges, so clearing the hierarchy is an empty list — the same
    contract the genre decision endpoint uses for its rewrite targets.

    Refuses, with 409, a parent the genre is already an ancestor of: storing it would
    close a cycle, and every walker of the graph (feeds, hardness inheritance, the
    genre tree) would then have to guess which edge was meant.
    """
    subject_key = rules.normalize_genre(name)
    wanted: list[str] = []
    for parent in request.parents:
        key = rules.normalize_genre(parent)
        if not key:
            continue
        if key == subject_key:
            raise HTTPException(status_code=400, detail='A genre cannot be its own parent')
        if key not in [rules.normalize_genre(w) for w in wanted]:
            wanted.append(parent.strip())

    conn = _connect()
    try:
        # Validation first, outside the transaction: a refused request (404, 403, 400,
        # or the 409 for a cycle) reads only and never opens one.
        with conn.cursor() as cursor:
            genre = rules.find_genre_by_name(cursor, name)
            if not genre:
                raise HTTPException(status_code=404, detail='Unknown genre')
            if genre['state'] != rules.WHITE:
                raise HTTPException(
                    status_code=403, detail='Curation has not accepted this genre, so it has no hierarchy to edit'
                )
            resolved = []
            for parent in wanted:
                parent_row = rules.find_genre_by_name(cursor, parent)
                if not parent_row:
                    raise HTTPException(status_code=400, detail=f"Unknown genre '{parent}'")
                if parent_row['state'] != rules.WHITE:
                    raise HTTPException(
                        status_code=400, detail=f"Genre '{parent_row['name']}' has not been accepted by curation"
                    )
                resolved.append(parent_row['name'])
            if resolved:
                graph, _names = _genre_graph(cursor)
                for parent_name in resolved:
                    if _closes_cycle(genre['name'], parent_name, graph):
                        raise HTTPException(
                            status_code=409, detail=f"{genre['name']} is already an ancestor of {parent_name}"
                        )
        with transaction(conn), conn.cursor() as cursor:
            cursor.execute('DELETE FROM rules_subgenre_hierarchy WHERE LOWER(subgenre) = LOWER(%s)', (genre['name'],))
            for parent_name in resolved:
                cursor.execute(
                    'INSERT INTO rules_subgenre_hierarchy (subgenre, genre) VALUES (%s, %s)',
                    (genre['name'], parent_name),
                )
    finally:
        conn.close()
    rules.refresh(rules.SUBGENRE_HELPER)
    return {'status': 'ok', 'parents': resolved}


@router.put('/genres/{name}/hardness')
def set_genre_hardness(name: str, request: HardnessRequest, _auth: dict = WRITE):
    """Where this genre sits between soft and hard, 0-100, or null to clear it back
    to "not scored" -- the statistic the daily mixes' three spectrum feeds bucket a
    track by (see feeds/hardness.py). Editable exactly where the hierarchy is: an
    accepted genre only, the same 403 for the same reason -- a rejected genre has
    nothing here to be a fact about.

    A curator's own value here is never silently overwritten by the startup seed
    (`feeds.hardness.seed_genre_hardness` only ever fills a row that is still NULL),
    so setting it back to null is the only way to hand a genre back to that seed's
    anchor-or-inherited default on the next restart.
    """
    hardness = rules.parse_hardness(request.hardness)
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            genre = rules.find_genre_by_name(cursor, name)
            if not genre:
                raise HTTPException(status_code=404, detail='Unknown genre')
            if genre['state'] != rules.WHITE:
                raise HTTPException(
                    status_code=403, detail='Curation has not accepted this genre, so it has no hardness to edit'
                )
            cursor.execute('UPDATE rules_genres SET hardness = %s WHERE id = %s', (hardness, genre['id']))
            conn.commit()
    finally:
        conn.close()
    return {'status': 'ok', 'hardness': hardness}


# ----------------------------------------------------------------------------- apply


def _run_retag(job_id: str, paths: list[str]) -> None:
    """Retag the files a rule matches, one at a time.

    Goes through `tagger_manager` rather than calling TagSingleFile directly so this
    takes the same lock a full tagging run holds: the two must not interleave over the
    same file. One unreadable file must not abandon the rest of the batch -- a single
    permission error on a CIFS share is common and is not a reason to leave the other
    hundred files on their old tags.
    """
    state = job_store.jobs.setdefault(job_id, {})
    state.update({'status': 'running', 'progress': 0, 'total': len(paths), 'current': None, 'failed': 0})
    for index, path in enumerate(paths, start=1):
        state['current'] = path
        try:
            tagger_manager.tag_single(path)
        except Exception as e:  # pylint: disable=broad-except
            state['failed'] = state.get('failed', 0) + 1
            logger.warning('Retag of %s failed: %s', path, e)
        state['progress'] = index
    state['status'] = 'finished'
    state['current'] = None
    job_store.finish(job_id, state)


@router.post('/retag', status_code=202)
def retag(request: RetagRequest, background: BackgroundTasks, _auth: dict = WRITE):
    """Apply the rules for one artist or label to the files they already match.

    A rule only changes a file the next time the tagger reaches it, which for a
    library this size can be a long wait. This is the shortcut, deliberately a
    separate action from saving the rule: saving is cheap and reversible, retagging
    hundreds of files is neither.
    """
    ceiling = _max_retag_files()
    conn = _connect()
    try:
        with conn.cursor() as cursor:
            if request.scope == 'artist':
                paths = rules.artist_track_paths(cursor, request.name, ceiling + 1)
            else:
                paths = rules.label_track_paths(cursor, request.name, ceiling + 1)
    finally:
        conn.close()

    if len(paths) > ceiling:
        raise HTTPException(
            status_code=400, detail=f'That matches more than {ceiling} files; start a full tagger run instead'
        )

    job_id = f'retag-{uuid.uuid4()}'
    job_store.jobs[job_id] = {'status': 'queued', 'progress': 0, 'total': len(paths), 'current': None, 'failed': 0}
    background.add_task(_run_retag, job_id, paths)
    return {'status': 'queued', 'job_id': job_id, 'files': len(paths)}
