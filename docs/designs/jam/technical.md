# Jam - Technical Design

> Status: agreed on 2026-12-02 in issue #294. Implements [functional.md](functional.md).

## Shape

music-manager owns the jam: the session, the guests, the jam queue and an ordered list of commands.
One device plays: the host device (the native `PlaybackService` on the phone, also when the car drives
it, or the web player). Every other client is a controller. A controller sends a command to
music-manager. The host device fetches the command, applies it to its own player, and reports the
result. Only the host device writes the playback state. A controller never writes a position.

LMS keeps streaming and browsing for the host. A guest never gets an LMS credential.

```
guest page ──POST command──▶ music-manager ◀──poll commands / report state── host device (phone/car or web)
guest page ◀──poll state────  (jam tables)                                      │
owner's other device ◀──GET /active, poll state                                  └─ streams from LMS as today
```

## Transport: Polling With A Revision

Each jam has a `revision` that goes up by one on every change. Clients poll:

- Guest pages and controllers: `GET .../state?since=<revision>` every 2 s. The answer is
  `204 No Content` when nothing changed, else the full state. Twenty guests is 10 requests a second,
  each one an indexed read of one row.
- Host device: `GET .../commands?after=<seq>` every 1 s while a jam is active, and
  `POST .../report` on every change of its own player and every 10 s as a heartbeat.

Server-sent events are not used in the first version. A held connection takes a worker thread and,
during a query, a pooled database connection, and the API has starved twice in 2026-09 from work
that held threads (the in-process tagger backlog and the `scan_single` lock). Polling has no state
on the server, survives a restart of music-manager, and needs no change to nginx. The `revision`
contract allows a later move to SSE without a change for the host device.

## Data Model

Every table goes in `services/common/schema_tables.py`. Each new column is `NULL` or has a default, so
`schema_reconcile` can add it on deploy.

| Table | Columns | Notes |
|---|---|---|
| `jam_sessions` | `id` CHAR(22) PK (random, base62), `owner_user_id` INT, `status` ENUM('active','ended'), `guest_playback` TINYINT DEFAULT 1, `revision` BIGINT DEFAULT 0, `host_device_id` VARCHAR(64), `host_device_name` VARCHAR(128) (for `host_device_name` in the State), `host_seen_at` DATETIME(3), `playback_json` JSON (last report), `created_at`, `ends_at` (created + 8 h), `ended_at` NULL, `ended_reason` VARCHAR(32) NULL (`ended` by the owner, `time_limit`, `host_offline`) | One active jam per owner: unique key on (`owner_user_id`, `active_marker`), where `active_marker` is a generated column, 1 while active and NULL after. |
| `jam_invites` | `jam_id`, `pin` VARCHAR(6) (MariaDB refuses a generated column over a CHAR column), `token_hash` BINARY(32), `created_at`, `revoked_at` NULL | Unique key on `pin` among active invites (same generated-column method). `token_hash` is SHA-256 of a 128-bit QR token. |
| `jam_guests` | `id` CHAR(22) PK, `jam_id`, `nickname` VARCHAR(32), `secret_hash` BINARY(32), `joined_at`, `last_seen_at`, `removed_at` NULL | |
| `jam_queue` | `id` BIGINT PK (the occurrence id), `jam_id`, `track_uid`, `lms_track_id`, `position` INT, `added_by_guest_id` NULL (NULL = host), `state` ENUM('pending','queued','playing','played','removed'), `added_at` | Holds the guest songs and mirrors the window of the host queue that the host device reports (the current song and 99 next). Also `title`, `artist`, `album`, `duration`, `cover_art`, so the state needs no lookup. The occurrence id makes two copies of one song different. A pending add is a row with `state = 'pending'`. |
| `jam_commands` | `seq` BIGINT PK auto, `jam_id`, `guest_id` NULL, `kind` ENUM('play','pause','next','previous','add','remove'), `target_occurrence` BIGINT NULL, `payload_json`, `idempotency_key` CHAR(36), `created_at`, `applied_at` NULL, `result` VARCHAR(16) NULL | Unique key on (`jam_id`, `idempotency_key`). |

Every write that changes more than one row goes through `transaction(conn)` and takes
`SELECT ... FOR UPDATE` on the `jam_sessions` row, so that two guests that add at the same time get
two positions and one revision each.

Expiry: a pass in the `feeds-refresh` style through `thread_registry.run_forever` (`jam-expiry`, every
30 s) ends a jam past `ends_at`, or with `host_seen_at` older than 5 minutes. It deletes ended jams after
7 days.

## Track Identity

A guest picks a `library_tracks` row: `form = 'track'` only (functional decision: songs only). The
server stores its `track_uid` and resolves the LMS track id from the file path in `lms.db`, the same way
`services/music_manager/spotify/sources.py` does. The host device gets the LMS id and the Subsonic-shaped
fields (title, artist, album, duration, coverArt id), so it can stream as for any other track. A song
without an LMS row is refused with `409 not_playable`.

