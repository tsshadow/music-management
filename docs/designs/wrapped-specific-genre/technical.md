# Wrapped Counts the Most Specific Genre — Technical Design

Functional design: [functional.md](functional.md).

## Data Model

No schema change. `services/music_manager/wrapped/data.py` reads the whole
`rules_subgenre_hierarchy` once per Wrapped computation (`feeds.queries.hierarchy_query()`, a few
dozen rows) into `PeriodData.genre_parents`, keyed by lowercase name like the feeds do.

`PeriodData.specific_genres(track_id)` returns the track's genres without any genre that is an
ancestor of another one on the same track. It calls `feeds.hierarchy.deepest()`, which walks the
whole chain, has a depth limit, and keeps one genre of a cycle. Names keep the case of
`rules_genres.name`.

`card_top_genres` and `card_seasons` in `listening_cards.py` count `specific_genres()`.
`card_new_genres` keeps `data.genres`: its history (`prior_genres`) holds every genre, so the two
sides stay comparable.

`WRAPPED_FORMAT` goes from 2 to 3, so every stored snapshot is recomputed on its next read
(`snapshots.is_fresh`).

## API Contract

`GET /api/wrapped/...` keeps its shape. The numbers in `top_genres` and `seasons` change. No
breaking change.

## Cross-App Impact

None. The page shows the cards as before, and their texts do not describe the count. The app
shows the same page. The Stats page has its own genre query and its note (`genresNote`) still
describes it.

## Technical Acceptance Criteria

1. `test_wrapped_cards.py`: a parent is not counted when its subgenre is on the track, also two
   levels down. Unrelated genres both count. "New genres" still counts the parent.
2. The query is the feeds' `hierarchy_query()`, which the feed build already runs against
   MariaDB. The Wrapped endpoints in `test_router_sql.py` keep answering 200.

## Related Docs

- [docs/designs/wrapped/](../wrapped/functional.md)
- `services/music_manager/feeds/hierarchy.py`: the same rule for the feeds.
