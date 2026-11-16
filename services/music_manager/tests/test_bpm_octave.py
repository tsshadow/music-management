"""The octave choice (bug report 140): T/2, T or 2T, weighed on priors, path and comb scores.

The cases are production's: André Hazes's ballads doubled to 256 through his artist's hardstyle
remixes, The Silence's "Nothing" doubled to 230 by the industrial hardcore band, a pop song in the
Spotify folder read at 234, and a genre-less uptempo track that must keep its 215. The learned
priors below are the values production's data gave on 2026-09-30.
"""

import math

import pytest

from services.music_manager.bpm import octave
from services.music_manager.bpm.octave import Evidence, Prior, Scores, choose_octave

#: Learned genre priors as production has them (centre log2 BPM, spread, samples).
GENRES = {
    'hardstyle': Prior(7.2687, 0.0479, 26903),
    'hardcore': Prior(7.5616, 0.1410, 23198),
    'industrial hardcore': Prior(7.4980, 0.1465, 948),
    'uptempo hardcore': Prior(7.6623, 0.0849, 7723),
    'dance': Prior(7.0969, 0.1526, 1435),
}
GENOSHA_RECORDS = Prior(7.3057, 0.1607, 65)
THE_SILENCE = Prior(7.1517, 0.1871, 15)


def test_andre_hazes_ballad_in_hitzone_is_128_not_256():
    """No genre of its own; the artist's profile came from remixes, which the priors leave out,
    so there is no artist prior; the Hitzone path and the neutral prior settle it."""
    choice = choose_octave(64.0, 1.0, Evidence(root='Hitzone', genre_priors=GENRES), Scores(0.5693, None, 0.4739))
    assert choice.bpm == 128.0
    assert choice.octave_corrected
    # Folded on the general priors alone: shown as 128, but not reliable (not written to the tag).
    assert choice.confidence <= octave.WEAK_FOLD_CAP


def test_andre_hazes_at_his_own_tempo_stays():
    choice = choose_octave(131.81, 1.0, Evidence(root='Hitzone', genre_priors=GENRES), Scores(0.4724, 0.467, None))
    assert choice.bpm == 131.81
    assert not choice.octave_corrected


def test_an_artist_prior_alone_never_folds_a_track_up_into_hard_dance():
    """Even a consistent uptempo artist prior may not double a genre-less 128 to 256."""
    evidence = Evidence(artist=Prior.around(250.0, 0.1, 40), genre_priors=GENRES)
    assert choose_octave(128.0, 0.9, evidence).bpm == 128.0


def test_a_genre_pure_label_may_fold_a_genre_less_track_up():
    """A terror label's genre-less 105 is a 210: labels here are genre-pure."""
    evidence = Evidence(label=Prior.around(210.0, 0.1, 200), genre_priors=GENRES)
    assert choose_octave(105.0, 0.9, evidence).bpm == 210.0


def test_the_silence_nothing_stays_at_its_slow_tempo():
    """Raw 115 with a clear pulse, genres Hardcore + Industrial Hardcore: the double scored 0.47 of
    the estimate, far below what a correct octave neighbour scores, so 115 stays -- confidently."""
    evidence = Evidence(
        genres=('Hardcore', 'Industrial Hardcore'),
        label=GENOSHA_RECORDS,
        artist=THE_SILENCE,
        genre_priors=GENRES,
    )
    choice = choose_octave(115.0, 0.956, evidence, Scores(0.3345, None, 0.15679))
    assert choice.bpm == 115.0
    assert choice.evidence == octave.EVIDENCE_ESTIMATE
    assert choice.confidence >= 0.75


def test_the_silence_without_comb_scores_stays_but_is_ambiguous():
    """A row from before the scores were stored: the priors alone keep 115, barely -- the worker
    re-measures it first to get the scores."""
    evidence = Evidence(
        genres=('Hardcore', 'Industrial Hardcore'),
        label=GENOSHA_RECORDS,
        artist=THE_SILENCE,
        genre_priors=GENRES,
    )
    choice = choose_octave(115.0, 0.97, evidence)
    assert choice.bpm == 115.0
    assert choice.ambiguous
    assert choice.confidence < 0.75


