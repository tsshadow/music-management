"""HTTP surface for the personalized feeds: the radar, the daily mix, the
listener's own taste profile, and the exclusions that shape it.

Auth is the canonical users.verify_api_key: a user key resolves its own
username and can never read or write anyone else's; the system key must say
whose feed it is asking for. See docs/designs/feeds/technical.md, "API
Contract", for the binding shape of every response below.
"""

import hashlib
from datetime import datetime
from typing import Any, Literal, cast

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel

from services.common.config_store import ConfigStore as Settings
from services.music_manager.database import get_db_connection
from services.music_manager.feeds import user_mixes
from services.music_manager.feeds.build import (
    CLASSIC_TITLE,
    DUTCH_BAND_TITLE,
    build_feed,
    describe_feed,
    resolve_profile,
)
from services.music_manager.feeds.old_hits import (
    OLD_HITS_SLUG,
    OLD_HITS_SUBTITLE,
    OLD_HITS_TITLE,
)
from services.music_manager.feeds.old_hits import SETTINGS as OLD_HITS_SETTINGS
from services.music_manager.feeds.old_hits import parse_config as parse_old_hits_config
from services.music_manager.feeds.old_hits_build import build_old_hits
from services.music_manager.feeds.policy import (
    FEED_SIZE_SETTING,
    HARDNESS_EDGES_SETTING,
    OLDER_MIN_RATING_SETTING,
    POLICIES,
    RECENT_PERCENT_SETTING,
    RECENT_WINDOW_SETTING,
    STARTING_GENRES_SETTING,
    parse_feed_size,
    parse_hardness_edges,
    parse_older_min_rating,
    parse_recent_share,
    parse_recent_window_days,
    parse_starting_genres,
    resize,
    with_recent_split,
)
from services.music_manager.feeds.queries import exclusions_query, genre_hardness_digest_query
from services.music_manager.feeds.snapshot import (
    LIST_SLUG,
)
from services.music_manager.feeds.snapshot import (
    delete_user as delete_user_snapshots,
)
from services.music_manager.feeds.snapshot import (
    extend as extend_snapshot,
)
from services.music_manager.feeds.snapshot import (
    serve as serve_snapshot,
)
from services.music_manager.identity import canonical_username
from services.music_manager.library_paths import relative_path
from services.music_manager.routers.users import verify_api_key

router = APIRouter(tags=['feeds'])
settings = Settings()

# Every policy currently agrees on this window (FeedPolicy's own default); the
# standalone profile view has no per-feed policy of its own to read it from.
PROFILE_WINDOW_DAYS = POLICIES['release-radar'].profile_window_days
# `list_body` resolves the profile once for every policy on the strength of that
# agreement; a policy that ever wanted its own window would silently be described
# from the wrong one, so the assumption fails at import rather than in a listing.
_disagreeing = [slug for slug, policy in POLICIES.items() if policy.profile_window_days != PROFILE_WINDOW_DAYS]
if _disagreeing:
    raise RuntimeError(f'feeds policies disagree on profile_window_days: {_disagreeing}')

# The fields /api/library/advanced already returns for a track, in the order
# the API Contract table documents them, plus the two fields a feed adds.
_TRACK_FIELDS = (
    'id',
    'title',
    'artist',
    'label',
    'genres',
    'duration_secs',
    'bpm',
    'bpm_approximate',
    'release_date',
    'file_path',
)


def _resolve_username(auth: dict, username: str | None) -> str:
    """A user key is always about its own account -- a `username` it passes is
    ignored, never honoured. Only the system key may ask for someone else's."""
    if auth.get('type') == 'system':
        if not username:
            raise HTTPException(status_code=400, detail='username is required for the system key')
        return _canonical(username)
    return auth['user']['username']


def _canonical(username: str) -> str:
    """The account's own spelling of a name the system key sent.

    The spelling is part of the feed, not just a lookup key: the daily picks are seeded on
    it (feeds/scoring.py), so "User" and "user" were two different mixes for one listener
    (docs/bug-reports/074-login-case-forks-user-identity.md). A database that does not
    answer leaves the name as sent -- the build that follows needs the database anyway.
    """
    conn = get_db_connection()
    if not conn:
        return username
    try:
        with conn.cursor() as cursor:
            return canonical_username(cursor, username) or username
    finally:
        conn.close()


