"""Which Spotify track a library track is: the matching ladder and its cache rows.

Per track, the first rung that decides wins: the form (a set is never searched), the cache in
`spotify_track_matches`, the file's ISRC, then a search on the cleaned title and the first artist.
Among good results the same cut as MuMa's wins; without it, the best other cut in
`song_versions.KIND_ORDER`. See docs/designs/spotify-playlist-export/technical.md#matching.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from collections.abc import Callable
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from typing import Any

from services.common.Helpers.ArtistEvidence import strip_packaging
from services.music_manager.scrobble_matching import normalize
from services.music_manager.song_versions import KIND_ORDER, version_kind

logger = logging.getLogger('music-manager.spotify')

#: Forms that are never on Spotify as such: never searched.
SKIP_FORMS = frozenset({'set', 'liveset', 'podcast', 'interview', 'preview'})
#: Confidence from which a match goes in without a person, and from which it is worth a look.
MATCH_MIN = 0.85
REVIEW_MIN = 0.60
#: A title below this similarity is another song.
TITLE_MIN = 0.80
#: A `not_found` is searched again after this long.
NOT_FOUND_RETRY = timedelta(days=30)
#: How many guesses a review row offers.
CANDIDATE_COUNT = 3

#: Statuses a person decided, which a search never replaces while the track is unchanged.
DECIDED = frozenset({'rejected'})


#: A store's dash suffix that names the cut or the remix: `Title - Extended Mix`, `Title - X Remix`.
_DASH_SUFFIX = re.compile(
    r"^(?P<head>.+?)\s+-\s+(?P<tail>[^-]*\b(?:mix|edit|remix|rmx|version|bootleg|vip|rework|remake|refix|"
    r"flip|mashup|instrumental|radio|remaster(?:ed)?)\b[^-]*)$",
    re.IGNORECASE,
)
#: A bracket that makes another work of the song: a remix, bootleg, VIP or rework by someone.
_VARIANT_BRACKET = re.compile(
    r"[\(\[]([^()\[\]]*\b(?:remix|rmx|bootleg|mashup|mash-up|rework|remake|refix|flip|vip)\b[^()\[\]]*)[\)\]]",
    re.IGNORECASE,
)


def bracket_dash_suffix(title: str) -> str:
    """`Title - Extended Mix` as `Title (Extended Mix)`, the way the library writes a cut."""
    found = _DASH_SUFFIX.match(title or '')
    return f"{found.group('head')} ({found.group('tail')})" if found else (title or '')


def variant(title: str) -> str:
    """The remix or bootleg a title names, normalized; empty for the song itself."""
    return ' '.join(sorted(normalize(m) for m in _VARIANT_BRACKET.findall(bracket_dash_suffix(title))))


def same_kind(kind: str) -> str:
    """`original` and `none` are one cut: a store says "Original Mix" or nothing for the same file."""
    return 'none' if kind == 'original' else kind


def kind_rank(kind: str) -> int:
    """Position in `KIND_ORDER`; unknown kinds rank as `none`."""
    kind = same_kind(kind)
    return KIND_ORDER.index(kind) if kind in KIND_ORDER else KIND_ORDER.index('none')


def clean_title(title: str) -> str:
    """The song name to search for: no mix bracket, premiere, free download or feature."""
    return strip_packaging(title or '') or (title or '')


def basis(track: dict[str, Any]) -> str:
    """The fingerprint of what a match was made from; a retag changes it and forces a new lookup."""
    duration = track.get('duration_secs')
    rounded = round(float(duration) / 5) if duration else ''
    text = '\t'.join(
        [
            normalize(' & '.join(track.get('artists') or [])),
            normalize(track.get('title') or ''),
            same_kind(version_kind(track.get('title'))),
            str(rounded),
        ]
    )
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def title_score(local: str, remote: str) -> float:
    """1.0 for equal clean titles, else their similarity, 0 below `TITLE_MIN`."""
    a, b = normalize(clean_title(local)), normalize(clean_title(remote))
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    ratio = SequenceMatcher(None, a, b).ratio()
    return ratio if ratio >= TITLE_MIN else 0.0


def artist_score(local: list[str], remote: list[str]) -> float:
    """The share of MuMa's credited artists that Spotify credits too."""
    wanted = [normalize(name) for name in local if normalize(name)]
    if not wanted:
        return 0.0
    names = {normalize(name) for name in remote}
    joined = ' '.join(sorted(names))
    found = sum(1 for name in wanted if name in names or (len(name) > 3 and name in joined))
    return found / len(wanted)