def test_genre_less_soundcloud_uptempo_with_a_strong_fast_pulse_stays():
    choice = choose_octave(215.0, 0.9, Evidence(root='Soundcloud'), Scores(0.5, 0.25, None))
    assert choice.bpm == 215.0


def test_genre_less_fast_reading_without_evidence_stays_unsettled_and_not_reliable():
    """Issue #153: the neutral prior alone halved 4,209 such tracks on production. Nothing real
    favours the half, so the estimate stays; nothing backs the estimate either, so it is a tie."""
    choice = choose_octave(210.0, 1.0, Evidence(root='Soundcloud'), Scores(0.5, 0.45, None))
    assert choice.bpm == 210.0
    assert not choice.octave_corrected
    assert choice.evidence == octave.EVIDENCE_UNSETTLED
    assert choice.ambiguous
    assert choice.confidence <= octave.WEAK_FOLD_CAP
    assert octave.weak_value(choice.octave_corrected, choice.evidence)


def test_genre_less_fast_reading_without_comb_scores_is_unsettled_too():
    choice = choose_octave(234.0, 0.95, Evidence(root='Youtube'))
    assert (choice.bpm, choice.evidence) == (234.0, octave.EVIDENCE_UNSETTLED)
    assert choice.confidence <= octave.WEAK_FOLD_CAP


@pytest.mark.parametrize(
    ('evidence', 'name'),
    [
        (Evidence(root='Soundcloud', artist=Prior.around(115.0, 0.15, 40)), octave.EVIDENCE_ARTIST),
        (Evidence(root='Soundcloud', label=Prior.around(110.0, 0.15, 200)), octave.EVIDENCE_LABEL),
        (Evidence(genres=('Dance',), genre_priors=GENRES), octave.EVIDENCE_GENRE),
        (Evidence(root='Soundcloud', folder=Prior.around(118.0, 0.15, 60)), octave.EVIDENCE_FOLDER),
    ],
)
def test_a_real_prior_on_the_half_still_halves_a_fast_reading(evidence, name):
    choice = choose_octave(230.0, 0.9, evidence, Scores(0.5, 0.45, None))
    assert choice.bpm == 115.0
    assert choice.octave_corrected
    assert choice.evidence in (name, octave.EVIDENCE_NEUTRAL)


def test_an_uploader_folder_settles_a_genre_less_fast_upload():
    """Issue #241: a Liquicity upload read at 348 with nothing else to go on is halved by its
    folder's 174; one from a hard-dance channel read at 234 keeps its estimate, settled."""
    liquid = Evidence(root='Youtube', folder=Prior.around(174.0, 0.08, 120))
    halved = choose_octave(348.0, 0.9, liquid, Scores(0.5, 0.45, None))
    assert (halved.bpm, halved.octave_corrected) == (174.0, True)
    assert not octave.weak_value(halved.octave_corrected, halved.evidence)

    fast = Evidence(root='Soundcloud', folder=Prior.around(230.0, 0.08, 120))
    kept = choose_octave(234.0, 0.9, fast, Scores(0.5, 0.45, None))
    assert (kept.bpm, kept.octave_corrected) == (234.0, False)
    assert kept.evidence != octave.EVIDENCE_UNSETTLED
    assert kept.confidence >= 0.75


def test_a_folder_prior_alone_never_folds_a_track_up_into_hard_dance():
    """Like an artist's: only the track's own genre, its label or GetSongBPM double past 205."""
    evidence = Evidence(root='Soundcloud', folder=Prior.around(250.0, 0.1, 400), genre_priors=GENRES)
    assert choose_octave(125.0, 0.9, evidence).bpm == 125.0


def test_a_thin_folder_prior_is_no_evidence_for_a_halving():
    choice = choose_octave(230.0, 0.9, Evidence(root='Soundcloud', folder=Prior.around(115.0, 0.15, 4)))
    assert (choice.bpm, choice.evidence) == (230.0, octave.EVIDENCE_UNSETTLED)


