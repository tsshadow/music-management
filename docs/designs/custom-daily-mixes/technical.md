# Custom Daily Mixes — Technical Design

Implements [functional.md](functional.md). A user mix is a `FeedPolicy` (`feeds/policy.py`) whose
fields come from a database row instead of the `POLICIES` dict. The ranker, the snapshot and the
clients do not get a second code path: they get a policy per (listener, slug), as now.

## Data Model

New table in `services/common/schema_tables.py`:

```sql
CREATE TABLE IF NOT EXISTS `feeds_user_mixes` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `username` varchar(255) NOT NULL,
  `slug` varchar(64) NOT NULL,
  `kind` enum('band','artist','label','old-hits') NOT NULL,
  `name` varchar(60) NOT NULL,
  `position` smallint unsigned NOT NULL,
  `params` text NOT NULL,
  `created_at` timestamp NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_user_slug` (`username`, `slug`),
  KEY `idx_user_position` (`username`, `position`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
```

`username` keys the row, as in `feeds_profile_exclusions` and `feeds_snapshot`. The reconcile adds
the table on deploy. No backfill script: rows are seeded on first use (below).

### `params`

JSON object. Every key is optional. A missing key or `null` means "Standaard": the value comes
from the built-in policy and the server settings, exactly as today.

| Key | Type | Maps to | Kinds |
|---|---|---|---|
| `hardness_min`, `hardness_max` | number 0-100, min < max | new `FeedPolicy.hardness_range` | band |
| `band` | `soft` / `mid` / `hard` | `FeedPolicy.hardness_band` | band, seeded rows only |
| `pools` | non-empty subset of `any`, `unheard`, `loved` | `pools` | band, artist, label |
| `recent_percent` | int 0-100 | `recent_share` | band, label |
| `recent_window_days` | int 7-3650 | `recent_window_days` | band, label |
| `older_min_rating` | int 1-5 | `older_min_rating` | band, label |
| `max_per_artist` | int 1-20 | `max_per_artist` | band, label |
| `max_track_minutes` | int 1-60 | `max_track_seconds` | band, artist, label |
| `genres`, `artists`, `labels` | list of 1-25 names, each 1-255 characters; `[]` is "Standaard" | `filter_genres`, `filter_artists`, `filter_labels` | band ([smart-lists](../smart-lists/technical.md)) |

A key that does not apply to the row's `kind`, an unknown key, or a value out of range is a 422
on write. On read, an unusable stored value counts as "Standaard" and logs a `WARNING`, so a bad
row never stops a build. One module, `feeds/user_mixes.py`, owns the validation, the parsing and
the mapping to `FeedPolicy`. The router and `scripts/feeds_dryrun.py` both call it.

### Hardness: band or range

A seeded band row stores `{"band": "soft"}` and keeps using `classify_band` with the edges from
`feeds_hardness_edges`, so an admin who moves the edges still moves these mixes. When the listener
saves the hardness handles, the write stores `hardness_min` / `hardness_max` and removes `band`.
`FeedPolicy` gets one new field, `hardness_range: tuple[float, float] | None`. `build.py` filters
a candidate with `lo <= hardness <= hi` when it is set, in the three places that now call
`classify_band(...) == policy.hardness_band`. The relaxation loop and the last-resort fill treat a
range the same as a band. The subtitle becomes `"<lo>–<hi> hardheid"`.

### Seeding

`ensure_seeded(conn, username)` runs inside `transaction(conn)` when a listener has no row. It
inserts six rows: `daily-mix-soft`, `daily-mix-mid`, `daily-mix-hard`, `daily-mix-artist`,
`daily-mix-label`, `old-hits`, with positions 0-5, the current Dutch titles as `name`, and
`params` `{"band": ...}` for the three band rows and `{}` for the rest. The seeded rows keep the
built-in slugs, so existing routes, the car's cached slugs and today's snapshots stay valid and
the same songs come back on the release day (the sample seed is `username|date|half`, no slug).

"No row" cannot be the test: a listener who deleted all six mixes also has no row, and must not
get them back. So the seed also writes a row to a second small table, and `ensure_seeded` runs
only when that row is missing:

```sql
CREATE TABLE IF NOT EXISTS `feeds_user_mixes_seeded` (
  `username` varchar(255) NOT NULL,
  `seeded_at` timestamp NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci
```

The six rows and the marker go in one transaction. Two parallel first requests both try to insert
the marker; the primary key makes the second one fail, and it reads the first one's rows.

New mixes get slug `mix-<id>` after insert. A slug never changes and is never reused.

### Limit

At most 10 rows per `username`. `POST` counts inside the transaction and answers 409
`mix_limit_reached` at 10.

## API Contract

All endpoints take the caller from `verify_api_key`, as the other `/api/feeds` routes do. A
system key may name `username`, as `GET /api/feeds` already allows.

| Endpoint | Request | Response | Error cases |
|---|---|---|---|
| `GET /api/feeds` | as now | as now, plus per feed: `kind`, `name`, `position`, `editable`, `params` (stored, not resolved), `defaults` (the resolved "Standaard" values). Order: radar first, then the listener's mixes by `position`. `limit` (10) at top level. | as now |
| `GET /api/feeds/{slug}` | as now | as now, built from the listener's row | 404 `unknown_feed` when the slug is neither a built-in non-mix slug (`release-radar`, `daily-mix`) nor one of the listener's rows |
| `POST /api/feeds/mixes` | `{kind, name, params}` | 201, the new feed entry as in the listing | 409 `mix_limit_reached`; 409 `mix_kind_exists` for a second `old-hits`; 422 on name or params |
| `PUT /api/feeds/mixes/{slug}` | `{name?, params?}`; `params` replaces the stored object whole | 200, the updated entry | 404 `unknown_feed`; 422; 400 when the body changes `kind` |
| `DELETE /api/feeds/mixes/{slug}` | — | 204 | 404 `unknown_feed` |
| `PUT /api/feeds/mixes/order` | `{slugs: [...]}`, every one of the listener's slugs once | 200, the listing | 422 when the set differs from the stored set |

### Listing entry

`GET /api/feeds` answers `{"feeds": [...], "limit": 10}`. The list is `release-radar`, then the
classic `daily-mix` (both `editable: false`, `kind: null`, `name: null`, `position: null`), then
the listener's mixes by `position`. One entry:

```json
{
  "slug": "mix-17",
  "size": 100,
  "window_days": null,
  "title": "Zachter",
  "subtitle": "0–40 hardheid",
  "kind": "band",
  "name": "Zachter",
  "position": 0,
  "editable": true,
  "params": {"hardness_min": 0, "hardness_max": 40},
  "defaults": {"hardness_min": 0, "hardness_max": 50, "pools": ["loved", "unheard"],
               "recent_percent": 50, "recent_window_days": 365, "older_min_rating": 3,
               "max_per_artist": 3, "max_track_minutes": 10}
}
```

`defaults` holds the value each key of the row's kind has on "Standaard", so the editor can show
it. For a seeded band row (`{"band": "soft"}`) the hardness defaults are that band's edges.
`title` and `subtitle` are what a tile shows, and the feed body of `GET /api/feeds/{slug}` has the
same two:

| Kind | `title` | `subtitle` |
|---|---|---|
| band | `name` | `"<lo>–<hi> hardheid"` (`≤ hi` from 0, `≥ lo` up to 100) |
| artist, label | today's artist or label; `name` when none qualifies | `name` |
| old-hits | `name` | the old-hits subtitle |

A system key without `username` gets the six seed entries, `editable: false`, slugs as seeded.

`GET /api/feeds/{slug}` for a built-in mix slug the listener deleted is a 404. That is a change
of contract for callers that hard-code slugs; see Cross-App Impact.

### Snapshot

- `params_key` (`routers/feeds.py`) adds the row's `kind`, `name` and stored `params` for a user
  mix. An edit therefore makes the snapshot stale on the next read, as an exclusion does now.
- `_HARDNESS_SLUGS` becomes "any band-kind row", resolved per listener.
- The listing (`LIST_SLUG`) key adds a digest of all the listener's rows, so a rename, add,
  delete or reorder shows on the next read.
- `DELETE` removes the slug's `feeds_snapshot` rows in the same transaction.
- `run_feeds_refresh` gets the slugs per listener from `feeds_user_mixes` (plus `release-radar`
  and `LIST_SLUG`) instead of the fixed `SNAPSHOT_SLUGS`. Ten mixes is the most one listener
  costs per night, against six today.

## Cross-App Impact

One merge request for all of these (AGENTS.md rule 7):

- **music-manager**: table, `feeds/user_mixes.py`, router, snapshot, refresh loop, `hardness_range`
  in `build.py`, `scripts/feeds_dryrun.py --slug mix-<id>`.
- **frontend** (web player and the app, which ships the web bundle):
  - `lib/feeds.js` and `lib/dailyMixes.js` draw the cards from the listing, not from the fixed
    `DAILY_MIX_BANDS` / `SHELF_FEEDS` lists. A card's colour: band kind by the middle of its range
    on the green-blue-red ramp, artist and label as now, a new kind by `hashColor(name)`.
  - `router.js`: a `mix-<id>` path opens `FeedView` like the fixed slugs.
  - New `DailyMixEditor.svelte` (bottom sheet on the phone, dialog on desktop) with the form from
    the functional design. The hardness control is a two-handle range slider. The style guide has
    no slider yet, so it is added to `docs/styleguide.md` first (AGENTS.md rule 15).
  - `DailyMixesPage.svelte` (`DailyMixTiles.svelte`): the tiles with a pencil, an empty "+" tile
    while under the limit, "Naar voren" and "Naar achteren" in the editor to reorder (no drag: it
    does not work on touch). The "Dagelijkse mixen" entry in `navigation.js` makes it a sidebar
    item on the desktop and a tile in the phone's Bladeren grid (`BrowseGrid.svelte`); "Alles
    tonen" beside the Home row opens it too (`DailyMixesShelf.svelte`).
  - Home (`DailyMixesShelf`, `PhoneHome`): no edit controls; order and names from the listing.
- **muma-mobile** (native car code): `FeedRepository.DAILY_MIXES` stops being a fixed list. The
  car's "Daily mixes" folder lists the mixes from `getFeeds()` in `position` order;
  `MumaAPIDefinition` gets the new fields. `ListQueueContinuation` needs no change, it takes any
  slug. This needs an app release (`versionCode` bump), also because the web bundle changes.
- **LMS**: none.

Breaking change: a client that calls a fixed mix slug gets a 404 once the listener deleted that
mix. The web player and the car read the listing after this change, so only an app older than
this release is affected, and only for mixes the listener deleted. Named in the changelog.

## Technical Acceptance Criteria

1. A listener with no marker row gets six rows and a marker on the first `GET /api/feeds`; a listener with a marker and no rows gets none; a second request in
   parallel does not insert a second set (unique key plus transaction, tested with
   `transaction_log`).
2. On the release day, `GET /api/feeds/daily-mix-soft` for a seeded listener returns the same
   track list as the build before the change (unit test against the stored policy).
3. `params` validation: each key rejects out-of-range values, keys of another kind, unknown keys,
   and `hardness_min >= hardness_max`, with 422.
4. A stored row with an unusable value builds with the default and logs one `WARNING`.
5. The 11th `POST` is a 409; a `DELETE` then a `POST` works.
6. `PUT` of `params` changes the `params_key`; the next `GET` rebuilds; the listing key changes
   on add, delete, rename and reorder.
7. `DELETE` removes the row and its snapshots; `GET /api/feeds/{slug}` then is a 404.
8. Listener A cannot read, change or delete listener B's mix (404, not 403, so slugs do not leak).
9. `hardness_range` (20, 40) keeps only candidates with 20 <= hardness <= 40; the relaxation loop
   still fills a short mix.
10. Every new query is in `tests/integration/test_router_sql.py`.
11. vitest: the editor disables Save on an empty name, hides "+" at 10, and sends `null` for a
    field on "Standaard".
12. Android unit test: the car folder lists the slugs from `getFeeds()` in `position` order.

## Old Hits

A row with `kind = 'old-hits'` has `params` `{}` in this version, and the API refuses any key for
it with 422. Its settings stay server-wide (`OLD_HITS_SETTINGS`). The listener can rename, move,
delete and add it back, one at a time: a second `old-hits` row is a 409 `mix_kind_exists`,
because two would always hold the same songs.

## Related Docs

- [docs/designs/feeds/](../feeds/technical.md): the ranker, the policies and the snapshot.
- [docs/designs/daily-mix-older-tracks/](../daily-mix-older-tracks/technical.md): the recent/older split.
- [docs/designs/feeds/home-load.md](../feeds/home-load.md): why Home builds nothing.
- [docs/designs/old-hits-feed/](../old-hits-feed/technical.md).
