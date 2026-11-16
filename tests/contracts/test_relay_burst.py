"""
LMS rating relay, burst case (issue #258).

Five ratings of one track, sent back to back: the last one must reach music-manager's
`rating_tracks` within seconds. On production the last rating of such a burst once waited about
2.5 minutes for a later wake of LMS's outbox relay. Back to back, most ratings are queued while the
relay still waits for music-manager's answer to the one before, which is the path under suspicion.

To measure rather than test, raise the rounds and print the times:
`MUMA_BURST_ROUNDS=10 pytest tests/contracts/test_relay_burst.py -s` against a running test stack.
"""

import os
import time

from test_listen_scrobble_flow import (  # noqa: F401 (reused fixtures)
    scanned_into_music_manager,
    song_id,
)
from test_lms_subsonic_contract import (  # noqa: F401 (reused fixtures)
    admin_credentials,
    expected_track,
    media_library,
)
from test_relay_outbox_outage import (
    _fixture_track_rated,
    _issue_admin_token,
    _query_track_ratings,
    _signed_rating,
)

ROUNDS = int(os.environ.get("MUMA_BURST_ROUNDS", "3"))
# On the test stack the last rating lands in about 0.1 to 0.3 s.
MAX_SECONDS = 10
# How long a round waits for a late rating, so a failure says how late it was.
GIVE_UP_SECONDS = 300
# Each round ends on another value than the round before, so its arrival can be seen.
BURSTS = [[2, 3, 4, 5, 3], [5, 4, 3, 2, 4], [1, 2, 3, 4, 2], [3, 5, 1, 4, 5], [4, 3, 2, 5, 1]]


def _seconds_until(username, entity_id, stars):
    """Polls `rating_tracks` until the track holds `stars`; None when it does not in time."""
    started = time.time()
    while time.time() < started + GIVE_UP_SECONDS:
        if _query_track_ratings(username).get(entity_id) == stars:
            return round(time.time() - started, 2)
        time.sleep(0.1)
    return None


def test_the_last_rating_of_a_burst_arrives_within_seconds(admin_credentials, song_id, scanned_into_music_manager):
    username, password = admin_credentials
    _issue_admin_token(username, password)
    # Differs from what music-manager holds, and from the end of the first burst.
    start = 2 if 1 in _query_track_ratings(username).values() else 1
    entity_id = _fixture_track_rated(username, song_id, start)

    results = []
    for round_ in range(ROUNDS):
        stars = BURSTS[round_ % len(BURSTS)]
        for value in stars:
            _signed_rating(username, song_id, value)
        sent = time.strftime("%H:%M:%S", time.gmtime())
        took = _seconds_until(username, entity_id, stars[-1])
        results.append((sent, stars[-1], took))
        print(f"round {round_ + 1}: last rating {stars[-1]} sent {sent} UTC, arrived after {took} s")

    late = [r for r in results if r[2] is None or r[2] > MAX_SECONDS]
    assert not late, f"the last rating of a burst arrived late (UTC sent, stars, seconds): {late}"
