"""Export a MuMa list to a Spotify playlist of the signed-in user.

Every route acts for the signed-in user only; the system key gets 403, because an export belongs
to a person. The callback is the one route without an API key: Spotify's redirect carries no
header, and the one-time `state` names the user. See docs/designs/spotify-playlist-export/.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any
from urllib.parse import urlencode, urlsplit

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from services.common.config_store import ConfigStore
from services.music_manager.database import get_db_connection
from services.music_manager.job_store import job_store
from services.music_manager.routers.users import dynamic_playlist_tracks, lms_db_targets, verify_api_key
from services.music_manager.spotify import accounts, export, matching, sources
from services.music_manager.spotify.client import SpotifyClient, SpotifyNotConnected, SpotifyUnavailable, playlist_url

router = APIRouter(tags=['spotify'])
logger = logging.getLogger('music-manager.spotify')

#: The longest playlist name Spotify shows whole.
MAX_NAME = 100
_TRACK_LINK = re.compile(r'^(?:https://open\.spotify\.com/(?:intl-[a-z-]+/)?track/|spotify:track:)([A-Za-z0-9]{22})')
_TRACK_ID = re.compile(r'^[A-Za-z0-9]{22}$')
NOT_CONNECTED = 'spotify_not_connected'


def _user(auth: dict) -> dict[str, Any]:
    """The signed-in user of `auth`; 403 for the system key."""
    if auth.get('type') != 'user' or not auth.get('user'):
        raise HTTPException(status_code=403, detail='An export belongs to a person: sign in with your own account')
    return auth['user']


def _connection() -> Any:
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail='Database unavailable')
    return conn


def _client_for(user_id: int) -> SpotifyClient:
    """A Spotify client with the user's own access token."""
    return SpotifyClient(lambda force: accounts.access_tokens.get(user_id, get_db_connection, force))


def _with_query(path: str, **params: str) -> str:
    joiner = '&' if '?' in path else '?'
    return f'{path}{joiner}{urlencode(params)}'


def safe_return_to(value: str | None) -> str | None:
    """`value` when it is a path on this site (`/...`, no scheme, no host), else None."""
    if not value or not value.startswith('/') or value.startswith('//') or '\\' in value:
        return None
    parts = urlsplit(value)
    if parts.scheme or parts.netloc:
        return None
    return value


class ConnectBody(BaseModel):
    """Where the browser returns after the Spotify sign-in."""

    return_to: str = '/'


class ExportBody(BaseModel):
    """A list to export: an LMS or dynamic playlist by id, or a song list by its definition."""

    source: str
    ref: str | int | None = None
    definition: dict[str, Any] | None = None
    name: str | None = None
    lms_track_ids: list[str] | None = None


class MatchBody(BaseModel):
    """A person's decision on one track: accept the guess, pick a candidate, link, or reject."""

    action: str
    spotify_track_id: str | None = None
    url: str | None = None


class WriteBody(BaseModel):
    """The name and visibility of the Spotify playlist to write."""

    name: str
    public: bool = False


@router.get('/account')
def get_account(auth: dict = Depends(verify_api_key)):
    """Whether the export is set up on this server, and whether the user is connected."""
    user = _user(auth)
    client_id, redirect_uri = accounts.settings()
    conn = _connection()
    try:
        with conn.cursor() as cursor:
            account = accounts.load_account(cursor, user['id'])
    finally:
        conn.close()
    return {
        'configured': bool(client_id and redirect_uri),
        'connected': bool(account),
        'display_name': account.get('display_name') if account else None,
        'spotify_user_id': account.get('spotify_user_id') if account else None,
    }


@router.post('/connect')
def connect(body: ConnectBody, auth: dict = Depends(verify_api_key)):
    """Start the sign-in: the Spotify page to send the browser to."""
    user = _user(auth)
    return_to = safe_return_to(body.return_to)
    if return_to is None:
        raise HTTPException(status_code=400, detail='return_to must be a path on this site')
    client_id, redirect_uri = accounts.settings()
    if not client_id or not redirect_uri:
        raise HTTPException(status_code=503, detail='The Spotify export is not set up on this server')
    state, verifier = accounts.pending_sign_ins.start(user['id'], return_to)
    return {'authorize_url': accounts.authorize_url(client_id, redirect_uri, state, accounts.code_challenge(verifier))}


