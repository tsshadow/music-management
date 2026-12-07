"""A listener's own daily mixes: storage, validation and the `FeedPolicy` each row stands for.

docs/designs/custom-daily-mixes/technical.md. A row of `feeds_user_mixes` is a kind (a
hardness band or range, the artist or label of the day, or Oude hitjes), a name, a place in
the list and a JSON object of overrides. A key missing from that object is "Standaard": the
value comes from the built-in policy and the server settings, exactly as a built-in mix gets
it. So the six rows every listener is seeded with build the same mixes as before.

The router and `scripts/feeds_dryrun.py` both turn a row into a policy here, so a dry run
measures the mix the listener gets.
"""

from __future__ import annotations

import json
import logging
import uuid
from dataclasses import dataclass, replace
from typing import Any

from services.music_manager.database import transaction
from services.music_manager.feeds.build import DUTCH_BAND_TITLE
from services.music_manager.feeds.old_hits import OLD_HITS_POLICY, OLD_HITS_SLUG, OLD_HITS_TITLE
from services.music_manager.feeds.policy import POLICIES, RANGE_BAND, FeedPolicy

logger = logging.getLogger(__name__)

#: The most mixes one listener keeps; every one is built once a day.
MAX_MIXES = 10
MAX_NAME_LENGTH = 60

KIND_BAND = 'band'
KIND_ARTIST = 'artist'
KIND_LABEL = 'label'
KIND_OLD_HITS = 'old-hits'
KINDS = (KIND_BAND, KIND_ARTIST, KIND_LABEL, KIND_OLD_HITS)

BANDS = ('soft', 'mid', 'hard')
POOLS = ('any', 'unheard', 'loved')

#: Which override keys each kind takes. `band` is never sent by a client on its own: it is
#: what a seeded row stores until the listener sets the hardness handles.
_SPLIT_KEYS = frozenset({'recent_percent', 'recent_window_days', 'older_min_rating', 'max_per_artist'})
#: A hardness mix's own filter (docs/designs/smart-lists/): lists of names, see `FeedPolicy`.
_FILTER_KEYS = {'genres': 'filter_genres', 'artists': 'filter_artists', 'labels': 'filter_labels'}
#: The most names one filter list holds; each becomes one placeholder of an IN list.
MAX_FILTER_NAMES = 25
MAX_FILTER_NAME_LENGTH = 255
KEYS: dict[str, frozenset[str]] = {
    KIND_BAND: frozenset({'hardness_min', 'hardness_max', 'band', 'pools', 'max_track_minutes'})
    | _SPLIT_KEYS
    | frozenset(_FILTER_KEYS),
    KIND_ARTIST: frozenset({'pools', 'max_track_minutes'}),
    KIND_LABEL: frozenset({'pools', 'max_track_minutes'}) | _SPLIT_KEYS,
    KIND_OLD_HITS: frozenset(),
}

#: Whole-number keys and their inclusive range.
_INT_RANGES = {
    'recent_percent': (0, 100),
    'recent_window_days': (7, 3650),
    'older_min_rating': (1, 5),
    'max_per_artist': (1, 20),
    'max_track_minutes': (1, 60),
}

#: The six mixes a listener starts with: (slug, kind, name, params), in display order. The
#: slugs are the built-in ones, so routes, the car's cached ids and today's snapshots stay valid.
SEED: tuple[tuple[str, str, str, dict], ...] = (
    ('daily-mix-soft', KIND_BAND, DUTCH_BAND_TITLE['soft'], {'band': 'soft'}),
    ('daily-mix-mid', KIND_BAND, DUTCH_BAND_TITLE['mid'], {'band': 'mid'}),
    ('daily-mix-hard', KIND_BAND, DUTCH_BAND_TITLE['hard'], {'band': 'hard'}),
    ('daily-mix-artist', KIND_ARTIST, 'Artiest van de dag', {}),
    ('daily-mix-label', KIND_LABEL, 'Label van de dag', {}),
    (OLD_HITS_SLUG, KIND_OLD_HITS, OLD_HITS_TITLE, {}),
)


class MixError(Exception):
    """A request the mix store refuses: `code` is the API's `detail`, `status` its HTTP status."""

    def __init__(self, code: str, status: int, message: str | None = None):
        super().__init__(message or code)
        self.code = code
        self.status = status


@dataclass(frozen=True)
class UserMix:
    """One stored mix, with `params` already parsed and cleaned."""

    slug: str
    kind: str
    name: str
    position: int
    params: dict