@pytest.mark.parametrize(
    ('path', 'key'),
    [
        ('/mnt/music/Soundcloud/Rebelion/track.mp3', 'soundcloud/rebelion'),
        ('/mnt/music/Youtube/Q-dance/2024/set.m4a', 'youtube/q-dance'),
        ('/mnt/music/SOUNDCLOUD/A B/c.mp3', 'soundcloud/a b'),
        ('/mnt/music/Soundcloud/loose.mp3', None),
        ('/mnt/music/EPs/Scantraxx/SCAN123/x.flac', None),
        ('/mnt/music/Soundcloud//x.mp3', None),
        ('/elsewhere/Soundcloud/Rebelion/x.mp3', None),
        (None, None),
    ],
)
def test_folder_key(path, key):
    assert octave.folder_key(path) == key


def test_a_folder_key_fits_the_prior_key_column():
    key = octave.folder_key('/mnt/music/Youtube/' + 'x' * 300 + '/t.mp3')
    assert key is not None and len(key) == octave.FOLDER_KEY_LENGTH


def test_a_thin_artist_prior_is_no_evidence_for_a_halving():
    """An artist with fewer than ARTIST_MIN_SAMPLES confident tracks says nothing."""
    choice = choose_octave(230.0, 0.9, Evidence(root='Soundcloud', artist=Prior.around(115.0, 0.15, 2)))
    assert (choice.bpm, choice.evidence) == (230.0, octave.EVIDENCE_UNSETTLED)


def test_an_artist_prior_on_the_fast_side_keeps_the_estimate_without_inflating_it():
    """The general priors favour the half, the artist the estimate: kept, but not made more certain
    than the scoring says -- the rule change must not make an old row reliable on its own."""
    evidence = Evidence(root='Soundcloud', artist=Prior.around(170.0, 0.4, 5))
    choice = choose_octave(230.0, 0.9, evidence, Scores(0.5, 0.45, None))
    assert (choice.bpm, choice.evidence) == (230.0, octave.EVIDENCE_UNSETTLED)
    assert choice.confidence <= octave.WEAK_FOLD_CAP


def test_a_clearly_weaker_half_pulse_settles_a_fast_estimate():
    choice = choose_octave(230.0, 0.9, Evidence(root='Soundcloud'), Scores(0.5, 0.2, None))
    assert choice.bpm == 230.0
    assert choice.evidence != octave.EVIDENCE_UNSETTLED
    assert not octave.weak_value(choice.octave_corrected, choice.evidence)


def test_weak_value_names_the_outcomes_the_writeback_skips():
    assert octave.weak_value(False, octave.EVIDENCE_UNSETTLED)
    assert octave.weak_value(True, octave.EVIDENCE_NEUTRAL)
    assert octave.weak_value(True, octave.EVIDENCE_PATH)
    assert not octave.weak_value(False, octave.EVIDENCE_NEUTRAL)  # the estimate itself, kept
    assert not octave.weak_value(True, octave.EVIDENCE_GENRE)
    assert not octave.weak_value(True, octave.EVIDENCE_ARTIST)
    assert not octave.weak_value(False, None)


def test_pop_in_the_spotify_folder_at_234_is_117():
    choice = choose_octave(234.0, 0.9, Evidence(root='Spotify'))
    assert choice.bpm == 117.0
    assert choice.evidence in (octave.EVIDENCE_PATH, octave.EVIDENCE_NEUTRAL)


def test_a_half_time_hardstyle_reading_is_doubled_by_its_genre():
    choice = choose_octave(75.0, 0.95, Evidence(genres=('Hardstyle',), genre_priors=GENRES))
    assert choice.bpm == 150.0
    assert choice.evidence == octave.EVIDENCE_GENRE
    assert not choice.ambiguous
    # A fold the track's own genre decided clearly can still be reliable.
    assert choice.confidence >= 0.75


def test_a_genre_less_half_time_reading_is_doubled_in_this_collection():
    assert choose_octave(87.0, 0.9, Evidence()).bpm == 174.0
    assert choose_octave(64.0, 0.9, Evidence()).bpm == 128.0


def test_a_genre_less_mid_tempo_stays():
    for raw in (100.0, 128.0, 160.0):
        assert choose_octave(raw, 0.9, Evidence()).bpm == raw


