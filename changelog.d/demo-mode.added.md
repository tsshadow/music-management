- **Demo mode shows the web player with made-up names and generated covers.** An admin switches it on
  in Settings > General, for that device only. Artist, album, track, label, festival, podcast,
  playlist, folder and user names are made up the same way on every page; genres stay real. The
  frontend rewrites the names in the answers of `/rest/` and `/api/` and turns them back into the
  real names in every request, so links, favorites and ratings keep working. The current track and
  the queue are not saved while it is on.

<!-- release notes -->

- Admins can switch on a demo mode that hides the names and covers of the library, for screenshots.
