"""The worker side of "Nu checken": run queued check requests while waiting between rounds.

A worker sleeps a whole sweep interval (15 minutes by default) between rounds. Instead of one
long sleep it now waits in slices of ``POLL_SECONDS`` and, after each slice, runs every queued
request for its own sources. A request that arrives during a round waits for the round to end.

A request is one account, checked outside its schedule: the downloaders already skip the
cooldown when an account is named. The source's backoff still applies. A parked source does not
run the request; it ends as ``skipped`` with the time left, so a click can never be the request
that turns a 429 into a ban.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Iterable

from services.downloader import shutdown
from services.downloader.check_requests import DONE, FAILED, SKIPPED

POLL_SECONDS = 15


def _cooldown_remaining(source: str) -> int:
    """Seconds the source is still parked for, from the stored backoff."""
    from services.downloader.rate_state import RateState
    from services.downloader.settings_store import load_timing_for

    return RateState(source, load_timing_for(source)).cooldown_remaining()


def serve(
    steps: Iterable[str],
    store,
    run: Callable[[str, str], None],
    cooldown_remaining: Callable[[str], int] = _cooldown_remaining,
) -> int:
    """Run every queued request for `steps`; return how many were claimed.

    `run(source, account)` is the downloader for one account. A failure ends that request as
    ``failed`` with the error and goes on with the next one.
    """
    sources = list(steps)
    handled = 0
    while not shutdown.is_requested():
        try:
            request = store.claim(sources)
        except Exception as exc:  # noqa: BLE001 - a database hiccup must not end the worker loop
            logging.warning('Could not read the check requests: %s', exc)
            return handled
        if request is None:
            return handled
        handled += 1
        _run_one(request, store, run, cooldown_remaining)
    return handled


def _run_one(request, store, run, cooldown_remaining) -> None:
    """Run one claimed request and write its outcome."""
    try:
        remaining = cooldown_remaining(request.source)
    except Exception:  # noqa: BLE001 - no backoff state means nothing is parked
        remaining = 0
    if remaining > 0:
        logging.info(
            'Check of %s %s skipped: the source is parked for %ds.', request.source, request.account, remaining
        )
        store.finish(request.id, SKIPPED, f'parked:{remaining}')
        return
    logging.info('Checking %s %s now, as asked in Beheer > Bronnen.', request.source, request.account)
    try:
        run(request.source, request.account)
    except Exception as exc:  # noqa: BLE001 - reported on the request, the loop goes on
        logging.warning('Check of %s %s failed: %s', request.source, request.account, exc)
        store.finish(request.id, FAILED, str(exc))
        return
    store.finish(request.id, DONE)


def wait_serving(
    seconds: int,
    steps: Iterable[str],
    store,
    run: Callable[[str, str], None],
    poll_seconds: int = POLL_SECONDS,
    clock: Callable[[], float] = time.monotonic,
) -> bool:
    """Wait `seconds`, running check requests every `poll_seconds`. True when a shutdown came."""
    sources = list(steps)
    deadline = clock() + seconds
    while True:
        serve(sources, store, run)
        left = deadline - clock()
        if left <= 0:
            return shutdown.is_requested()
        if shutdown.wait(min(poll_seconds, left)):
            return True