def test_a_genre_without_a_learned_prior_falls_back_to_its_band():
    choice = choose_octave(80.0, 0.9, Evidence(genres=('Happy Hardcore',)))
    assert choice.bpm == 160.0
    assert choice.evidence == octave.EVIDENCE_BAND


def test_the_most_specific_genre_decides():
    prior, _, kind = octave.genre_evidence(('Hardcore', 'Uptempo Hardcore'), GENRES)
    assert prior == GENRES['uptempo hardcore']
    assert kind == octave.EVIDENCE_GENRE


def test_a_thin_or_wide_learned_prior_is_ignored():
    assert octave.genre_evidence(('Hardstyle',), {'hardstyle': Prior(7.27, 0.05, 3)})[2] == octave.EVIDENCE_BAND
    wide_label = Evidence(label=Prior.around(210.0, 0.8, 500))
    assert choose_octave(105.0, 0.9, wide_label).bpm == 105.0


def test_candidates_stay_inside_40_to_500():
    assert choose_octave(45.0, 0.9, Evidence()).bpm in (45.0, 90.0)
    assert choose_octave(480.0, 0.9, Evidence(genres=('Speedcore',))).bpm in (480.0, 240.0)


def test_a_tie_halves_the_confidence_and_a_clear_win_keeps_it():
    assert choose_octave(150.0, 0.8, Evidence(genres=('Hardstyle',), genre_priors=GENRES)).confidence > 0.75
    tie = octave.Choice(bpm=1.0, factor=1.0, confidence=0.0, evidence='x', margin=0.0)
    assert tie.ambiguous
    assert math.isclose(1.0 - 0.5 * math.exp(-octave.CERTAINTY_RATE * 0.0), 0.5)


def test_no_raw_confidence_means_no_confidence():
    assert choose_octave(150.0, None).confidence == 0.0


@pytest.mark.parametrize(
    ('ratio', 'expected'),
    [(None, 0.0), (1.0, 0.0), (1.4, 0.0), (float('nan'), 0.0)],
)
def test_the_audio_term_is_zero_without_evidence_against(ratio, expected):
    assert octave.audio_term(ratio) == expected


def test_the_audio_term_bites_below_the_knee():
    assert octave.audio_term(0.8) > -0.5
    assert octave.audio_term(0.47) < -3.0


def test_band_prior_puts_the_band_edges_at_one_sigma():
    prior = octave.band_prior((135.0, 175.0))
    assert math.isclose(2**prior.centre, math.sqrt(135.0 * 175.0))
    assert math.isclose(prior.spread, math.log2(175.0 / 135.0) / 2)


@pytest.mark.parametrize(
    ('path', 'root'),
    [
        ('/mnt/music/Hitzone/Hitzone 33/CD/a.mp3', 'Hitzone'),
        ('/mnt/music/Top 100/x.mp3', 'Top 100'),
        ('/elsewhere/Soundcloud/x.mp3', 'elsewhere'),
        (None, None),
        ('', None),
    ],
)
def test_root_of(path, root):
    assert octave.root_of(path) == root


# ----------------------------------------------------------------------------- GetSongBPM (issue #152)


def _listed(bpm):
    """A GetSongBPM tempo as the evidence carries it."""
    return Prior.around(bpm, octave.EXTERNAL_SPREAD)


def test_a_listed_tempo_makes_the_hazes_fold_reliable():
    evidence = Evidence(root='Hitzone', genre_priors=GENRES, external=_listed(128.0))
    choice = choose_octave(64.0, 1.0, evidence, Scores(0.5693, None, 0.4739))
    assert (choice.bpm, choice.evidence, choice.external_bpm) == (128.0, octave.EVIDENCE_EXTERNAL, 128.0)
    assert choice.confidence >= 0.75


def test_a_listed_half_time_keeps_a_ballad_at_its_measured_octave():
    evidence = Evidence(root='Spotify', genre_priors=GENRES, external=_listed(72.0))
    choice = choose_octave(144.4, 0.9, evidence)
    assert choice.bpm == pytest.approx(72.2)
    assert choice.evidence == octave.EVIDENCE_EXTERNAL


