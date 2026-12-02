"""`verify_jam_guest`: who a guest is, from `X-Jam-Guest: <guest_id>.<secret>`.

The secret works only on `/api/jams/{jam_id}/guest/*` of its own jam, and stops when the guest
is removed or leaves. `verify_api_key` and the LMS proxy never accept it. A header and not a
cookie, so there is no CSRF surface. The two cover paths also take it as the query parameter
`g`, because an `<img>` cannot send a header.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import Header, HTTPException, Query

from services.music_manager import database
from services.music_manager.jams import state as jam_state
from services.music_manager.jams import store, tokens


@dataclass
class JamGuest:
    """A checked guest and the session row of their jam."""

    guest: dict[str, Any]
    session: dict[str, Any]


def connection() -> Any:
    """A pooled connection, or 503 when there is none."""
    conn = database.get_db_connection()
    if not conn:
        raise HTTPException(status_code=503, detail='Database unavailable')
    return conn


def _unauthorized() -> HTTPException:
    return HTTPException(status_code=401, detail='unauthorized')


def check_guest(jam_id: str, credential: str | None, *, allow_ended: bool = False) -> JamGuest:
    """The guest of this credential in this jam: 401 when it is wrong or removed, 410 when the jam ended."""
    parsed = tokens.split_guest_credential(credential)
    if not parsed:
        raise _unauthorized()
    guest_id, secret = parsed
    conn = connection()
    try:
        with conn.cursor() as cursor:
            guest = store.load_guest(cursor, guest_id)
            if (
                not guest
                or guest['jam_id'] != jam_id
                or guest.get('removed_at') is not None
                or not tokens.matches(secret, guest.get('secret_hash'))
            ):
                raise _unauthorized()
            session = store.load_session(cursor, jam_id)
            if not session:
                raise _unauthorized()
            if session['status'] != 'active' and not allow_ended:
                raise HTTPException(status_code=410, detail='ended')
            store.touch_guest(cursor, guest, jam_state.utc_now())
        conn.commit()
    finally:
        conn.close()
    return JamGuest(guest=guest, session=session)


def verify_jam_guest(jam_id: str, x_jam_guest: str | None = Header(None)) -> JamGuest:
    """FastAPI dependency for the guest routes: the header only."""
    return check_guest(jam_id, x_jam_guest)


def verify_jam_guest_for_cover(
    jam_id: str, x_jam_guest: str | None = Header(None), g: str | None = Query(None)
) -> JamGuest:
    """FastAPI dependency for the two cover routes: the header, else the query parameter `g`."""
    return check_guest(jam_id, x_jam_guest or g)
