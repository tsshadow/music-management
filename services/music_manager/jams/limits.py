"""The rate limits of a jam, in memory per process (docs/designs/jam/technical.md, Authentication).

music-manager runs as one container, as for the login limits in `rate_limit`. A wrong PIN or
token counts against the caller's address and against the whole server; a search and an add
count against the guest.
"""

from __future__ import annotations

from fastapi import HTTPException

from services.music_manager.rate_limit import SlidingWindowRateLimiter, register_limiter

JOIN_PER_ADDRESS = 5
JOIN_PER_SERVER = 200
SEARCH_PER_GUEST = 30
ADD_PER_GUEST = 10

join_address_limiter = register_limiter(SlidingWindowRateLimiter(JOIN_PER_ADDRESS, 60))
join_server_limiter = register_limiter(SlidingWindowRateLimiter(JOIN_PER_SERVER, 3600))
search_limiter = register_limiter(SlidingWindowRateLimiter(SEARCH_PER_GUEST, 60))
add_limiter = register_limiter(SlidingWindowRateLimiter(ADD_PER_GUEST, 60))

SERVER_KEY = '*'


def _too_many(retry_after: int) -> HTTPException:
    return HTTPException(status_code=429, detail='too_many_requests', headers={'Retry-After': str(retry_after)})


def check_join(address: str) -> None:
    """429 when this address or the whole server has used up its wrong joins."""
    blocked_here, wait_here = join_address_limiter.blocked(address)
    blocked_all, wait_all = join_server_limiter.blocked(SERVER_KEY)
    if blocked_here or blocked_all:
        raise _too_many(max(wait_here, wait_all))


def record_wrong_join(address: str) -> None:
    """Count one wrong PIN or token from `address`."""
    join_address_limiter.register_attempt(address)
    join_server_limiter.register_attempt(SERVER_KEY)


def spend(limiter: SlidingWindowRateLimiter, guest_id: str) -> None:
    """Count one search or add of `guest_id`, or 429 when the guest has none left."""
    blocked, wait = limiter.blocked(guest_id)
    if blocked:
        raise _too_many(wait)
    limiter.register_attempt(guest_id)