def test_a_listed_tempo_near_no_octave_is_another_recording_and_ignored():
    evidence = Evidence(root='Hitzone', genre_priors=GENRES, external=_listed(100.0))
    with_it = choose_octave(64.0, 1.0, evidence, Scores(0.5693, None, 0.4739))
    without = choose_octave(64.0, 1.0, Evidence(root='Hitzone', genre_priors=GENRES), Scores(0.5693, None, 0.4739))
    assert with_it == without
    assert with_it.external_bpm is None


def test_a_listed_fast_tempo_vouches_for_a_doubling_above_the_limit():
    """Without it a genre-less 107 never doubles to 214; with GetSongBPM saying 214 it may."""
    plain = choose_octave(107.0, 0.9, Evidence(root='Spotify'))
    assert plain.bpm == 107.0
    listed = choose_octave(107.0, 0.9, Evidence(root='Spotify', external=_listed(214.0)))
    assert listed.bpm == 214.0


def test_weak_priors_means_a_mainstream_path_without_label_or_artist_prior():
    assert octave.weak_priors(Evidence(root='Hitzone'))
    assert octave.weak_priors(Evidence(root='top 100', artist=Prior.around(120, 0.2, 2)))  # too thin
    assert not octave.weak_priors(Evidence(root='Soundcloud'))
    assert not octave.weak_priors(Evidence(root='Lidarr', artist=Prior.around(120, 0.2, 40)))
    assert not octave.weak_priors(Evidence(root='Spotify', label=GENOSHA_RECORDS))


# ----------------------------------------------------------------------------- Mutation pilot (issue #261)
# Each test below kills mutants that survived the first mutmut run: the outcome was right, but
# no test pinned the number, the boundary or the branch that produced it.


def test_a_fold_keeps_the_raw_confidence_times_certainty_and_the_fold_discount():
    choice = choose_octave(64.123, 0.8, Evidence(genres=('hardstyle',), genre_priors=GENRES))
    assert choice.bpm == 128.25
    assert choice.factor == 2.0
    assert choice.margin == 4.202
    expected = 0.8 * (1.0 - 0.5 * math.exp(-octave.CERTAINTY_RATE * 4.202)) * octave.FOLD_DISCOUNT
    assert choice.confidence == round(expected, 3) == 0.718


def test_confidence_never_passes_one():
    assert choose_octave(150.0, 1.5).confidence == 1.0


def test_an_unsettled_estimate_has_the_confidence_of_a_tie():
    """A fast reading whose uploader folder sides with the half, while the audio picks the reading:
    the reading stays, but nothing real backs it (the second unsettled branch of choose_octave)."""
    evidence = Evidence(folder=Prior.around(110.0, 0.1, 50))
    choice = choose_octave(450.0, 1.0, evidence, Scores(0.5, 0.31, None))
    assert (choice.bpm, choice.evidence, choice.margin, choice.confidence) == (
        450.0,
        octave.EVIDENCE_UNSETTLED,
        0.0,
        0.5,
    )


def test_a_reading_with_no_octave_in_range_keeps_the_full_margin():
    # Half of 1100 is above 500 and double is far above the fold limit: one candidate only.
    choice = choose_octave(1100.0, 1.0, Evidence(), Scores(0.5, 0.1, None))
    assert (choice.bpm, choice.evidence, choice.margin) == (1100.0, octave.EVIDENCE_ESTIMATE, 10.0)


def test_the_fold_up_limit_itself_is_not_fast():
    # At exactly 205 the reading is not "fast": the neutral prior may halve it, nothing is unsettled.
    choice = choose_octave(octave.FOLD_UP_LIMIT, 1.0)
    assert choice.evidence == octave.EVIDENCE_NEUTRAL


def test_a_half_out_of_range_does_not_stop_the_doubling():
    # Half of 70 is below 40; the doubled 140 must still be weighed.
    assert choose_octave(70.0, 1.0, Evidence(genres=('hardstyle',), genre_priors=GENRES)).bpm == 140.0


