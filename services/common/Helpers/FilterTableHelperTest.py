import unittest
from unittest.mock import MagicMock, patch

from services.common.Helpers.FilterTableHelper import MAX_CHAIN_DEPTH, FilterTableHelper, resolve_redirect_chains


class FilterTableHelperTest(unittest.TestCase):
    def setUp(self):
        patcher = patch('services.common.Helpers.FilterTableHelper.DatabaseConnector')
        self.addCleanup(patcher.stop)
        self.mock_connector_cls = patcher.start()
        self.mock_connection = MagicMock()
        self.mock_cursor = MagicMock()
        self.mock_connection.cursor.return_value.__enter__.return_value = self.mock_cursor
        self.mock_connector_cls.return_value.connect.return_value = self.mock_connection
        self.helper = FilterTableHelper('rules_genres', 'name', 'corrected_genre', preload=False)

    def test_exists_true(self):
        self.mock_cursor.fetchone.return_value = (1,)
        self.assertTrue(self.helper.exists('Hardcore'))
        self.mock_cursor.execute.assert_called_once()

    def test_exists_false(self):
        self.mock_cursor.fetchone.return_value = None
        self.assertFalse(self.helper.exists('UnknownGenre'))

    def test_get_corrected_found(self):
        self.mock_cursor.fetchone.return_value = ('Uptempo Hardcore',)
        result = self.helper.get_corrected('uptempo hardcore')
        self.assertEqual(result, 'Uptempo Hardcore')

    def test_get_corrected_not_found(self):
        self.mock_cursor.fetchone.return_value = None
        result = self.helper.get_corrected('ambient')
        self.assertEqual(result, '')

    def test_get_corrected_or_exists_corrected(self):
        self.mock_cursor.fetchone.return_value = ('speedcore', 'Speedcore')
        result = self.helper.get_corrected_or_exists('speedcore')
        self.assertEqual(result, 'Speedcore')

    def test_get_corrected_or_exists_only_exists(self):
        self.mock_cursor.fetchone.return_value = ('rave', '')
        result = self.helper.get_corrected_or_exists('rave')
        self.assertEqual(result, 'rave')

    def test_get_corrected_or_exists_returns_the_stored_spelling(self):
        self.mock_cursor.fetchone.return_value = ('uptempo', '')
        result = self.helper.get_corrected_or_exists('UPTEMPO')
        self.assertEqual(result, 'uptempo')

    def test_get_corrected_or_exists_asks_the_database_case_insensitively(self):
        self.mock_cursor.fetchone.return_value = ('uptempo', '')
        self.helper.get_corrected_or_exists('Uptempo')
        query = self.mock_cursor.execute.call_args[0][0]
        self.assertIn('LOWER(name) = LOWER(%s)', query)

    def test_get_corrected_or_exists_not_found(self):
        self.mock_cursor.fetchone.return_value = None
        result = self.helper.get_corrected_or_exists('jazz')
        self.assertFalse(result)

    def test_add_with_correction_success(self):
        self.assertTrue(self.helper.add('Hard Tek', 'Hardtek'))
        self.mock_connection.commit.assert_called_once()

    def test_add_with_correction_failure(self):
        self.mock_cursor.execute.side_effect = Exception('Insert error')
        result = self.helper.add('Terror', 'Terrorcore')
        self.assertFalse(result)
        self.mock_connection.rollback.assert_called_once()

    def test_get_all(self):
        self.mock_cursor.fetchall.return_value = [('Hardcore',), ('Terror',), ('Speedcore',)]
        result = self.helper.get_all()
        self.assertEqual(result, ['Hardcore', 'Speedcore', 'Terror'])

    def test_reload_replaces_the_cached_values(self):
        helper = FilterTableHelper('rules_ignored_artists', 'name', 'corrected_name', preload=False)
        helper.cache_enabled = True
        helper._canonical_map = {'old': 'Old'}
        helper._corrected_map = {'old': 'Older'}
        self.mock_cursor.fetchall.return_value = [('Typo Name', 'Correct Name')]
        helper.reload()
        self.assertEqual(helper.get_corrected('Typo Name'), 'Correct Name')
        self.assertEqual(helper.get_corrected('old'), '')

    def test_reload_does_nothing_when_the_helper_is_not_cached(self):
        self.helper.reload()
        self.mock_cursor.execute.assert_not_called()