def _starting_genres() -> list[str] | None:
    """The configured fallback genres, or None when nothing is configured."""
    return parse_starting_genres(settings.get(STARTING_GENRES_SETTING))


def _hardness_edges() -> tuple[tuple[float, float], str]:
    """The configured (soft/mid, mid/hard) band edges, and 'setting'|'default' for
    whether `feeds_hardness_edges` actually supplied them."""
    return parse_hardness_edges(settings.get(HARDNESS_EDGES_SETTING))


def _feed_size() -> int:
    """The configured feed length (`feeds_size`), or the default for anything unusable."""
    return parse_feed_size(settings.get(FEED_SIZE_SETTING))


def _recent_split() -> tuple[float, int, int]:
    """The configured recent/older split of the daily mixes (bug report 131): the
    recent share, the recent window in days and the older half's minimum rating."""
    return (
        parse_recent_share(settings.get(RECENT_PERCENT_SETTING)),
        parse_recent_window_days(settings.get(RECENT_WINDOW_SETTING)),
        parse_older_min_rating(settings.get(OLDER_MIN_RATING_SETTING)),
    )


def _old_hits_config(size: int):
    """The "Oude hitjes" settings (`old_hits_*`, group Feeds) at `size` places."""
    return parse_old_hits_config(settings.get, size)


#: The feeds every listener has and nobody edits: listed first, before the listener's own mixes.
FIXED_SLUGS = ('release-radar', 'daily-mix')


def _resolve(conn, username: str, slug: str):
    """`(policy, mix)` for one of this listener's feeds, sized and with the mix's own
    overrides; `(None, None)` when the listener has no feed of that slug.

    A fixed feed (`FIXED_SLUGS`) has no mix. Any other slug is one of the listener's own
    rows (docs/designs/custom-daily-mixes/): a built-in mix slug the listener deleted is
    unknown to them, as any other slug is.
    """
    if slug in FIXED_SLUGS:
        return _sized(POLICIES[slug]), None
    mix = user_mixes.get_mix(conn, username, slug)
    if mix is None:
        return None, None
    return user_mixes.apply_overrides(_sized(user_mixes.base_policy(mix)), mix.params), mix


def _sized(policy):
    """`policy` at the configured length and, for a daily mix that splits, the configured
    recent/older split -- every build goes through this, so the settings and not the
    `FeedPolicy` defaults decide how long a feed is and how much of it is recent."""
    return with_recent_split(resize(policy, _feed_size()), *_recent_split())


#: Snapshot fields kept for the continuation and never sent to a client.
_STORED_ONLY = frozenset({'exhausted', 'reserve'})

#: The longest a feed's stored list grows to through continuations in one day:
#: five pages at the default length, at most four extra builds per feed per day.
MAX_FEED_LENGTH = 500


def _genre_hardness_digest(conn) -> tuple:
    """`(scored genres, checksum)` over `rules_genres.hardness` -- changes on any edit."""
    with conn.cursor() as cursor:
        cursor.execute(genre_hardness_digest_query())
        row = cursor.fetchone() or {}
    return (int(row.get('genres') or 0), int(row.get('checksum') or 0))