def test_the_implausibility_penalty_starts_past_the_limits():
    def neutral(bpm):
        return octave._terms(bpm, 1.0, bpm, Evidence(), None)[octave.EVIDENCE_NEUTRAL]

    def plain(bpm):
        return -octave.W_NEUTRAL_ALONE * octave._penalty(bpm, Prior.around(135.0, octave.NEUTRAL_SPREAD))

    assert math.isclose(neutral(octave.FOLD_UP_LIMIT), plain(octave.FOLD_UP_LIMIT))
    assert math.isclose(neutral(octave.IMPLAUSIBLE_BELOW), plain(octave.IMPLAUSIBLE_BELOW))
    assert math.isclose(neutral(206.0), plain(206.0) - octave.IMPLAUSIBLE_PENALTY)
    assert math.isclose(neutral(69.0), plain(69.0) - octave.IMPLAUSIBLE_PENALTY)


def test_any_track_evidence_lowers_the_neutral_weight():
    def neutral(evidence):
        return octave._terms(150.0, 1.0, 150.0, evidence, None)[octave.EVIDENCE_NEUTRAL]

    alone = neutral(Evidence())
    ratio = octave.W_NEUTRAL_WITH_EVIDENCE / octave.W_NEUTRAL_ALONE
    good = Prior.around(150.0, 0.1, 50)
    for evidence in (
        Evidence(label=good),
        Evidence(artist=good),
        Evidence(folder=good),
        Evidence(genres=('hardstyle',), genre_priors=GENRES),
        Evidence(external=Prior.around(150.0, octave.EXTERNAL_SPREAD)),
    ):
        assert math.isclose(neutral(evidence), alone * ratio), evidence


def test_thin_priors_add_no_term_and_leave_the_neutral_weight_alone():
    thin = Prior.around(150.0, 0.1, 2)
    terms = octave._terms(150.0, 1.0, 150.0, Evidence(label=thin, artist=thin, folder=thin), None)
    assert set(terms) == {octave.EVIDENCE_ESTIMATE, octave.EVIDENCE_NEUTRAL}
    assert terms == octave._terms(150.0, 1.0, 150.0, Evidence(), None)


def test_the_path_prior_counts_half_next_to_a_genre():
    alone = octave._terms(150.0, 1.0, 150.0, Evidence(root='Hitzone'), None)[octave.EVIDENCE_PATH]
    with_genre = octave._terms(
        150.0, 1.0, 150.0, Evidence(root='Hitzone', genres=('hardstyle',), genre_priors=GENRES), None
    )[octave.EVIDENCE_PATH]
    assert alone < 0.0
    assert math.isclose(with_genre, alone * octave.PATH_WITH_GENRE)


def test_a_learned_prior_at_the_sample_and_spread_limits_still_counts():
    at_limits = Prior.around(150.0, octave.MAX_SPREAD, 10)
    assert octave._learned_weight(at_limits, 1.5, 10, 20) == 0.5
    assert octave._learned_weight(Prior.around(150.0, octave.MAX_SPREAD, 9), 1.5, 10, 20) == 0.0


def test_an_empty_or_unknown_genre_does_not_hide_a_known_one():
    for genres in (('', 'hardstyle'), ('aaa unknown', 'hardstyle')):
        assert octave.genre_evidence(genres, GENRES)[0] == GENRES['hardstyle']


def test_a_band_weighs_less_than_a_learned_genre():
    _, weight, kind = octave.genre_evidence(('hardstyle',), {})
    assert kind == octave.EVIDENCE_BAND
    assert math.isclose(weight, octave.W_GENRE * octave.BAND_WEIGHT)