@router.get('/callback')
def callback(code: str | None = None, state: str | None = None, error: str | None = None):
    """Spotify's redirect after the sign-in: store the refresh token, send the browser back."""
    pending = accounts.pending_sign_ins.take(state)
    if pending is None:
        return RedirectResponse(_with_query('/', spotify='expired'), status_code=302)
    back = pending['return_to']
    if error or not code:
        outcome = 'cancelled' if error == 'access_denied' or not code else 'failed'
        return RedirectResponse(_with_query(back, spotify=outcome), status_code=302)
    client_id, redirect_uri = accounts.settings()
    user_id = pending['user_id']
    try:
        tokens = accounts.exchange_code(client_id, redirect_uri, code, pending['verifier'])
        accounts.access_tokens.remember(user_id, tokens['access_token'], tokens.get('expires_in'))
        status, me = SpotifyClient(lambda force: tokens['access_token']).request('GET', '/me')
        if status == 403:
            accounts.access_tokens.forget(user_id)
            return RedirectResponse(_with_query(back, spotify='not_allowed'), status_code=302)
        if status != 200 or not isinstance(me, dict) or not tokens.get('refresh_token'):
            raise SpotifyUnavailable(f'Spotify: /me answered {status}')
        conn = get_db_connection()
        if not conn:
            raise SpotifyUnavailable('No database connection')
        try:
            with conn.cursor() as cursor:
                accounts.save_account(
                    cursor,
                    user_id,
                    me.get('id') or '',
                    me.get('display_name'),
                    tokens['refresh_token'],
                    tokens.get('scope') or accounts.SCOPES,
                )
            conn.commit()
        finally:
            conn.close()
    except (SpotifyUnavailable, SpotifyNotConnected) as exc:
        logger.warning('Spotify sign-in of user %s failed: %s', user_id, exc)
        accounts.access_tokens.forget(user_id)
        return RedirectResponse(_with_query(back, spotify='failed'), status_code=302)
    return RedirectResponse(_with_query(back, spotify='connected'), status_code=302)


@router.delete('/account', status_code=204)
def disconnect(auth: dict = Depends(verify_api_key)):
    """Forget the user's Spotify sign-in. Spotify keeps its playlists."""
    user = _user(auth)
    conn = _connection()
    try:
        with conn.cursor() as cursor:
            accounts.delete_account(cursor, user['id'])
        conn.commit()
    finally:
        conn.close()
    return Response(status_code=204)


def _ref_of(body_source: str, ref: str | None, definition: dict[str, Any] | None) -> str:
    if body_source == 'list':
        if not definition:
            raise HTTPException(status_code=400, detail='A list export needs its definition')
        return sources.definition_ref(definition)
    if body_source not in ('lms', 'dynamic') or not ref or not ref.isdigit():
        raise HTTPException(status_code=400, detail='source must be lms, dynamic or list, with a numeric ref')
    return ref


@router.get('/exports/last')
def last_export(source: str, ref: str, auth: dict = Depends(verify_api_key)):
    """The user's earlier export of this list, so the dialog can offer the same playlist."""
    user = _user(auth)
    if source == 'list':
        try:
            ref = sources.definition_ref(json.loads(ref)) if ref.startswith('{') else ref
        except ValueError as exc:
            raise HTTPException(status_code=400, detail='ref is not a definition') from exc
    conn = _connection()
    try:
        with conn.cursor() as cursor:
            row = export.load_export(cursor, user['id'], source, ref)
    finally:
        conn.close()
    if not row:
        raise HTTPException(status_code=404, detail='Not exported yet')
    return {
        'spotify_playlist_url': playlist_url(row['spotify_playlist_id']),
        'public': bool(row['public']),
        'total': row['total'],
        'added': row['added'],
        'exported_at': row['exported_at'],
        'source_name': row.get('source_name'),
    }