class FilterTableHelperCachedTest(unittest.TestCase):
    """The preloaded path, which is the one every long-running service uses.

    SoundCloud hands out genres in whatever casing the uploader typed, so a
    lookup that only matches the stored spelling silently throws away genres
    that are in `rules_genres` under a different casing.
    """

    def setUp(self):
        patcher = patch('services.common.Helpers.FilterTableHelper.DatabaseConnector')
        self.addCleanup(patcher.stop)
        self.mock_connector_cls = patcher.start()
        self.mock_connection = MagicMock()
        self.mock_cursor = MagicMock()
        self.mock_connection.cursor.return_value.__enter__.return_value = self.mock_cursor
        self.mock_connector_cls.return_value.connect.return_value = self.mock_connection
        self.mock_cursor.fetchall.return_value = [
            ('uptempo', None),
            ('Hardcore', ''),
            ('uptempo hardcore', 'Uptempo Hardcore'),
        ]
        self.helper = FilterTableHelper('rules_genres', 'name', 'corrected_genre')

    def test_exists_ignores_case(self):
        self.assertTrue(self.helper.exists('HARDCORE'))

    def test_get_corrected_or_exists_ignores_case(self):
        self.assertEqual(self.helper.get_corrected_or_exists('Uptempo'), 'uptempo')

    def test_get_corrected_or_exists_returns_the_stored_spelling(self):
        self.assertEqual(self.helper.get_corrected_or_exists('hardcore'), 'Hardcore')

    def test_get_corrected_or_exists_prefers_the_correction(self):
        self.assertEqual(self.helper.get_corrected_or_exists('UPTEMPO HARDCORE'), 'Uptempo Hardcore')

    def test_get_corrected_ignores_case(self):
        self.assertEqual(self.helper.get_corrected('Uptempo Hardcore'), 'Uptempo Hardcore')

    def test_unknown_genre_is_still_rejected(self):
        self.assertFalse(self.helper.get_corrected_or_exists('jazz'))


class ResolveRedirectChainsTest(unittest.TestCase):
    """Bug 080: a redirect to a name that is itself redirected wrote the middle name."""

    def test_a_single_hop_is_left_as_it_is(self):
        resolved, paths, cycles = resolve_redirect_chains({'Dr.Peacock': 'Dr. Peacock'})
        self.assertEqual(resolved, {'Dr.Peacock': 'Dr. Peacock'})
        self.assertEqual(paths, {})
        self.assertEqual(cycles, [])

    def test_a_chain_resolves_to_its_final_target(self):
        resolved, paths, _cycles = resolve_redirect_chains({'Y': 'X', 'X': 'Z', 'W': 'y'})
        self.assertEqual(resolved, {'Y': 'Z', 'X': 'Z', 'W': 'Z'})
        self.assertEqual(paths['Y'], ['Y', 'X', 'Z'])
        # Matched case-insensitively, the way the helper looks names up.
        self.assertEqual(paths['W'], ['W', 'Y', 'X', 'Z'])

    def test_a_casing_fix_of_the_name_itself_is_not_a_loop(self):
        resolved, _paths, cycles = resolve_redirect_chains({'angerfist': 'Angerfist', 'Angerfst': 'angerfist'})
        self.assertEqual(cycles, [])
        self.assertEqual(resolved['angerfist'], 'Angerfist')
        self.assertEqual(resolved['Angerfst'], 'Angerfist')

    def test_a_loop_is_reported_once_and_settles_on_its_first_name(self):
        resolved, paths, cycles = resolve_redirect_chains({'b': 'c', 'c': 'a', 'a': 'b', 'd': 'a'})
        self.assertEqual(cycles, [['a', 'b', 'c']])
        # Every member, and the name that runs into the loop, ends on the anchor, and the
        # anchor ends on itself: a second pass changes nothing (issue #237).
        self.assertEqual(resolved, {'b': 'a', 'c': 'a', 'a': 'a', 'd': 'a'})
        self.assertEqual(paths, {})

    def test_the_sinner_loop_settles_on_sinner(self):
        """Issue #237: production rejects each with the other as its correction."""
        resolved, _paths, cycles = resolve_redirect_chains({'Sinner': 'The Sinner', 'The Sinner': 'Sinner'})
        self.assertEqual(cycles, [['Sinner', 'The Sinner']])
        self.assertEqual(resolved, {'Sinner': 'Sinner', 'The Sinner': 'Sinner'})

    def test_the_anchor_is_chosen_without_regard_to_case(self):
        resolved, _paths, cycles = resolve_redirect_chains({'beta': 'Alpha', 'Alpha': 'beta'})
        self.assertEqual(cycles, [['Alpha', 'beta']])
        self.assertEqual(set(resolved.values()), {'Alpha'})

    def test_a_chain_longer_than_the_bound_keeps_its_one_hop_answer(self):
        chain = {f'n{i}': f'n{i + 1}' for i in range(MAX_CHAIN_DEPTH + 5)}
        resolved, _paths, cycles = resolve_redirect_chains(chain)
        self.assertEqual(resolved['n0'], 'n1')
        self.assertEqual(cycles, [])
        # Near the end the chain is short enough to follow.
        self.assertEqual(resolved[f'n{MAX_CHAIN_DEPTH + 3}'], f'n{MAX_CHAIN_DEPTH + 5}')


