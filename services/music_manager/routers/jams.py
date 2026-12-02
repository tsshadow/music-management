"""The jam API under /api/jams (docs/designs/jam/technical.md, API Contract).

Three callers: the owner with the `X-API-Key` of their own account (the system key gets 403,
because a jam belongs to a person), the owner's host device with the same key and its
`device_id`, and guests with `X-Jam-Guest` on the `/guest/*` paths. The logic is in
`services/music_manager/jams/`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from services.common.config_store import ConfigStore
from services.music_manager.jams import library, limits, store
from services.music_manager.jams import settings as jam_settings
from services.music_manager.jams import state as jam_state
from services.music_manager.jams.auth import (
    JamGuest,
    check_guest,
    connection,
    verify_jam_guest,
    verify_jam_guest_for_cover,
)
from services.music_manager.jams.state import utc_now
from services.music_manager.jams.store import JamError
from services.music_manager.rate_limit import client_key
from services.music_manager.routers.users import verify_api_key

router = APIRouter(tags=['jams'])

NICKNAME_MAX = 32


async def jam_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    """A JamError as `{"detail": <code>, ...extra}` with its status."""
    assert isinstance(exc, JamError)
    return JSONResponse(status_code=exc.status, content={'detail': exc.detail, **exc.extra})


class QueueItem(BaseModel):
    """One song of the host queue, as the host device knows it."""

    occurrence: int | None = None
    lms_track_id: str | None = None
    track_uid: str | None = None
    title: str | None = None
    artist: str | None = None
    album: str | None = None
    duration: float | None = None
    cover_art: str | None = None


class StartBody(BaseModel):
    """Start a jam on this device with the queue that plays."""

    device_id: str = Field(min_length=1, max_length=64)
    device_name: str | None = None
    queue: list[QueueItem] = Field(default_factory=list)
    current_index: int = 0
    guest_playback: bool | None = None


class PatchBody(BaseModel):
    """Allow or forbid playback control for guests."""

    guest_playback: bool


class CommandBody(BaseModel):
    """One command for the host device."""

    idempotency_key: str = Field(min_length=1, max_length=36)
    kind: Literal['play', 'pause', 'next', 'previous', 'add', 'remove']
    target_occurrence: int | None = None
    track_uid: str | None = None


class JoinBody(BaseModel):
    """A PIN or a QR token, and a nickname."""

    pin: str | None = None
    token: str | None = None
    nickname: str | None = None


class AppliedCommand(BaseModel):
    """How the host device applied one command."""

    seq: int
    result: Literal['ok', 'stale', 'failed']


class ReportBody(BaseModel):
    """The host device's player: applied commands, the queue window, status and position."""

    device_id: str = Field(min_length=1, max_length=64)
    applied: list[AppliedCommand] = Field(default_factory=list)
    queue_offset: int = 0
    queue: list[QueueItem] = Field(default_factory=list, max_length=store.MAX_WINDOW)
    status: Literal['playing', 'paused', 'stopped']
    position_ms: int = Field(default=0, ge=0)


# --- helpers -----------------------------------------------------------------------------------


def _owner_id(auth: dict[str, Any]) -> int:
    """The signed-in user's id; 403 for the system key."""
    user = auth.get('user') if auth.get('type') == 'user' else None
    if not user:
        raise HTTPException(status_code=403, detail='A jam belongs to a person: sign in with your own account')
    return int(user['id'])


def _with_connection[T](work: Callable[[Any], T]) -> T:
    conn = connection()
    try:
        return work(conn)
    finally:
        conn.close()


def _owned(cursor: Any, jam_id: str, owner_id: int) -> dict[str, Any]:
    """The session of `jam_id`: 404 when unknown, 403 when it is another user's."""
    session = store.load_session(cursor, jam_id)
    if not session:
        raise store.not_found()
    if int(session['owner_user_id']) != owner_id:
        raise JamError(403, 'forbidden')
    return session


def _check_owner(jam_id: str, owner_id: int) -> dict[str, Any]:
    def work(conn: Any) -> dict[str, Any]:
        with conn.cursor() as cursor:
            return _owned(cursor, jam_id, owner_id)

    return _with_connection(work)


