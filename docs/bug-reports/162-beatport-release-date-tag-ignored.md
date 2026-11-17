# Beatport release date tag ignored by the date ladder

# status: fixed

# reported problem

On 2026-11-17 the album ZAAGSTEP by Dr Donk (label Disciple, 18 tracks) showed the release year
2026 in the web player. The report suspected that the importer read the `.nfo` wrong.

Measured read-only on production the same day:

- The year is correct. Every file has `RELEASE_TIME=2026-11-06` and `RECORDING_DATE=2026-11-06`,
  written by Beatport, and an ISRC from 2026 (`CA6D22600594`). DATE and YEAR are `2026`.
- The `.nfo` has `Year : 2026`, a Beatport link and no date line. There is no Deezer link, so
  `release_store_lookups` has no row for the album.
- No file has ORIGINALDATE or DATE_SOURCE yet: the release is still in the import queue
  (`/mnt/music/import`), arrived 2026-11-16 20:59.

The same import batch (2026-11-16) has 142 release folders, all from 2026, and all show the
correct year. The defect is the day: 49 of the 144 folders in the queue that changed on or after
2026-11-16 are Beatport FLAC downloads with `RELEASE_TIME` (88 tracks), with release dates from
2026-01-29 to 2026-11-06. None of them has an `.nfo` date line or a Deezer link.

# Possible reason

The `tag` rung of `InferReleaseDateFromNfoRule` read only DATE. A Beatport download keeps the
store's release date in `RELEASE_TIME` and the year only in DATE. `TagCollection` does not map
`RELEASE_TIME`, so the rule never saw it.

For these releases the best rung the rule could find was `arrival`, the day the release reached
the import queue (2026-11-16 for ZAAGSTEP, ten days after its release), or nothing at all. The
year guard accepts any arrival in the right year, so a release from January 2026 would get a date
in November.

The library already has the same gap. 4,060 WEB-FLAC tracks in the label tree have no full
release date in `library_tracks`. In a random sample of 35 of them, 11 carry `RELEASE_TIME`
(about 1,300 tracks if the sample holds).

# solution

- The `tag` rung reads `RELEASE_TIME` from the file itself when DATE has no day
  (`release_time_tag`). It keeps rank 25: an `.nfo` street or release date and a Deezer date still
  win, and it beats `nfo-rip` and `arrival`. The tag is never written back.
- `release_date_backfill` reads `RELEASE_TIME` from the first file of a `none` or `deezer-gone`
  release. When it is a full date in the folder's year, the release gets the verdict `tag`, and
  `--apply` queues its tracks for a retag.
- A retag heals a track whose DATE_SOURCE is `nfo-rip` or `arrival`, because `tag` ranks better. A
  track with `deezer`, `nfo-street` or `nfo-release` keeps its date.
- The releases still in the import queue need nothing: the tagger runs the ladder when the
  importer places them.
