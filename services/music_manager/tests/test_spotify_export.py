"""The export's sources and job: LMS playlist reads, list definitions, match and write phases."""

import sqlite3

import pytest

from services.music_manager.job_store import job_store
from services.music_manager.spotify import export, sources
from services.music_manager.tests.scripted_cursor import ScriptedCursor


class FakeConnection:
    """A connection that hands out one scripted cursor."""

    def __init__(self, cursor):
        self._cursor = cursor
        self.commits = 0

    def cursor(self):
        return self._cursor

    def commit(self):
        self.commits += 1

    def close(self):
        pass


@pytest.fixture
def lms_db(tmp_path):
    """An lms.db with one private and one public playlist of user 5."""
    path = tmp_path / 'lms.db'
    db = sqlite3.connect(path)
    db.executescript(
        """
        CREATE TABLE tracklist (id INTEGER, name TEXT, user_id INTEGER, visibility INTEGER, type INTEGER);
        CREATE TABLE tracklist_entry (id INTEGER, tracklist_id INTEGER, track_id INTEGER);
        CREATE TABLE track (id INTEGER, absolute_file_path TEXT);
        INSERT INTO tracklist VALUES (1, 'Mine', 5, 0, 0), (2, 'Shared', 5, 1, 0);
        INSERT INTO track VALUES (10, '/music/a.flac'), (11, '/music/b.flac');
        INSERT INTO tracklist_entry VALUES (2, 1, 11), (1, 1, 10), (3, 2, 10);
        """
    )
    db.commit()
    db.close()
    return str(path)


def test_an_lms_playlist_keeps_its_order(lms_db):
    assert sources.lms_playlist_paths(lms_db, 1, '5') == ('Mine', ['/music/a.flac', '/music/b.flac'])


def test_another_users_private_playlist_is_forbidden(lms_db):
    with pytest.raises(sources.SourceForbidden):
        sources.lms_playlist_paths(lms_db, 1, '6')
    assert sources.lms_playlist_paths(lms_db, 2, '6')[0] == 'Shared'


def test_an_unknown_playlist_is_not_found(lms_db):
    with pytest.raises(sources.SourceNotFound):
        sources.lms_playlist_paths(lms_db, 99, '5')


def test_list_track_ids_map_to_paths_in_order(lms_db):
    assert sources.lms_track_paths(lms_db, ['11', '99', '10']) == ['/music/b.flac', None, '/music/a.flac']


def test_paging_does_not_change_a_list_definition():
    a = sources.definition_ref({'lineup': 'Friction/2026', 'minRating': 2, 'offset': 0, 'count': 50})
    b = sources.definition_ref({'minRating': 2, 'lineup': 'Friction/2026', 'offset': 50, 'query': ''})
    assert a == b
    assert a != sources.definition_ref({'lineup': 'Friction/2026', 'minRating': 3})


def test_the_library_root_names_the_source():
    assert sources.library_root_source('/mnt/music/Soundcloud/x.mp3', None) == 'soundcloud'
    assert sources.library_root_source('/mnt/eps/Scantraxx/x.flac', '/mnt/eps') == 'label'
    assert sources.library_root_source('/mnt/music/other/x.flac', '/mnt/eps') == 'other'


def test_a_file_outside_the_library_is_reported_missing():
    cursor = ScriptedCursor(
        [
            (
                'FROM library_media_files',
                None,
                [
                    {
                        'file_path': '/mnt/music/a.flac',
                        'id': 1,
                        'track_uid': 'u1',
                        'title': 'A',
                        'duration_secs': 200,
                        'form': 'track',
                        'primary_artist': 'X',
                    }
                ],
            ),
        ]
    )
    entries = sources.tracks_by_paths(cursor, ['/music/a.flac', '/music/gone.flac'], None)
    assert entries[0]['track_uid'] == 'u1' and entries[0]['artists'] == ['X']
    assert entries[1] == {'missing': True, 'path': '/music/gone.flac'}


