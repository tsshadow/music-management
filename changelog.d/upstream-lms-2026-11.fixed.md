- **A playlist saved with `public=false` became public, and an update without `public` made it
  private.** `updatePlaylist` tested whether the parameter was sent, not its value. Removing a song
  in the web player therefore unshared a public playlist, and editing a private one in the app
  (which always sends `public=false`) shared it. Port of upstream LMS `fdd58486`.
- **A stream the client stopped kept its file or transcoder open.** An aborted request now closes
  it at once (upstream `0ef4f440`); a request proxied to MuMa is left alone.
- **Smaller fixes from upstream LMS:** the scanner's abort flag is atomic (`07013e0b`, a data race
  when a scan is aborted from the web), a file with a negative duration counts as unreadable
  (`63b2335e`), a failed zip download no longer looks complete (`169d726c`), `getStarred2` keeps
  starred artists to the asked music folder (`ab4a2d34`), and the `alphabeticalByName` and
  `byGenre` album lists sort by sort name (`5e958f7e`, `3caaca0d`).

<!-- release notes -->
- A playlist no longer turns public or private by itself when you edit it.
- A stream you stop no longer leaves an open file or transcoder on the server.
- Smaller fixes from LMS itself: the scanner, zip downloads, starred artists per music folder and
  album lists sorted by sort name.