def qr_url(request: Request, token: str) -> str:
    """The QR address: the Origin of the request, else `public_base_url`, else relative."""
    for base in (request.headers.get('origin'), ConfigStore().get('public_base_url')):
        if not isinstance(base, str) or not base.strip():
            continue
        parts = urlsplit(base.strip())
        if parts.scheme in ('http', 'https') and parts.hostname and parts.username is None:
            return f'{base.strip().rstrip("/")}/jam#t={token}'
    return f'/jam#t={token}'


def _since_unchanged(state_revision: int, since: int | None) -> bool:
    return since is not None and since == state_revision


def _resolve_song(conn: Any, jam_id: str, body: CommandBody) -> dict[str, Any] | None:
    """The library song of an `add`, or None for any other kind and for a repeated key."""
    if body.kind != 'add':
        return None
    with conn.cursor() as cursor:
        if store.existing_command(cursor, jam_id, body.idempotency_key) is not None:
            return None
        if not body.track_uid:
            raise JamError(422, 'track_uid is required')
        song = library.playable_song(cursor, body.track_uid)
    if not song:
        raise JamError(409, 'not_playable')
    return song


def _queue_command(jam_id: str, body: CommandBody, guest: dict[str, Any] | None) -> int:
    settings = jam_settings.current()

    def work(conn: Any) -> int:
        song = _resolve_song(conn, jam_id, body)
        return store.command(
            conn,
            jam_id,
            guest=guest,
            kind=body.kind,
            idempotency_key=body.idempotency_key,
            target_occurrence=body.target_occurrence,
            song=song,
            settings=settings,
            now=utc_now(),
        )

    return _with_connection(work)


# --- owner -------------------------------------------------------------------------------------


@router.post('', status_code=201)
def start_jam(body: StartBody, request: Request, auth: dict = Depends(verify_api_key)):
    """Start a jam on the calling device; 409 `already_active` when the owner has one."""
    owner_id = _owner_id(auth)
    settings = jam_settings.current()
    guest_playback = settings.guest_playback_default if body.guest_playback is None else body.guest_playback

    def work(conn: Any) -> dict[str, Any]:
        started = store.start(
            conn,
            owner_id,
            device_id=body.device_id,
            device_name=body.device_name,
            queue=[item.model_dump() for item in body.queue],
            current_index=body.current_index,
            guest_playback=guest_playback,
            settings=settings,
            now=utc_now(),
        )
        with conn.cursor() as cursor:
            session = store.load_session(cursor, started.jam_id)
            assert session is not None
            state = store.owner_state(cursor, session, utc_now())
        state['qr_url'] = qr_url(request, started.token)
        state['occurrences'] = started.occurrences
        return state

    return _with_connection(work)


@router.get('/active')
def active_jam(device_id: str | None = None, auth: dict = Depends(verify_api_key)):
    """The owner's active jam, with `is_host_device` for `device_id`; 204 when there is none."""
    owner_id = _owner_id(auth)

    def work(conn: Any) -> Any:
        with conn.cursor() as cursor:
            session = store.active_session_of(cursor, owner_id)
            if not session:
                return Response(status_code=204)
            state = store.owner_state(cursor, session, utc_now())
        state['is_host_device'] = bool(device_id) and device_id == session.get('host_device_id')
        return state

    return _with_connection(work)


@router.get('/{jam_id}/state')
def owner_jam_state(jam_id: str, since: int | None = None, auth: dict = Depends(verify_api_key)):
    """The owner's State, or 204 when the revision is still `since`."""
    owner_id = _owner_id(auth)

    def work(conn: Any) -> Any:
        with conn.cursor() as cursor:
            session = _owned(cursor, jam_id, owner_id)
            if _since_unchanged(int(session.get('revision') or 0), since):
                return Response(status_code=204)
            return store.owner_state(cursor, session, utc_now())

    return _with_connection(work)


@router.patch('/{jam_id}')
def update_jam(jam_id: str, body: PatchBody, auth: dict = Depends(verify_api_key)):
    """Switch playback control for guests on or off."""
    owner_id = _owner_id(auth)
    _check_owner(jam_id, owner_id)

    def work(conn: Any) -> dict[str, Any]:
        store.set_guest_playback(conn, jam_id, body.guest_playback)
        with conn.cursor() as cursor:
            session = _owned(cursor, jam_id, owner_id)
            return store.owner_state(cursor, session, utc_now())

    return _with_connection(work)


