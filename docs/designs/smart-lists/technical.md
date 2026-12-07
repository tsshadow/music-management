# Smart Lists — Technical Design

Implements [functional.md](functional.md). Issue #306.

Today three code paths pick songs for a saved list:

| Path | Code | Used by |
|---|---|---|
| Feeds engine | `services/music_manager/feeds/` (`build_feed`, `FeedPolicy`, daily snapshot) | daily mixes, Release Radar, Oude hitjes |
| LMS `getSongs` with `clusters` | `services/frontend/src/lib/presets.js` `presetQuery`, `TileInfo` in muma-mobile | presets in the web player, the app and Android Auto |
| music-manager SQL | `routers/users.py` `dynamic_playlist_tracks` | the management tab, the Spotify export |

After this change there is one definition and one evaluator, in music-manager. The feeds engine
becomes that evaluator. LMS only plays the songs.

## What Is A Filter And What Is Not

A daily mix is not "a filter plus a sort". Its steps fall into three groups, and the definition
keeps them apart:

| Group | Steps | Why it matters |
|---|---|---|
| Filter (per song) | genre, artist, label, festival, year, hardness range, rating, pool (unheard / loved), form, length, quality | Can be a SQL `WHERE`. |
| Selection and order (per list) | artist or label of the day, genre shares from the taste profile, version collapse, heard penalty and rediscovery, the recent/older split with fill from the other part, per-artist cap | Depends on the other candidates. Runs in `build.py`, not in SQL. |
| Refresh | live, or a daily snapshot | `feeds/snapshot.py`. A day-stable random draw alone is not enough: the candidates change during the day. |

Hardness is the song's resolved hardness (`feeds/hardness.py` `track_hardness`: its genres, then
its label, then its artist, then tempo), not a property of one genre. The three fixed bands use
the edges in `feeds_hardness_edges` (default 50/75).

## Data Model

### Table `smart_lists`

New table in `services/common/schema_tables.py`. It replaces `feeds_user_mixes` and the
listener-made rows of `dynamic_playlists`. A new table, because `feeds_user_mixes.kind` is an enum
and the reconcile cannot change an enum.

