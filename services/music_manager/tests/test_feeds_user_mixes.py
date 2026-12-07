"""A listener's own daily mixes (docs/designs/custom-daily-mixes/, issue #273): what a row may
hold, which policy it builds, and how the store seeds, adds, removes and orders them."""

import json
import unittest
from unittest.mock import MagicMock

from services.music_manager.feeds import user_mixes
from services.music_manager.feeds.build import in_hardness_band, range_subtitle
from services.music_manager.feeds.policy import POLICIES, RANGE_BAND, resize, with_recent_split
from services.music_manager.tests.scripted_cursor import ScriptedCursor, assert_atomic, transaction_log


def _mix(kind='band', params=None, slug='mix-7', name='Mijn mix', position=0):
    return user_mixes.UserMix(slug=slug, kind=kind, name=name, position=position, params=params or {})


def _conn(cursor):
    conn = MagicMock()
    conn.cursor.return_value = cursor
    return conn


class ValidateParamsTest(unittest.TestCase):
    def test_a_null_key_is_standaard_and_left_out(self):
        self.assertEqual(
            user_mixes.validate_params('label', {'pools': None, 'max_per_artist': 4}), {'max_per_artist': 4}
        )

    def test_a_band_mix_without_hardness_is_the_middle_band(self):
        self.assertEqual(user_mixes.validate_params('band', {}), {'band': 'mid'})

    def test_hardness_handles_replace_a_seeded_band(self):
        params = user_mixes.validate_params('band', {'band': 'soft', 'hardness_min': 0, 'hardness_max': 40})
        self.assertEqual(params, {'hardness_min': 0, 'hardness_max': 40})

    def test_pools_are_stored_sorted_and_once(self):
        self.assertEqual(
            user_mixes.validate_params('artist', {'pools': ['unheard', 'loved', 'unheard']}),
            {'pools': ['loved', 'unheard']},
        )

    def test_refused_values(self):
        cases = [
            ('band', {'hardness_min': 50, 'hardness_max': 40}),
            ('band', {'hardness_min': 10}),
            ('band', {'hardness_min': -1, 'hardness_max': 40}),
            ('band', {'hardness_min': True, 'hardness_max': 40}),
            ('band', {'band': 'extreme'}),
            ('band', {'pools': []}),
            ('band', {'pools': ['popular']}),
            ('band', {'recent_percent': 101}),
            ('band', {'recent_window_days': 6}),
            ('band', {'older_min_rating': 0}),
            ('band', {'max_per_artist': 21}),
            ('band', {'max_track_minutes': 2.5}),
            ('artist', {'recent_percent': 50}),
            ('artist', {'hardness_min': 0, 'hardness_max': 10}),
            ('label', {'shuffle': True}),
            ('old-hits', {'pools': ['any']}),
            ('mood', {}),
            ('band', ['not', 'an', 'object']),
        ]
        for kind, params in cases:
            with self.subTest(kind=kind, params=params), self.assertRaises(ValueError):
                user_mixes.validate_params(kind, params)

    def test_a_name_is_trimmed_and_bounded(self):
        self.assertEqual(user_mixes.validate_name('  Ochtend  '), 'Ochtend')
        for bad in ('', '   ', None, 'x' * 61):
            with self.subTest(name=bad), self.assertRaises(ValueError):
                user_mixes.validate_name(bad)


