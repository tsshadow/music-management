import unittest
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

pytestmark = pytest.mark.mock_base('DatabaseConnector')

import services.music_manager.routers.users  # noqa: E402

services.music_manager.routers.users.run_lms_db_sync = lambda only_sources=None: None
import services.music_manager.database  # noqa: E402

services.music_manager.database.get_db_connection = MagicMock(return_value=None)

from fastapi.testclient import TestClient  # noqa: E402

from services.downloader.account_schedule import AccountCheck  # noqa: E402
from services.downloader.account_snapshot import AccountSnapshot  # noqa: E402
from services.downloader.check_requests import InMemoryCheckRequestStore  # noqa: E402
from services.music_manager.api_key import resolve_system_api_key  # noqa: E402
from services.music_manager.main import app  # noqa: E402
from services.music_manager.routers import sources  # noqa: E402
from services.music_manager.sources import accounts as accounts_module  # noqa: E402
from services.music_manager.sources.accounts import Account, AccountNotFound, AccountStore  # noqa: E402
from services.music_manager.tests.scripted_cursor import ScriptedCursor, assert_atomic, transaction_log  # noqa: E402

NOW = datetime(2026, 12, 2, 12, 0, 0)


class FakeAccountStore:
    def __init__(self):
        self.rows = {
            'youtube': [
                Account('@qdance', modes={'audio': 60, 'video': 1200}),
                Account('@quiet', active=False, modes={'audio': 60}),
            ],
            'soundcloud': [Account('brainimpact', soundcloud_id=42)],
            'telegram': [],
        }
        self.added = []
        self.updates = []

    def accounts(self, source):
        return list(self.rows[source])

    def add(self, source, names, modes=('audio',)):
        self.added.append((source, names, modes))
        known = [name for name in names if name in {a.name for a in self.rows[source]}]
        return [name for name in names if name not in known], known

    def update(self, source, name, active=None, modes=None, min_duration=None):
        self.updates.append((source, name, active, modes, min_duration))
        for account in self.rows[source]:
            if account.name == name:
                return account
        raise AccountNotFound(name)

    def delete(self, source, name):
        return any(account.name == name for account in self.rows[source])


class FakeCheckStore:
    def load(self, source):
        if source != 'youtube':
            return {}
        snapshot = AccountSnapshot(listed=100, held=80, excluded=10, remaining=10, state='complete', taken_at=NOW)
        return {
            '@qdance': AccountCheck(last_checked_at=NOW, snapshot=snapshot),
            '@qdance#video': AccountCheck(last_checked_at=NOW, snapshot=None),
        }


class FakeCoverage:
    def archive_summary(self, source):
        return {}, {}

    def recent_downloads(self, source):
        return 5, 20

    def write_offs(self, source):
        return {}

    def channels(self, source):
        return {}