def params_key(conn, username: str, slug: str) -> str:
    """A digest of everything a snapshot of `(username, slug)` is built under.

    Stored beside each snapshot; a snapshot whose key differs from the current one is
    stale whatever its age. It covers the settings (the hardness edges, the starting
    genres, the feed length and the daily mixes' recent/older split), for the spectrum mixes and the listing the curated per-genre hardness, and
    the listener's own exclusions -- so an admin who moves the edges, a curator who
    re-scores a genre and a listener who excludes an artist all see the change on the
    next read, not tomorrow. The exclusions are in here, and not only handled by
    `delete_user_snapshots`, because a build already running when the exclusion lands
    would otherwise write a row from the old ones that nothing ages. Callers compute
    the key *before* the build for the same reason. Anything new that shapes a build
    belongs in here.
    """
    edges, edges_source = _hardness_edges()
    exclusions = sorted((row['entity_type'], row['entity_name']) for row in _exclusion_rows(conn, username))
    # The listing describes every mix; a mix's own key covers its own row (issue #273).
    if slug == LIST_SLUG:
        mixes = user_mixes.list_mixes(conn, username)
        mix_part: tuple = user_mixes.digest(mixes)
        hardness_dependent = True
    elif slug in FIXED_SLUGS:
        mix_part, hardness_dependent = (), False
    else:
        mix = user_mixes.get_mix(conn, username, slug)
        mix_part = user_mixes.digest([mix]) if mix else ()
        hardness_dependent = bool(mix and mix.kind == user_mixes.KIND_BAND)
    hardness = _genre_hardness_digest(conn) if hardness_dependent else None
    parts: tuple = (
        sorted(_starting_genres() or []),
        edges,
        edges_source,
        exclusions,
        hardness,
        _feed_size(),
        _recent_split(),
    )
    if mix_part:
        # Only a listener's own mix carries this, so the fixed feeds' keys stay as they were.
        parts = (*parts, mix_part)
    if slug == OLD_HITS_SLUG:
        # Only this feed's key moves with its own settings; the daily mixes' keys stay as they were.
        parts = (*parts, tuple(str(settings.get(key)) for key in OLD_HITS_SETTINGS))
    material = repr(parts)
    return hashlib.sha256(material.encode('utf-8')).hexdigest()[:32]


def _track_view(track: dict) -> dict:
    view = {field: track.get(field) for field in _TRACK_FIELDS}
    # What a client hands to LMS's getSongsByPath to turn this into something playable. The
    # absolute `file_path` beside it is muma's own spelling (/mnt/music/...), which names a
    # file LMS does not have -- see library_paths.relative_path.
    view['library_path'] = relative_path(track.get('file_path'))
    view['bucket'] = track.get('bucket')
    view['reason'] = track.get('reason')
    # The song this track stands for (None for an ungrouped track): what a continuation
    # compares against, so "Meer laden" never repeats a song under another version's id.
    view['work_id'] = track.get('work_id')
    return view


def _rows(conn, sql: str, params=None) -> list[dict]:
    with conn.cursor() as cursor:
        cursor.execute(sql, params)
        return list(cursor.fetchall())


def _exclusion_rows(conn, username: str) -> list[dict]:
    sql, params = exclusions_query(username)
    return _rows(conn, sql, params)


def _affinities(values: dict[str, float]) -> list[dict]:
    return [
        {'name': name, 'affinity': affinity}
        for name, affinity in sorted(values.items(), key=lambda item: (-item[1], item[0]))
    ]


def _fallback_title(policy) -> str:
    """A name for a feed with no listener in mind at all.

    Reached only when the caller is a system key that named no `username` -- there
    is no profile to resolve, so nothing here calls `describe_feed`, but the
    spectrum mixes' and the classic mix's Dutch names are static and do not need
    one either.
    """
    if policy.hardness_band:
        return DUTCH_BAND_TITLE.get(policy.hardness_band, policy.slug)
    if policy.rotate == 'artist':
        return 'Artiestmix'
    if policy.rotate == 'label':
        return 'Labelmix'
    if policy.slug == 'release-radar':
        return 'Release Radar'
    if policy.slug == 'daily-mix':
        return CLASSIC_TITLE
    if policy.slug == OLD_HITS_SLUG:
        return OLD_HITS_TITLE
    return policy.slug


#: The rotating mixes' titles when no artist or label qualifies today (build._describe).
_ROTATION_FALLBACK_TITLES = frozenset({'Artiestmix', 'Labelmix'})


def _display(mix, info: dict) -> dict:
    """The title and subtitle a tile shows for a listener's mix, from what the build said.

    docs/designs/custom-daily-mixes/technical.md, "Listing entry": a band mix and Oude hitjes
    are called by their own name; a rotating mix by today's artist or label, with its name
    under it.
    """
    if mix is None:
        return {'title': info.get('title'), 'subtitle': info.get('subtitle')}
    if mix.kind in (user_mixes.KIND_ARTIST, user_mixes.KIND_LABEL):
        chosen = info.get('title')
        if not chosen or chosen in _ROTATION_FALLBACK_TITLES:
            return {'title': mix.name, 'subtitle': None}
        return {'title': chosen, 'subtitle': mix.name}
    if mix.kind == user_mixes.KIND_OLD_HITS:
        return {'title': mix.name, 'subtitle': OLD_HITS_SUBTITLE}
    return {'title': mix.name, 'subtitle': info.get('subtitle')}


