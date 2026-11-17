- **A Beatport download got the day it arrived as its release date, or no day at all.** Beatport
  writes the store's release date in `RELEASE_TIME` and only the year in DATE, and the date ladder
  read only DATE. ZAAGSTEP by Dr Donk came out on 2026-11-06; the ladder had nothing better than
  its arrival on 2026-11-16. The ladder's `tag` rung now reads `RELEASE_TIME` too, and
  `release_date_backfill` queues label releases that have it (bug report 162). In the 2026-11-16
  import batch, 49 of 144 releases carry the tag; in the label tree about 1,300 tracks without a
  full date do.

<!-- release notes -->

- **Beatport downloads get their real release date.** The tagger now reads the release date
  Beatport writes into the file, instead of falling back to the day the release arrived.