class FilterParamsTest(unittest.TestCase):
    """A hardness mix's own filter (docs/designs/smart-lists/)."""

    def test_names_are_trimmed_and_a_repeat_keeps_its_first_spelling(self):
        params = user_mixes.validate_params('band', {'genres': ['  Raw Hardstyle ', 'raw hardstyle', 'Rawstyle']})
        self.assertEqual(params, {'band': 'mid', 'genres': ['Raw Hardstyle', 'Rawstyle']})

    def test_an_empty_list_is_standaard_and_left_out(self):
        params = user_mixes.validate_params('band', {'genres': [], 'artists': None, 'labels': ['Dirty Workz']})
        self.assertEqual(params, {'band': 'mid', 'labels': ['Dirty Workz']})

    def test_refused_filters(self):
        cases = [
            ('band', {'genres': 'Raw Hardstyle'}),
            ('band', {'genres': [1]}),
            ('band', {'genres': ['  ']}),
            ('band', {'artists': ['x' * 256]}),
            ('band', {'labels': [f'Label {i}' for i in range(26)]}),
            ('artist', {'genres': ['Raw Hardstyle']}),
            ('label', {'artists': ['Angerfist']}),
            ('old-hits', {'labels': ['Dirty Workz']}),
        ]
        for kind, params in cases:
            with self.subTest(kind=kind, params=params), self.assertRaises(ValueError):
                user_mixes.validate_params(kind, params)

    def test_the_most_names_a_list_takes(self):
        names = [f'Label {i}' for i in range(user_mixes.MAX_FILTER_NAMES)]
        self.assertEqual(user_mixes.validate_params('band', {'labels': names})['labels'], names)

    def test_a_filter_becomes_the_policy_s_name_lists(self):
        policy = user_mixes.base_policy(_mix())
        filtered = user_mixes.apply_overrides(
            policy,
            {'genres': ['Raw Hardstyle'], 'artists': ['Sub Zero Project', 'Rebelion'], 'labels': ['Dirty Workz']},
        )
        self.assertEqual(filtered.filter_genres, ('Raw Hardstyle',))
        self.assertEqual(filtered.filter_artists, ('Sub Zero Project', 'Rebelion'))
        self.assertEqual(filtered.filter_labels, ('Dirty Workz',))

    def test_no_filter_leaves_the_policy_unfiltered(self):
        policy = user_mixes.base_policy(_mix())
        self.assertEqual(user_mixes.apply_overrides(policy, {'max_per_artist': 3}).filter_genres, ())

    def test_the_standaard_of_a_filter_is_an_empty_list_on_a_band_mix_only(self):
        sized = with_recent_split(resize(user_mixes.base_policy(_mix()), 100), 0.5, 365, 3)
        values = user_mixes.defaults(_mix(), sized, (50.0, 75.0))
        self.assertEqual((values['genres'], values['artists'], values['labels']), ([], [], []))
        self.assertNotIn('genres', user_mixes.defaults(_mix(kind='label'), sized, (50.0, 75.0)))


class ParseStoredTest(unittest.TestCase):
    def test_an_unusable_value_falls_back_to_standaard_with_a_warning(self):
        stored = json.dumps({'max_per_artist': 99, 'pools': ['loved']})
        with self.assertLogs('services.music_manager.feeds.user_mixes', 'WARNING'):
            params = user_mixes.parse_stored('band', stored, 'mix-1')
        self.assertEqual(params, {'pools': ['loved'], 'band': 'mid'})

    def test_unreadable_json_is_every_default(self):
        with self.assertLogs('services.music_manager.feeds.user_mixes', 'WARNING'):
            self.assertEqual(user_mixes.parse_stored('label', '{oops', 'mix-1'), {})

    def test_a_crossed_range_falls_back_to_the_middle_band(self):
        with self.assertLogs('services.music_manager.feeds.user_mixes', 'WARNING'):
            params = user_mixes.parse_stored('band', json.dumps({'hardness_min': 60, 'hardness_max': 20}), 'mix-1')
        self.assertEqual(params, {'band': 'mid'})