def _mix_fields(mix, policy, edges: tuple[float, float]) -> dict:
    """The editable part of a listing entry; the fixed feeds carry nulls."""
    if mix is None:
        return {'kind': None, 'name': None, 'position': None, 'editable': False, 'params': None, 'defaults': None}
    sized = _sized(user_mixes.base_policy(mix))
    return {
        'kind': mix.kind,
        'name': mix.name,
        'position': mix.position,
        'editable': True,
        'params': mix.params,
        'defaults': user_mixes.defaults(mix, sized, edges),
    }


def _seed_mixes() -> list:
    """The six starting mixes, for a listing with no listener to look them up for."""
    return [
        user_mixes.UserMix(slug=slug, kind=kind, name=name, position=position, params=dict(params))
        for position, (slug, kind, name, params) in enumerate(user_mixes.SEED)
    ]


def list_body(conn, username: str | None, now: datetime) -> dict:
    """The `GET /api/feeds` body: the fixed feeds, then the listener's own mixes, each with a
    title and subtitle and, for a mix, what the editor needs.

    One `resolve_profile` for every entry -- every policy shares `profile_window_days`,
    and resolving it per policy was most of what this listing cost. `conn` may be
    None only when there is no listener (`username` None): the six starting mixes are
    listed then, not editable, and the titles fall back to their generic spellings rather
    than the endpoint failing.
    """
    starting_genres = _starting_genres()
    edges, edges_source = _hardness_edges()
    size = _feed_size()
    resolution = None
    if conn and username:
        resolution = resolve_profile(conn, username, PROFILE_WINDOW_DAYS, now, starting_genres)
        mixes = user_mixes.list_mixes(conn, username)
    else:
        mixes = _seed_mixes()
    entries: list[tuple[Any, user_mixes.UserMix | None]] = [(_sized(POLICIES[slug]), None) for slug in FIXED_SLUGS]
    entries += [(user_mixes.apply_overrides(_sized(user_mixes.base_policy(mix)), mix.params), mix) for mix in mixes]
    feeds = []
    for policy, mix in entries:
        if policy.slug == OLD_HITS_SLUG:
            # Static: nothing about this feed's name depends on the listener's profile.
            info: dict = {'title': OLD_HITS_TITLE, 'subtitle': OLD_HITS_SUBTITLE}
        elif resolution is not None:
            info = describe_feed(
                conn,
                cast(str, username),  # resolution is only set for a listener
                policy,
                now,
                starting_genres,
                hardness_edges=edges,
                hardness_edges_source=edges_source,
                resolution=resolution,
            )
        else:
            info = {'title': _fallback_title(policy), 'subtitle': None}
        fields = _mix_fields(mix, policy, edges)
        if resolution is None:
            fields['editable'] = False
        feeds.append(
            {
                'slug': policy.slug,
                'size': size,
                'window_days': policy.release_window_days,
                **_display(mix, info),
                **fields,
            }
        )
    return {'feeds': feeds, 'limit': user_mixes.MAX_MIXES}


def feed_body(conn, username: str, policy, now: datetime, mix=None) -> dict:
    """The `GET /api/feeds/{slug}` body for one policy, built live; `mix` is the listener's
    row it came from, which names it."""
    if policy.slug == OLD_HITS_SLUG:
        feed = build_old_hits(conn, username, now, _old_hits_config(policy.size))
        return _named(_body(feed, policy, now), mix)
    kwargs: dict[str, Any] = {}
    starting_genres = _starting_genres()
    if starting_genres:
        kwargs['starting_genres'] = starting_genres
    if policy.hardness_band:
        edges, edges_source = _hardness_edges()
        kwargs['hardness_edges'] = edges
        kwargs['hardness_edges_source'] = edges_source

    if policy.recent_share is not None:
        # A split daily mix ranks MAX_FEED_LENGTH places in the same build and stores the
        # rest as `reserve` (issue #137): its two samples are the expensive part, and
        # "Meer laden" then serves from the row instead of sampling again.
        kwargs['reserve_size'] = MAX_FEED_LENGTH

    feed = build_feed(conn, username, policy, now, **kwargs)
    return _named(_body(feed, policy, now), mix)