def test_the_reading_itself_is_vouched_against_its_other_octave():
    uptempo = octave.genre_evidence(('uptempo hardcore',), GENRES)
    hardstyle = octave.genre_evidence(('hardstyle',), GENRES)
    # A fast reading is compared with its half.
    assert octave._vouched(Evidence(), uptempo, 220.0, 220.0)
    assert not octave._vouched(Evidence(), hardstyle, 220.0, 220.0)
    # A slow reading is compared with its double.
    assert octave._vouched(Evidence(), (Prior.around(60.0, 0.1), 1.0, 'genre'), 60.0, 60.0)
    assert not octave._vouched(Evidence(), (Prior.around(100.0, 0.1), 1.0, 'genre'), 60.0, 60.0)
    # A reading at exactly the fold limit is not fast: it is compared with its double.
    assert not octave._vouched(Evidence(), (Prior.around(300.0, 0.1), 1.0, 'genre'), 205.0, 205.0)
    # A doubled candidate is compared with the reading, not with another octave.
    assert not octave._vouched(Evidence(), (Prior.around(150.0, 0.1), 1.0, 'genre'), 214.0, 107.0)


def test_a_thin_label_vouches_for_nothing():
    assert not octave._vouched(Evidence(label=Prior.around(220.0, 0.1, 2)), None, 220.0, 220.0)
    thin = Evidence(label=Prior.around(110.0, 0.1, 2))
    assert choose_octave(220.0, 1.0, thin).evidence == octave.EVIDENCE_UNSETTLED


def test_a_listed_half_tempo_halves_a_fast_reading():
    choice = choose_octave(240.0, 1.0, Evidence(external=_listed(120.0)))
    assert (choice.bpm, choice.evidence, choice.external_bpm) == (120.0, octave.EVIDENCE_EXTERNAL, 120.0)


def test_a_listed_tempo_equal_to_the_reading_matches():
    assert octave.external_prior(Evidence(external=_listed(150.0)), 150.0) is not None


def test_the_genre_alone_supports_a_fast_reading():
    uptempo = octave.genre_evidence(('uptempo hardcore',), GENRES)
    assert octave._estimate_supported(Evidence(), uptempo, 220.0, None)
    choice = choose_octave(220.0, 1.0, Evidence(genres=('uptempo hardcore',), genre_priors=GENRES))
    assert (choice.bpm, choice.evidence) == (220.0, octave.EVIDENCE_GENRE)


def test_only_a_clearly_weaker_half_pulse_supports_a_fast_reading():
    assert octave._estimate_supported(Evidence(), None, 220.0, Scores(0.5, 0.25, None))
    assert not octave._estimate_supported(Evidence(), None, 220.0, Scores(0.2, 0.15, None))
    assert not octave._estimate_supported(Evidence(), None, 220.0, Scores(0.0, 0.1, None))
    assert not octave._estimate_supported(Evidence(), None, 220.0, None)


def test_a_prior_nearer_the_half_does_not_support_a_fast_reading():
    assert not octave._estimate_supported(Evidence(label=Prior.around(140.0, 0.1, 50)), None, 220.0, None)
    assert octave._estimate_supported(Evidence(external=_listed(220.0)), None, 220.0, None)


def test_a_zero_reading_has_no_listed_tempo():
    assert octave.external_prior(Evidence(external=_listed(120.0)), 0.0) is None


def test_the_listed_tempo_is_reported_to_two_decimals():
    choice = choose_octave(123.456, 1.0, Evidence(external=_listed(123.456)))
    assert choice.external_bpm == 123.46
    assert choice.bpm == 123.46


def test_the_octave_bounds_40_and_500_are_candidates():
    at_40 = {'x': Prior.around(40.0, 0.1, 100)}
    assert choose_octave(80.0, 1.0, Evidence(genres=('x',), genre_priors=at_40)).bpm == 40.0
    at_500 = {'x': Prior.around(500.0, 0.1, 100)}
    assert choose_octave(250.0, 1.0, Evidence(genres=('x',), genre_priors=at_500)).bpm == 500.0


def test_a_double_at_exactly_the_fold_limit_needs_no_vouching():
    # An artist prior never vouches, yet a double of exactly 205 is not above the limit.
    choice = choose_octave(102.5, 1.0, Evidence(artist=Prior.around(205.0, 0.1, 50)))
    assert choice.bpm == 205.0


def test_a_music_root_with_a_trailing_slash_works_the_same():
    assert octave.folder_key('/mnt/music/Soundcloud/Up/a.mp3', '/mnt/music/') == 'soundcloud/up'
    assert octave.root_of('/mnt/music/Hitzone/a.mp3', '/mnt/music/') == 'Hitzone'
