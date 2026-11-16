# Rejected artist names survive a retag

# status: fixed

# reported problem

Issue #237: on 2026-11-16, 249 files on production still had an artist name that
`rules_ignored_artists` rejects. Three names stood out: `Sinner` / `The Sinner`, `MadZON 🦘`, and
`Studio Brussel`.

# Possible reason

Three separate causes, measured read-only on production.

1. **A correction loop.** `Sinner -> The Sinner` and `The Sinner -> Sinner` are both in
   `rules_ignored_artists`, both black in `rules_artists` (`legacy-redirect`, 2026-09-16).
   `resolve_redirect_chains` gave each name in a loop its one-hop answer, so every retag swapped the
   file to the other name. The file never carried an accepted name.
2. **Emoji twins.** `rules_ignored_artists` rejects `MadZON 🥵` with the correction `MadZON`.
   utf8mb4_general_ci gives every emoji the same weight, so the scanner files `MadZON 🦘`,
   `MadZON 🪚` and the other variants under the one `library_artists` row `MadZON 🥵` (row 39419,
   31 tracks, all in `Youtube/MadZON Uptempo/`). The tagger compares in Python and correctly leaves
   those files alone, so the count of 249 included them as false positives. The curation API did
   not compare exactly: a decision on `MadZON 🦘` would have overwritten or deleted the decision on
   `MadZON 🥵`, because both tables key on that collation.
3. **A failed start-up read that was never retried.** `Studio Brussel` is rejected without a
   correction (2026-09-20). 96 files in `Youtube/Studio Brussel/` lost the name as they should. The
   30 that kept it were all downloaded between 2026-10-30 00:47 and 01:31 (0.93.2). The downloader
   tags new files in its own process, and it restarted on 2026-10-29 at 04:32 and 05:46 while
   MariaDB refused connections: `[rules_ignored_artists] Error preloading table: (2003, "Can't
   connect to MySQL server on 'db'")`. `FilterTableHelper` read the table once, at start-up, and
   never again, so that process tagged with an empty rejection list. The files' mtime equals their
   last processing time, so the tagger's round skips them and never fixed them.

# solution

- `FilterTableHelper` re-reads its table once the copy is older than 60 seconds, like
  `TableHelper`, and only replaces the copy after a read that succeeded. A failed read keeps the
  previous copy (`RecoveryAfterAFailedReadTest`).
- `resolve_redirect_chains` resolves every name in a loop, and every name that leads into one, to
  the loop's alphabetically first member, which keeps its own name. A file settles on `Sinner` and
  stays there (`CheckArtistRuleTest.RejectionTableTest`). The loop still shows on
  `GET /api/rules/artists/redirects/issues` until a curator decides it.
- `POST /api/rules/artists/decide` reads the redirects inside its transaction and rolls a
  correction back with a 409 when it would close a loop. It and `DELETE /api/rules/artists/{name}`
  refuse a name with a 409 when the database calls it equal to a different stored name
  (`EmojiTwinDecisionTest`, `ArtistRedirectsTest` against MariaDB). Table collations are unchanged.

The files already on disk need a re-mark: the downloader's files from 2026-10-29 onwards are
unchanged since, so no round looks at them again on its own.