def _named(body: dict, mix) -> dict:
    """`body` with the title and subtitle the listener's mix shows (`_display`)."""
    if mix is not None:
        body.update(_display(mix, body))
    return body


def _body(feed, policy, now: datetime) -> dict:
    """A built `Feed` as the response body (and the snapshot row) of `GET /api/feeds/{slug}`."""
    body = {
        'slug': feed.slug,
        'state': feed.state,
        'scope': feed.scope,
        'generated_at': now.isoformat(),
        'tracks': [_track_view(track) for track in feed.tracks] if feed.state == 'ok' else [],
        'funnel': feed.funnel,
        'title': feed.title,
        'subtitle': feed.subtitle,
        'hardness_band': list(feed.hardness_band) if feed.hardness_band else None,
        'hardness_edges_source': feed.hardness_edges_source,
        'hardness_source_counts': feed.hardness_source_counts,
        'hardness_percentiles': feed.hardness_percentiles,
        'relaxed_to': feed.relaxed_to,
        'filled_from_unknown': feed.filled_from_unknown,
        # How many tracks came from the recent and the older half (bug report 131); None
        # for release-radar and the artist mix, which do not split.
        'pool_counts': feed.pool_counts,
        # Stored, never sent (`get_feed` strips it): whether a bigger build could find more.
        'exhausted': _ran_out(feed.tracks, feed.funnel, policy.size),
    }
    reserve = feed.reserve
    if reserve is not None:
        # Stored, never sent either: the continuation's tracks, already ranked.
        body['reserve'] = [_track_view(track) for track in reserve] if feed.state == 'ok' else []
        body['exhausted'] = not body['reserve']
    return body


def _ran_out(tracks: list, funnel: dict, size: int) -> bool:
    """Whether a build used every candidate it had: it came out short of `size` and the
    quota could not even hand out `size` places. Short only because the per-artist cap
    removed a few is not running out -- a bigger build may still find more -- so that
    feed stays continuable. Saves the continuation build (up to ~20 s) that would only
    find out the same thing."""
    return len(tracks) < size and int(funnel.get('allocated') or 0) < size


def snapshot_body(conn, username: str, slug: str) -> dict:
    """What the `feeds-refresh` thread stores for one key: the listing for
    `LIST_SLUG`, the full-size feed for a policy slug. Same functions the request
    path uses, so a warm row and a live answer can never differ."""
    now = datetime.now()
    if slug == LIST_SLUG:
        return list_body(conn, username, now)
    policy, mix = _resolve(conn, username, slug)
    if policy is None:
        raise LookupError(f'{username} has no feed {slug}')
    return feed_body(conn, username, policy, now, mix)


def snapshot_slugs(conn, username: str) -> list[str]:
    """Every key the refresh thread keeps warm for one listener: the listing, the fixed
    feeds and the listener's own mixes."""
    return [LIST_SLUG, *FIXED_SLUGS, *(mix.slug for mix in user_mixes.list_mixes(conn, username))]


@router.get('')
@router.get('/')
def list_feeds(response: Response, username: str | None = None, auth: dict = Depends(verify_api_key)):
    """Every feed slug this caller may ask for, with a title and subtitle to show
    before it has even been built.

    A system key may look this up for a specific listener via `?username=`, the same
    optional-but-honoured parameter `GET /api/feeds/{slug}` requires; without one
    (or for a user key, always its own) the title/subtitle for the personalised
    slugs -- the rotating artist/label mixes, the spectrum's actual hardness numbers
    -- fall back to a generic description rather than failing the whole listing.

    Answered from the day's snapshot when there is one; `X-MuMa-Feed-Source` says
    which it was.
    """
    resolved = username if auth.get('type') == 'system' else auth['user']['username']

    conn = get_db_connection() if resolved else None
    now = datetime.now()
    try:
        if not conn:
            body, source = list_body(None, None, now), 'live'
        else:
            assert resolved  # a connection is only opened for a listener
            body, source = serve_snapshot(
                conn,
                resolved,
                LIST_SLUG,
                now,
                params_key(conn, resolved, LIST_SLUG),
                lambda: list_body(conn, resolved, now),
            )
    finally:
        if conn:
            conn.close()
    response.headers['X-MuMa-Feed-Source'] = source
    return body


