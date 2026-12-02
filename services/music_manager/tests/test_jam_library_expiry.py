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
    assert params[-2:] == (library.SEARCH_LIMIT, 0)


def test_every_word_of_a_search_must_be_in_the_title_or_the_artist():
    cursor = ScriptedCursor([])
    library.search(cursor, 'angerfist  raise')
    sql, params = cursor.executed[0]
    assert sql.count('t.title LIKE %s OR t.display_artist LIKE %s OR a.name LIKE %s) AND') >= 1
    assert params[:6] == ('%angerfist%',) * 3 + ('%raise%',) * 3
    assert params[6:9] == ('angerfist raise%',) * 3
    assert 'ORDER BY CASE' in sql


def test_a_search_without_words_lists_the_newest_songs():
    cursor = ScriptedCursor([])
    library.search(cursor, '   ', offset=50)
    sql, params = cursor.executed[0]
    assert 'LIKE' not in sql
    assert 'ORDER BY t.created_at DESC, t.id DESC' in sql
    assert params == (library.SEARCH_LIMIT, 50)


def test_a_genre_filter_matches_the_genre_and_its_aliases_and_a_label_filter_its_label():
    cursor = ScriptedCursor([])
    library.search(cursor, '', genre_id=7, label_id=3)
    sql, params = cursor.executed[0]
    assert 'g.id = %s OR g.canonical_id = %s' in sql
    assert 'tl.label_id = %s' in sql
    assert params[:3] == (7, 7, 3)


def test_the_offset_is_capped_and_words_are_limited():
    cursor = ScriptedCursor([])
    library.search(cursor, ' '.join(f'w{n}' for n in range(10)), offset=10_000)
    _sql, params = cursor.executed[0]
    assert params[-1] == library.MAX_OFFSET
    assert len(library.search_words('x' * 100 + ' b')[0]) == library.MAX_WORD_LENGTH
    assert len(library.search_words(' '.join('abcdefghij'))) == library.MAX_WORDS


def test_the_next_offset_stops_on_a_short_page_and_past_the_cap():
    assert library.next_offset(0, library.SEARCH_LIMIT) == library.SEARCH_LIMIT
    assert library.next_offset(0, 3) is None
    assert library.next_offset(library.MAX_OFFSET, library.SEARCH_LIMIT) is None


def test_the_facets_leave_out_blocked_genres_and_are_cached():
    library.clear_facet_cache()
    cursor = ScriptedCursor(
        [
            ('FROM library_track_genres', None, [{'id': 4, 'name': 'Hardstyle', 'count': 12}]),
            ('FROM library_track_labels', None, [{'id': 9, 'name': 'Scantraxx', 'count': 5}]),
        ]
    )
    clock = iter([0.0, 10.0, library.FACET_TTL_SECONDS + 1.0])
    first = library.facets(cursor, clock=lambda: next(clock))
    assert first == {
        'genres': [{'id': 4, 'name': 'Hardstyle', 'count': 12}],
        'labels': [{'id': 9, 'name': 'Scantraxx', 'count': 5}],
    }
    assert "c.state <> 'black'" in cursor.executed[0][0]
    assert 'COALESCE(g.canonical_id, g.id)' in cursor.executed[0][0]
    library.facets(cursor, clock=lambda: next(clock))
    assert len(cursor.executed) == 2
    library.facets(cursor, clock=lambda: next(clock))
    assert len(cursor.executed) == 4
    library.clear_facet_cache()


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


def test_the_lms_id_is_the_subsonic_id_of_the_row_for_the_file_path(tmp_path):
    # The Subsonic API of LMS knows a track as `tr-<row id>`; the bare row id makes the host
    # device fail on stream, which is how a guest's song broke on "next".
    file_path = '/mnt/music/Labels/Example/song.flac'
    db = make_lms_db(tmp_path, server_candidate_paths(file_path)[0])
    assert library.lms_track_ids(file_path, targets=lambda: [(db, 'stable')]) == ['tr-812']


def test_a_file_lms_does_not_know_has_no_lms_id(tmp_path):
    db = make_lms_db(tmp_path, '/music/other.flac')
    assert library.lms_track_ids('/mnt/music/x.flac', targets=lambda: [(db, 'stable')]) == []
    assert library.lms_track_ids(None) == []


def test_a_missing_lms_db_is_skipped(tmp_path):
    assert library.lms_track_ids('/mnt/music/x.flac', targets=lambda: [(str(tmp_path / 'none.db'), 's')]) == []


def test_a_song_lms_does_not_have_is_not_playable():
    found = {'id': 1, 'track_uid': 'u', 'title': 'T', 'artist': 'A', 'duration_secs': 100, 'file_path': '/mnt/music/x'}
    with patch.object(library, 'track', return_value=found), patch.object(library, 'lms_track_ids', return_value=[]):
        assert library.playable_song(MagicMock(), 'u') is None


def test_the_id_that_lms_confirms_wins_over_an_id_of_another_server():
    found = {'id': 1, 'track_uid': 'u', 'title': 'T', 'artist': 'A', 'duration_secs': 100, 'file_path': '/mnt/music/x'}
    with (
        patch.object(library, 'track', return_value=found),
        patch.object(library, 'lms_track_ids', return_value=['tr-5', 'tr-812']),
        patch.object(library, 'lms_song', side_effect=lambda i: {'title': 'Real'} if i == 'tr-812' else None),
    ):
        song = library.playable_song(MagicMock(), 'u')
    assert song['lms_track_id'] == 'tr-812'
    assert song['title'] == 'Real'


def test_without_an_answer_from_lms_the_first_id_is_used():
    found = {'id': 1, 'track_uid': 'u', 'title': 'T', 'artist': 'A', 'duration_secs': 100, 'file_path': '/mnt/music/x'}
    with (
        patch.object(library, 'track', return_value=found),
        patch.object(library, 'lms_track_ids', return_value=['tr-5', 'tr-812']),
        patch.object(library, 'lms_song', return_value=None),
    ):
        song = library.playable_song(MagicMock(), 'u')
    assert song['lms_track_id'] == 'tr-5'
    assert song['title'] == 'T'


def test_a_playable_song_prefers_the_lms_fields():
    found = {'id': 1, 'track_uid': 'u', 'title': 'T', 'artist': 'A', 'duration_secs': 100, 'file_path': '/mnt/music/x'}
    subsonic = {'title': 'LMS title', 'artist': 'LMS artist', 'album': 'Album', 'duration': 101, 'coverArt': 'mf-1'}
    with (
        patch.object(library, 'track', return_value=found),
        patch.object(library, 'lms_track_ids', return_value=['tr-812']),
        patch.object(library, 'lms_song', return_value=subsonic),
    ):
        song = library.playable_song(MagicMock(), 'u')
    assert song == {
        'lms_track_id': 'tr-812',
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
