- **A rejected artist name stayed in files the downloader tagged after a database outage.** The
  downloader read the rejection list once, at start-up. When MariaDB was down at that moment, as on
  2026-10-29, it tagged every new file with an empty list until its next restart: 30 files in
  `Youtube/Studio Brussel/` kept the rejected name. The list is now read again once a minute, and a
  failed read keeps the last good copy (issue #237).
- **Two names that corrected each other swapped places on every retag.** `Sinner -> The Sinner`
  and `The Sinner -> Sinner` now both resolve to `Sinner`, so a file settles. A decision that would
  close such a loop is refused with a 409.
- **A decision on one emoji variant of a name could overwrite the decision on another.** The
  database calls `MadZON 🥵` and `MadZON 🦘` equal. The curation page now refuses a twin of a
  stored name with a 409, and the tagger keeps the two apart.

<!-- release notes -->

- **A rejected artist name stayed in new downloads after a database outage.** The downloader now
  reloads the list of rejected names every minute.
- **Two names that corrected each other no longer swap on every retag.**