def _check_value(key: str, value: Any) -> Any:
    """`value` for `key` in its stored form, or ValueError naming what is wrong."""
    if key in ('hardness_min', 'hardness_max'):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 100:
            raise ValueError(f'{key} must be a number from 0 to 100')
        return value
    if key == 'band':
        if value not in BANDS:
            raise ValueError('band must be soft, mid or hard')
        return value
    if key == 'pools':
        if not isinstance(value, list) or not value or any(pool not in POOLS for pool in value):
            raise ValueError('pools must be a non-empty list of any, unheard, loved')
        return sorted(set(value))
    if key in _FILTER_KEYS:
        return _check_names(key, value)
    low, high = _INT_RANGES[key]
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f'{key} must be a whole number from {low} to {high}')
    return value


def _check_names(key: str, value: Any) -> list[str]:
    """A filter list in its stored form: trimmed names, first spelling of a repeat kept, in order.

    An empty list is refused rather than stored: "no filter" is the key left out.
    """
    if not isinstance(value, list) or any(not isinstance(name, str) for name in value):
        raise ValueError(f'{key} must be a list of names')
    names: list[str] = []
    seen: set[str] = set()
    for raw in value:
        name = raw.strip()
        if not name:
            raise ValueError(f'{key} holds an empty name')
        if len(name) > MAX_FILTER_NAME_LENGTH:
            raise ValueError(f'{key} holds a name longer than {MAX_FILTER_NAME_LENGTH} characters')
        if name.casefold() not in seen:
            seen.add(name.casefold())
            names.append(name)
    if not names:
        raise ValueError(f'{key} must name at least one')
    if len(names) > MAX_FILTER_NAMES:
        raise ValueError(f'{key} holds more than {MAX_FILTER_NAMES} names')
    return names


def _normalize_hardness(kind: str, params: dict) -> dict:
    """A band row has exactly one hardness: its own range, or a fixed band (mid by default)."""
    if kind != KIND_BAND:
        return params
    has_min, has_max = 'hardness_min' in params, 'hardness_max' in params
    if has_min != has_max:
        raise ValueError('hardness_min and hardness_max go together')
    if has_min:
        if params['hardness_min'] >= params['hardness_max']:
            raise ValueError('hardness_min must be below hardness_max')
        params.pop('band', None)
    else:
        params.setdefault('band', 'mid')
    return params


def validate_params(kind: str, raw: Any) -> dict:
    """The overrides a client sent, cleaned for storage, or ValueError for anything off.

    A key set to null is "Standaard" and is left out; a key the kind does not take, an
    unknown key or a value out of range is refused.
    """
    if kind not in KINDS:
        raise ValueError(f'kind must be one of {", ".join(KINDS)}')
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ValueError('params must be an object')
    allowed = KEYS[kind]
    params = {}
    for key, value in raw.items():
        if key not in allowed:
            raise ValueError(f'{key} does not apply to a {kind} mix')
        # An empty filter list is the editor's way of saying "no filter", like null.
        if value is not None and not (key in _FILTER_KEYS and value == []):
            params[key] = _check_value(key, value)
    return _normalize_hardness(kind, params)


def parse_stored(kind: str, text: str | None, slug: str = '') -> dict:
    """A stored `params` column as overrides. A value that no longer passes counts as
    "Standaard" and logs a WARNING, so one bad row never stops a build."""
    try:
        raw = json.loads(text or '{}')
    except ValueError:
        logger.warning('feeds.user_mixes slug=%s has unreadable params, using the defaults', slug)
        return _normalize_hardness(kind, {})
    if not isinstance(raw, dict):
        raw = {}
    params = {}
    for key, value in raw.items():
        try:
            if key not in KEYS.get(kind, frozenset()):
                raise ValueError(f'{key} does not apply')
            if value is not None:
                params[key] = _check_value(key, value)
        except ValueError as error:
            logger.warning('feeds.user_mixes slug=%s ignores stored %s: %s', slug, key, error)
    try:
        return _normalize_hardness(kind, params)
    except ValueError as error:
        logger.warning('feeds.user_mixes slug=%s ignores its stored hardness: %s', slug, error)
        params.pop('hardness_min', None)
        params.pop('hardness_max', None)
        return _normalize_hardness(kind, params)


def validate_name(raw: Any) -> str:
    """A mix name, trimmed: 1 to `MAX_NAME_LENGTH` characters, or ValueError."""
    name = raw.strip() if isinstance(raw, str) else ''
    if not name:
        raise ValueError('name is required')
    if len(name) > MAX_NAME_LENGTH:
        raise ValueError(f'name is longer than {MAX_NAME_LENGTH} characters')
    return name