@router.get('/profile')
def get_profile(username: str | None = None, auth: dict = Depends(verify_api_key)):
    """The listener's taste profile the feeds are built from: top artists, labels and genres, and their exclusions."""
    resolved = _resolve_username(auth, username)
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail='Database connection failed')
    try:
        excluded = _exclusion_rows(conn, resolved)
        # The same resolution build_feed runs, so what this reports always
        # explains the feed the listener actually gets.
        profile = resolve_profile(conn, resolved, PROFILE_WINDOW_DAYS, datetime.now(), _starting_genres()).profile
    finally:
        conn.close()
    return {
        'scope': profile.scope,
        'distinct_tracks': profile.distinct_tracks,
        'artists': _affinities(profile.artists),
        'labels': _affinities(profile.labels),
        'genres': _affinities(profile.genres),
        'excluded': [{'entity_type': row['entity_type'], 'entity_name': row['entity_name']} for row in excluded],
    }


class ExclusionUpdate(BaseModel):
    """The body of PUT /profile/exclusions: one artist, label or genre to leave out of the feeds, or to bring back."""

    entity_type: Literal['artist', 'label', 'genre']
    entity_name: str
    excluded: bool


@router.put('/profile/exclusions')
def update_exclusion(payload: ExclusionUpdate, username: str | None = None, auth: dict = Depends(verify_api_key)):
    """Leave an artist, label or genre out of the listener's feeds, or bring it back, and drop the stored feeds."""
    resolved = _resolve_username(auth, username)
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail='Database connection failed')
    entity_name = payload.entity_name.strip().lower()
    try:
        with conn.cursor() as cursor:
            if payload.excluded:
                cursor.execute(
                    'INSERT IGNORE INTO feeds_profile_exclusions (username, entity_type, entity_name) '
                    'VALUES (%s, %s, %s)',
                    (resolved, payload.entity_type, entity_name),
                )
            else:
                cursor.execute(
                    'DELETE FROM feeds_profile_exclusions '
                    'WHERE username = %s AND entity_type = %s AND entity_name = %s',
                    (resolved, payload.entity_type, entity_name),
                )
        conn.commit()
        # The snapshots were built from a profile this exclusion has just changed;
        # the next read rebuilds rather than serving a mix the entity still shapes.
        delete_user_snapshots(conn, resolved)
    finally:
        conn.close()
    return {'status': 'ok'}


def _can_grow(body: dict) -> bool:
    """Whether a stored feed may still be continued: built `ok`, not yet found
    exhausted, and short of `MAX_FEED_LENGTH`."""
    return body.get('state') == 'ok' and not body.get('exhausted') and len(body.get('tracks') or []) < MAX_FEED_LENGTH