def _read_source(user: dict[str, Any], body: ExportBody, ref: str) -> tuple[str, list[dict[str, Any]]]:
    """`(name, entries)` of the list to export, as library tracks in order."""
    eps_root = getattr(ConfigStore(), 'eps_folder_path', '') or None
    name = 'MuMa'
    paths: list[str | None] = []
    targets = lms_db_targets() if body.source in ('lms', 'list') else []
    if body.source in ('lms', 'list') and not targets:
        raise HTTPException(status_code=503, detail='The server database is not available')
    if body.source == 'list':
        ids = body.lms_track_ids or []
        if not ids or len(ids) > sources.MAX_TRACKS:
            raise HTTPException(status_code=400, detail=f'A list needs 1 to {sources.MAX_TRACKS} tracks')
        paths = sources.lms_track_paths(targets[0][0], ids)
        name = (body.name or '').strip() or 'MuMa'
    elif body.source == 'lms':
        try:
            name, found_paths = sources.lms_playlist_paths(targets[0][0], int(ref), user.get('server_user_id'))
            paths = list(found_paths)
        except sources.SourceNotFound as exc:
            raise HTTPException(status_code=404, detail='Playlist not found') from exc
        except sources.SourceForbidden as exc:
            raise HTTPException(status_code=403, detail='This playlist is private') from exc
    conn = _connection()
    try:
        with conn.cursor() as cursor:
            if body.source == 'dynamic':
                try:
                    rows = dynamic_playlist_tracks(cursor, user['id'], int(ref), user.get('username') or '')
                except LookupError as exc:
                    raise HTTPException(status_code=404, detail='Playlist not found') from exc
                cursor.execute(
                    'SELECT name FROM dynamic_playlists WHERE id = %s AND user_id = %s', (int(ref), user['id'])
                )
                found = cursor.fetchone()
                name = found['name'] if found else name
                track_ids = [int(row['id']) for row in rows][: sources.MAX_TRACKS]
                return name, sources.tracks_by_ids(cursor, track_ids, eps_root)
            return name, sources.tracks_by_paths(cursor, paths, eps_root)
    finally:
        conn.close()


@router.post('/exports', status_code=202)
def start_export(body: ExportBody, background_tasks: BackgroundTasks, auth: dict = Depends(verify_api_key)):
    """Read the list and start matching it in the background."""
    user = _user(auth)
    ref = _ref_of(body.source, None if body.ref is None else str(body.ref), body.definition)
    running = export.current_job(user['id'])
    if running and running.get('phase') in export.RUNNING:
        return {'job_id': running['job_id']}
    conn = _connection()
    try:
        with conn.cursor() as cursor:
            connected = accounts.load_account(cursor, user['id'])
    finally:
        conn.close()
    if not connected:
        raise HTTPException(status_code=409, detail=NOT_CONNECTED)
    name, entries = _read_source(user, body, ref)
    definition = sources.canonical_definition(body.definition) if body.definition else None
    job_id, created = export.new_job(user['id'], body.source, ref, name, definition)
    if created:
        background_tasks.add_task(export.run_matching, job_id, entries, get_db_connection, _client_for(user['id']))
    return {'job_id': job_id}


def _own_job(user: dict[str, Any], job_id: str) -> dict[str, Any]:
    state = job_store.state(job_id)
    if not state or state.get('user_id') != user['id']:
        raise HTTPException(status_code=404, detail='Job not found')
    return state


@router.get('/jobs/current')
def get_current_job(auth: dict = Depends(verify_api_key)):
    """The user's running or last export job, so a reopened page picks it up again."""
    user = _user(auth)
    state = export.current_job(user['id'])
    if not state:
        raise HTTPException(status_code=404, detail='No export job')
    return export.public_state(state)


@router.get('/jobs/{job_id}')
def get_job(job_id: str, auth: dict = Depends(verify_api_key)):
    """Progress, and in `ready` and `done` the match report."""
    return export.public_state(_own_job(_user(auth), job_id))


