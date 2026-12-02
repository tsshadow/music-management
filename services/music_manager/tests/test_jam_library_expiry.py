"""The jam's view of the library (songs only, LMS ids from lms.db) and the jam-expiry pass."""

import sqlite3
from unittest.mock import MagicMock, patch

import pytest
import requests

pytestmark = pytest.mark.mock_base('DatabaseConnector')

from services.common.Helpers.LmsEndpoint import LmsNotConfigured
from services.music_manager import database
from services.music_manager.jams import expiry, library, store
from services.music_manager.library_paths import server_candidate_paths
from services.music_manager.tests.scripted_cursor import ScriptedCursor


def test_a_search_asks_for_songs_only_and_escapes_like_wildcards():
    cursor = ScriptedCursor([('FROM library_tracks t', None, [{'track_uid': 'u'}])])
    assert library.search(cursor, ' 50%_off ') == [{'track_uid': 'u'}]
    sql, params = cursor.executed[0]
    assert "t.form = 'track'" in sql
    assert params[0] == '%50\\%\\_off%'
    assert params[-1] == library.SEARCH_LIMIT


def test_a_set_is_not_a_track_a_guest_can_add():
    cursor = ScriptedCursor([])
    assert library.track(cursor, 'uid-set') is None
    assert "t.form = 'track'" in cursor.executed[0][0]


def make_lms_db(tmp_path, absolute_path):
    path = tmp_path / 'lms.db'
    connection = sqlite3.connect(path)
    connection.execute('CREATE TABLE track (id INTEGER PRIMARY KEY, absolute_file_path TEXT)')
    connection.execute('INSERT INTO track (id, absolute_file_path) VALUES (812, ?)', (absolute_path,))
    connection.commit()
    connection.close()
    return str(path)


def test_the_lms_id_comes_from_the_file_path_in_lms_db(tmp_path):
    file_path = '/mnt/music/Labels/Example/song.flac'
    db = make_lms_db(tmp_path, server_candidate_paths(file_path)[0])
    assert library.lms_track_id(file_path, targets=lambda: [(db, 'stable')]) == '812'


def test_a_file_lms_does_not_know_has_no_lms_id(tmp_path):
    db = make_lms_db(tmp_path, '/music/other.flac')
    assert library.lms_track_id('/mnt/music/x.flac', targets=lambda: [(db, 'stable')]) is None
    assert library.lms_track_id(None) is None


def test_a_missing_lms_db_is_skipped(tmp_path):
    assert library.lms_track_id('/mnt/music/x.flac', targets=lambda: [(str(tmp_path / 'none.db'), 's')]) is None


def test_a_song_lms_does_not_have_is_not_playable():
    found = {'id': 1, 'track_uid': 'u', 'title': 'T', 'artist': 'A', 'duration_secs': 100, 'file_path': '/mnt/music/x'}
    with patch.object(library, 'track', return_value=found), patch.object(library, 'lms_track_id', return_value=None):
        assert library.playable_song(MagicMock(), 'u') is None


def test_a_playable_song_prefers_the_lms_fields():
    found = {'id': 1, 'track_uid': 'u', 'title': 'T', 'artist': 'A', 'duration_secs': 100, 'file_path': '/mnt/music/x'}
    subsonic = {'title': 'LMS title', 'artist': 'LMS artist', 'album': 'Album', 'duration': 101, 'coverArt': 'mf-1'}
    with (
        patch.object(library, 'track', return_value=found),
        patch.object(library, 'lms_track_id', return_value='812'),
        patch.object(library, 'lms_song', return_value=subsonic),
    ):
        song = library.playable_song(MagicMock(), 'u')
    assert song == {
        'lms_track_id': '812',
        'track_uid': 'u',
        'title': 'LMS title',
        'artist': 'LMS artist',
        'album': 'Album',
        'duration': 101,
        'cover_art': 'mf-1',
    }


def test_no_lms_configured_means_no_song_and_no_cover():
    with patch.object(library, 'lms_base_url', side_effect=LmsNotConfigured('none')):
        assert library.lms_song('1') is None
        assert library.fetch_cover('mf-1') is None


def test_a_cover_answer_that_is_not_an_image_is_dropped():
    response = MagicMock(status_code=200, headers={'content-type': 'application/json'}, content=b'{}')
    with (
        patch.object(library, 'lms_base_url', return_value='http://lms'),
        patch.object(library, 'resolve_lms_api_key', return_value='k'),
        patch.object(library.requests, 'get', return_value=response),
    ):
        assert library.fetch_cover('mf-1') is None


def test_a_cover_comes_back_with_its_type():
    response = MagicMock(status_code=200, headers={'content-type': 'image/jpeg'}, content=b'jpg')
    with (
        patch.object(library, 'lms_base_url', return_value='http://lms'),
        patch.object(library, 'resolve_lms_api_key', return_value='k'),
        patch.object(library.requests, 'get', return_value=response) as get,
    ):
        assert library.fetch_cover('mf-1') == (b'jpg', 'image/jpeg')
    assert get.call_args.kwargs['params']['apiKey'] == 'k'


def test_a_failing_lms_request_is_no_song():
    with (
        patch.object(library, 'lms_base_url', return_value='http://lms'),
        patch.object(library, 'resolve_lms_api_key', return_value='k'),
        patch.object(library.requests, 'get', side_effect=requests.ConnectionError('down')),
    ):
        assert library.lms_song('1') is None


def test_an_expiry_pass_without_a_database_does_nothing():
    with patch.object(database, 'get_db_connection', return_value=None):
        assert expiry.expire_once() == (0, 0)


def test_an_expiry_pass_closes_its_connection():
    conn = MagicMock()
    with (
        patch.object(database, 'get_db_connection', return_value=conn),
        patch.object(store, 'expire', return_value=(2, 1)) as expire,
    ):
        assert expiry.expire_once() == (2, 1)
    expire.assert_called_once()
    conn.close.assert_called_once()


def test_the_expiry_loop_runs_every_30_seconds():
    with patch.object(expiry, 'run_forever') as run_forever:
        expiry.run_jam_expiry()
    name, _tick, interval = run_forever.call_args.args
    assert (name, interval) == ('jam-expiry', 30)