## Authentication

- The owner: the existing `X-API-Key` (`verify_api_key` in `routers/users.py`).
- A guest: a new dependency `verify_jam_guest`. `POST /api/jams/join` returns a random 256-bit guest
  secret once. The server stores its SHA-256. The guest page keeps it in `sessionStorage` and sends it
  as `X-Jam-Guest: <guest_id>.<secret>`. The secret works only on `/api/jams/{id}/guest/*` for its own
  jam, and stops when the guest is removed or the jam ends. A header, not a cookie, means no CSRF
  surface. `verify_api_key` and the LMS proxy never accept it.
- The QR code holds `https://<domain>/jam#t=<token>`. The fragment never reaches a server log. The page
  posts the token to `join` and replaces the URL with `/jam`.
- The PIN is six random digits from `secrets`, unique among active invites. A PIN alone gives 1 in a
  million per guess.

Rate limits, per client address (nginx already sets the real address, issue #234), in memory per
process:

| Action | Limit | Answer over the limit |
|---|---|---|
| `join` with a wrong PIN or token | 5 per minute per address, 200 per hour for the whole server | `429` with `Retry-After` |
| `search` | 30 per minute per guest | `429` |
| `add` | 10 per minute per guest, 5 queued songs per guest | `429`, or `409 guest_limit` |
| guests per jam | 20 | `409 jam_full` |

A wrong PIN, an expired PIN and an ended jam all answer `404 not_found` with the same body.

## Settings

`ConfigField`s in a new group `Jam` in `services/common/config_store.py`, read on every request:

| Key | Type | Default | Used for |
|---|---|---|---|
| `jam_guest_queue_limit` | integer | 5 | songs per guest that have not played; 0 is no limit |
| `jam_refuse_duplicates` | boolean | true | refuse an `add` of a `track_uid` that is pending, queued or playing |
| `jam_guest_playback_default` | boolean | true | `guest_playback` of a new jam when the start request leaves it out |
| `jam_max_guests` | integer | 20 | guests per jam |
| `jam_max_hours` | integer | 8 | `ends_at` = start + this |
| `jam_host_timeout_minutes` | integer | 5 | a jam ends when the host device reported nothing for this long |

## API Contract

All paths are under `/api/jams` (`/muma/api/jams` through nginx). New router
`services/music_manager/routers/jams.py`; logic in `services/music_manager/jams/`. Times are ISO 8601
UTC strings, positions are milliseconds.

### Shared Shapes

```jsonc
// Song: what a guest or a controller may see.
{"occurrence": 812, "track_uid": "…", "title": "…", "artist": "…", "duration": 214,
 "cover_url": "/api/jams/<id>/guest/cover/812", "added_by": "Sanne" /* null = host */,
 "pending": false /* true: an add the host device has not applied yet */,
 "mine": true /* guest state only: this guest added it, by guest id */}

// State: GET …/state and GET …/guest/state.
{"jam_id": "…", "revision": 41, "status": "active" /* or "ended" */, "ended_reason": null,
 "guest_playback": true, "host_online": true, "host_device_name": "Pixel 8",
 "playback": {"status": "playing" /* paused|stopped */, "position_ms": 61000, "reported_at": "…"},
 "now_playing": Song | null, "queue": [Song, …] /* next songs, at most 100, pending adds last-in-place */,
 "me": {"guest_id": "…", "nickname": "Sanne", "queued": 2, "limit": 5} /* guest only */,
 "guests": [{"guest_id": "…", "nickname": "Sanne", "joined_at": "…"}] /* owner only */,
 "pin": "482913", "qr_url": "https://<domain>/jam#t=<token>" /* owner only */}
```

`pin` and `qr_url`: the server keeps only the hash of the QR token, so the owner gets `qr_url` from
`POST /api/jams` and `POST …/invite` only. The owner state has `pin` and `qr_url: null`; the client
keeps the last `qr_url` it got (in the app: the native controller; on the web: `sessionStorage`).
`POST …/invite` gives a new one.

The base URL of `qr_url` is the `Origin` of the request that started the jam, else the setting
`public_base_url` when it exists, else a relative `/jam#t=…` that the client completes with its own
origin. The app completes it with the server address in `ServerAddress`.

### Owner (`X-API-Key`)

| Endpoint | Request | Response | Errors |
|---|---|---|---|
| `POST /api/jams` | `{device_id, device_name, queue: [QueueItem], current_index, guest_playback?}` | `201 State + {qr_url, occurrences: [int]}` (one occurrence per item of the window, as in the report answer) | `409 {"detail":"already_active","jam_id":…}` |
| `GET /api/jams/active` | | `200 State + {is_host_device}` (query `device_id`) or `204` | |
| `GET /api/jams/{id}/state?since=<rev>` | | `200 State` or `204` when `revision == since` | `403`, `404` |
| `PATCH /api/jams/{id}` | `{guest_playback}` | `200 State` | `403`, `404`, `410` |
| `POST /api/jams/{id}/invite` | | `200 {pin, qr_url}`; the old invite is revoked | `403`, `404`, `410` |
| `DELETE /api/jams/{id}/guests/{guest_id}` | | `204` | `403`, `404`, `410` |
| `POST /api/jams/{id}/end` | | `204` (also when already ended) | `403`, `404` |
| `POST /api/jams/{id}/commands` | as the guest command | `202 {seq}` | as the guest command, never `403 playback_off` |

### Host Device (owner key; `device_id` must equal `host_device_id`)

| Endpoint | Request | Response | Errors |
|---|---|---|---|
| `GET /api/jams/{id}/host/commands?device_id=&after=<seq>` | | `200 {"commands": [Command], "status": "active"}` | `409 not_host_device`, `410 ended` |
| `POST /api/jams/{id}/host/report` | Report | `200 {revision, occurrences: [int]}` | `409 not_host_device`, `410 ended`, `422` |

```jsonc
// QueueItem: one song of the host queue, as the host device knows it.
{"occurrence": 812 /* null for a song the server has not seen */, "lms_track_id": "4711",
 "track_uid": "…" /* null when unknown */, "title": "…", "artist": "…", "album": "…",
 "duration": 214, "cover_art": "<subsonic coverArt id>"}

// Command, as the host device gets it.
{"seq": 17, "kind": "add" /* play|pause|next|previous|add|remove */, "target_occurrence": 812 /* next, previous, remove */,
 "song": {"occurrence": 813, "lms_track_id": "4712", "track_uid": "…", "title": "…", "artist": "…",
          "album": "…", "duration": 190, "cover_art": "…", "added_by": "Sanne"} /* add only */}

// Report.
{"device_id": "…", "applied": [{"seq": 17, "result": "ok" /* ok|stale|failed */}],
 "queue_offset": 0, "queue": [QueueItem] /* the current song first, then at most 99 next songs */,
 "status": "playing", "position_ms": 61000}
```

`occurrences` in the report answer has one id per `queue` item, in the same order: the given id, or a
new one for an item without. The host device stores them in its queue (`MediaItem` extras on Android).
The server sets `reported_at` itself. A report raises the revision only when the queue, the current
song or the status changed; else it only updates `host_seen_at` and the position.

### Guest (public, `X-Jam-Guest: <guest_id>.<secret>`)

| Endpoint | Request | Response | Errors |
|---|---|---|---|
| `POST /api/jams/join` | `{pin}` or `{token}`, and `{nickname}` (1 to 32 characters after trim) | `200 {jam_id, guest_id, secret}` | `404 not_found`, `409 jam_full`, `422`, `429` |
| `GET /api/jams/{id}/guest/state?since=<rev>` | | `200 State` or `204` | `401` removed or wrong secret, `410 ended` |
| `GET /api/jams/{id}/guest/search?q=&genre_id=&label_id=&offset=` | `q` empty (browse) or 2 or more characters | `200 {"results": [{track_uid, title, artist, duration, cover_url, in_queue}], "next_offset"}`, at most 25 | `401`, `410`, `422`, `429` |
| `GET /api/jams/{id}/guest/facets` | | `200 {"genres": [{id, name, count}], "labels": [...]}` | `401`, `410`, `429` |
| `POST /api/jams/{id}/guest/commands` | `{idempotency_key, kind, target_occurrence?, track_uid?}` | `202 {seq}`; a repeated key returns the first `seq` | `401`, `403 playback_off`, `409 guest_limit`, `409 duplicate`, `409 not_playable`, `410`, `429` |
| `POST /api/jams/{id}/guest/leave` | | `204` | `401` |
| `GET /api/jams/{id}/guest/cover/{occurrence}` and `…/guest/cover/t/{track_uid}` | | the cover image | `401`, `404` |

The guest secret may also come as the query parameter `g` on the two cover paths only, because an
`<img>` cannot send a header.

`next` and `previous` carry `target_occurrence`, the song that the guest saw. The host device applies
the command only while that occurrence still plays, else it reports `result = stale`. So a late or
repeated tap skips one song. `remove` is allowed for the guest that added the song, and only while it
is pending or queued; a `remove` of a pending add cancels the add on the server, and the host device
never sees it.

The state never has a file path, a stream URL, an LMS id, a user id or the name of the owner. The cover
goes through music-manager, which fetches it from LMS with the system Subsonic key
(`LmsEndpoint.resolve_lms_api_key()`); the guest never talks to LMS.

### Queue Order

A guest `add` inserts after the current song and after the guest songs already queued, before the rest
of the host queue (Spotify's order). The host device does the insert in its own queue on the command
and reports the new order.

## Host Device

### Android (`services/muma-mobile`)

- New `service/jam/JamController.kt`, owned by `PlaybackService`, not by the Capacitor plugin. It runs
  while the service runs, so a jam started in the car works with no Activity. It polls commands, applies
  them on the Media3 application thread (`addMediaItem(index, item)`, `seekToNextMediaItem`, `play`,
  `pause`, `removeMediaItem`), and reports on `Player.Listener` events and on the 10 s heartbeat. It keeps
  the occurrence id in the `MediaItem` extras, so a queue restore keeps it.
- Car: a custom `SessionCommand` `muma.jam.toggle`, shown as a button on Now Playing through
  `setMediaButtonPreferences` with an icon constant (Android Auto 17.6 needs both; see the existing car
  buttons). In Browse, a `Jam` item at the top of the root while a jam runs, with the title
  `Jam 482 913` and the subtitle `<domain>/jam`. The car refreshes the root with
  `notifyChildrenChanged`. A QR image as the artwork of that item is a test in the car first (functional
  open question).
- `MumaPlayerPlugin.kt` gets `jamState()`, `startJam()`, `endJam()` and a `jamChanged` event, so the web
  UI in the app shows the jam that the service runs.

### Web player (`services/frontend`)

- New `lib/jam/jamHost.js` with the same loop for a browser host: it applies commands to the queue
  store and `platform.player`, and reports. In the app, `jamHost.js` is not used: the native controller
  is the host, and the web UI only shows it.
- New `lib/jam/JamSheet.svelte`: Start jam; while active, the QR code (generated in the browser, no
  external service), the PIN in large digits, the address, the guests with Remove, the playback switch,
  New code and End jam. On a device that is not the host device it shows "Playing on <device>" and
  works as a controller.
- New public route `/jam` (`lib/jam/JamGuestPage.svelte`), mounted before the login branch in
  `App.svelte`, with no player, no stores of the signed-in app and no LMS call.
- Removed: `syncMode` and its `lms_sync_mode` key (the store deletes the old key once), `pushJamState`,
  `syncJam`, `toggleJamMode`, the follower branches in `Player.svelte`, `shouldPushJamState` in
  `radioSync.js` (the radio clock maths stays), and
  `services/music-management-server/todo/radio-and-sync-mode.md`.
- Starting MuMa Radio, a live station or the news during a jam asks to end the jam first.

While a jam is active, a queue edit on the host device itself (a tap on a song, Play next) is a normal
local edit. The next report carries it to the guests.

## Cross-App Impact

New API only; no existing contract changes. music-manager, the frontend (web player and the bundled
app UI) and muma-mobile change in one merge request (rule 7). LMS and nginx do not change: `/jam` is a
route of the existing web bundle and `/muma/api/jams` is under the existing location. The app needs a
versionCode bump, because the APK bakes in the web bundle.

The old play-queue sync used `savePlayQueue`/`getPlayQueue`. Those Subsonic endpoints stay for other
clients; only the jam use goes.

## Technical Acceptance Criteria

1. Two `add` commands in parallel on one jam give two different positions and two revisions
   (`transaction_log` test plus a `test_router_sql.py` case against MariaDB).
2. A repeated `idempotency_key` returns the first `seq` and adds no second command.
3. `next` with a `target_occurrence` that no longer plays gives `result = stale` and no skip
   (`JamController` unit test).
4. A guest secret gives `401` on every non-guest endpoint, on another jam, after removal and after the
   end.
5. A wrong PIN, an expired PIN and an ended jam give the same `404` body. The sixth wrong `join` in a
   minute from one address gives `429`.
6. Guest search never returns a row with `form` other than `track`.
7. No guest response contains a path, a stream URL, an LMS id or a user id (a test walks every guest
   response for those keys).
8. `GET /active` from the phone returns the jam that the car started, with `is_host_device = true` on
   the same device id.
9. The expiry pass ends a jam past `ends_at`, and a jam with `host_seen_at` older than 5 minutes.
10. `Player.svelte` has no `syncMode`, and the persisted `lms_sync_mode` key is deleted on start.
11. A BDD feature under `tests/bdd/features/jam.feature`: the owner starts a jam, a guest joins with
    the PIN, adds a song, the host report shows it with the nickname, the owner ends the jam, and the
    guest gets `410`.

## Related Docs

- [docs/radio-mode.md](../../radio-mode.md): MuMa Radio, which stays out of the jam.
- [Spotify support: Jam](https://support.spotify.com/us/article/jam/).
- [Android Authority on Spotify Jam in Android Auto](https://www.androidauthority.com/spotify-jam-android-auto-3602035/):
  the QR code on the car screen and its weak points.
