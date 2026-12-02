# Wrapped Extra Cards — Technical Design

Implements [functional.md](functional.md). Builds on
[../wrapped-page/technical.md](../wrapped-page/technical.md); its definitions (period `P`, zone
`Z`, linked listen, release year, most specific genre) apply unchanged.

## Data

`UserHistory` (`wrapped/data.py`) gets the reader's linked listens of the five calendar years
before `P`, read once:

```sql
SELECT l.listened_at, l.track_id, t.primary_artist_id AS artist_id,
       COALESCE(a.name, t.display_artist) AS artist, <release_year_sql('t')> AS release_year
FROM scrobble_listens l
JOIN library_tracks t ON t.id = l.track_id
LEFT JOIN library_artists a ON a.id = t.primary_artist_id
WHERE l.username = %s AND l.listened_at >= %s AND l.listened_at < %s
```

The bounds are 1 January of `year(from) - 5` and 1 January of `year(from)`, both local midnight in
`Z`, converted to UTC as `ListeningScope._as_utc` does. A custom range that starts mid-year
therefore compares with whole earlier years only. The genres of those tracks come from one more
query, the `GENRES_SQL` join over the same username and bounds. Both use the `username` key. On
2026-11-12 the one account with history has 12.108 such rows.

Each row becomes a `PriorListen(local, track_id, artist_id, artist, release_year)`; the year of a
listen is the year of its local time.

## Cards

All five are User tab only and pure functions in `listening_cards.py`. `deepest()` from
`feeds/hierarchy.py` picks the most specific genres, through `PeriodData.genre_parents`.

| Card id | Data | Definition | Min |
|---|---|---|---|
| `time_machine` | `years: [{year, listens, artist_id, artist, genre, current}]`, oldest first | Per local year of the prior listens: count, top primary artist and top specific genre, ranked as `top_artists` and `top_genres`. A last row for `P` itself (`current: true`, `year` = year of `to`) | 1 prior year and `P` with 50 linked listens each; status `below_minimum`, reason `no_earlier_year` when no prior year reaches it |
| `listening_age` | `age, median_year, counted, previous_age, previous_year, change` | `median_low` of the release years of linked listens in `P`; `age = year(to) - median`. `previous_*` the same over the prior listens of `year(from) - 1`, or null below 50. `change` is `older`, `younger` or `same` (null without a previous age) | 50 listens with a release year |
| `sound_status` | `share, status, top_listens, listens, artists` | Listens of the five artists of `top_artists` over linked listens with a primary artist. `status`: `devoted` from 0.5, `balanced` from 0.2, else `explorer` | 50 listens, 5 artists |
| `listening_place` | `places: [{origin, genre, listens, tagged}]`, most tagged first | Origins `web`, `phone`, `car` by `origin_of()`. Per origin, the top specific genre of its linked listens; `tagged` is the origin's listens of a tagged track | 2 origins with 20 tagged listens each |
| `artist_card` | `artist_id, artist, listens, share, estimated_secs, months, first_listen, tracks, top_track` | The artist of `top_artist_id()`. `share` over linked listens with an artist; `estimated_secs` the sum of `Listen.length`; `months` distinct local months; `top_track` the artist's most played track (`_track_ref` plus `listens`, so it is playable) | 5 listens of the artist, and `top_artists` at its minimum |

`artist_card` repeats nothing from another card except the artist's name and play count, which a
trading card has to carry.

## Payload

- `USER_ORDER` places the cards next to the card they extend (see functional.md).
- `WRAPPED_FORMAT` goes from 3 to 4, so every stored User snapshot, closed years included, is
  computed again on its first read. Library snapshots are recomputed too; their content does not
  change.
- `coverage.left_out` lists the new cards with their reason as any other card. New reason:
  `no_earlier_year`.

No endpoint, parameter or response field changes shape: the new cards are new entries in `cards`.
Not a breaking change.

## Frontend

`wrapped.js` gets a face per card and two card kinds:

- `stats` (`StatsCard.svelte`): a list of label and value pairs without rank numbers, for
  `artist_card`. The face also has `items`, so the share image lists the stats as it lists a
  ranking. It has a play button for the top track.
- `guess` (`GuessCard.svelte`): for `listening_age` with a `previous_age`. Before a tap it shows
  the label, the question and two buttons (`Older` / `Younger`). A tap shows the headline, the
  sentence and whether the guess was right. A `same` change counts every guess as wrong and says
  so. The state lives in the component only (acceptance criterion 4). Without a `previous_age` the
  card renders as a `fact`.

`time_machine` and `listening_place` are `rank` cards. `sound_status` is a `fact` card. The share
image draws the face as before; a `guess` card always shares the answer.

Both kinds use existing tokens only. Per AGENTS.md rule 15 they are added to the "Wrapped card"
entry of `docs/styleguide.md` in the same change.

Strings: `wrapped.cards.<id>.label/text`, `wrapped.soundStatus.<status>`, `wrapped.guess.*` and
`wrapped.reason.no_earlier_year` in `en` and `nl`.

## Tests

- `services/music_manager/tests/test_wrapped_cards.py`: per card `ok`, `empty` or
  `below_minimum`, the thresholds of Sound Status, the year boundary in the reader's zone for Time
  Machine, and that a listen of `P` never lands in a prior year.
- `test_wrapped_service.py` or the payload test: the new ids sit in `USER_ORDER` and not in
  `LIBRARY_ORDER`.
- `tests/integration/test_router_sql.py`: the existing `/api/wrapped/user` calls run the two new
  SELECTs against MariaDB.
- Vitest: each new face, the `guess` kind before and after a tap, and the fallback to `fact`.

## Cross-App Impact

| App | Change |
|---|---|
| `music_manager` | Two SELECTs in `data.py`, five card functions, card order, format 4 |
| `frontend` | Faces, `StatsCard`, `GuessCard`, i18n |
| `muma-mobile` | None in code. The app bundles the web build, so phones see the cards after the next app release with a new `versionCode` |
| LMS | None |
