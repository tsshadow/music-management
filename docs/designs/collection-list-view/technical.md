# Collection List View - Technical Design

Functional design: [functional.md](functional.md).

## Frontend

- `store.js`: `albumsLayout` and `artistsLayout`, two account settings (`accountSetting`) with the
  value `grid` or `list`, default `grid`. One key per page, because each page keeps its own choice.
- `LayoutToggle.svelte`: two icon buttons (grid, list) with `aria-pressed`, `data-testid`
  `layout-grid` and `layout-list`. `Dashboard.svelte` shows it in the page title row only when
  `$isMobile` is false, and shows the list only when the setting is `list` and `$isMobile` is
  false.
- `CollectionListTable.svelte`: the table. It gets the loaded items, the column definitions, a
  `valueOf(item, key)` for the sort and a `row` snippet that draws the cells of one item. It keeps
  the heading sort in local state. The sort is not stored.
- `collectionListView.js`: the column definitions of both pages (`ALBUM_COLUMNS`,
  `ARTIST_COLUMNS`), the sort values (`albumValue`, `artistValue`) and `nextListSort`, the
  asc, desc, none cycle.
- The sort itself is `sortByValue` in `trackTableColumns.js`, which the song table also uses:
  natural text order, numbers as numbers, empty values last, stable.
- A new list clears the sort by the same rule as the song table (`isNewList`): a shorter list or
  another first id is a new list, a longer list with the same first id is the next page.
- Artist genres come from `fetchArtistGenres` in `artistBrowse.js`, which posts the names in chunks
  of 200. `Dashboard.svelte` asks it only when Artiesten shows the list: for each loaded page, and
  for the rows already loaded when you switch to the list.

## Backend

`POST /api/rules/artists/genres` (`routers/artist_curation.py`), body `{"names": [...]}`, at most
200 names, the same body and limit as `/status`. The answer is
`{"genres": {"<name as asked>": ["Hardcore", "Uptempo"]}}`: per name at most three genres, the
genre with the most of the artist's tracks first, a tie by name. The query joins
`library_artists`, `library_track_artists`, `library_track_genres` and `rules_genres`, and counts
each track once per genre over every credit role. A name without tracks or genres gets `[]`.

The endpoint is new and additive. No existing contract changes.

## Tests

- `services/music_manager/tests/test_artist_curation.py` (`GenresTest`): the order, the limit of
  three, the spelling of the key, the empty and the too-long request.
- `tests/integration/test_router_sql.py` (`ArtistStatusTest`): the query against MariaDB.
- `services/frontend/tests/unit/collectionListView.test.js`: the sort values and the cycle.
- `services/frontend/tests/unit/collectionListTable.test.js`: the toggle, the heading sort, the
  reset on a new list, the next page, the row click.