def duration_score(local_secs: Any, remote_ms: Any, same_cut: bool) -> float:
    """1.0 within 3 s, falling to 0 at 15 s; 0.5 for another cut or an unknown length."""
    if not same_cut or not local_secs or not remote_ms:
        return 0.5
    diff = abs(float(local_secs) - float(remote_ms) / 1000)
    if diff <= 3:
        return 1.0
    if diff >= 15:
        return 0.0
    return 1.0 - (diff - 3) / 12


def score(track: dict[str, Any], candidate: dict[str, Any]) -> dict[str, Any]:
    """`candidate` with its `confidence`, `kind` and `same_cut` against `track`."""
    remote_title = bracket_dash_suffix(candidate.get('title') or '')
    local_kind = same_kind(version_kind(track.get('title')))
    remote_kind = same_kind(version_kind(remote_title))
    same_cut = local_kind == remote_kind
    title = title_score(track.get('title') or '', remote_title)
    if variant(track.get('title') or '') != variant(remote_title):
        title = 0.0
    artist = artist_score(track.get('artists') or [], candidate.get('artists') or [])
    if title == 0 or artist == 0:
        confidence = 0.0
    else:
        duration = duration_score(track.get('duration_secs'), candidate.get('duration_ms'), same_cut)
        confidence = 0.45 * title + 0.35 * artist + 0.20 * duration
    return {**candidate, 'confidence': round(confidence, 2), 'kind': remote_kind, 'same_cut': same_cut}