@router.post('/{jam_id}/invite')
def new_invite(jam_id: str, request: Request, auth: dict = Depends(verify_api_key)):
    """A new PIN and QR token; the old ones stop working. Guests that joined stay."""
    owner_id = _owner_id(auth)
    _check_owner(jam_id, owner_id)
    pin, token = _with_connection(lambda conn: store.new_invite(conn, jam_id, utc_now()))
    return {'pin': pin, 'qr_url': qr_url(request, token)}


@router.delete('/{jam_id}/guests/{guest_id}', status_code=204)
def remove_guest(jam_id: str, guest_id: str, auth: dict = Depends(verify_api_key)):
    """Take a guest out of the jam."""
    owner_id = _owner_id(auth)
    _check_owner(jam_id, owner_id)
    _with_connection(lambda conn: store.remove_guest(conn, jam_id, guest_id, utc_now()))
    return Response(status_code=204)


@router.post('/{jam_id}/end', status_code=204)
def end_jam(jam_id: str, auth: dict = Depends(verify_api_key)):
    """End the jam; also 204 when it already ended. The music on the host plays on."""
    owner_id = _owner_id(auth)
    _check_owner(jam_id, owner_id)
    _with_connection(lambda conn: store.end(conn, jam_id, utc_now()))
    return Response(status_code=204)


@router.post('/{jam_id}/commands', status_code=202)
def owner_command(jam_id: str, body: CommandBody, auth: dict = Depends(verify_api_key)):
    """A command from the owner's other device, as a guest command but never `playback_off`."""
    owner_id = _owner_id(auth)
    _check_owner(jam_id, owner_id)
    return {'seq': _queue_command(jam_id, body, None)}


# --- host device -------------------------------------------------------------------------------


@router.get('/{jam_id}/host/commands')
def host_commands(
    jam_id: str,
    device_id: str = Query(..., min_length=1, max_length=64),
    after: int = 0,
    auth: dict = Depends(verify_api_key),
):
    """The commands the host device has not applied yet, after `after`."""
    owner_id = _owner_id(auth)

    def work(conn: Any) -> dict[str, Any]:
        with conn.cursor() as cursor:
            session = _owned(cursor, jam_id, owner_id)
            if session['status'] != 'active':
                raise store.ended()
            if session.get('host_device_id') != device_id:
                raise JamError(409, 'not_host_device')
            return {'commands': store.host_commands(cursor, jam_id, after), 'status': 'active'}

    return _with_connection(work)


@router.post('/{jam_id}/host/report')
def host_report(jam_id: str, body: ReportBody, auth: dict = Depends(verify_api_key)):
    """The host device's player state; answers the new revision and an occurrence per queue item."""
    owner_id = _owner_id(auth)
    _check_owner(jam_id, owner_id)

    def work(conn: Any) -> dict[str, Any]:
        revision, occurrences = store.report(
            conn,
            jam_id,
            device_id=body.device_id,
            applied=[item.model_dump() for item in body.applied],
            queue_offset=body.queue_offset,
            queue=[item.model_dump() for item in body.queue],
            status=body.status,
            position_ms=body.position_ms,
            now=utc_now(),
        )
        return {'revision': revision, 'occurrences': occurrences}

    return _with_connection(work)


# --- guests ------------------------------------------------------------------------------------


@router.post('/join')
def join_jam(body: JoinBody, request: Request):
    """Join with a PIN or a QR token and a nickname; the secret is given out once."""
    nickname = (body.nickname or '').strip()
    if not 1 <= len(nickname) <= NICKNAME_MAX:
        raise HTTPException(status_code=422, detail='nickname must be 1 to 32 characters')
    pin = body.pin.strip() if body.pin is not None else None
    token = body.token.strip() if body.token else None
    if not pin and not token:
        raise HTTPException(status_code=422, detail='pin or token is required')
    address = client_key(request)
    limits.check_join(address)
    settings = jam_settings.current()
    try:
        jam_id, guest_id, secret = _with_connection(
            lambda conn: store.join(conn, pin=pin, token=token, nickname=nickname, settings=settings, now=utc_now())
        )
    except JamError as exc:
        if exc.status == 404:
            limits.record_wrong_join(address)
        raise
    return {'jam_id': jam_id, 'guest_id': guest_id, 'secret': secret}


@router.get('/{jam_id}/guest/state')
def guest_jam_state(jam_id: str, since: int | None = None, guest: JamGuest = Depends(verify_jam_guest)):
    """A guest's State, or 204 when the revision is still `since`."""
    if _since_unchanged(int(guest.session.get('revision') or 0), since):
        return Response(status_code=204)
    settings = jam_settings.current()

    def work(conn: Any) -> dict[str, Any]:
        with conn.cursor() as cursor:
            return store.guest_state(cursor, guest.session, guest.guest, settings, utc_now())

    return _with_connection(work)