class PolicyTest(unittest.TestCase):
    def test_a_seeded_row_builds_the_built_in_policy(self):
        """The release-day promise: a seeded mix is the same policy under the same slug."""
        for slug, kind, name, params in user_mixes.SEED:
            with self.subTest(slug=slug):
                mix = _mix(kind=kind, params=dict(params), slug=slug, name=name)
                policy = user_mixes.base_policy(mix)
                expected = POLICIES.get(slug) or policy
                self.assertEqual(policy, expected)
                self.assertEqual(user_mixes.apply_overrides(policy, mix.params), policy)

    def test_a_hardness_range_becomes_a_range_band(self):
        policy = user_mixes.base_policy(_mix(params={'hardness_min': 20, 'hardness_max': 40}))
        self.assertEqual(
            (policy.slug, policy.hardness_band, policy.hardness_range), ('mix-7', RANGE_BAND, (20.0, 40.0))
        )
        self.assertTrue(in_hardness_band(policy, 20, 20, 40))
        self.assertTrue(in_hardness_band(policy, 40, 20, 40))
        self.assertFalse(in_hardness_band(policy, 41, 20, 40))

    def test_a_fixed_band_still_follows_the_server_edges(self):
        policy = user_mixes.base_policy(_mix(params={'band': 'hard'}))
        self.assertTrue(in_hardness_band(policy, 80, 50, 75))
        self.assertFalse(in_hardness_band(policy, 60, 50, 75))

    def test_overrides_win_over_the_settings_and_standaard_keeps_them(self):
        sized = with_recent_split(resize(user_mixes.base_policy(_mix(kind='label', slug='mix-3')), 100), 0.5, 365, 3)
        policy = user_mixes.apply_overrides(
            sized,
            {'pools': ['unheard'], 'recent_percent': 80, 'older_min_rating': 4, 'max_track_minutes': 8},
        )
        self.assertEqual(policy.pools, frozenset({'unheard'}))
        self.assertEqual((policy.recent_share, policy.older_min_rating), (0.8, 4))
        self.assertEqual(policy.max_track_seconds, 480)
        self.assertEqual(policy.recent_window_days, 365)

    def test_a_split_override_never_switches_the_split_on(self):
        artist = user_mixes.base_policy(_mix(kind='artist', slug='mix-4'))
        self.assertIsNone(user_mixes.apply_overrides(artist, {'recent_percent': 80}).recent_share)

    def test_defaults_are_the_kinds_keys_with_the_band_edges_as_handles(self):
        mix = _mix(params={'band': 'soft'}, slug='daily-mix-soft')
        sized = with_recent_split(resize(user_mixes.base_policy(mix), 100), 0.5, 365, 3)
        values = user_mixes.defaults(mix, sized, (50.0, 75.0))
        self.assertEqual((values['hardness_min'], values['hardness_max']), (0.0, 50.0))
        self.assertEqual(values['pools'], ['loved', 'unheard'])
        self.assertEqual(values['recent_percent'], 50)
        self.assertNotIn('band', values)
        self.assertEqual(set(user_mixes.defaults(_mix(kind='artist'), sized, (50, 75))), {'pools', 'max_track_minutes'})
        self.assertEqual(user_mixes.defaults(_mix(kind='old-hits'), sized, (50, 75)), {})

    def test_the_range_subtitle_reads_an_open_end_as_one_bound(self):
        self.assertEqual(range_subtitle(0, 40), '≤ 40 hardheid')
        self.assertEqual(range_subtitle(60, 100), '≥ 60 hardheid')
        self.assertEqual(range_subtitle(20, 40), '20–40 hardheid')


class SeedTest(unittest.TestCase):
    def test_a_new_listener_gets_the_six_mixes_and_the_marker_in_one_transaction(self):
        cursor = ScriptedCursor(rowcount=1)
        conn = _conn(cursor)
        log = transaction_log(conn, cursor)
        user_mixes.ensure_seeded(conn, 'anna')
        assert_atomic(self, log, 'INSERT IGNORE INTO feeds_user_mixes_seeded', 'INSERT IGNORE INTO feeds_user_mixes (')
        inserts = cursor.statements_matching('INSERT IGNORE INTO feeds_user_mixes (')
        self.assertEqual([params[1] for _, params in inserts], [slug for slug, *_ in user_mixes.SEED])
        self.assertEqual([params[4] for _, params in inserts], list(range(6)))

    def test_a_seeded_listener_who_deleted_everything_gets_nothing_back(self):
        cursor = ScriptedCursor([('FROM feeds_user_mixes_seeded', None, {'1': 1})])
        user_mixes.ensure_seeded(_conn(cursor), 'anna')
        self.assertFalse(cursor.statements_matching('INSERT'))

    def test_the_second_of_two_parallel_first_requests_inserts_no_mixes(self):
        cursor = ScriptedCursor(rowcount=0)
        user_mixes.ensure_seeded(_conn(cursor), 'anna')
        self.assertTrue(cursor.statements_matching('INSERT IGNORE INTO feeds_user_mixes_seeded'))
        self.assertFalse(cursor.statements_matching('INSERT IGNORE INTO feeds_user_mixes ('))


_SEEDED = ('FROM feeds_user_mixes_seeded', None, {'1': 1})


def _rows(count, kind='band'):
    return [{'slug': f'mix-{i}', 'kind': kind, 'position': i} for i in range(count)]