def base_policy(mix: UserMix) -> FeedPolicy:
    """The built-in policy a mix starts from, under the mix's own slug, before any sizing.

    Oude hitjes keeps its own slug: the router dispatches its builder on it, and a listener
    has at most one.
    """
    if mix.kind == KIND_OLD_HITS:
        return OLD_HITS_POLICY
    if mix.kind == KIND_ARTIST:
        return replace(POLICIES['daily-mix-artist'], slug=mix.slug)
    if mix.kind == KIND_LABEL:
        return replace(POLICIES['daily-mix-label'], slug=mix.slug)
    params = mix.params
    if 'hardness_min' in params:
        return replace(
            POLICIES['daily-mix-mid'],
            slug=mix.slug,
            hardness_band=RANGE_BAND,
            hardness_range=(float(params['hardness_min']), float(params['hardness_max'])),
        )
    band = params.get('band', 'mid')
    return replace(POLICIES[f'daily-mix-{band}'], slug=mix.slug)


def apply_overrides(policy: FeedPolicy, params: dict) -> FeedPolicy:
    """`policy`, already sized and split by the server settings, with the mix's own overrides.

    Runs after the settings, so an override wins and a key left on "Standaard" keeps
    following them.
    """
    changes: dict[str, Any] = {}
    if 'pools' in params:
        changes['pools'] = frozenset(params['pools'])
    if 'max_track_minutes' in params:
        changes['max_track_seconds'] = params['max_track_minutes'] * 60
    if 'max_per_artist' in params:
        changes['max_per_artist'] = params['max_per_artist']
    for key, field in _FILTER_KEYS.items():
        if params.get(key):
            changes[field] = tuple(params[key])
    if policy.recent_share is not None:
        if 'recent_percent' in params:
            changes['recent_share'] = params['recent_percent'] / 100.0
        if 'recent_window_days' in params:
            changes['recent_window_days'] = params['recent_window_days']
        if 'older_min_rating' in params:
            changes['older_min_rating'] = params['older_min_rating']
    return replace(policy, **changes) if changes else policy


def defaults(mix: UserMix, sized: FeedPolicy, edges: tuple[float, float]) -> dict:
    """The value of each key the mix's kind takes when it is on "Standaard".

    `sized` is the mix's policy after the server settings and before its overrides; `edges`
    the server's band edges, which give a seeded band row its hardness handles.
    """
    keys = KEYS[mix.kind] - {'band'}
    band = mix.params.get('band', 'mid')
    lo, hi = {'soft': (0.0, edges[0]), 'mid': edges, 'hard': (edges[1], 100.0)}[band]
    values: dict[str, Any] = {
        'hardness_min': lo,
        'hardness_max': hi,
        'pools': sorted(sized.pools),
        'recent_percent': round((sized.recent_share or 0) * 100),
        'recent_window_days': sized.recent_window_days,
        'older_min_rating': sized.older_min_rating,
        'max_per_artist': sized.max_per_artist,
        'max_track_minutes': sized.max_track_seconds // 60,
        # "Standaard" for a filter is no filter.
        'genres': [],
        'artists': [],
        'labels': [],
    }
    return {key: values[key] for key in sorted(keys)}


def _row_to_mix(row: dict) -> UserMix:
    return UserMix(
        slug=row['slug'],
        kind=row['kind'],
        name=row['name'],
        position=int(row['position']),
        params=parse_stored(row['kind'], row.get('params'), row['slug']),
    )


def ensure_seeded(conn, username: str) -> None:
    """Give a listener the six starting mixes, once.

    The marker row in `feeds_user_mixes_seeded` is what says "once": a listener who deleted
    every mix has no rows either, and must not get them back. Two first requests at the same
    time both try the marker; the primary key lets one of them through.
    """
    with conn.cursor() as cursor:
        cursor.execute('SELECT 1 FROM feeds_user_mixes_seeded WHERE username = %s', (username,))
        if cursor.fetchone():
            return
    with transaction(conn), conn.cursor() as cursor:
        cursor.execute('INSERT IGNORE INTO feeds_user_mixes_seeded (username) VALUES (%s)', (username,))
        if cursor.rowcount != 1:
            return
        for position, (slug, kind, name, params) in enumerate(SEED):
            cursor.execute(
                'INSERT IGNORE INTO feeds_user_mixes (username, slug, kind, name, position, params) '
                'VALUES (%s, %s, %s, %s, %s, %s)',
                (username, slug, kind, name, position, json.dumps(params, sort_keys=True)),
            )