def parse_track_link(value: str | None) -> str | None:
    """The Spotify track id in an open.spotify.com link, a spotify:track: URI or a bare id."""
    value = (value or '').strip()
    if _TRACK_ID.match(value):
        return value
    found = _TRACK_LINK.match(value)
    return found.group(1) if found else None


def _report_line(user_id: int, track_uid: str) -> dict[str, Any]:
    state = export.current_job(user_id)
    for line in (state or {}).get('report', {}).get('tracks', []):
        if line['track_uid'] == track_uid:
            return line
    raise HTTPException(status_code=404, detail='This track is not in your current export')


@router.put('/matches/{track_uid}')
def decide_match(track_uid: str, body: MatchBody, auth: dict = Depends(verify_api_key)):
    """Store a person's decision for a track, for this export and every later one."""
    user = _user(auth)
    line = _report_line(user['id'], track_uid)
    track = {
        'track_uid': track_uid,
        'title': line['title'],
        'artists': [a.strip() for a in line['artist'].split(',') if a.strip()],
        'duration_secs': line['duration_secs'],
    }
    conn = _connection()
    try:
        with conn.cursor() as cursor:
            cached = matching.load_rows(cursor, [track_uid]).get(track_uid) or {}
            basis = cached.get('basis') or matching.basis(track)
            if body.action == 'reject':
                row = {**matching.row_for(track, 'rejected', 'manual'), 'basis': basis}
            elif body.action == 'accept':
                if not line.get('spotify_track_id'):
                    raise HTTPException(status_code=400, detail='There is no guess to accept')
                row = {
                    **cached,
                    'track_uid': track_uid,
                    'status': 'matched',
                    'method': 'manual',
                    'spotify_track_id': line['spotify_track_id'],
                    'spotify_title': line.get('spotify_title'),
                    'spotify_artists': line.get('spotify_artists'),
                    'spotify_duration_ms': line.get('spotify_duration_ms'),
                    'other_version': line.get('other_version'),
                    'candidates': [],
                    'basis': basis,
                }
            elif body.action in ('pick', 'link'):
                spotify_id = parse_track_link(body.spotify_track_id if body.action == 'pick' else body.url)
                if not spotify_id:
                    raise HTTPException(status_code=400, detail='Not a Spotify track link')
                try:
                    found = _client_for(user['id']).track(spotify_id)
                except SpotifyNotConnected as exc:
                    raise HTTPException(status_code=409, detail=NOT_CONNECTED) from exc
                except SpotifyUnavailable as exc:
                    raise HTTPException(status_code=503, detail='Spotify did not answer') from exc
                if not found:
                    raise HTTPException(status_code=404, detail='Spotify does not know this track')
                scored = matching.score(track, found)
                row = {
                    **matching.row_for(track, 'matched', 'manual', scored, scored.get('confidence')),
                    'basis': basis,
                    'candidates': [],
                }
            else:
                raise HTTPException(status_code=400, detail='action must be accept, pick, link or reject')
            matching.save_row(cursor, row, decided_by=user['id'])
        conn.commit()
    finally:
        conn.close()
    changed = export.apply_decision(user['id'], track_uid, row)
    return changed[0] if changed else export.report_row(line['position'], {**track, 'source': line['source']}, row)


@router.post('/jobs/{job_id}/write', status_code=202)
def write_playlist(
    job_id: str, body: WriteBody, background_tasks: BackgroundTasks, auth: dict = Depends(verify_api_key)
):
    """Create or refill the Spotify playlist with every matched track of the report."""
    user = _user(auth)
    state = _own_job(user, job_id)
    name = body.name.strip()
    if not name or len(name) > MAX_NAME:
        raise HTTPException(status_code=400, detail=f'The name must be 1 to {MAX_NAME} characters')
    if state.get('phase') not in ('ready', 'done') or not state.get('report'):
        raise HTTPException(status_code=409, detail='The match report is not ready')
    state.update(phase='writing', message='')
    background_tasks.add_task(export.run_write, job_id, name, body.public, get_db_connection, _client_for(user['id']))
    return {'job_id': job_id}