class SourcesApiTestBase(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.headers = {'x-api-key': resolve_system_api_key()}
        self.store = FakeAccountStore()
        self.requests = InMemoryCheckRequestStore()
        self.state = {'cooldown_remaining': 0}
        patch.object(sources, 'account_store', self.store).start()
        patch.object(sources, 'check_request_store', self.requests).start()
        patch.object(sources, 'check_store', FakeCheckStore()).start()
        patch.object(sources.downloaders, 'coverage_queries', FakeCoverage()).start()
        patch.object(sources, '_rate_state', lambda source: dict(self.state)).start()
        patch.object(sources, '_open_proposals', lambda source: 3).start()

    def tearDown(self):
        patch.stopall()


class ListSourcesTest(SourcesApiTestBase):
    def test_every_source_gets_a_card_with_its_capabilities(self):
        body = self.client.get('/api/sources', headers=self.headers).json()
        keys = [card['key'] for card in body['sources']]
        self.assertEqual(keys, ['youtube', 'soundcloud', 'telegram'])
        youtube = body['sources'][0]
        self.assertEqual(youtube['modes'], ['audio', 'video'])
        self.assertTrue(youtube['coverage'])
        self.assertEqual(youtube['open_proposals'], 3)

    def test_the_card_counts_paused_accounts_apart(self):
        youtube = self.client.get('/api/sources', headers=self.headers).json()['sources'][0]
        self.assertEqual(youtube['totals']['accounts'], 2)
        self.assertEqual(youtube['totals']['paused'], 1)
        self.assertEqual(youtube['totals']['downloads_7d'], 5)

    def test_telegram_has_no_link_proposals(self):
        telegram = self.client.get('/api/sources', headers=self.headers).json()['sources'][2]
        self.assertEqual(telegram['open_proposals'], 0)
        self.assertFalse(telegram['coverage'])


class SourceDetailTest(SourcesApiTestBase):
    def test_a_youtube_channel_is_one_row_with_a_form_per_mode(self):
        body = self.client.get('/api/sources/youtube', headers=self.headers).json()
        row = next(row for row in body['accounts'] if row['name'] == '@qdance')
        self.assertEqual(row['modes'], ['audio', 'video'])
        self.assertEqual([form['mode'] for form in row['forms']], ['audio', 'video'])
        self.assertEqual(row['url'], 'https://www.youtube.com/@qdance')

    def test_row_sums_count_only_forms_that_were_counted(self):
        body = self.client.get('/api/sources/youtube', headers=self.headers).json()
        row = next(row for row in body['accounts'] if row['name'] == '@qdance')
        self.assertEqual(row['listed'], 100)
        self.assertEqual(row['remaining'], 10)
        self.assertAlmostEqual(row['coverage'], 0.9)
        self.assertTrue(row['counted'])

    def test_totals_leave_paused_accounts_out(self):
        body = self.client.get('/api/sources/youtube', headers=self.headers).json()
        # @qdance audio + video; @quiet is paused.
        self.assertEqual(body['totals']['configured'], 2)

    def test_the_latest_check_request_is_on_the_row(self):
        self.requests.enqueue('soundcloud', 'brainimpact', 'curator')
        body = self.client.get('/api/sources/soundcloud', headers=self.headers).json()
        self.assertEqual(body['accounts'][0]['check']['state'], 'queued')

    def test_an_unknown_source_is_404(self):
        self.assertEqual(self.client.get('/api/sources/bandcamp', headers=self.headers).status_code, 404)

    def test_telegram_rows_have_no_coverage(self):
        self.store.rows['telegram'] = [Account('somechannel')]
        body = self.client.get('/api/sources/telegram', headers=self.headers).json()
        self.assertIsNone(body['accounts'][0]['listed'])
        self.assertEqual(body['accounts'][0]['url'], 'https://t.me/somechannel')


class AddAccountsTest(SourcesApiTestBase):
    def test_pasted_urls_are_parsed_and_reported_per_line(self):
        body = self.client.post(
            '/api/sources/soundcloud/accounts',
            headers=self.headers,
            json={'input': 'https://soundcloud.com/brainimpact\nhttps://soundcloud.com/newone/tracks\nurl!'},
        ).json()
        self.assertEqual(body['added'], ['newone'])
        self.assertEqual(body['known'], ['brainimpact'])
        self.assertEqual(body['invalid'], ['url!'])

    def test_youtube_passes_the_chosen_modes(self):
        self.client.post(
            '/api/sources/youtube/accounts',
            headers=self.headers,
            json={'input': '@new', 'modes': ['video', 'audio']},
        )
        self.assertEqual(self.store.added, [('youtube', ['@new'], ('audio', 'video'))])

    def test_an_unknown_mode_is_refused(self):
        response = self.client.post(
            '/api/sources/youtube/accounts', headers=self.headers, json={'input': '@new', 'modes': ['shorts']}
        )
        self.assertEqual(response.status_code, 400)


class UpdateAccountTest(SourcesApiTestBase):
    def test_pause(self):
        response = self.client.patch(
            '/api/sources/soundcloud/accounts', headers=self.headers, json={'name': 'brainimpact', 'active': False}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.store.updates, [('soundcloud', 'brainimpact', False, None, None)])

    def test_both_modes_off_is_refused(self):
        response = self.client.patch(
            '/api/sources/youtube/accounts', headers=self.headers, json={'name': '@qdance', 'modes': []}
        )
        self.assertEqual(response.status_code, 400)

    def test_min_duration_is_youtube_only(self):
        response = self.client.patch(
            '/api/sources/soundcloud/accounts',
            headers=self.headers,
            json={'name': 'brainimpact', 'min_duration': {'audio': 30}},
        )
        self.assertEqual(response.status_code, 400)

    def test_an_unknown_account_is_404(self):
        response = self.client.patch(
            '/api/sources/soundcloud/accounts', headers=self.headers, json={'name': 'nobody', 'active': False}
        )
        self.assertEqual(response.status_code, 404)

    def test_delete_takes_the_name_from_the_query(self):
        response = self.client.delete('/api/sources/youtube/accounts?name=%40qdance', headers=self.headers)
        self.assertEqual(response.status_code, 200)


class CheckNowTest(SourcesApiTestBase):
    def test_a_check_is_queued(self):
        response = self.client.post('/api/sources/soundcloud/check', headers=self.headers, json={'name': 'brainimpact'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['state'], 'queued')

    def test_a_parked_source_refuses_with_the_time_left(self):
        self.state = {'cooldown_remaining': 600, 'cooldown_until': '2026-12-02T12:10:00'}
        response = self.client.post('/api/sources/soundcloud/check', headers=self.headers, json={'name': 'brainimpact'})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()['detail']['cooldown_remaining'], 600)
        self.assertEqual(self.requests.latest('soundcloud'), {})

    def test_an_account_that_is_not_followed_is_404(self):
        response = self.client.post('/api/sources/soundcloud/check', headers=self.headers, json={'name': 'nobody'})
        self.assertEqual(response.status_code, 404)


class AccountStoreTest(unittest.TestCase):
    def _connect(self, cursor):
        conn = MagicMock()
        conn.cursor.return_value = cursor
        return conn

    def test_youtube_rows_fold_into_one_account_per_channel(self):
        cursor = ScriptedCursor(
            [
                (
                    'FROM downloads_youtube_accounts',
                    None,
                    [
                        {'name': '@a', 'download_type': 'audio', 'active': 0, 'min_duration': 60},
                        {'name': '@a', 'download_type': 'video', 'active': 1, 'min_duration': 1800},
                    ],
                )
            ]
        )
        with patch.object(accounts_module, 'get_db_connection', return_value=self._connect(cursor)):
            [account] = AccountStore().accounts('youtube')
        self.assertEqual(account.modes, {'audio': 60, 'video': 1800})
        self.assertTrue(account.active)

    def test_switching_video_on_inserts_the_video_form_in_one_transaction(self):
        rows = [{'name': '@a', 'download_type': 'audio', 'active': 1, 'min_duration': 60}]
        cursor = ScriptedCursor([('SELECT name, download_type', None, rows)])
        conn = self._connect(cursor)
        log = transaction_log(conn, cursor)
        with patch.object(accounts_module, 'get_db_connection', return_value=conn):
            AccountStore().update('youtube', '@a', modes=['audio', 'video'], min_duration={'video': 900})
        inserts = cursor.statements_matching('INSERT INTO downloads_youtube_accounts')
        self.assertEqual(inserts[0][1], ('@a', 'video', 1200, 1))
        assert_atomic(self, log, 'INSERT INTO downloads_youtube_accounts', 'UPDATE downloads_youtube_accounts')

    def test_switching_a_form_off_deletes_it(self):
        rows = [
            {'name': '@a', 'download_type': 'audio', 'active': 1, 'min_duration': 60},
            {'name': '@a', 'download_type': 'video', 'active': 1, 'min_duration': 1200},
        ]
        cursor = ScriptedCursor([('SELECT name, download_type', None, rows)])
        with patch.object(accounts_module, 'get_db_connection', return_value=self._connect(cursor)):
            AccountStore().update('youtube', '@a', modes=['audio'])
        deletes = cursor.statements_matching('DELETE FROM downloads_youtube_accounts')
        self.assertEqual(deletes[0][1], ('@a', 'video'))

    def test_pausing_a_soundcloud_account(self):
        rows = [{'name': 'a', 'soundcloud_id': None, 'active': 1}]
        cursor = ScriptedCursor([('SELECT name, soundcloud_id, active', None, rows)])
        with patch.object(accounts_module, 'get_db_connection', return_value=self._connect(cursor)):
            AccountStore().update('soundcloud', 'a', active=False)
        updates = cursor.statements_matching('UPDATE downloads_soundcloud_accounts SET active')
        self.assertEqual(updates[0][1], (0, 'a'))

    def test_adding_reports_known_accounts_without_writing_them(self):
        rows = [{'name': 'a', 'active': 1, 'added_at': None}]
        cursor = ScriptedCursor([('SELECT name, active, added_at', None, rows)])
        with patch.object(accounts_module, 'get_db_connection', return_value=self._connect(cursor)):
            added, known = AccountStore().add('telegram', ['a', 'b'])
        self.assertEqual((added, known), (['b'], ['a']))
        inserts = cursor.statements_matching('INSERT IGNORE INTO downloads_telegram_accounts')
        self.assertEqual([params for _, params in inserts], [('b',)])