def choose(scored: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The winner among scored results: the best of the same cut, else the best-ranked other cut."""
    good = [s for s in scored if s['confidence'] >= REVIEW_MIN]
    if not good:
        return None
    same = [s for s in good if s['same_cut']]
    if same:
        return max(same, key=lambda s: s['confidence'])
    return min(good, key=lambda s: (kind_rank(s['kind']), -s['confidence']))


def _guess(candidate: dict[str, Any]) -> dict[str, Any]:
    return {
        'id': candidate['id'],
        'title': candidate.get('title'),
        'artists': ', '.join(candidate.get('artists') or []),
        'duration_ms': candidate.get('duration_ms'),
        'confidence': candidate.get('confidence'),
    }


def row_for(
    track: dict[str, Any],
    status: str,
    method: str | None = None,
    best: dict[str, Any] | None = None,
    confidence: float | None = None,
    candidates: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """A `spotify_track_matches` row for `track`."""
    return {
        'track_uid': track['track_uid'],
        'status': status,
        'method': method,
        'spotify_track_id': best['id'] if best else None,
        'spotify_title': best.get('title') if best else None,
        'spotify_artists': ', '.join(best.get('artists') or []) if best else None,
        'spotify_duration_ms': best.get('duration_ms') if best else None,
        'confidence': confidence,
        'other_version': bool(best and not best.get('same_cut', True)),
        'candidates': [_guess(c) for c in candidates or []],
        'basis': basis(track),
    }


def cached_row_holds(row: dict[str, Any] | None, track: dict[str, Any], now: datetime) -> bool:
    """Whether a cached row answers for `track` without a new search."""
    if not row or row.get('basis') != basis(track):
        return False
    if row.get('status') == 'not_found':
        looked_up = row.get('looked_up_at')
        return bool(looked_up and now - looked_up < NOT_FOUND_RETRY)
    return True


def match_track(
    track: dict[str, Any],
    search: Callable[[str], list[dict[str, Any]]],
    read_isrc: Callable[[str], str | None],
) -> dict[str, Any]:
    """The match row for one library track, searching Spotify through `search(query)`."""
    if (track.get('form') or 'track') in SKIP_FORMS:
        return row_for(track, 'skipped')
    artists = track.get('artists') or []

    isrc = read_isrc(track['path']) if track.get('path') else None
    if isrc:
        found = [score(track, c) for c in search(f'isrc:{isrc}')]
        found = [c for c in found if artist_score(artists, c.get('artists') or []) > 0]
        if found:
            same = [c for c in found if c['same_cut']]
            best = same[0] if same else min(found, key=lambda c: kind_rank(c['kind']))
            return row_for(track, 'matched', 'isrc', best, 1.0)

    title = clean_title(track.get('title') or '')
    if not title:
        return row_for(track, 'not_found', 'search')
    first = artists[0] if artists else ''
    results = search(f'track:"{title}" artist:"{first}"') if first else []
    if not results:
        results = search(f'{title} {first}'.strip())
    scored = sorted((score(track, c) for c in results), key=lambda c: -c['confidence'])
    winner = choose(scored)
    if winner is None:
        return row_for(track, 'not_found', 'search')
    if winner['confidence'] >= MATCH_MIN:
        return row_for(track, 'matched', 'search', winner, winner['confidence'])
    guesses = [winner] + [c for c in scored if c['id'] != winner['id'] and c['confidence'] >= REVIEW_MIN]
    return row_for(track, 'review', 'search', winner, winner['confidence'], guesses[:CANDIDATE_COUNT])


def read_isrc(path: str) -> str | None:
    """The ISRC tag of an audio file (ID3 TSRC, MP4 iTunes ISRC, Vorbis ISRC), or None."""
    try:
        import mutagen  # pylint: disable=import-outside-toplevel  # heavy, and only the export needs it

        audio = mutagen.File(path)
    except Exception:  # pylint: disable=broad-except  # an unreadable file just has no ISRC
        return None
    tags = getattr(audio, 'tags', None)
    if not tags:
        return None
    for key in ('TSRC', '----:com.apple.iTunes:ISRC', 'isrc', 'ISRC'):
        try:
            value = tags.get(key)
        except (KeyError, ValueError, TypeError):
            value = None
        text = _first_text(value)
        if text:
            cleaned = text.replace('-', '').strip().upper()
            if len(cleaned) == 12 and cleaned.isalnum():
                return cleaned
    return None


def _first_text(value: Any) -> str | None:
    """The first string in a tag value of any of mutagen's shapes."""
    if value is None:
        return None
    if hasattr(value, 'text'):
        value = value.text
    if isinstance(value, list | tuple):
        value = value[0] if value else None
    if isinstance(value, bytes):
        value = value.decode('utf-8', 'replace')
    return str(value) if value else None


def load_rows(cursor: Any, track_uids: list[str]) -> dict[str, dict[str, Any]]:
    """Cached match rows by track_uid, in chunks of 500."""
    rows: dict[str, dict[str, Any]] = {}
    unique = list(dict.fromkeys(track_uids))
    for start in range(0, len(unique), 500):
        chunk = unique[start : start + 500]
        placeholders = ', '.join(['%s'] * len(chunk))
        cursor.execute(
            'SELECT track_uid, status, method, spotify_track_id, spotify_title, spotify_artists, '
            'spotify_duration_ms, confidence, other_version, candidates, basis, looked_up_at '
            f'FROM spotify_track_matches WHERE track_uid IN ({placeholders})',
            tuple(chunk),
        )
        for row in cursor.fetchall():
            row = dict(row)
            row['candidates'] = _json_list(row.get('candidates'))
            row['other_version'] = bool(row.get('other_version'))
            if row.get('confidence') is not None:
                row['confidence'] = float(row['confidence'])
            rows[row['track_uid']] = row
    return rows


def _json_list(value: Any) -> list:
    if isinstance(value, list):
        return value
    if isinstance(value, str | bytes) and value:
        try:
            parsed = json.loads(value)
        except ValueError:
            return []
        return parsed if isinstance(parsed, list) else []
    return []


def save_row(cursor: Any, row: dict[str, Any], decided_by: int | None = None) -> None:
    """Insert or replace one cached match row."""
    cursor.execute(
        'INSERT INTO spotify_track_matches (track_uid, status, method, spotify_track_id, spotify_title, '
        'spotify_artists, spotify_duration_ms, confidence, other_version, candidates, basis, decided_by, '
        'looked_up_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW()) '
        'ON DUPLICATE KEY UPDATE status = VALUES(status), method = VALUES(method), '
        'spotify_track_id = VALUES(spotify_track_id), spotify_title = VALUES(spotify_title), '
        'spotify_artists = VALUES(spotify_artists), spotify_duration_ms = VALUES(spotify_duration_ms), '
        'confidence = VALUES(confidence), other_version = VALUES(other_version), '
        'candidates = VALUES(candidates), basis = VALUES(basis), decided_by = VALUES(decided_by), '
        'looked_up_at = NOW()',
        (
            row['track_uid'],
            row['status'],
            row.get('method'),
            row.get('spotify_track_id'),
            _cut(row.get('spotify_title')),
            _cut(row.get('spotify_artists')),
            row.get('spotify_duration_ms'),
            row.get('confidence'),
            1 if row.get('other_version') else 0,
            json.dumps(row.get('candidates') or []),
            row['basis'],
            decided_by,
        ),
    )


def _cut(value: str | None, length: int = 512) -> str | None:
    return value[:length] if value else value