class FollowChainsPreloadTest(unittest.TestCase):
    def setUp(self):
        patcher = patch('services.common.Helpers.FilterTableHelper.DatabaseConnector')
        self.addCleanup(patcher.stop)
        connector = patcher.start()
        cursor = MagicMock()
        connection = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        connector.return_value.connect.return_value = connection
        cursor.fetchall.return_value = [('Y', 'X'), ('X', 'Z'), ('Loop A', 'Loop B'), ('Loop B', 'Loop A')]

    def test_the_artist_helper_answers_with_the_end_of_the_chain(self):
        helper = FilterTableHelper('rules_ignored_artists', 'name', 'corrected_name', follow_chains=True)
        self.assertEqual(helper.get_corrected('y'), 'Z')
        self.assertEqual(helper.get_corrected_or_exists('Y'), 'Z')
        # A loop settles on its first name, which maps to itself.
        self.assertEqual(helper.get_corrected('Loop B'), 'Loop A')
        self.assertEqual(helper.get_corrected('Loop A'), 'Loop A')

    def test_without_the_flag_the_helper_still_answers_one_hop(self):
        helper = FilterTableHelper('rules_genres', 'name', 'corrected_genre')
        self.assertEqual(helper.get_corrected('Y'), 'X')


class EmojiTwinTest(unittest.TestCase):
    """Issue #237: MariaDB's general_ci calls `MadZON 🥵` and `MadZON 🦘` equal; the cache must not."""

    def setUp(self):
        patcher = patch('services.common.Helpers.FilterTableHelper.DatabaseConnector')
        self.addCleanup(patcher.stop)
        connector = patcher.start()
        cursor = MagicMock()
        connection = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor
        connector.return_value.connect.return_value = connection
        cursor.fetchall.return_value = [('MadZON 🥵', 'MadZON')]
        self.helper = FilterTableHelper('rules_ignored_artists', 'name', 'corrected_name', follow_chains=True)

    def test_the_rejected_variant_is_corrected(self):
        self.assertTrue(self.helper.exists('MadZON 🥵'))
        self.assertEqual(self.helper.get_corrected('MadZON 🥵'), 'MadZON')

    def test_another_emoji_variant_is_not_rejected(self):
        self.assertFalse(self.helper.exists('MadZON 🦘'))
        self.assertEqual(self.helper.get_corrected('MadZON 🦘'), '')
        self.assertFalse(self.helper.get_corrected_or_exists('MadZON 🦘'))


class RecoveryAfterAFailedReadTest(unittest.TestCase):
    """Issue #237: the downloader started while MariaDB was down and tagged with no rejections."""

    def setUp(self):
        patcher = patch('services.common.Helpers.FilterTableHelper.DatabaseConnector')
        self.addCleanup(patcher.stop)
        self.connector = patcher.start()
        self.cursor = MagicMock()
        self.connection = MagicMock()
        self.connection.cursor.return_value.__enter__.return_value = self.cursor
        self.cursor.fetchall.return_value = [('Studio Brussel', None)]
        clock = patch('services.common.Helpers.FilterTableHelper.time.monotonic', return_value=1000.0)
        self.addCleanup(clock.stop)
        self.clock = clock.start()

    def _helper_whose_first_read_fails(self):
        self.connector.return_value.connect.side_effect = [
            Exception("(2003, \"Can't connect to MySQL server on 'db'\")"),
            self.connection,
        ]
        return FilterTableHelper('rules_ignored_artists', 'name', 'corrected_name', follow_chains=True)

    def test_a_failed_start_up_read_is_retried_once_the_cache_is_stale(self):
        helper = self._helper_whose_first_read_fails()
        self.assertFalse(helper.exists('Studio Brussel'))
        self.clock.return_value = 1000.0 + FilterTableHelper.STALE_AFTER_SECONDS
        self.assertTrue(helper.exists('Studio Brussel'))

    def test_the_retry_waits_for_the_stale_window(self):
        helper = self._helper_whose_first_read_fails()
        self.clock.return_value = 1000.0 + FilterTableHelper.STALE_AFTER_SECONDS - 1
        self.assertFalse(helper.exists('Studio Brussel'))
        self.assertEqual(self.connector.return_value.connect.call_count, 1)

    def test_a_failed_reload_keeps_the_previous_snapshot(self):
        self.connector.return_value.connect.side_effect = [self.connection, Exception('down')]
        helper = FilterTableHelper('rules_ignored_artists', 'name', 'corrected_name', follow_chains=True)
        helper.reload()
        self.assertTrue(helper.exists('Studio Brussel'))

    def test_a_new_decision_reaches_a_running_process(self):
        self.connector.return_value.connect.return_value = self.connection
        helper = FilterTableHelper('rules_ignored_artists', 'name', 'corrected_name', follow_chains=True)
        self.cursor.fetchall.return_value = [('Studio Brussel', None), ('MNM', None)]
        self.assertFalse(helper.exists('MNM'))
        self.clock.return_value = 1000.0 + FilterTableHelper.STALE_AFTER_SECONDS
        self.assertTrue(helper.exists('MNM'))


unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(FilterTableHelperTest))