def continuation(conn, username: str, policy, now: datetime, stored: dict, wanted: int) -> dict | None:
    """`stored` grown to at least `wanted` tracks where the feed allows, or None for no change.

    docs/designs/feed-length/technical.md, "Continuation". The feed is built again with
    more places -- the same ranker, profile, exclusions, quota and per-song collapse -- and
    every track whose song is already stored is dropped; what is left is appended in the
    build's order. A superset build rather than "the rest of the first build" because the
    quota is allocated over the number of places: a 200-place feed is not a 100-place feed
    with 100 appended, and filtering by song keeps the first page exactly as it was.

    A build that ran out of candidates (`_ran_out`), or found nothing new, marks the result
    `exhausted`, and nothing will try again today.

    A row that carries a `reserve` (a split daily mix, issue #137) builds nothing: the next
    places come off the reserve, which the day's build already ranked for
    `MAX_FEED_LENGTH` places -- the same superset rule, without two library samples on the
    request path.
    """
    tracks = list(stored.get('tracks') or [])
    if not _can_grow(stored) or len(tracks) >= wanted:
        return None
    if 'reserve' in stored:
        return _continue_from_reserve(policy, stored, tracks, wanted)
    target = min(MAX_FEED_LENGTH, len(tracks) + max(policy.size, wanted - len(tracks)))
    built = feed_body(conn, username, resize(policy, target), now)
    # Both the song and the track id: a row stored before `work_id` was part of a track has
    # only the id to go on.
    seen_ids = {track.get('id') for track in tracks}
    seen_works = {track['work_id'] for track in tracks if track.get('work_id')}
    fresh = []
    for track in built.get('tracks') or []:
        work_id = track.get('work_id')
        if track.get('id') in seen_ids or (work_id and work_id in seen_works):
            continue
        seen_ids.add(track.get('id'))
        if work_id:
            seen_works.add(work_id)
        fresh.append(track)
    exhausted = not fresh or bool(built.get('exhausted'))
    return {**stored, 'tracks': tracks + fresh, 'exhausted': exhausted}


def _continue_from_reserve(policy, stored: dict, tracks: list, wanted: int) -> dict:
    """`stored` grown from its `reserve`: at least one configured length, or up to
    `wanted`, never past `MAX_FEED_LENGTH`. A song already stored is skipped, as a
    continuation build would. `exhausted` once the reserve is empty."""
    count = min(max(policy.size, wanted - len(tracks)), MAX_FEED_LENGTH - len(tracks))
    seen_ids = {track.get('id') for track in tracks}
    seen_works = {track['work_id'] for track in tracks if track.get('work_id')}
    remaining = [
        track
        for track in stored.get('reserve') or []
        if track.get('id') not in seen_ids and not (track.get('work_id') and track['work_id'] in seen_works)
    ]
    fresh, rest = remaining[:count], remaining[count:]
    return {**stored, 'tracks': tracks + fresh, 'reserve': rest, 'exhausted': not rest}


class MixCreate(BaseModel):
    """The body of POST /mixes: a new mix of one kind, with its name and overrides."""

    kind: str
    name: str
    params: dict | None = None


class MixUpdate(BaseModel):
    """The body of PUT /mixes/{slug}: a new name and/or overrides, the latter replacing the stored ones whole."""

    name: str | None = None
    params: dict | None = None


class MixOrder(BaseModel):
    """The body of PUT /mixes/order: every one of the listener's mix slugs, once, in the new order."""

    slugs: list[str]


def _mix_entry(conn, username: str, mix) -> dict:
    """One listener mix as its listing entry, described without building it.

    Reads the listing a client refreshes afterwards anyway, so the entry here only has to
    be right about the stored fields; the title comes from the cheapest source, its name.
    """
    edges, _ = _hardness_edges()
    policy = user_mixes.apply_overrides(_sized(user_mixes.base_policy(mix)), mix.params)
    return {
        'slug': mix.slug,
        'size': _feed_size(),
        'window_days': policy.release_window_days,
        'title': mix.name,
        'subtitle': None,
        **_mix_fields(mix, policy, edges),
    }


def _mix_connection():
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail='Database connection failed')
    return conn


def _invalid(error: Exception) -> HTTPException:
    return HTTPException(status_code=422, detail=str(error))


@router.post('/mixes', status_code=201)
def create_mix(payload: MixCreate, username: str | None = None, auth: dict = Depends(verify_api_key)):
    """Add a mix at the end of the listener's list (docs/designs/custom-daily-mixes/)."""
    resolved = _resolve_username(auth, username)
    try:
        name = user_mixes.validate_name(payload.name)
        params = user_mixes.validate_params(payload.kind, payload.params)
    except ValueError as error:
        raise _invalid(error) from error
    conn = _mix_connection()
    try:
        mix = user_mixes.create_mix(conn, resolved, payload.kind, name, params)
        return _mix_entry(conn, resolved, mix)
    except user_mixes.MixError as error:
        raise HTTPException(status_code=error.status, detail=error.code) from error
    finally:
        conn.close()


