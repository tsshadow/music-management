- **A song a jam guest added failed to play on the host.** The server sent the bare LMS row id
  (`812`), while the Subsonic API of LMS names a track `tr-812`, so `stream` failed when the song
  came up, and the song had no cover. With more than one `lms.db`, the id now also comes from the
  server that LMS confirms (bug report 165).
<!-- release notes -->
- A song that a jam guest adds now plays on the host, with its cover.
