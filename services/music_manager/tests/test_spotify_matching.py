"""The Spotify match ladder: forms that are never searched, ISRC, search, version choice, cache."""

from datetime import datetime, timedelta

import pytest

from services.music_manager.spotify import matching

TRACK = {
    'track_uid': 'uid-1',
    'title': 'Kut Uptempo (Extended Mix)',
    'artists': ['Dr. Donk'],
    'duration_secs': 300,
    'form': 'track',
    'path': '/mnt/music/a.flac',
}


def candidate(id_, title, artists=('Dr. Donk',), duration_ms=300_000):
    """A Spotify search result as the client returns it."""
    return {'id': id_, 'title': title, 'artists': list(artists), 'duration_ms': duration_ms, 'isrc': None}


def test_a_dash_suffix_becomes_a_bracket():
    assert matching.bracket_dash_suffix('Kut Uptempo - Extended Mix') == 'Kut Uptempo (Extended Mix)'
    assert matching.bracket_dash_suffix('Kut Uptempo') == 'Kut Uptempo'


def test_the_same_cut_with_a_dash_suffix_scores_full():
    scored = matching.score(TRACK, candidate('a' * 22, 'Kut Uptempo - Extended Mix'))
    assert scored['confidence'] == 1.0
    assert scored['same_cut'] is True


def test_a_remix_is_never_the_original():
    scored = matching.score(TRACK, candidate('a' * 22, 'Kut Uptempo - Angerfist Remix'))
    assert scored['confidence'] == 0.0


def test_another_cut_counts_as_other_version():
    scored = matching.score(TRACK, candidate('a' * 22, 'Kut Uptempo - Radio Edit', duration_ms=180_000))
    assert scored['same_cut'] is False
    assert scored['confidence'] >= matching.MATCH_MIN


def test_an_other_artist_is_no_candidate():
    assert matching.score(TRACK, candidate('a' * 22, 'Kut Uptempo', artists=('Someone',)))['confidence'] == 0.0


@pytest.mark.parametrize('form', sorted(matching.SKIP_FORMS))
def test_sets_and_podcasts_are_skipped_without_a_request(form):
    def search(_query):
        raise AssertionError('no search for a skipped form')

    row = matching.match_track({**TRACK, 'form': form}, search, lambda _path: None)
    assert row['status'] == 'skipped'


def test_isrc_decides_first():
    queries = []

    def search(query):
        queries.append(query)
        return [candidate('i' * 22, 'Kut Uptempo - Extended Mix')]

    row = matching.match_track(TRACK, search, lambda _path: 'NLA1B2300001')
    assert queries == ['isrc:NLA1B2300001']
    assert (row['status'], row['method'], row['confidence']) == ('matched', 'isrc', 1.0)


def test_the_same_cut_wins_over_a_better_ranked_other_cut():
    results = [
        candidate('r' * 22, 'Kut Uptempo - Radio Edit', duration_ms=180_000),
        candidate('e' * 22, 'Kut Uptempo - Extended Mix'),
    ]
    row = matching.match_track(TRACK, lambda _q: results, lambda _p: None)
    assert row['spotify_track_id'] == 'e' * 22
    assert row['other_version'] is False


def test_with_no_same_cut_the_ranking_picks_and_marks_other_version():
    results = [candidate('r' * 22, 'Kut Uptempo - Radio Edit', duration_ms=180_000)]
    row = matching.match_track(TRACK, lambda _q: results, lambda _p: None)
    assert row['status'] == 'matched'
    assert row['other_version'] is True


def test_a_weak_result_asks_for_review_with_candidates():
    weak = candidate('w' * 22, 'Kut Uptempos', artists=('Dr. Donk', 'Other'), duration_ms=330_000)
    row = matching.match_track({**TRACK, 'artists': ['Dr. Donk', 'Partner']}, lambda _q: [weak], lambda _p: None)
    assert row['status'] == 'review'
    assert row['candidates'][0]['id'] == 'w' * 22


def test_no_result_retries_without_the_artist_filter_then_gives_not_found():
    queries = []

    def search(query):
        queries.append(query)
        return []

    row = matching.match_track(TRACK, search, lambda _p: None)
    assert row['status'] == 'not_found'
    assert queries == ['track:"Kut Uptempo" artist:"Dr. Donk"', 'Kut Uptempo Dr. Donk']


def test_a_cached_row_holds_until_the_tags_change():
    row = {**matching.row_for(TRACK, 'matched', 'search'), 'looked_up_at': datetime(2026, 1, 1)}
    now = datetime(2026, 11, 26)
    assert matching.cached_row_holds(row, TRACK, now)
    assert not matching.cached_row_holds(row, {**TRACK, 'title': 'Other Song'}, now)


def test_not_found_is_searched_again_after_thirty_days():
    now = datetime(2026, 11, 26)
    row = matching.row_for(TRACK, 'not_found', 'search')
    assert matching.cached_row_holds({**row, 'looked_up_at': now - timedelta(days=29)}, TRACK, now)
    assert not matching.cached_row_holds({**row, 'looked_up_at': now - timedelta(days=31)}, TRACK, now)