@router.put('/mixes/order')
def reorder_mixes(payload: MixOrder, username: str | None = None, auth: dict = Depends(verify_api_key)):
    """Put the listener's mixes in a new order; answers the listing."""
    resolved = _resolve_username(auth, username)
    conn = _mix_connection()
    try:
        user_mixes.reorder(conn, resolved, payload.slugs)
        return list_body(conn, resolved, datetime.now())
    except user_mixes.MixError as error:
        raise HTTPException(status_code=error.status, detail=error.code) from error
    finally:
        conn.close()


@router.put('/mixes/{slug}')
def update_mix(slug: str, payload: MixUpdate, username: str | None = None, auth: dict = Depends(verify_api_key)):
    """Rename a mix and/or replace its overrides. The kind never changes."""
    resolved = _resolve_username(auth, username)
    conn = _mix_connection()
    try:
        mix = user_mixes.get_mix(conn, resolved, slug)
        if mix is None:
            raise HTTPException(status_code=404, detail='unknown_feed')
        try:
            name = None if payload.name is None else user_mixes.validate_name(payload.name)
            params = None if payload.params is None else user_mixes.validate_params(mix.kind, payload.params)
        except ValueError as error:
            raise _invalid(error) from error
        updated = user_mixes.update_mix(conn, resolved, slug, name, params)
        return _mix_entry(conn, resolved, updated)
    finally:
        conn.close()


@router.delete('/mixes/{slug}', status_code=204)
def delete_mix(slug: str, username: str | None = None, auth: dict = Depends(verify_api_key)):
    """Remove one of the listener's mixes and its stored feeds."""
    resolved = _resolve_username(auth, username)
    conn = _mix_connection()
    try:
        if not user_mixes.delete_mix(conn, resolved, slug):
            raise HTTPException(status_code=404, detail='unknown_feed')
    finally:
        conn.close()
    return Response(status_code=204)


@router.get('/{slug}')
def get_feed(
    slug: str,
    response: Response,
    offset: int = Query(0, ge=0),
    limit: int | None = Query(None, ge=1, le=100),
    username: str | None = None,
    auth: dict = Depends(verify_api_key),
):
    """One page of a feed, from the day's snapshot when it is fresh, built live when it is not.

    Without `offset` this is what it always was: `limit` takes the head of the stored list
    -- the Home row is literally the top of the page it links to -- and no `limit` returns
    the whole stored list, the configured length (`feeds_size`) until it is continued.

    `offset` is "Meer laden": the window `[offset, offset + limit)` of the same day's list,
    `limit` defaulting to the configured length. A window past the stored list continues
    it (`continuation`), stored under the snapshot's lock, so the same page asked twice on
    one day holds the same tracks and no song repeats. `next_offset` is where the next page
    starts, or null when the feed has nothing more to give.
    """
    resolved = _resolve_username(auth, username)
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail='Database connection failed')

    now = datetime.now()
    try:
        policy, mix = _resolve(conn, resolved, slug)
        if policy is None:
            raise HTTPException(status_code=404, detail='unknown_feed')
        key = params_key(conn, resolved, slug)
        body, source = serve_snapshot(
            conn, resolved, slug, now, key, lambda: feed_body(conn, resolved, policy, now, mix)
        )
        stored = len(body.get('tracks') or [])
        # No `limit`: the whole stored list for the head, one configured length for a later page.
        default_page = stored if offset == 0 else policy.size
        page = limit if limit is not None else default_page
        end = offset + page
        if end > stored and _can_grow(body):
            grown = extend_snapshot(
                conn,
                resolved,
                slug,
                now,
                key,
                lambda current: continuation(conn, resolved, policy, now, current, end),
            )
            if grown is not None:
                body, source = grown, 'extended'
    finally:
        conn.close()

    tracks = body.get('tracks') or []
    more = end < len(tracks) or _can_grow(body)
    body = {key_: value for key_, value in body.items() if key_ not in _STORED_ONLY}
    body['tracks'] = tracks[offset:end]
    body['offset'] = offset
    body['next_offset'] = end if more else None
    response.headers['X-MuMa-Feed-Source'] = source
    return body
