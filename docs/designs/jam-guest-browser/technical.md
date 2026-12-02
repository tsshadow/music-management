# Jam Guest Browser - Technical Design

Implements [functional.md](functional.md). The guest API, its credential and its limits are in
[the jam technical design](../jam/technical.md); this design changes the guest search and adds one
endpoint.

## Data Model

No new table or column. The browser reads:

- `library_tracks`: `form = 'track'` and `track_uid IS NOT NULL`, as the jam search did. `created_at`
  (indexed) orders the list when no text is typed.
- `library_track_genres(track_id, genre_id)` and `rules_genres(id, name, state, canonical_id)`. A genre
  with `state = 'black'` is never offered. A genre with a `canonical_id` counts as its canonical genre:
  the facet list groups on `COALESCE(canonical_id, id)`, and a filter on genre `G` matches the tracks
  linked to `G` or to a genre whose `canonical_id` is `G`.
- `library_track_labels(track_id, label_id)` and `library_labels(id, name)`.

Genre and label filters use `EXISTS`, so a song with two genres shows once.

## Search

`services/music_manager/jams/library.py`:

- `search(cursor, query, genre_id=None, label_id=None, offset=0)`.
- The query is split on white space into at most 6 words of at most 64 characters each. Every word must
  match `title`, `display_artist` or the primary artist name with `LIKE %word%` (wildcards escaped).
- With words, the order is: the title or the artist starts with the whole text (0), the title or the
  artist contains the whole text (1), the rest (2); then the title and the id. Without words, the order
  is `created_at DESC, id DESC`.
- `SEARCH_LIMIT = 25` rows from `offset`. `offset` is at most `MAX_OFFSET = 175`, so a guest sees at
  most 200 songs for one search.
- The cost per request is the same full scan of `library_tracks` that the first version did for text.
  The browse without text uses the `created_at` index, or the `idx_genre_id` / `idx_label_id` index
  with a filter.

`facets(cursor)` returns the genres and the labels that have at least one song, each with its count,
the largest first, at most 300 of each. The result is cached in the process for 10 minutes
(`FACET_TTL_SECONDS`), because the counts walk the whole link tables.

## API Contract

| Endpoint | Request | Response | Error cases |
|---|---|---|---|
| `GET /api/jams/{id}/guest/search` | `q` (optional; empty is browse, else 2 or more characters after trim, at most 200), `genre_id`, `label_id` (optional integers), `offset` (0 to 175) | `200 {"results": [{track_uid, title, artist, duration, cover_url, in_queue}], "next_offset": int \| null}` | `401`, `410`, `422` for a one-character `q` or a bad number, `429` |
| `GET /api/jams/{id}/guest/facets` | | `200 {"genres": [{id, name, count}], "labels": [{id, name, count}]}` | `401`, `410`, `429` |

`next_offset` is `offset + 25` when the page was full and the next offset is within `MAX_OFFSET`,
else `null`.

Both calls count against the existing search limit of 30 per minute per guest. The page asks for the
facets once, when the guest opens it.

The change to `search` is additive: a call with `q` only gets the same fields as before plus
`next_offset`. No other consumer calls the guest search.

## Frontend

`services/frontend/src/lib/jam/`:

- `jamGuest.js`: `guestApi.search(session, q, {genreId, labelId, offset})`, `guestApi.facets(session)`,
  and a pure `searchPath(...)` that builds the query string. `MIN_SEARCH_LENGTH` stays 2; an empty
  query is now a valid browse.
- `JamGuestPicker.svelte` (new): the search field with a clear button, the Genre and Label chips, the
  result rows with cover (`guestCoverUrl`), title, artist, duration (`formatTime`) and the Add button,
  the empty text, and the "More songs" button. A chip opens `BottomSheet.svelte` with a filter field and
  the list. Each new request raises a round counter; a stale answer is dropped.
- `JamGuestPage.svelte` keeps the jam state, the queue and `add`; it shows the picker in place of the
  old search section and passes the queued track uids and an `onadd` callback.

The authenticated `FilterBar.svelte` and `TrackList.svelte` are not used: they read LMS and the account
stores, which a guest does not have.

## Cross-App Impact

music-manager and the web frontend change in one commit. The Android app does not call the guest
search. LMS does not change.

## Technical Acceptance Criteria

1. `search` without text orders by `created_at DESC` and returns songs only.
2. `search` with two words adds one `LIKE` group per word, joined with `AND`.
3. A genre filter matches tracks linked to the genre or to one of its alias genres.
4. `facets` leaves out genres with `state = 'black'` and folds an alias genre into its canonical one.
5. `facets` is read from the database at most once per 10 minutes per process.
6. `guest/search?q=a` answers 422; `guest/search` without `q` answers 200.
7. `next_offset` is `null` on a page with fewer than 25 rows and past `MAX_OFFSET`.
8. The SQL of both endpoints runs on MariaDB (`tests/integration/test_router_sql.py`).
9. The guest page shows the newest songs before the guest types, and a chip value narrows the list.

## Related Docs

- [Jam technical design](../jam/technical.md)
