# Release Sort Date: Technical Design

Implements [functional.md](functional.md).

## Data Model

No new column and no migration. The sort reads three existing columns of the LMS `track` table:

- `original_date`: the ORIGINALDATE tag. The tagger's date ladder (`InferReleaseDateFromNfoRule`)
  writes its best day here.
- `date`: the DATE tag, often only a year for a label rip.
- `file_added`: the moment the server first saw the file, stored as text
  (`2026-11-16T20:59:01.946`). On a first scan it is the file's last write time, and an
  ENCODINGTIME tag with a day replaces it.

`PartialDateTime` stores a date as text at its own precision: `2026`, `2026-04` or `2026-04-20`.
Text order put `2026` below every `2026-xx-xx`.

`releaseSortDateSQL(prefix)` (`database/objects/Types.hpp`) builds the sort key. The first branch
that applies wins:

1. `original_date` when it has a day.
2. `date` when it has a day and starts with `COALESCE(original_date, date)`: the same release at a
   finer precision. A reissue (ORIGINALDATE 1995, DATE 2026-10-01) does not match.
3. `file_added` when it starts with `COALESCE(original_date, date)`: the arrival falls in the
   known year or month.
4. `COALESCE(original_date, date)`, the previous key: a bare year, or NULL for an undated track.

Branches 1 to 3 return the first ten characters, so a key is a day, a bare year, or NULL.

`TrackSortMethod::OriginalDateDescAndRelease` orders by this key DESC, then release, disc and
track number, in both query builders (`Track::find` and `Track::find_advanced`, through
`sortMethodToSQL`).

The index `track_release_sort_date_idx` is on the same expression without the `t.` prefix, and is
created at every start (`Session::createIndexesIfNeeded`). SQLite uses an expression index only
for the identical expression, so the index and the query both call `releaseSortDateSQL`. The
previous index, `track_filing_date_release_idx` on `COALESCE(original_date, date)`, had no other
reader and is dropped at start.

Other sorts are unchanged: `DateDescAndRelease`, the album sorts (`ReleaseSortMethod`), the
artist link sorts and Memories (`findIdsByReleaseAnniversary`), which needs a real day.

## API Contract

No endpoint changes. The order of these answers changes:

| Endpoint | Request | Response | Error cases |
|---|---|---|---|
| `getSpotifyTracks` | `sort=recent` or `sort=releasedate` | Same track list, new order | Unchanged |
| `getSpotifyPlaylist` | `id=spotify:release_radar` | Same, new order | Unchanged |
| `getSongsByFilter` | `sortMethod=OriginalDateDescAndRelease` | Same, new order | Unchanged |

## Cross-App Impact

LMS only. The web player (`PhoneHome.svelte`, `presets.js`), the app (`HomeSorts.RELEASED`) and
the car and voice search (`SortMethods.RELEASED`) already ask for this sort. The app's offline
sort (`OfflineSubsonic`, `releasedate`) sorts downloaded tracks on the device by `date` and is not
changed.

MuMa's `library_tracks.release_date` (`release_date_sync.py`) copies only a full date and stays as
it is. The feeds that filter on it are not a sort by release date.

A deploy is enough. The key uses columns that every track already has, so no rescan and no retag
is needed. The first start after the deploy builds the index once.

## Technical Acceptance Criteria

1. `Track_recentlyReleasedFilesUnderTheBestKnownDay` (`database/test/Track.cpp`): eight tracks,
   one per branch and edge case, come back in the expected order from `Track::findIds` and from
   `Track::find_advanced`.
2. `Track_originalDateSortWalksItsIndex`: the query plan of
   `sortMethodToSQL(OriginalDateDescAndRelease)` uses `track_release_sort_date_idx`.

## Measured on production (2026-11-17, read-only)

Per release, the highest key of its tracks:

| | Old key | New key |
|---|---|---|
| Releases dated 2026-05-17 or later | 3,637 | 7,196 |
| Releases with only the year 2026 | 4,108 | 0 |
| Releases that now file under their arrival day | | 4,714 |
| Releases with only the year 2025 | 1,679 | 1,175 |

Of the 4,108 year-only 2026 releases, 3,284 are in the import queue (`/music/import`), 821 in the
label tree (`/music/EPs`), 3 elsewhere. On the track level, 51,963 tracks have a day in
ORIGINALDATE and a bare year in DATE (the ladder at work), and 138 have a bare year in
ORIGINALDATE and a day in DATE (branch 2).

## Related Docs

- [docs/designs/release-info-enrichment/](../release-info-enrichment/functional.md): the date
  ladder that writes ORIGINALDATE.
- [docs/bug-reports/162-beatport-release-date-tag-ignored.md](../../bug-reports/162-beatport-release-date-tag-ignored.md)
- [docs/bug-reports/141-scoped-scans-recompute-the-whole-library.md](../../bug-reports/141-scoped-scans-recompute-the-whole-library.md):
  why the sort needs its index.
