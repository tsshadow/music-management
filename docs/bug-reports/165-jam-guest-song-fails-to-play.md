# A song a jam guest added fails to play

# status: fixed

# reported problem

A guest adds a song on the `/jam` page. The host taps next, and the player shows an error instead
of the song. Songs the host queued play normally. The guest's song also never showed a cover.

# Possible reason

The server tells the host device which LMS track to play in `lms_track_id`. `jams/library.py`
read it from `lms.db` as the bare row id (`812`), but the Subsonic API of LMS names a track
`tr-<row id>` (`services/music-management-server/src/libs/subsonic/impl/SubsonicId.cpp`). The web
player (`trackFromSong`) and the app (`PlayerJamQueue`) use the value as the Subsonic id, so
`stream?id=812` failed. The same bare id made `getSong` fail, which hid the problem in the
search tests: the song kept the MuMa title and lost its cover, and no error was logged.

A second, smaller fault: with more than one `lms.db` the directory order chose the file, so the id
could belong to another LMS server than the one music-manager talks to.

# solution

`lms_track_ids` returns `tr-<row id>`, one per `lms.db` that has the file. `playable_song` and the
cover lookup take the first id that LMS confirms with `getSong`, and fall back to the first id
when LMS does not answer. Tests: `services/music_manager/tests/test_jam_library_expiry.py`.