class StoreTest(unittest.TestCase):
    def test_a_new_mix_goes_last_and_gets_its_id_as_slug(self):
        cursor = ScriptedCursor([_SEEDED, ('FOR UPDATE', None, _rows(3))], lastrowid=42)
        conn = _conn(cursor)
        log = transaction_log(conn, cursor)
        mix = user_mixes.create_mix(conn, 'anna', 'label', 'Labels', {'max_per_artist': 2})
        self.assertEqual((mix.slug, mix.position), ('mix-42', 3))
        assert_atomic(self, log, 'INSERT INTO feeds_user_mixes', 'UPDATE feeds_user_mixes SET slug')

    def test_the_eleventh_mix_is_refused(self):
        cursor = ScriptedCursor([_SEEDED, ('FOR UPDATE', None, _rows(10))])
        with self.assertRaises(user_mixes.MixError) as raised:
            user_mixes.create_mix(_conn(cursor), 'anna', 'band', 'Nog een', {'band': 'mid'})
        self.assertEqual((raised.exception.code, raised.exception.status), ('mix_limit_reached', 409))
        self.assertFalse(cursor.statements_matching('INSERT INTO feeds_user_mixes'))

    def test_a_second_old_hits_is_refused_and_a_first_one_keeps_its_slug(self):
        taken = ScriptedCursor([_SEEDED, ('FOR UPDATE', None, _rows(1, kind='old-hits'))])
        with self.assertRaises(user_mixes.MixError) as raised:
            user_mixes.create_mix(_conn(taken), 'anna', 'old-hits', 'Oud', {})
        self.assertEqual(raised.exception.code, 'mix_kind_exists')
        free = ScriptedCursor([_SEEDED, ('FOR UPDATE', None, _rows(2))])
        self.assertEqual(user_mixes.create_mix(_conn(free), 'anna', 'old-hits', 'Oud', {}).slug, 'old-hits')
        self.assertFalse(free.statements_matching('UPDATE feeds_user_mixes SET slug'))

    def test_delete_removes_the_row_and_its_snapshots_together(self):
        cursor = ScriptedCursor(rowcount=1)
        conn = _conn(cursor)
        log = transaction_log(conn, cursor)
        self.assertTrue(user_mixes.delete_mix(conn, 'anna', 'mix-3'))
        assert_atomic(self, log, 'DELETE FROM feeds_user_mixes', 'DELETE FROM feeds_snapshot')

    def test_delete_of_a_mix_the_listener_lacks_is_false(self):
        cursor = ScriptedCursor(rowcount=0)
        self.assertFalse(user_mixes.delete_mix(_conn(cursor), 'anna', 'mix-3'))
        self.assertFalse(cursor.statements_matching('DELETE FROM feeds_snapshot'))

    def test_reorder_needs_every_mix_once(self):
        stored = [
            {'slug': 'mix-1', 'kind': 'band', 'name': 'a', 'position': 0, 'params': '{}'},
            {'slug': 'mix-2', 'kind': 'label', 'name': 'b', 'position': 1, 'params': '{}'},
        ]
        for slugs in (['mix-1'], ['mix-1', 'mix-1'], ['mix-1', 'mix-2', 'mix-3']):
            cursor = ScriptedCursor([_SEEDED, ('ORDER BY position', None, stored)])
            with self.subTest(slugs=slugs), self.assertRaises(user_mixes.MixError):
                user_mixes.reorder(_conn(cursor), 'anna', slugs)
        cursor = ScriptedCursor([_SEEDED, ('ORDER BY position', None, stored)])
        user_mixes.reorder(_conn(cursor), 'anna', ['mix-2', 'mix-1'])
        updates = cursor.statements_matching('UPDATE feeds_user_mixes SET position')
        self.assertEqual([params for _, params in updates], [(0, 'anna', 'mix-2'), (1, 'anna', 'mix-1')])

    def test_update_keeps_what_the_request_left_out(self):
        stored = {'slug': 'mix-1', 'kind': 'label', 'name': 'Labels', 'position': 0, 'params': '{"max_per_artist": 2}'}
        cursor = ScriptedCursor([_SEEDED, ('AND slug', None, stored)])
        mix = user_mixes.update_mix(_conn(cursor), 'anna', 'mix-1', 'Nieuw', None)
        self.assertEqual((mix.name, mix.params), ('Nieuw', {'max_per_artist': 2}))

    def test_the_digest_changes_with_a_rename(self):
        self.assertNotEqual(user_mixes.digest([_mix(name='a')]), user_mixes.digest([_mix(name='b')]))


if __name__ == '__main__':
    unittest.main()
