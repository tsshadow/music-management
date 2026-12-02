# Artist Browse Filters — Technical Design

Implements [functional.md](functional.md).

## Data Model

No schema change.

- **LMS** (`lms.db`): `Artist::FindParameters` already has `filters.clusters` and
  `filters.label`, and `Artist.cpp` already applies them. A single cluster and the label both join
  through the same `track_artist_link` row (`t_a_l`), so a genre and a label together match on one
  track. `forms` is new on `Artist::FindParameters`: it reuses the `t.form IN (...)` condition the
  track builder has, on the `track t` join that the label filter already uses.
- **music-manager** (MariaDB): curation status is read from `library_artists`, `rules_artists` and
  `rules_artist_legacy_trust`, with the same rule as `TrustedArtistHelper`:

  | Row | Status |
  |---|---|
  | `rules_artists.state = 'black'` | `rejected` |
  | `rules_artists.state = 'white'` | `trusted` |
  | no `rules_artists` row, a `rules_artist_legacy_trust` row | `trusted` |
  | only a `library_artists` row | `pending` |
  | none of these | `unknown` |

## API Contract

| Endpoint | Request | Response | Error cases |
|---|---|---|---|
| LMS `GET /rest/getArtistList` | New optional parameters: `genre` (GENRE cluster name), `label` (label name), `form` (repeatable or comma-separated, same values and parser as `getSongs`). Existing `type`, `role`, `query`, `offset`, `size`, `musicFolderId` unchanged. | Unchanged `artistList.artist[]`. | Unknown `genre` or `label`: an empty list, not an error, so a stale saved filter shows "no artists". Unknown `form` value: error 10 (bad parameter), as in `getSongs`. |
| music-manager `POST /api/rules/artists/status` | Body `{"names": ["Angerfist", ...]}`, at most 200 names. Permission `music.read`. | `{"statuses": {"Angerfist": "trusted", ...}}`, one key per requested name, spelled as requested. | More than 200 names: 400. Database unavailable: 503. |

`starred` (`type=starred`) and the new filters combine. No breaking change: every new parameter is
optional, and a client that does not send one gets today's answer.

## Cross-App Impact

- **LMS**: `Browsing.cpp` `handleGetArtistListRequest` parses the three parameters;
  `Artist.hpp`/`Artist.cpp` get `forms`.
- **music-manager**: the status endpoint in `routers/artist_curation.py`.
- **frontend**: `FilterBar.svelte` gets genre and label pickers for `view="artists"` (label list
  from `getRecordLabels`, at least 10 tracks, like genres). `Dashboard.svelte` sends `genre`,
  `label`, and in Sets mode `form=set,liveset,podcast`; the tile shows `songCount`/`albumCount`
  and a tag from the status endpoint, fetched once per loaded page of artists.
- **MuMa Mobile**: the phone runs the same web bundle. Offline, `OfflineSubsonic.kt` answers
  `getArtistList` itself: it filters on `genre` and `label` against the downloaded tracks and
  ignores `form`, because the offline track record has no form. The status call fails offline and
  the tiles show without tags.

## Technical Acceptance Criteria

1. `Artist::find` with `forms = {"liveset"}` returns only artists linked to a track with that form
   (LMS database test).
2. `Artist::find` with one cluster and a label returns an artist only when one of its tracks has
   both (LMS database test).
3. `POST /api/rules/artists/status` maps black to `rejected`, white and legacy to `trusted`, a
   library-only name to `pending`, and a missing name to `unknown`; it returns 400 above 200 names
   (unit test); its SQL runs on MariaDB (`tests/integration/test_router_sql.py`).
4. The offline `getArtistList` filters on genre and label (JVM unit test).
5. The tile label and the tag are covered by a frontend unit test of the helper that builds them.

## Related Docs

- [docs/designs/artist-curation/](../artist-curation/functional.md): what pending means.
- [docs/designs/track-form/](../track-form/functional.md): the forms.
- [docs/designs/library-search-sort/](../library-search-sort/functional.md): the existing artist
  search and sort.