```sql
CREATE TABLE IF NOT EXISTS `smart_lists` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `username` varchar(255) NOT NULL,
  `slug` varchar(64) NOT NULL,
  `template` varchar(16) DEFAULT NULL,
  `name` varchar(255) NOT NULL,
  `refresh` varchar(8) NOT NULL DEFAULT 'live',
  `position` smallint unsigned NOT NULL,
  `definition` text NOT NULL,
  `legacy_playlist_id` int(11) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_user_slug` (`username`, `slug`),
  UNIQUE KEY `uq_legacy_playlist` (`legacy_playlist_id`),
  KEY `idx_user_refresh_position` (`username`, `refresh`, `position`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
```

- `username` keys the row, as `feeds_user_mixes` and `feeds_snapshot` do.
- `name` is 255 characters, because a migrated preset may have a name that long
  (`dynamic_playlists.name`). A name typed in the editor is limited to 60 characters.
- `template` is `band`, `artist`, `label`, `old-hits` or NULL. It names the ready-made list a row
  came from, so "Standaard" values resolve as they do today. A NULL template has no "Standaard":
  a missing key means "off".
- `refresh` is `live` or `daily`. Only `daily` rows are built at night and listed in
  `GET /api/feeds`.
- `slug` keeps the existing slugs: `daily-mix-soft` and the other seeded slugs, `mix-<id>`, and
  `preset-<dynamic_playlists.id>` for a migrated preset. A new list gets `list-<id>`. A slug never
  changes and is never reused.
- `legacy_playlist_id` links a migrated preset to its `dynamic_playlists` row, for the old-app
  adapter below.

### The definition (`definition`, JSON, version 1)

A flat object with fixed keys. Not a general AND/OR tree: the editor shows fixed fields, and a
tree would allow lists that no screen can show or change.

```json
{
  "v": 1,
  "filter": {
    "genres": ["Raw Hardstyle"],
    "artists": [],
    "artist_of_the_day": false,
    "labels": [],
    "label_of_the_day": false,
    "festivals": [],
    "years": [],
    "hardness": [0, 25],
    "band": null,
    "rating": [3, 5],
    "include_unrated": true,
    "pools": ["any"],
    "length": "short",
    "form": null,
    "max_minutes": 10,
    "min_quality": null
  },
  "split": {"recent_days": 365, "recent_percent": 50, "older_min_rating": 3},
  "order": "random",
  "max_per_artist": 3,
  "size": 100
}
```

| Key | Values | Maps to |
|---|---|---|
| `filter.genres`, `artists`, `labels`, `festivals`, `years` | lists of names; OR within a key, AND across keys | new predicates in `feeds/queries.py` |
| `filter.genres_all` | list of names, every one must match; only on migrated tab playlists | genre predicate per name |
| `filter.artist_of_the_day`, `label_of_the_day` | bool, only with `refresh = daily` | `FeedPolicy.rotate` |
| `filter.hardness` | `[lo, hi]`, 0-100, `lo < hi` | `FeedPolicy.hardness_range` |
| `filter.band` | `soft` / `mid` / `hard`, seeded rows only | `FeedPolicy.hardness_band` |
| `filter.rating`, `include_unrated` | 1-5 stars | rating predicate; NULL rating passes only with `include_unrated` |
| `filter.pools` | subset of `any`, `unheard`, `loved` | `FeedPolicy.pools` |
| `filter.length`, `form`, `max_minutes` | `short` / `long`, a track form, 1-60 | `MUSIC_ONLY`, `t.form`, `max_track_seconds` |
| `filter.min_quality` | `lossless`, `320`, `aac`, `192` | new predicate, see Quality and festival |
| `split` | null, or `recent_days` 7-3650, `recent_percent` any whole number 0-100, `older_min_rating` 1-5 | `recent_share`, `recent_window_days`, `older_min_rating` |
| `order` | `random`, `release_desc`, `release_asc`, `added_desc`, `rating_desc`, `name`, `taste` | order key, below |
| `max_per_artist` | null or 1-20 | `max_per_artist` (null: no cap) |
| `size` | 1-2000 | `size` |

The editor moves the split handle in steps of 5 %. Storage and the API take any whole number, so a
mix saved today with 33 % keeps 33 %.

A key that is missing is "Standaard" on a row with a template, and "off" on a row without one.
Validation and parsing live in one module, `services/music_manager/smart_lists/definition.py`, as
`feeds/user_mixes.py` does today. Write: an unknown key, a value out of range or a key that does
not fit `refresh` is a 422. Read: an unusable value counts as "Standaard" or "off" and logs one
`WARNING`, so a bad row never stops a build.

`split.recent_days` counts back from today over the song's agreed release date
(`_release_window_conditions`). The arrival date never counts. A song without a day-precision
release date is in neither part while `split` is set, as the daily mixes do today
(`split_sample_query`).

### Order

| `order` | Within the list |
|---|---|
| `random` | Live: `seed` from the request, so pages are stable. Daily: the day-stable draw (`daily_sample`). |
| `release_desc` | `_release_sort_key`, the release date the "Recently released" sort uses. |
| `release_asc` | the same date, oldest first. Only migrated management-tab playlists with `oldest` use it. |
| `added_desc` | `arrived_at`, then `created_at`. |
| `rating_desc` | the listener's rating, then release date. |
| `name` | title. |
| `taste` | today's daily-mix pipeline: profile genre shares (`quota.py`), heard penalty, rediscovery. The profile comes from `resolve_profile`: the listener's listens, else the server's, else the starting genres. Only when its `scope` is `empty` does the list fall back to `random`. |

Only `taste` builds a taste profile. A filter-only list never reads listening history.

### Quality and festival

music-manager has no per-track quality tier or festival today. LMS reads both from the file
(`TrackMetadataParser.cpp`) for its `QUALITY` and `FESTIVAL` clusters. Phase 3 adds two columns to
`library_tracks`, filled by the scanner from the same tags and the file's codec and bitrate:
`quality` (`varchar(8)`, the tier names of `services/frontend/src/lib/quality.js`) and `festival`
(`varchar(255)`). Both are NULL until the next scan of the file. Until the scanner has passed over
the library once, a preset that filters on them shows fewer songs. The operator can start a full
scan after the deploy.

### Templates

The six seeded rows map onto definitions without a change in songs:

| Slug | `template` | `refresh` | Stored definition |
|---|---|---|---|
| `daily-mix-soft` / `-mid` / `-hard` | `band` | daily | `{"v":1,"filter":{"band":"soft"}}` and so on |
| `daily-mix-artist` | `artist` | daily | `{"v":1,"filter":{"artist_of_the_day":true}}` |
| `daily-mix-label` | `label` | daily | `{"v":1,"filter":{"label_of_the_day":true}}` |
| `old-hits` | `old-hits` | daily | `{"v":1}`; the evaluator calls `old_hits_build` |

A migrated mix keeps its stored overrides: `params` translates key by key (`hardness_min` and
`hardness_max` to `filter.hardness`, `recent_percent` to `split.recent_percent`, and so on).

Every key left out resolves to "Standaard" exactly as `user_mixes.py` resolves it today: the
template's policy from `POLICIES`, then the server settings (`_sized`: size and split), then the
row's own overrides (`apply_overrides`), in that order. "Standaard" is therefore not one value for
every template. The artist mix has no split and its cap follows the size (`policy.py` `resize`);
the band and label mixes have the split and a cap of 3. The resolving code is moved, not
rewritten.

Same songs also needs the same random draws. The SQL sample seed stays `username|date|half`
(`build.py` `_load_half`) and the ranking key stays username, date and track uid
(`_order_key_fn`). Neither gets a slug or a list id. Oude hitjes keeps its own builder.

A migrated preset gets `template = NULL` and `refresh = live`. Its definition is translated from
the stored `params`, not from `normalizePreset`, because that function folds sorts together:

| Stored | Definition |
|---|---|
| Kotlin `sortMethod` | as `SERVER_TO_SORT`: `Random` to `random`, `AddedDesc` to `added_desc`, the date sorts to `release_desc`, `Name` to `name`, `StarredDateDesc` to `rating_desc` |
| tab `sort_method` | `newest` to `release_desc`, `oldest` to `release_asc`, `highest_rated` to `rating_desc`, `random` to `random` |
| tab `rules` with `column = genre` | added to `filter.genres` as an AND: stored as one more genre list, see below |
| `song_type` | `track` to `length: short`, `set` to `length: long` |

`filter.genres` is one OR list. A tab playlist whose `rules` add a second genre that must also
match (`dynamic_playlist_tracks` ANDs them) gets `filter.genres_all`, a list of which every name
must match. Only migrated rows use it, and the editor shows it as read-only chips.

## Evaluator

`services/music_manager/smart_lists/evaluate.py`:

```python
def to_policy(row: SmartList, settings) -> tuple[FeedPolicy, Filter]: ...
def build(conn, username: str, row: SmartList, now: datetime, seed: int | None) -> Feed: ...
```

- `to_policy` turns a definition into the `FeedPolicy` that `build_feed` runs today, plus a
  `Filter` with the new predicates. `build_feed` is not forked.
- `candidates_query` and `split_sample_query` get the `Filter` and add one `EXISTS` or column test
  per non-empty key. Genres match `library_track_genres` and `library_track_ml_labels`, as
  `dynamic_playlist_tracks` does.
- `order != taste`: one share (`{'all': 1.0}`) instead of the profile quotas, and the order key from
  the table above.
- `old-hits`: `old_hits_build`, unchanged.
- Live lists: built per request, never stored in `feeds_snapshot`. The candidate draw has the same
  pool limits as the split (`recent_pool_limit`, `older_pool_limit`) and one for an unsplit list
  (`pool_limit`, 5000), so a list over the whole library never loads it into Python.
- The per-artist cap stays where it is: after the quotas, without a refill
  (`build.py` `_rank`). A list can come out a few songs short. This design does not change that.

## API Contract

All endpoints take the caller from `verify_api_key`. A system key may name `username`, as
`/api/feeds` allows.

| Endpoint | Request | Response | Error cases |
|---|---|---|---|
| `GET /api/lists` | — | `{"lists": [...], "daily_limit": 10}`; every row, daily first, each by `position` | — |
| `POST /api/lists` | `{name, refresh, definition, template?}` | 201, the new entry | 409 `daily_limit_reached`; 409 `old_hits_exists`; 422 |
| `PUT /api/lists/{slug}` | `{name?, refresh?, definition?}`; `definition` replaces the stored one whole | 200, the entry | 404 `unknown_list`; 409 `daily_limit_reached` when `refresh` becomes `daily`; 422 |
| `DELETE /api/lists/{slug}` | — | 204 | 404 `unknown_list` |
| `PUT /api/lists/order` | `{slugs: [...]}`, every slug of the listener once | 200, the listing | 422 when the set differs |
| `GET /api/lists/{slug}/tracks` | `offset`, `limit`, `seed` (live only) | the feed body of `GET /api/feeds/{slug}`: tracks with `library_path`, `next_offset` | 404 `unknown_list` |

One entry:

```json
{
  "slug": "preset-42",
  "name": "Random Raw Hardstyle",
  "template": null,
  "refresh": "live",
  "position": 3,
  "definition": {"v": 1, "filter": {"genres": ["Raw Hardstyle"], "length": "short"}, "order": "random", "size": 500},
  "defaults": {},
  "subtitle": "Raw Hardstyle · willekeurig"
}
```

`defaults` holds the resolved "Standaard" value per key for a row with a template, as `GET
/api/feeds` does today.

### Kept for compatibility

- `GET /api/feeds`, `GET /api/feeds/{slug}` and `/api/feeds/mixes*` read and write `smart_lists`
  rows with `refresh = daily`. Shapes do not change. The listing keeps `release-radar` and the
  classic `daily-mix` before the listener's rows, as `list_body` does now, because the car asks
  for `daily-mix` by name (`FeedRepository.kt`). A `PUT /api/feeds/mixes/{slug}` on a row without
  a template is a 409 `use_lists_api`.
- The car caches a feed's tracks per slug, day and server (`FeedRepository.kt`). A same-day edit
  therefore reaches the car the next day, as it does today. This design does not change that.
- `/api/users/{id}/dynamic-playlists` (phase 3) becomes an adapter over `smart_lists` rows with
  `refresh = live`, for app versions older than phase 3. `GET` answers the old row shape with
  `params` in the Kotlin tile spelling (`presetParams`), and those apps play it through LMS as
  before. `TileInfo` has no field for a split, hardness, a pool or `taste`, so a list that uses
  one is left out of the adapter's answer: an old app cannot play it the same way. `POST`, `PUT`
  and `DELETE` write `smart_lists`. Rows from the LMS server sync (`source` set, issue #223) stay
  in `dynamic_playlists` and are listed as they are.
- `dynamic_playlist_tracks` (management tab, Spotify export) calls the evaluator from phase 3.

### Snapshot and refresh

- `feeds_snapshot` stays keyed by slug. `params_key` keeps every part it has today: the settings,
  the hardness edges, the starting genres, the listener's exclusions, the genre hardness for a
  hardness list and the old-hits settings. Only its own-row part changes source:
  - a row with a template contributes `user_mixes.digest` of its legacy form (kind, name,
    params translated back). A migrated mix therefore has the same key as the day before, and
    the release-day snapshot stays valid;
  - a row without a template contributes `(refresh, name, definition)`, and counts as
    hardness-dependent when `filter.hardness` is set.
- `run_feeds_refresh` builds the `daily` rows. Ten per listener is the most, as today.
- Turning `refresh` from `daily` to `live` deletes the slug's `feeds_snapshot` rows in the same
  transaction.

## Migration

Per listener, lazily, on the first request that touches `smart_lists`, with the pattern of
`ensure_seeded`: claim a marker first, then copy.

```sql
CREATE TABLE IF NOT EXISTS `smart_lists_migrated` (
  `username` varchar(255) NOT NULL,
  `step` varchar(16) NOT NULL,
  `migrated_at` timestamp NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`username`, `step`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
```

`ensure_migrated(conn, username, step)`, inside one `transaction(conn)`:

1. `INSERT IGNORE INTO smart_lists_migrated (username, step)`. When `rowcount != 1`, another
   request has the step (or had it): return and read the rows.
2. Step `mixes` (phase 2): run `ensure_seeded`, then copy every `feeds_user_mixes` row of the
   listener (same slug, name, position, `refresh = daily`, `template = kind`, params translated).
3. Step `presets` (phase 3): copy every `dynamic_playlists` row of the listener's account with
   `source` NULL or `default` (`refresh = live`, slug `preset-<id>`, `legacy_playlist_id = id`),
   positions after the existing rows.

The marker and the copy land in one transaction, so a failed copy also undoes the marker. Each
step has its own marker, so phase 2 never copies presets while the old preset endpoints still
write `dynamic_playlists`.

`feeds_user_mixes` stays read-only until phase 4; then a script in `tools/` with a dry run and a
backup drops it. `dynamic_playlists` stays: the LMS playlist sync writes it (issue #223). Phase 4
deletes only its migrated rows, with the same kind of script.

## Phases

Each phase is one merge request with its tests and changelog fragment.

1. **Filters and the new editor on today's mixes.** `feeds_user_mixes` and `/api/feeds/mixes`
   stay. A hardness mix (kind `band`) takes three more override keys, `genres`, `artists` and
   `labels`: lists of at most 25 names, an empty list is "Standaard". `apply_overrides` puts them
   on `FeedPolicy.filter_genres` / `filter_artists` / `filter_labels`, and
   `queries.filter_clauses` adds one `t.id IN (...)` condition per non-empty list to
   `candidates_query` and `split_sample_query`. A policy without a filter gets no condition and
   no parameter, so the six seeded mixes run the same statements, hit the same sample memo and
   keep the same `params_key`. The artist and label of the day take no filter, because their
   rotation counts would ignore it. Editor: the filter pickers on a hardness mix, the split
   slider with one Standaard chip for its three keys, and "Geavanceerd" around songs from, the
   split, the per-artist limit and the longest song. The split stays on for band and label mixes:
   "off" would change what a seeded band mix builds.
2. **Daily lists on the new model.** `smart_lists`, `definition.py`, the `mixes` migration step,
   `/api/lists` for daily rows, `/api/feeds*` on the new table, `order = taste` only.
   Acceptance: the six mixes give the same songs (criterion 2 below). Presets stay as they are.
3. **Live lists in music-manager.** The other filter predicates, the `quality` and `festival`
   columns and their scanner step, the other order keys, `/api/lists/{slug}/tracks` for live
   rows, the `presets` migration step, the dynamic-playlists adapter, "Dagelijks" for any list.
   The web player, the app and the car play live lists through `/api/lists` and
   `getSongsByPath`, as they play feeds.
4. **Cleanup.** Remove `presetQuery`'s LMS path, `dynamic_playlist_tracks`'s own SQL, the
   adapter, `feeds_user_mixes` and the migrated `dynamic_playlists` rows.

## Cross-App Impact

- **music-manager**: as above.
- **frontend** (web player, and the app through its bundled web player): one editor
  (`SmartListEditor.svelte`, from `DailyMixEditor.svelte` and `PresetBuilder.svelte`), the
  "Slimme lijsten" page, Home reads `/api/lists`. The split slider is a new control: it goes into
  `docs/styleguide.md` first (AGENTS.md rule 15), next to the Range slider.
- **muma-mobile** (native car code): the Daily mixes folder is unchanged. In phase 3 the
  Afspeellijsten folder lists live rows from `/api/lists` and plays them as it plays a feed
  (`ListQueueContinuation`). Needs an app release.
- **LMS**: none. `getSongs` stays for the filter bar and the genre pages.

Breaking changes: none in phases 1 and 2. In phase 3, "Nieuwste" of a management-tab playlist sorts on the
release date instead of `created_at`. In phase 4, an app older than phase 3 loses its presets.
All three go in the changelog.

## Technical Acceptance Criteria

1. Migration: a listener with mixes and presets gets one `smart_lists` row per mix and per
   listener-made preset, with the same slug or `preset-<id>`, name and order. Two parallel first
   requests write one set: the second sees `rowcount != 1` on the marker and copies nothing
   (tested with `transaction_log`).
2. Same songs: for each seeded template, and for a migrated mix with overrides, at a fixed `now`,
   `build` on the migrated row returns the same track ids as `build_feed` on the policy
   `user_mixes.py` resolves today (unit test).
3. Same snapshot: `params_key` of a migrated mix equals its key before the migration, so the
   release-day snapshot is served, not rebuilt.
4. Validation rejects, with 422: unknown keys, `hardness` with `lo >= hi`, `recent_percent`
   outside 0-100 or not whole, `artist_of_the_day` on a live list, `size` outside 1-2000. A
   stored 33 % passes.
5. An unusable stored value builds with its default and logs one `WARNING`.
6. Split: with `recent_percent = 30` and enough candidates in both parts, 30 % of the songs before
   the per-artist cap have a release date inside `recent_days`. A song with an arrival date inside
   the window and an older release date is in the older part.
7. A list without `order = taste` never queries listens (asserted on the scripted cursor).
8. A live list with the same `seed` returns the same pages. Without `seed`, two requests may
   differ.
9. The eleventh `daily` row (by `POST` or by `PUT` of `refresh`) is a 409.
10. The dynamic-playlists adapter returns the old shape for a migrated preset that `TileInfo` can
    express, leaves out one that it cannot, and a `POST` through it creates a live `smart_lists`
    row.
11. A migrated tab playlist with `oldest`, `highest_rated` or a genre rule returns the same tracks
    as `dynamic_playlist_tracks` did, except for the sort on release date instead of `created_at`.
12. Every new query is in `tests/integration/test_router_sql.py`; the new table and columns pass
    the schema snapshot test.

## Related Docs

- [feeds technical design](../feeds/technical.md): the build pipeline this evaluator reuses.
- [custom-daily-mixes](../custom-daily-mixes/technical.md): the table and editor this replaces.
- [daily-mix-older-tracks](../daily-mix-older-tracks/technical.md): the recent/older split.
- [old-hits-feed](../old-hits-feed/technical.md): stays its own strategy.