ENTRY = {
    'track_id': 1,
    'track_uid': 'u1',
    'title': 'Song',
    'artists': ['Artist'],
    'duration_secs': 200,
    'form': 'track',
    'path': '/mnt/music/a.flac',
    'source': 'other',
}


class FakeClient:
    """Search and playlist writes, recorded."""

    def __init__(self, results=(), existing_ok=True):
        self.results = list(results)
        self.queries = []
        self.created = []
        self.updated = []
        self.items = None
        self.existing_ok = existing_ok
        self.on_wait = None

    def search_tracks(self, query):
        self.queries.append(query)
        return self.results

    def create_playlist(self, name, public, description):
        self.created.append((name, public))
        return {'id': 'n' * 22, 'url': 'https://open.spotify.com/playlist/' + 'n' * 22}

    def update_playlist(self, playlist_id, name, public):
        self.updated.append(playlist_id)
        return self.existing_ok

    def replace_items(self, playlist_id, uris):
        self.items = (playlist_id, uris)


def new_job(source='lms', ref='1'):
    """A fresh job for user 7, with no other job of theirs in the way."""
    export._user_jobs.pop(7, None)
    job_id, created = export.new_job(7, source, ref, 'Mine')
    assert created
    return job_id


def test_matching_searches_once_per_track_and_reports():
    hit = {'id': 'a' * 22, 'title': 'Song', 'artists': ['Artist'], 'duration_ms': 200_000, 'isrc': None}
    client = FakeClient([hit])
    cursor = ScriptedCursor()
    job_id = new_job()
    entries = [ENTRY, {'missing': True, 'path': '/music/gone.flac'}, ENTRY]
    export.run_matching(job_id, entries, lambda: FakeConnection(cursor), client, read_isrc=lambda _p: None)
    state = job_store.state(job_id)
    assert state['phase'] == 'ready'
    report = state['report']
    assert (report['total'], report['matched'], report['not_in_library']) == (3, 2, 1)
    assert len(client.queries) == 1
    assert sum('INSERT INTO spotify_track_matches' in sql for sql, _ in cursor.executed) == 1


def test_a_second_start_returns_the_running_job():
    job_id = new_job()
    assert export.new_job(7, 'lms', '2', 'Other') == (job_id, False)


def test_writing_refills_the_earlier_playlist():
    cursor = ScriptedCursor([('FROM spotify_playlist_exports', None, {'spotify_playlist_id': 'o' * 22})])
    client = FakeClient()
    job_id = new_job()
    job_store.jobs[job_id]['report'] = export.summarize(
        [export.report_row(1, ENTRY, {'status': 'matched', 'spotify_track_id': 'a' * 22})]
    )
    export.run_write(job_id, 'Mine', False, lambda: FakeConnection(cursor), client)
    assert client.created == []
    assert client.items == ('o' * 22, ['spotify:track:' + 'a' * 22])
    assert job_store.state(job_id)['phase'] == 'done'


def test_a_deleted_spotify_playlist_is_made_again():
    cursor = ScriptedCursor([('FROM spotify_playlist_exports', None, {'spotify_playlist_id': 'o' * 22})])
    client = FakeClient(existing_ok=False)
    job_id = new_job()
    job_store.jobs[job_id]['report'] = export.summarize([])
    export.run_write(job_id, 'Mine', True, lambda: FakeConnection(cursor), client)
    assert client.created == [('Mine', True)]
    assert job_store.state(job_id)['spotify_playlist_url'].endswith('n' * 22)


def test_a_list_job_shows_its_definition_as_ref():
    state = {'job_id': 'j', 'user_id': 7, 'source': 'list', 'ref': 'f' * 64, 'definition': '{"lineup":"x"}'}
    assert export.public_state(state) == {'job_id': 'j', 'source': 'list', 'ref': '{"lineup":"x"}'}