def list_mixes(conn, username: str) -> list[UserMix]:
    """The listener's mixes in display order, seeding them first when needed."""
    ensure_seeded(conn, username)
    with conn.cursor() as cursor:
        cursor.execute(
            'SELECT slug, kind, name, position, params FROM feeds_user_mixes WHERE username = %s ORDER BY position, id',
            (username,),
        )
        return [_row_to_mix(row) for row in cursor.fetchall()]


def get_mix(conn, username: str, slug: str) -> UserMix | None:
    """One of the listener's mixes by slug, or None."""
    ensure_seeded(conn, username)
    with conn.cursor() as cursor:
        cursor.execute(
            'SELECT slug, kind, name, position, params FROM feeds_user_mixes WHERE username = %s AND slug = %s',
            (username, slug),
        )
        row = cursor.fetchone()
    return _row_to_mix(row) if row else None


def create_mix(conn, username: str, kind: str, name: str, params: dict) -> UserMix:
    """Store a new mix at the end of the list. MixError at the limit, or for a second Oude hitjes.

    A new mix's slug is `mix-<id>`; it never changes and is never given out again. `name`
    and `params` are already validated.
    """
    ensure_seeded(conn, username)
    with transaction(conn), conn.cursor() as cursor:
        cursor.execute('SELECT slug, kind, position FROM feeds_user_mixes WHERE username = %s FOR UPDATE', (username,))
        rows = cursor.fetchall()
        if len(rows) >= MAX_MIXES:
            raise MixError('mix_limit_reached', 409)
        if kind == KIND_OLD_HITS and any(row['kind'] == KIND_OLD_HITS for row in rows):
            raise MixError('mix_kind_exists', 409)
        position = max((int(row['position']) for row in rows), default=-1) + 1
        slug = OLD_HITS_SLUG if kind == KIND_OLD_HITS else f'_new-{uuid.uuid4().hex[:16]}'
        cursor.execute(
            'INSERT INTO feeds_user_mixes (username, slug, kind, name, position, params) '
            'VALUES (%s, %s, %s, %s, %s, %s)',
            (username, slug, kind, name, position, json.dumps(params, sort_keys=True)),
        )
        if kind != KIND_OLD_HITS:
            new_id = cursor.lastrowid
            final = f'mix-{new_id}'
            cursor.execute(
                'UPDATE feeds_user_mixes SET slug = %s WHERE id = %s',
                (final, new_id),
            )
            slug = final
    return UserMix(slug=slug, kind=kind, name=name, position=position, params=params)


def update_mix(conn, username: str, slug: str, name: str | None, params: dict | None) -> UserMix | None:
    """Rename a mix and/or replace its overrides; None when the listener has no such mix."""
    mix = get_mix(conn, username, slug)
    if mix is None:
        return None
    new_name = mix.name if name is None else name
    new_params = mix.params if params is None else params
    with conn.cursor() as cursor:
        cursor.execute(
            'UPDATE feeds_user_mixes SET name = %s, params = %s WHERE username = %s AND slug = %s',
            (new_name, json.dumps(new_params, sort_keys=True), username, slug),
        )
    return replace(mix, name=new_name, params=new_params)


def delete_mix(conn, username: str, slug: str) -> bool:
    """Remove a mix and its stored feeds; False when the listener has no such mix."""
    with transaction(conn), conn.cursor() as cursor:
        cursor.execute('DELETE FROM feeds_user_mixes WHERE username = %s AND slug = %s', (username, slug))
        if cursor.rowcount == 0:
            return False
        cursor.execute('DELETE FROM feeds_snapshot WHERE username = %s AND slug = %s', (username, slug))
    return True


def reorder(conn, username: str, slugs: list[str]) -> None:
    """Put the listener's mixes in the order of `slugs`, which must name every one once."""
    current = {mix.slug for mix in list_mixes(conn, username)}
    if len(slugs) != len(set(slugs)) or set(slugs) != current:
        raise MixError('order_mismatch', 422, 'slugs must name every mix once')
    with transaction(conn), conn.cursor() as cursor:
        for position, slug in enumerate(slugs):
            cursor.execute(
                'UPDATE feeds_user_mixes SET position = %s WHERE username = %s AND slug = %s',
                (position, username, slug),
            )


def digest(mixes: list[UserMix]) -> tuple:
    """Everything about a listener's mixes that the listing shows, for its snapshot key."""
    return tuple((mix.slug, mix.kind, mix.name, mix.position, json.dumps(mix.params, sort_keys=True)) for mix in mixes)