@router.get('/{jam_id}/guest/search')
def guest_search(
    jam_id: str,
    q: str = Query('', max_length=library.MAX_QUERY),
    genre_id: int | None = Query(None, ge=1),
    label_id: int | None = Query(None, ge=1),
    offset: int = Query(0, ge=0, le=library.MAX_OFFSET),
    guest: JamGuest = Depends(verify_jam_guest),
):
    """Songs (form `track` only), 25 per page: the newest without `q`, else every word in title or artist.

    `genre_id` and `label_id` narrow the list (docs/designs/jam-guest-browser/).
    """
    query = q.strip()
    if query and len(query) < library.MIN_QUERY:
        raise HTTPException(status_code=422, detail='q must be empty or 2 or more characters')
    limits.spend(limits.search_limiter, str(guest.guest['id']))

    def work(conn: Any) -> dict[str, Any]:
        with conn.cursor() as cursor:
            rows = library.search(cursor, query, genre_id=genre_id, label_id=label_id, offset=offset)
            queued = store.queued_track_uids(cursor, jam_id)
        return {
            'results': [
                {
                    'track_uid': row['track_uid'],
                    'title': row.get('title') or '',
                    'artist': row.get('artist') or '',
                    'duration': int(row['duration_secs']) if row.get('duration_secs') is not None else None,
                    'cover_url': jam_state.track_cover_url(jam_id, row['track_uid']),
                    'in_queue': row['track_uid'] in queued,
                }
                for row in rows
            ],
            'next_offset': library.next_offset(offset, len(rows)),
        }

    return _with_connection(work)


@router.get('/{jam_id}/guest/facets')
def guest_facets(jam_id: str, guest: JamGuest = Depends(verify_jam_guest)):
    """The genres and labels a guest can filter on, each with its number of songs."""
    del jam_id  # verify_jam_guest already checked that the guest belongs to this jam
    limits.spend(limits.search_limiter, str(guest.guest['id']))

    def work(conn: Any) -> dict[str, Any]:
        with conn.cursor() as cursor:
            return library.facets(cursor)

    return _with_connection(work)


@router.post('/{jam_id}/guest/commands', status_code=202)
def guest_command(jam_id: str, body: CommandBody, guest: JamGuest = Depends(verify_jam_guest)):
    """A guest's command for the host device; a repeated idempotency key returns the first seq."""
    if body.kind == 'add':
        limits.spend(limits.add_limiter, str(guest.guest['id']))
    return {'seq': _queue_command(jam_id, body, guest.guest)}


@router.post('/{jam_id}/guest/leave', status_code=204)
def guest_leave(jam_id: str, request: Request):
    """The guest leaves; the secret stops working. Also 204 after the jam ended."""
    found = check_guest(jam_id, request.headers.get('x-jam-guest'), allow_ended=True)
    _with_connection(lambda conn: store.remove_guest(conn, jam_id, str(found.guest['id']), utc_now(), ended_ok=True))
    return Response(status_code=204)


def _cover_response(cover_art: str | None) -> Response:
    image = library.fetch_cover(cover_art) if cover_art else None
    if not image:
        raise HTTPException(status_code=404, detail='not_found')
    content, content_type = image
    return Response(content=content, media_type=content_type, headers={'Cache-Control': 'private, max-age=3600'})


@router.get('/{jam_id}/guest/cover/t/{track_uid:path}')
def guest_track_cover(jam_id: str, track_uid: str, _guest: JamGuest = Depends(verify_jam_guest_for_cover)):
    """The cover of a search result."""

    def work(conn: Any) -> str | None:
        with conn.cursor() as cursor:
            return library.cover_art_of_track(cursor, track_uid)

    return _cover_response(_with_connection(work))


@router.get('/{jam_id}/guest/cover/{occurrence}')
def guest_cover(jam_id: str, occurrence: int, _guest: JamGuest = Depends(verify_jam_guest_for_cover)):
    """The cover of a song in the jam queue."""

    def work(conn: Any) -> str | None:
        with conn.cursor() as cursor:
            row = store.queue_row(cursor, jam_id, occurrence)
        return row.get('cover_art') if row else None

    return _cover_response(_with_connection(work))
