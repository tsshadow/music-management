## 🔌 API Specification

The `music-manager` service provides a REST API (FastAPI) for managing the music library, users, and events.

### 🔐 Authentication
- **POST `/api/auth/login`**: Authenticate with username/password and receive the user's own API
  key: `200 {status, api_key, access_token, refresh_token, user}`, `user` carrying `permissions`,
  `role_name` and `is_admin`. The username matches in any case, and `user.username` is the account's
  own spelling, which clients sign in under afterwards (see `docs/authentication.md`, "Account names
  are case-insensitive"). `POST /api/users` answers `409` for a case variant of an existing name.
  The web player reaches it as `/muma/api/auth/login` (nginx, or LMS's
  pass-through when LMS is reached directly); LMS no longer answers that path itself with its own
  `api-key` (breaking for any client that read LMS's flat `{id, username, is_admin, api_key}`). The
  session endpoints (`/api/auth/*`) and `GET /api/roles` are the only `users` routes under the bare
  `/api` prefix; every other user route is under `/api/users` only (there is no `/api/{user_id}/...`,
  and no `/api/users/auth/*`).
  An unknown username and a wrong password both answer `401 Invalid username or password`, at the
  same bcrypt cost; `403 Account disabled` only follows a correct password.
- **GET `/api/auth/verify`**: Verify the validity of an `X-API-Key`. 401 without a key, 403 for an
  unknown key or a disabled account, 503 (`Retry-After: 5`) when the users table cannot be read.
- **GET `/api/auth/subsonic-token`**: the caller's own Subsonic API token, issued into LMS's
  `lms.db` on first request, as `{status: "ok", username, token}` -- `username` is LMS's login name
  for the account, which is what `u=` must carry. Clients sign every `/rest` call with
  `t=md5(token + salt)&s=salt` instead of `p=` (bug report 103). Only a user key: no key or an
  unknown key 401, a disabled account 403, a system key 403 (a service has no token of its own). No
  parameter can name another account. 404 when no server database knows the account yet, 503 when
  music-manager sees no server database or cannot read it (`Retry-After: 5`). The key check counts
  towards the login rate limit (429 with `Retry-After`). An administrator-issued token is returned
  as it is; see [docs/designs/subsonic-token-signing/technical.md](designs/subsonic-token-signing/technical.md).
- **POST `/api/auth/setup`**: create the first account, as admin, while no account exists. `409 Setup
  already completed` once one does (was 400); concurrent calls create exactly one admin.

Every route below takes the key in `X-API-Key` and resolves it through the one
`routers.users.verify_api_key` (401 without a key or for a key no account holds, 403 for a disabled
account, 503 when the database cannot be asked -- no router answers "Invalid API key" for an outage
any more). `GET /api/auth/verify` itself still answers 403 for an unknown key. "Admin"
means the admin role (`rbac.require_admin`); a named permission means `rbac.require_permission`.
The system key passes every check. Routes not marked otherwise need any authenticated account.

### 👤 User & Settings Management
- **GET `/users/`**: List all registered users (`users.read`). The rows do **not** carry `api_key`
  (removed in the RBAC-gaps fix: the api_key is password-equivalent).
- **POST|PUT `/users/{user_id}/password`**: Body `{"password": ..., "current_password": ...}`. Another
  account's password, and any admin's, needs the admin role. A non-admin changing their own must send
  `current_password` (403 when missing or wrong); an account without a password yet may set its first.
- **PUT `/users/{user_id}/role`** (`users.assign-role`), **POST `/users/{user_id}/disable`**
  (`users.disable`), **DELETE `/users/{user_id}`** (`users.update`): `409` when the change would leave no enabled
  admin -- demoting, disabling or deleting the last one. Delete answered 400 before and counted
  disabled admins; demote and disable did not check at all. Disabling or demoting an unknown id is
  now 404. Enable, disable and delete each poke the music server's user sync (`/muma/users/sync`)
  after the commit; LMS disables a user whose account is disabled or gone from `GET /users/` and
  revokes its keys. **Breaking (issue #38):** delete takes `users.update` (admins by default) for
  every account, the caller's own included; a plain account deleting itself used to pass and now
  gets `403 Missing permission: users.update`. An admin may still delete itself unless it is the
  last enabled admin (the 409 above, bug report 052).
- **POST `/users/sync/muma-server`**: run the
  lms.db sync now and return `{"synced": <int>}`. Admin only; 409 while a sync (manual or the hourly
  loop) is running.
- **GET `/users/{user_id}/settings/{app_id}`**: Retrieve application-specific settings (e.g., `app_id=ultrasonic` for MuMa Mobile's settings backup, `app_id=frontend` for the account settings the web player and the app share). Response: `{"settings": "<JSON string>", "updated_at": "<timestamp>"}`, or `{"settings": null}` when nothing is stored.
- **POST `/users/{user_id}/settings/{app_id}`**: Body `{"settings": "<JSON string>"}`. Replaces the whole blob. Kept unchanged for older clients; a writer that changes a few keys should use the `PATCH` below, because two devices posting the whole blob at once lose whichever change landed first. 404 for an unknown user.
- **PATCH `/users/{user_id}/settings/{app_id}`** (since the per-key settings write, bug report 116, GitLab issue #39): Body `{"set": {<key>: <any JSON>}, "remove": ["<key>", ...]}`, both optional. Sets and removes individual **top-level** keys and leaves every other key as stored: each value in `set` replaces that key's value whole (nested objects are not merged, and `null` is stored as a value -- removing is only through `remove`). A missing blob is created; a stored blob that is not a JSON object counts as empty. The read-merge-write runs in one transaction under `SELECT ... FOR UPDATE`, so two concurrent PATCHes of different keys both survive; a deadlock, duplicate-key or "record has changed since last read" (1020) collision is retried up to three times. Response: `{"status": "ok", "settings": "<merged JSON string>", "updated_at": "<timestamp>"}` -- the GET's shape plus `status`. Errors: 403 for another user's blob without `users.update`, 404 for an unknown user, 422 for a key both set and removed, a non-object `set` or a non-string key in `remove`. Additive: no existing request or response changed.
- **GET `/users/{user_id}/listenbrainz`**: Get ListenBrainz integration details; `POST|PUT` stores
  them. (The `/lb-account` alias was removed with bug report 084.)

### 🔔 Events
- **GET `/api/events`**: Query the event log. All query parameters are optional and combine as AND filters:
  - `level` (repeatable): restrict to one or more of `INFO`, `WARNING`, `ERROR`, `CRITICAL`. Omitted means all levels; an unknown value returns 400.
  - `source` (repeatable): restrict to one or more of `music-manager`, `downloader`, `importer` — the three processes that call `setup_logging`. The tagger and scanner loops run inside the music-manager process, so their events carry `source=music-manager`. Omitted means all sources; an unknown value returns 400.
  - `since` / `until`: an ISO-8601 timestamp, or a relative form such as `-30m`, `-1h`, `-7d` (minutes/hours/days ago).
  - `q`: substring match against `title` and `message`.
  - `limit`: default 100, capped at 1000.
  - `offset`: default 0.
  - Response: `{"events": [...], "total": <int>, "counts": {"INFO": <int>, "WARNING": <int>, "ERROR": <int>, "CRITICAL": <int>}}`. `total` reflects every filter in the request, including `level`. `counts` is computed with the `level` filter deliberately dropped (every other filter still applies) — it reports how many events each level chip would reveal if selected, not how many the current level selection already shows.
  - Any authenticated account may list events (the Home Assistant REST sensor uses this).
- **DELETE `/api/events/{id}`**: Remove a specific event. Admin only.
- **DELETE `/api/events`**: Clear all events. Admin only.

### 📈 Scrobbling & Ratings
- **POST `/api/scrobble/event`**: General scrobble/playback event endpoint.
  - `artist_name`, `track_title`, `username`: required. A user key may only name its own
    `username` (403 otherwise); admins and the system key (LMS) may name anyone.
  - `source`: where the play happened — `frontend`, `mobile`, `auto` (phone in the car), `lms-web`,
    `listenbrainz`. Defaults to `manual`. Listens recorded before 2026-08 carry the historical
    constant `lms`, which meant "played through the server" and said nothing about the device.
  - `played_secs`: seconds actually played. Optional; `NULL` when the client did not report it, which
    is not the same as zero and must not be read as such. A non-positive value is stored as `NULL`.
  - Both new fields are optional in both directions: a client that sends neither behaves exactly as
    before. See [docs/designs/wrapped/technical.md](designs/wrapped/technical.md).
- **POST `/api/rating/lms-event`**: the LMS rating webhook (the `/server-event` alias was removed with
  bug report 084). System key
  only (403 for any user key, admin included): the body names the `username` the rating is stored under.
  Body: `{"event", "object_type", "object_id", "username", "rating", "path"?}` where `object_type` is
  `artist`, `release` or `track`, and `path` (tracks only) is resolved to a `track_uid`.
  - `event: "rating_changed"` upserts `rating_tracks`; response `{"status": "success", "entity_id"}`.
  - `event: "rating_removed"` (sent with `rating: 0`) deletes the mirrored row; response
    `{"status": "removed", "entity_id"}`. A `rating_changed` with `rating <= 0` is treated the same
    way, since no star count below 1 exists. Added with bug report 044: before it, clearing a rating
    on the server sent nothing and the old rating stayed in `rating_tracks` for good. An older
    music-manager answers `rating_removed` with `{"status": "ignored"}`, so the server and
    music-manager must be deployed together.
  - Any other `event` is answered with `{"status": "ignored", "reason": "unsupported event type"}`.
  - 503 when the `path` lookup gets no database connection, and 500 when the write does: nothing is
    stored, and LMS keeps the change in its rating outbox and sends it again (LMS db version 128+,
    [docs/designs/lms-rating-outbox/](designs/lms-rating-outbox/technical.md)). A `path` that
    matches no track is not an error: the rating is stored under the LMS `object_id`.
  - A repeat is harmless, and LMS sends one when it never saw the answer: `rating_changed` is an
    upsert and `rating_removed` a delete by key.
- **GET `/api/rating/ratings/{username}`**: an account's ratings. Own username, or admin/system key.

### 🛠 Management & Rules
- **GET `/api/rules`**, `/api/artists`, `/api/labels`, `/api/label-proposals`, `/api/config`,
  `/api/stats`, the curation queues and the downloader account lists: any authenticated account.
- **`rules.manage`**: `POST /api/rules/genres/{id}/decide`, `POST /api/rules/podcasts/{id}/decide|rename`,
  `POST|DELETE /api/rules/podcasts/{id}/aliases`, `POST /api/rules/artist-genres`,
  `DELETE /api/rules/artist-genres/{id}`, `POST /api/rules/label-genres`, `DELETE /api/rules/label-genres/{id}`,
  `POST /api/label-proposals/{id}/confirm|reject`, `POST /api/tagger/rescan`,
  `POST /api/tagger/tag/all|stop|file`, `POST /api/tagger/retag/run|restart`,
  `POST /api/scanner/scan/all|file`, `POST /api/library/tracks/{id}/rerun-parse|redownload`,
  `POST /api/library/rerun-parse-path`.
  Until issue #216 any account could start these.
- **`GET /api/config`** returns the database settings only to a caller with `config.manage`. Any
  other account gets `{"VERSION": <version>}`, which is all Beheer reads from it to check a sign-in.
- **A file path** sent to `POST /api/tagger/tag/file`, `POST /api/scanner/scan/file` or
  `POST /api/library/rerun-parse-path` must be inside `music_folder_path`, `eps_folder_path` or the
  import queue after links and `..` are resolved. A path outside them is a `400`. The LMS spelling
  (`/music/...`) is turned into music-manager's (`/mnt/music/...`) first.
- **`POST /api/label-proposals/{id}/confirm`**: `label` must be one folder name. An empty name, `.`,
  `..`, a `/`, a `\` or a NUL byte is a `422`, and a target that resolves outside `eps_folder_path`
  is a `400`.
- **GET `/api/import-conflicts`** (any authenticated account): the folder pairs the importer's renamer or
  mover left in place because the name it wanted is taken by a folder holding a different release
  (bug report 091), and the single files its extractor left in place (bug report 119).
  `[{step, source, target, reason, first_seen, last_seen}]`, oldest first. For `step` `renamer` or
  `mover`, `source`/`target` are the two folders and `reason` is null. For `step` `extractor`, `source`
  is the file, `target` a detail or empty, and `reason` one of `not-an-archive`, `loose-audio`,
  `not-music-video`, `not-music-image`, `not-music-document`, `not-music-other`, `unreadable`,
  `extraction-failed`, `extraction-empty`, `extraction-name-taken`, `extraction-unsafe`, `extraction-too-large`. Read-only: a row disappears on the
  importer's next cycle once the folder or file was removed or renamed by hand.
- **Channel links** (`/api/channel-links`, docs/designs/channel-links/technical.md): proposals that link a
  SoundCloud/YouTube channel to its label or artist on strong name equality.
  - **GET `/proposals?status=new|confirmed|rejected|stale&kind=label|artist`** (any authenticated account):
    `[{id, channel_id, platform, channel_name, kind, target_id, target_name, source, status, track_count,
    created_at, decided_at}]`, busiest channel first. `source` is `name`, `alias`, `redirect` or (a hand link,
    since issue #58) `manual`. `400` for an unknown status or kind.
  - **POST `/proposals/refresh`** (`rules.manage`): runs the search, `{created, open, withdrawn, ambiguous}`.
    Decided rows are never touched; a second run in a row reports `created: 0, withdrawn: 0`.
  - **POST `/proposals/{id}/confirm`** (`rules.manage`): writes `channels.label_id`/`artist_id`,
    `{status: "confirmed", channel_id, kind, target_id, queued}`, or `status: "stale"` when the target was
    deleted. `queued` (additive, issue #58) is how many of the channel's files were queued for the tagger
    (reason `channel_link`); `0` on a repeat.
    Idempotent. `404` unknown id, `409` when the proposal is rejected/stale or the channel is linked to
    another target of that kind.
  - **POST `/proposals/{id}/reject`** (`rules.manage`): `{status: "rejected"}`, idempotent; `409` on a
    confirmed proposal.
  - **DELETE `/channels/{channel_id}/{kind}`** (`rules.manage`): clears the link and rejects the proposal
    behind it, `{status: "unlinked", queued}` (`queued` additive since issue #58; `0` when there was no
    link); `400` unknown kind, `404` unknown channel.
  - **PUT `/channels/{channel_id}/{kind}`** (`rules.manage`, issue #58): link by hand, body `{target_id}`.
    `{status: "linked", channel_id, kind, target_id, target_name, queued}`. Stored as a confirmed row with
    source `manual` (or turns the existing row for exactly this link into the confirmed one) and withdraws
    the channel's other open proposals of that kind. Idempotent. `400` unknown kind, `404` unknown channel
    or target, `409` when the channel is linked to another target of that kind, the artist is not approved,
    or the label is a placeholder or platform.
  - **GET `/channels?q=&limit=`** (any authenticated account): SoundCloud/YouTube channels whose name
    contains `q` (wildcards literal), `[{id, platform, name, track_count, label: {id, name}|null,
    artist: {id, name}|null, open_proposals}]`; an exact name first, then a prefix, then busiest. `limit`
    1-50, default 20.
  - **GET `/targets?kind=label|artist&q=&limit=`** (any authenticated account): `[{id, name}]` -- labels
    that are not placeholders or platforms, or approved (`white`) artists the library has an id for. Blank
    `q` returns `[]`; `400` for an unknown kind.
  - **GET `/by-label?name=`** (any authenticated account, issue #122): the channels linked to the label
    of that name, for the label page. `[{id, platform, name, track_count, artist: {id, name}|null, album,
    source_url}]`, busiest first. `album` is `<Platform> (<channel>)`, the album the tagger files the
    channel's downloads under (`null` for an unknown platform); `source_url` is the platform page of the
    followed account whose letters and digits equal the channel's, when exactly one does, else `null`.
    An unknown label, a label nothing is linked to, or a blank name return `[]` (never `404`).
  - **GET `/by-artist?name=`** (any authenticated account, issue #126): the same for the artist of that
    name, for the artist page. Each row has `label: {id, name}|null` in place of `artist`. Keyed on the
    name because the artist page's route carries the LMS artist id. `[]` for an unknown or blank name.
- **GET `/api/downloaders/coverage/{source}`**: each account row gained (additive) `channel`: `null` or
  `{id, name, label: {id, name}|null, artist: {id, name}|null, open_proposals}`, found through one archive
  path of the account. SoundCloud `last_download_at` is now looked up by `soundcloud_id` (bug report 089).
- **GET `/api/tagger/retag/pending`**: `{"total": <int>, "by_reason": [{"reason", "count"}], "failed": <int>,
  "busy": <bool>, "stopping": <bool>}`. `total` counts the queued files; `failed` (added, additive) counts
  the files parked after failing `TAGGER_PARK_AFTER` times in a row, which are not in `total` and wait
  until the file changes or a retag is requested (bug report 051).
- **GET|POST `/api/tagger/todo-label-repair`** (admin): one page of the `__TODO` label repair (bug
  report 087). Query `after` (cursor: the previous page's `next_after`), `limit` 1-2000 (default 300).
  Response `{mode, reason, roots, scanned, poisoned, by_area, by_field, by_label, poisoned_paths, undecidable_count,
  undecidable, queued, next_after, done}`. GET is a dry run and writes nothing; POST queues the page's
  poisoned files for the tagger with reason `todo_label_repair` and never retags inline. `422` for a
  bad `limit`; a database error is a `500`, never an empty page reported as `done`.
- **PUT `/api/curation/genres/{name}/parents`** (`rules.manage`): body `{"parents": [<genre>, ...]}`,
  replaces the genre's parents in `rules_subgenre_hierarchy`. `400` for a genre listed as its own parent
  or an unknown/unaccepted parent, `403` when curation has not accepted the genre itself, and `409` with
  detail `"<genre> is already an ancestor of <parent>"` when a parent sits below the genre (at any depth),
  since storing it would close a cycle. Nothing is written when any parent is refused (bug report 064).
- **GET `/api/curation/genres/{name}`**: the edit page's view -- `name`, `genre_id`, `state`, `editable`,
  `occurrences`, `hardness`, `parents`, `children`, and (added, additive) `descendants`: every genre below
  this one at any depth, the ones the page will not offer as a parent.
- **GET `/api/curation/genre-hierarchy/cycles`**: read-only integrity check, any authenticated account.
  `{"count": <int>, "cycles": [[<genre>, ...], ...]}`, one sorted member list per cycle (a genre that is
  its own parent is a one-member cycle). New cycles are refused by the `PUT` above; a stored one is
  fixed by removing a parent on the genre edit page in Management.
- **GET `/api/rules/artists`** (any authenticated account): `state` is one of `unknown` (the queue),
  `pending` (added, additive: the part of the queue the tagger does not trust -- undecided names that were
  not in the library when the queue was wired up), `white`, `black`, `all`. Every row carries (added,
  additive) `pending: <bool>`. **GET `/api/rules/artists/summary`** adds `pending`, the count of those names.
  See docs/designs/artist-curation/technical.md, "Wiring the queue". Added, additive: `decided_by=<name>`
  narrows a decided list to one decider, and `sort=decided` orders it newest decision first --
  `?state=white&decided_by=auto-external&sort=decided` is the review list of the scheduled evidence run.
- **POST `/api/rules/artists/status`** (added; `music.read`): body `{"names": [...]}`, at most 200 names
  (more is a `400`). Response `{"statuses": {<name>: "pending"|"rejected"|"trusted"|"unknown"}}`, keyed by
  the spelling asked; the match ignores case. `trusted` is approved or legacy-trusted, `pending` is in the
  library and undecided, `unknown` is neither in the library nor decided. The Artiesten page asks it per
  page for its pending and rejected tags; LMS `getArtistList` takes the optional `genre`, `label` and
  `form` filters for the same page. See docs/designs/artist-browse-filters/technical.md.
- **POST `/api/rules/artists/genres`** (added; `music.read`): the same body and limit as `/status`.
  Response `{"genres": {<name>: ["Hardcore", "Uptempo"]}}`, keyed by the spelling asked: per name at most
  three genres of the artist's tracks, the one with the most tracks first, `[]` for a name without any. The
  Artiesten page asks it only in its list view. See docs/designs/collection-list-view/technical.md.
- **GET `/api/rules/artists/auto-approve/runs`** (added; any authenticated account; `limit` 1-365, default
  30): the scheduled evidence run's ledger, `{"runs": [{"id", "started_at", "finished_at", "dry_run",
  "new_names", "backlog_names", "approved", "applied", "unresolved", "skipped", "incomplete", "requests",
  "failed_requests", "stopped_early"}], "approvals": [{"name", "rule", "run_id", "checked_at", "applied_at",
  "state", "decided_by"}]}`. `approvals` are the names those rounds judged `approve` (at most 500);
  `applied_at` is null in a dry run. See docs/designs/artist-curation/technical.md, "Scheduled evidence run".
- **POST `/api/rules/artists/decide`** (`rules.manage`): body `{"names": [...], "state": "white"|"black",
  "canonical_name": <string|null>}`. Response (fields `repointed` and `returned_to_queue` added, additive):
  `{"status": "ok", "decided": <int>, "canonical_name": ..., "repointed": [<name>], "returned_to_queue": [<name>]}`.
  Rejecting a name that other redirects point at settles them in the same transaction (bug report 080):
  with a `canonical_name` they are re-pointed to it (`repointed`); without one their decision is forgotten
  and they go back to the queue (`returned_to_queue`). A `canonical_name` that is rejected is a `400`.
- **DELETE `/api/rules/artists/{name}`** (`rules.manage`): forgets a decision; `404` when there is none
  (nothing is changed then). Both this and `decide` reload the tagger's trusted-artist snapshot, so an
  approval is recognised in titles and an undone name stops being so at once. Redirects that pointed at the
  name go back to the queue with it; response
  `{"status": "ok", "returned_to_queue": [<name>]}`.
- **GET `/api/rules/artists/redirects/issues`**: read-only integrity check, any authenticated account.
  `{"count": <int>, "dangling": [{"name", "target", "path", "reason"}], "cycles": [[<name>, ...]],
  "chains": [{"name", "path"}]}`. `dangling` is a redirect (from `rules_ignored_artists`, or an unmirrored
  `rules_artists` correction) whose final target is rejected, a plain drop row, or -- for a redirect made on
  the curation page -- has no decision any more. `cycles` are redirect loops. `chains` are redirects of
  more than one hop; the tagger follows those to the end since bug 080, so they are information and not
  counted in `count`. Fix a finding by deciding the name again on the Artiestcuratie page.
- **Admin**: `POST /api/soundcloud`, `DELETE /api/soundcloud/{name}`, `POST /api/youtube`,
  `DELETE /api/youtube/{name}`.
- **GET `/api/system/containers`**: the installation's Docker containers. Admin only.
- **GET `/api/system/logs/{name}?tail=`**: one container's log tail. Admin only; `name` must be a container
  the list above returns (exact name, not an id), otherwise 404.
- **POST `/api/scanner/relink-orphans?dry_run=`** (admin only, `require_admin`): an idempotent repair
  for track rows that a retag left without a file (bug reports 042 and 104). Two keys are tried in
  order. First the metadata key: exactly one track with a file has the same normalised title and
  duration, and the same primary artist or the same set of artists in another order. Then the
  file-name key: the orphan's title is exactly the file name (without extension) of the files of
  exactly one track. A match moves the orphan's ratings, listens and ml-analyzer rows to that track
  and deletes the orphan. A name that several tracks share is left unmatched. The repair runs in
  the background under the scanner lock. Response:
  `{"message": "...", "dry_run": bool, "last": <totals of the previous run or null>}`. It returns
  `409` while a scan, a relink or a purge is running, and `403` for a non-admin key. The totals
  are `orphans`, `relinked`, `relinked_metadata`, `relinked_file_name`, `ambiguous_file_name`,
  `unmatched`, `failed`, `ratings_moved`, `ratings_merged`, `listens_moved`, `listens_dropped`,
  `tracks_deleted`, `dry_run` and `finished_at` (epoch seconds). They are also written as an
  `INFO` event titled "Orphaned tracks relinked". With `dry_run=1` the endpoint counts what each
  key would relink, writes nothing and records no event.
- **GET `/api/scanner/relink-orphans`** (admin only): returns
  `{"running": bool, "keys": ["metadata", "file_name"], "dry_run_supported": true, "progress": <running totals or null>, "last": <totals or null>}`.
  This is the state of the relink above, kept in memory for the life of the process.
- **POST `/api/scanner/purge-orphans?dry_run=`** (admin only): deletes fileless track rows that
  nothing a user made points at (bug report 104). That means no listen, no rating on the
  `track_uid`, no work pin and no ml label that is reviewed or approved for training. Run it after
  the relink. It works in batches of 1000, each batch one transaction, under the scanner lock. A
  purged row takes its artist, genre, label and channel links and its unreviewed ml labels with
  it, and a work that named it as canonical or previous canonical has that cleared and recomputed.
  Response and status codes are as for the relink. The totals are `orphans`, `purged`, `kept`,
  `kept_listens`, `kept_ratings`, `kept_pinned`, `kept_reviewed_labels`, `skipped_changed`,
  `failed_batches`, `links_deleted`, `ml_labels_deleted`, `works_cleared`, `dry_run`,
  `finished_at`, and `kept_list` (up to 1000 kept rows, each with `id`, `title`, `listens`,
  `ratings`, `pinned` and `reviewed_labels`). The totals without `kept_list` are also written as
  an `INFO` event titled "Orphaned tracks purged".
- **GET `/api/scanner/purge-orphans`** (admin only): `{"running": bool, "progress": ..., "last": ...}`.

### 📥 Download sources (`/api/sources`)
Beheer > Bronnen ([docs/designs/sources/](designs/sources/technical.md)). Reads need an API key,
writes the admin role. `{source}` is `youtube`, `soundcloud` or `telegram`; another value is `404`.
An account name goes in the body or the query, never in the path (`channel/UC...` has a slash).
- **GET `/api/sources`**: `{sources: [{key, label, url_template, add_example, coverage, modes, links,
  rate_state, totals, error, open_proposals}]}`, one card per source. A source whose accounts
  cannot be read has `totals: null` and `error` set.
- **GET `/api/sources/{source}`**: `{source, rate_state, totals, accounts}`. A row has `name, active,
  modes, min_duration, soundcloud_id, url, forms, listed, held, excluded, remaining, coverage,
  counted, last_checked_at, last_download_at, last_deep_sweep_at, channel, check`. A YouTube channel
  is one row; `forms` has one entry per form (`mode` `audio`/`video`), and the numbers are sums over
  them. `check` is the latest "Nu checken" request or `null`. `503` when the accounts cannot be read.
- **POST `/api/sources/{source}/accounts`** `{input, modes?}`: `input` is free text, one URL, handle
  or name per line, space or comma. Returns `{added, known, invalid}`. `400` for more than 200
  names, an empty `modes` or a mode the source does not have.
- **PATCH `/api/sources/{source}/accounts`** `{name, active?, modes?, min_duration?}`: pause or resume,
  set the YouTube forms, or their minimum duration in seconds (`{mode: 0..86400}`, YouTube only).
  Returns the account. `400` for an empty or unknown mode; `404` for an account not followed.
- **DELETE `/api/sources/{source}/accounts?name=`**: stop following, in every form. The schedule,
  archive and coverage rows stay. `404` for an account not followed.
- **POST `/api/sources/{source}/check`** `{name}`: queue a check of one account now. Returns the
  request `{id, source, account, state, requested_by, requested_at, started_at, finished_at,
  detail}`; a second call while one is open returns the open one. `409` with `{reason: "parked",
  cooldown_remaining, cooldown_until}` while the source is parked, `404` for an account not followed.

### 🎚 Song versions (`/api/songs`)
Which of a song's versions plays, and the Versions page in Management that corrects it
([docs/designs/song-versions/](designs/song-versions/technical.md)). Reads need an API key, writes
need `rules.manage`.
- **GET `/api/songs/curation?q=&sort=versions|changed|title&changed_only=&page=&page_size=`**: every
  song (work) with more than one version, paged (`page_size` at most 100, `422` above). `q` matches
  the title or the artist. `changed` sorts songs whose automatic choice the last rescore changed
  first, newest change first. Response `{"items": [{work_id, title, artist, version_count,
  canonical_track_id, canonical_title, pinned_track_id, previous_canonical_track_id,
  canonical_changed_at}], "total", "page", "page_size"}`. An unknown `sort` is a `422`.
- **GET `/api/songs/ranking`**: `{"signature": "v2-lossless", "prefer_lossless": true,
  "pending_works": <works still scored under another ranking>, "changed_works": <works flagged by a
  rescore>}`.
- **GET `/api/songs/{work_id}`**: one song and its versions, one entry per file, best score first:
  `track_id, title, version_kind, version_score, file_path, format, bitrate_kbps` (derived from size and
  length), `duration_secs, source` (`label|soundcloud|youtube|other`), `is_official, rating` (highest any
  user gave), `plays, is_canonical`; plus the song's `artist, canonical_track_id, pinned_track_id,
  previous_canonical_track_id, canonical_changed_at`. `404` for an unknown song.
- **POST `/api/songs/{work_id}/pin`** `{"track_id": int | null}`: pin a version as best, or `null` to
  reset to automatic. Clears the rescore flag. `404` unknown song or track, `400` a track of another
  song, `403` without `rules.manage` (since 2026-09-26; it accepted any API key before, and had no
  consumer outside tests).
- **POST `/api/songs/{work_id}/dismiss-change`**: accept what the rescore chose; clears the flag, keeps
  the canonical. `404` unknown song.

### 🎨 Artist images
- Reads (`/api/artists/search`, `/search-all`, `/images/stats`, `/fetch-progress`, `/manage/search`,
  `/{id}/images`) need any authenticated account; `GET /api/artists/{name}/image` is public.
- **`rules.manage`**: `POST /api/artists/{id}/image/url`, `/image/upload`, `/image/select/{image_id}`,
  `/image/clear`, `POST /api/artists/fetch-missing` (alias `/fetch-images`), `POST /api/artists/{id}/fetch-image`.
- `/image/url` accepts only http(s) URLs whose host resolves to public addresses (400 otherwise; each
  redirect hop is re-checked, at most three) and downloads at most 10 MB (413) within 10 seconds. The
  host is resolved once and the download connects to that checked address (bug report 114). `/image/upload` takes base64 of at most
  10 MB (413).

### ⚙️ Configuration (`config.manage`)
- **POST `/api/downloaders/settings`** and **POST `/api/downloaders/rate-state/{source}/reset`** need
  `config.manage` too. The downloader `GET` routes stay open to any account.
- **GET `/api/config/fields`**: The schema: per field `key`, `type`, `group`, `description`, `nullable`, `default`, `secret`, `read_only` and the current `value`. A secret that is set reads as the sentinel (eight `•`), an unset one as its empty value.
- **GET `/api/config/`**: `{"config": {<key>: <value>}, "groups": [...]}`, secrets masked the same way.
- **POST `/api/config/`**: Body `{"updates": {<key>: <value>}}`. The whole payload is validated before anything changes: an unknown key, an unparsable value or a changed `read_only` field (the `db_*` database settings, which come from the environment) is a 400. A secret posted as the sentinel is left untouched. Response: `{"status": "success", "config": {<key>: <public value>}}` for every posted key -- **masked like the GET**. Until 0.72 this echoed each secret back in the clear. Only keys that differ from their environment value or default are persisted; see "Runtime Configuration" in `AGENTS.md` for the precedence.

### 🖼 Artist images
- **POST `/api/artists/{artist_id}/image/clear`**: Unsets the primary image (files and image rows are kept) and sets `image_status = 'cleared'`. The start-up bulk run and `/fetch-missing` skip a `cleared` artist; before this status existed the clear set `none` and the next restart fetched the portrait again. It also removes the published copies behind the fixed URL (`/media/artist-images/{id}/primary.jpg` and `thumb_<size>.jpg`), and the next server sync (start-up, then hourly) unsets the server's `preferred_artwork_id` when it still points at one of this artist's stored files -- artwork the server found itself is left alone (bug report 080).
- **POST `/api/artists/{artist_id}/image/select/{image_id}`**: Makes a stored image the primary one and republishes `primary.jpg`/`thumb_<size>.jpg` from it.
- **POST `/api/artists/{artist_id}/fetch-image`**: Looks up a new portrait in the background. Skips a `cleared` artist unless `?force=true`; the manager's "search automatically" button sends `force=true`.
- **POST `/api/artists/fetch-missing`** (alias `/fetch-images`): Background run over every artist without an image, excluding `cleared` ones and `failed` ones inside the retry window (`ARTIST_IMAGE_RETRY_AFTER_DAYS`, default 30).
- `image_status` values: `active`, `failed`, `cleared`, or empty (never decided).

### ❤️ Health
- **GET `/health`**: Reports actual service health instead of a hard-coded `ok`. Public through nginx at `https://<domain>/health` (issue #218). Without a valid `X-API-Key` (the system key or a user's own) the response is `{"status": "ok"|"degraded", "source_url": <string>}` only, with the same status code; a wrong key also gets this short body, not a 401. With a valid key the response is: `{"status": "ok"|"degraded", "service": "music-manager", "version": <string>, "source_url": <string>, "database": "ok"|"unreachable", "schema": "ok"|"failed"|"unknown", "threads": {"tagger": <bool>, "scanner": <bool>, "radio": <bool>, "news": <bool>, "events-retention": <bool>, "scrobble-rematch": <bool>, "song-versions": <bool>, "feeds-refresh": <bool>, "lms-db-sync": <bool>, "lms-listen-backfill": <bool>, "artist-auto-approve": <bool>, "events": <bool>}, "heartbeats": {"<loop>": {"alive": <bool>, "stale": <bool>, "last_tick_age_seconds": <float|null>, "stale_after_seconds": <float|null>, "ticks": <int>, "failures": <int>}}, "lms_listen_outbox": [{"server": <string>, "count": <int|null>, "oldest": <ISO-8601 UTC|null>}] | null, "lms_rating_outbox": [{"server": <string>, "count": <int|null>, "oldest": <ISO-8601 UTC|null>}] | null}`. `source_url` is the `public_source_url` setting (AGPL-3.0 section 13: where users get the source), shown as the Source code link on the About screen; it is `""` when unset or not an http(s) address, and was added without changing any other field (docs/designs/agpl-source-link/). `database` is the result of `SELECT 1` on a dedicated short-lived connection, bounded at about 2 s, so the endpoint always answers. `threads` covers the long-running background loops plus the event worker; a loop is `true` only when its thread is alive and its last completed tick is younger than its staleness window (three intervals with a one-hour floor; tagger 24 h, scanner 12 h, news 3 h), counted from startup. One-shot startup tasks are deliberately excluded, since registering them would pin the endpoint to `degraded` within a minute of every restart. `schema` is how the start-up create pass (`db_init.ensure_tables_exist`) ended: `failed` means tables may be missing, `unknown` that it has not run. `status` is `degraded` — and the HTTP status code is 503 — when the database is unreachable, the create pass failed, or any of those threads has died or gone stale. `lms_listen_outbox` is informational and never affects `status`: per LMS database, how many listens its outbox (`muma_listen_outbox`, LMS db version 125+) still holds for music-manager and when the oldest was queued. `count` is `null` for an LMS without the table; an unreadable file adds an `error` string; the whole field is `null` when the LMS databases cannot be listed (docs/designs/lms-listen-outbox/). `lms_rating_outbox` has the same shape and rules for rating changes (`muma_rating_outbox`, LMS db version 128+; `count` is `null` for an older LMS) and never affects `status` either (docs/designs/lms-rating-outbox/). `bpm_analysis` is informational too: the bpm-analyzer container's status file (`{heartbeat_at, state: "running"|"idle"|"paused"|"disabled", analyzed, failed, remaining, rate_per_hour, eta_hours, workers, method, started_at, age_seconds, stale}`), also shown as a `bpm-analyzer` entry in `heartbeats`, or `null` when the worker has never written one (docs/designs/bpm-browse/).
- **Any endpoint — 503 `{"detail": "No free database connection: the pool is exhausted"}`** with `Retry-After: 5`, when every pooled database connection stayed busy for `DB_POOL_WAIT_SECONDS` (default 5). Before, such a request waited forever.
- **Any endpoint — 503 `{"detail": "Database unavailable"}`** with `Retry-After: 5`, when the connection pool could not be created at all (MariaDB unreachable at startup). The curation, festival, genre and artist rules, radio, news and songs routers used to answer this with a 500.

### 📚 Library track lists
- **GET `/api/library/tracks`**: newest-first track list, `?q=` searches title, artist and label.
  `page` starts at 1 and `limit` (default 50) is capped at 500; `page=0`, a negative page or a larger
  `limit` is a 422 (it used to be a 500 from a negative `OFFSET`). Rows no longer carry `sc_url` /
  `yt_url`: those were two correlated `LIKE '%<basename>%'` scans of the download archives per row, and
  no client read them. `GET /api/library/tracks/by-path` and `POST /api/library/tracks/{id}/redownload`
  still resolve a track's source URL.
- **GET `/api/library/tracks/by-path?path=`**: what MuMa knows about one file for the player's details
  sheet (channels, source URL, ingestion tags, ML genre). Its BPM is the effective BPM resolved live by
  `bpm/effective.py` (issue #141): `bpm`, `bpm_source` (`measured`/`tag`/`analyzer`), `bpm_confidence`
  (`high`/`medium`/`low`), `bpm_approximate` and `bpm_folded`, all null when the track has no tempo.
  `bpm_external_source` is `getsongbpm` when the tempo is a measurement whose octave was chosen with
  GetSongBPM's listed tempo (issue #152), so the sheet can show the attribution link; else null.
  `404` for a file MuMa never scanned.
- **POST `/api/library/tracks/{id}/redownload`**: fetches the track again from the archive's source URL
  and replaces the file in place, atomically (a failed download leaves the old file). The source is
  found by the exact stored path (SoundCloud archive `filename`, YouTube archive `path`) over every
  spelling of the library path; only when none matches, by the exact file name in the same folder (or
  in a row that recorded no folder). Response unchanged: `{"status": "ok", "message": ...}`. `404` no
  file for the track, `400` no archive knows it, `409` the file name matches more than one archived
  download and the path does not say which (it used to take the first `LIKE '%<name>%'` hit).
- **GET `/api/library/advanced`**: the filtered library browser list. Same paging bounds: `page` from 1,
  `limit` (default 100) at most 500, otherwise 422.
  Filters (shared with every `/api/analytics/*` endpoint, `routers/analytics_filters.py`): `form`
  (repeatable, OR; one of `track`, `set`, `liveset`, `podcast`, otherwise 422; a track not yet
  classified matches none) and `year_min`/`year_max`, which compare the year a track files under --
  a live set's `performance_date` first, then `library_tracks.release_date`, then the analyzer's
  `release_year` (docs/designs/track-form/).
  BPM (issue #141): each track's `bpm` is its *effective BPM* -- the one the BPM browse shows, read
  from `library_track_effective_bpm`, which the bpm-analyzer keeps in sync -- with `bpm_approximate`
  (1 when it is not a measurement, clients print "≈152"; null without a BPM) and `bpm_source`
  (`manual`, `measured`, `tag` or `analyzer`; bug report 140). `bpm_min`/`bpm_max`
  and a bare number in `q` (50-300, ±2) filter on it, and `sort=bpm` sorts on it with tracks
  without a BPM last in both directions, ties broken by id. The `/api/analytics/*` BPM filters,
  `summary.coverage.bpm` and `bpm-histogram` read the same value, and so does `GET
  /api/library/tracks` (`bpm`, `bpm_approximate`).

### 🥁 Browse by BPM (`/api/library/bpm`)
Design: [docs/designs/bpm-browse/](designs/bpm-browse/technical.md). Any valid API key. Both endpoints
read an in-memory index of every track's *effective BPM* (a tempo set by hand, else a measurement from
`library_track_bpm` whose octave the analyzer chose on learned priors -- see
[docs/designs/bpm-octave/](designs/bpm-octave/technical.md) --, else the file's BPM tag, else the old
analyzer's tempo, the latter two folded by a factor of two into the band of the track's genres),
rebuilt at most every ten minutes. Sets and podcasts are not listed.
- **GET `/api/library/bpm/tracks`**: the tracks at `bpm` ± `tol` or from `bpm_from` to `bpm_to`
  (inclusive; either bound may be left out). `tol` defaults to the `bpm_browse_tolerance` setting
  (2), at most 10. Optional `min_confidence` (`low` default, `medium`, `high`; anything else 422) and
  `genre` (one genre name, case-insensitive). Paged with `limit` (default 100, at most 500) and
  `offset`. A picked tempo sorts nearest first, then the more trusted; a range sorts by tempo.
  Response: `{bpm_from, bpm_to, center, tolerance, min_confidence, genre, total, offset, next_offset,
  tracks: [{id, title, artist, duration_secs, work_id, genres, library_path, bpm, bpm_source
  ("manual"|"measured"|"tag"|"analyzer"), bpm_confidence ("high"|"medium"|"low"), bpm_folded,
  bpm_approximate}]}`. `library_path` is what a client hands LMS's `getSongsByPath`. `400` when
  neither `bpm` nor a range bound is given, or `bpm_from` > `bpm_to`; `422` for a value outside
  40-500.
- **GET `/api/library/bpm/histogram`**: `{bins: [{bpm, count, high, medium, low}], genres: [{name,
  count}], default_tolerance, summary: {tracks, by_source, by_confidence}}` -- track counts per whole
  BPM from `bpm_from` (default 60) to `bpm_to` (default 300), with the same `min_confidence` and
  `genre` filters, and the 40 genres with the most tracks for the page's genre picker.
- **PUT `/api/library/bpm/tracks/{track_id}/manual`** (permission `bpm.override`): set the track's
  tempo by hand, body `{"bpm": 40..500}` or `{"factor": 0.5}` / `{"factor": 2}` (halve or double the
  tempo it shows now). Stored in `library_track_bpm_manual`, the effective BPM's first source, never
  overwritten by the analyzer, written into the file's tag by the next writeback round; audited as
  `bpm.manual_set`. Response: `{track_id, bpm, bpm_source, bpm_confidence, bpm_folded,
  bpm_approximate, measured_bpm, raw_bpm}` after the change. `400` when neither or both are given or
  the result lies outside 40-500; `404` unknown track; `409` a factor on a track without a BPM; `422`
  another factor; `403` without the permission.
- **DELETE `/api/library/bpm/tracks/{track_id}/manual`** (permission `bpm.override`): back to the
  measured (or tagged) tempo; audited as `bpm.manual_cleared` when there was a manual tempo. Same
  response; `404` unknown track.

### 📡 Personalized feeds (`/api/feeds`)
Release Radar and the daily mixes; the full contract is `docs/designs/feeds/technical.md`, the length
and continuation `docs/designs/feed-length/technical.md`. A user key always reads its own feeds; the
system key must pass `?username=`.
- **GET `/api/feeds`**: `{feeds, limit}`. `feeds` holds Release Radar and the classic `daily-mix`
  first, then the listener's own mixes in their order (docs/designs/custom-daily-mixes/), each
  `{slug, size, window_days, title, subtitle, kind, name, position, editable, params, defaults}`;
  the two fixed feeds have `editable: false` and null mix fields. `limit` is the most mixes a
  listener may have (10). A listener's first request seeds the six starting mixes (`daily-mix-soft`,
  `-mid`, `-hard`, `-artist`, `-label`, `old-hits`); a mix they delete is `404` afterwards. `size` is
  the configured length (`feeds_size`, Management > Configuration -> Feeds, 10-200, default 100).
  `window_days` is `null` for the daily mixes that split recent/older (all but the artist mix,
  docs/designs/daily-mix-older-tracks/); their balance is `feeds_daily_recent_percent` (50),
  `feeds_daily_recent_window_days` (365) and `feeds_daily_older_min_rating` (3), and the feed body
  reports it as `pool_counts: {"recent", "older"}` (`null` for Release Radar and the artist mix).
- **GET `/api/feeds/{slug}`**: one page of the day's feed, answered from the stored snapshot
  (`X-MuMa-Feed-Source: snapshot|stale|live|extended`). `offset` (>= 0, default 0) and `limit`
  (1-100): without `offset`, `limit` takes the head and no `limit` returns the whole stored list;
  with `offset`, `limit` defaults to the configured length. A window past the stored list continues
  the feed -- the same ranker built with more places, songs already stored (by `work_id`, else track
  id) left out -- and stores the continuation, so a page asked twice on one day is the same page;
  at most 500 tracks per feed per day. The body carries `offset` and `next_offset` (where the next
  page starts, `null` when the feed has nothing more); each track carries `work_id`. `404` unknown
  slug, `422` a bad `offset`/`limit`, `400` the system key without `username`.
- **`old-hits`** ("Oude hitjes", `docs/designs/old-hits-feed/technical.md`): listed and paged like
  every feed, but built by its own builder, not the ranker: old songs (released more than
  `old_hits_min_age_years` ago) the listener rated 4-5, played often but not lately, or that are
  known hits (Deezer/Last.fm top tracks, many library versions) by artists they like; never rated
  1-2, never played in the last `old_hits_rest_days`. Each track's `reason` is `favourite:<stars>`,
  `worn:<plays>`, `hit:<source>:<position>` or `hit:versions:<n>`, its `bucket`
  `old-hits:<tier>`; the `hardness_*` fields are null.
- **POST `/api/feeds/mixes`** `{kind, name, params}`: add a mix (`kind` one of `band`, `artist`,
  `label`, `old-hits`); `201` with its listing entry, slug `mix-<id>` (`old-hits` keeps that slug).
  `409 mix_limit_reached` at 10 mixes, `409 mix_kind_exists` for a second Oude hitjes, `422` a
  name or a param outside its range. A param left out follows the server setting ("Standaard").
- **PUT `/api/feeds/mixes/{slug}`** `{name, params}`: change one mix; its kind stays. `404
  unknown_feed`, `422` as above. **DELETE `/api/feeds/mixes/{slug}`**: `204`; the mix and its
  stored snapshot go. **PUT `/api/feeds/mixes/order`** `{slugs}`: every mix slug in the new order;
  `422 order_mismatch` when the list is not exactly the listener's mixes; answers the listing.
- **GET `/api/feeds/profile`**, **PUT `/api/feeds/profile/exclusions`**: the taste profile a feed is
  built from, and the artists/labels/genres excluded from it.

### 🎧 Listening statistics (`/api/listening`)
What was played, when and how often; the design is `docs/designs/listening-stats/`. Every endpoint
is GET, authenticates with `X-API-Key` and shares one set of scope parameters:
- `from`, `to` (ISO dates in the caller's zone, `to` inclusive), `tz` (IANA zone, default `UTC`,
  400 when unknown), `username` (a user key may only name itself, 403 otherwise; the system key
  naming nobody reads every user).
- `genre` (repeatable, OR): the listen's track carries one of these genres by `rules_genres.name`,
  never a blacklisted one. An unknown name matches nothing -- an empty answer, not an error.
- `year` (repeatable, OR; a year `1000`-`2999` or `unknown`), `year_from`, `year_to` (inclusive,
  either end optional): the track's release year -- `library_tracks.release_date`, the analyzer's
  date when that is NULL, as in the feeds -- is one of `year`, or inside the range, or missing when
  `year=unknown`. The listed years and the range are alternatives. A malformed `year` or a range
  whose `year_to` precedes `year_from` is 400; a `year_from`/`year_to` outside the bounds is 422.
- Across `genre` and the year parameters the conditions must all hold, and with the period.

A genre or year filter can only test a track, so it excludes every unmatched listen. Under a filter
`unmatched` is 0 everywhere and `excluded_unmatched` counts what the filter dropped; without one,
`excluded_unmatched` is 0.

- **GET `/summary`**: `listens`, `matched`, `unmatched`, `unmatched_share`, `filtered`,
  `excluded_unmatched`, `tracks`, `artists`, the duration breakdown (`measured_*`, `imputed_*`,
  `estimated_secs`, `unknown_duration_listens`, `measured_share`), `first_listen`, `last_listen`.
- **GET `/timeline?bucket=day|week|month`**: `{bucket, timezone, buckets: [{bucket, matched,
  unmatched, listens}]}`.
- **GET `/clock`**: `{timezone, hours[24], weekdays[7]}` (Monday first).
- **GET `/sources`**: `{sources: [{source, matched, unmatched, listens}]}`.
- **GET `/top-tracks`**, **`/top-artists`**, **`/top-labels`** (`limit` 1-100, default 20): matched
  listens only, each with `unmatched` and `excluded_unmatched`.
- **GET `/top-genres`** (`limit` 1-500, default 20): `{unmatched, excluded_unmatched, matched,
  untagged, genres: [{genre_id, genre, listens, tracks}]}`. A listen counts once in *each* genre of
  its track, so the rows overlap and their sum exceeds `matched`; `untagged` is how many matched
  listens have no (non-blacklisted) genre at all.
- **GET `/years`**: `{unmatched, excluded_unmatched, matched, unknown: {listens, tracks}, years:
  [{year, listens, tracks}]}`, only the years that occur, oldest first. `years` plus `unknown` adds
  up to `matched`.

### 🎁 MuMa Wrapped (`/api/wrapped`)
The year-in-review page; the design is `docs/designs/wrapped-page/`. Every GET authenticates with
`X-API-Key` and answers with `Cache-Control: private, max-age=300`. A period is `year`, or `from`
and `to` (ISO dates, inclusive, at most three years apart); both or neither is 400.

- **GET `/periods?tz=`**: `{years: [{year, listens, own_listens}], server_tz, today}`. The UTC
  calendar years with any listen on the server, newest first, with the caller's own count.
- **GET `/user`** (`year` | `from`+`to`, `tz`, `username`): the caller's own tab in zone `tz`. A
  user key that names another account is 403; the system key must name one (400 without).
- **GET `/library`** (`year` | `from`+`to`): every account's listens, the collection and the
  system, in the server zone (config `wrapped_server_tz`). No card holds a username.
- Both tabs answer `{scope, format, tz, period: {key, from, to, year, running, data_until},
  generated_at, coverage, cards: [{id, status, reason?, basis?, data?}]}`. `status` is `ok`,
  `empty`, `below_minimum` or `blocked`; only `ok` cards have `data`. Every track a card names
  has `track_id`, `file_path` (muma's mount) and `library_path` (the path LMS's
  `getSongsByPath` takes). A tab is computed once and
  stored: a running period for 24 hours, a closed one until a refresh. A first computation over
  20 seconds is 503 with `Retry-After: 20`, and the result is stored when it finishes.
- **POST `/refresh`** (permission `wrapped.refresh`, admin only), JSON body `{scope: 'user' |
  'library', year | from+to, username?}`: deletes the stored tabs of that period (one account's,
  or all) and computes them again in the background. `202 {queued: n}`.

### 🔁 LMS listen reconcile (admin)
Repairs listen times bug report 039 moved, from LMS's own `listen` table. Rules and the file-path
join are in the 2026-09-24 section of `docs/designs/ratings-scrobbling/technical.md`.
- **GET `/api/scrobble/reconcile/lms`**: dry run, writes nothing. `username` (optional) limits it to
  one user. Response `{username, servers, zones: {process_offset_seconds, database_offset_seconds,
  database_zone, consistent}, totals: {exact, shifted, muma_only, lms_only, lms_only_insertable,
  lms_unmapped}, users: {<username>: <same counts>}, sample: {shifted, muma_only, lms_only,
  lms_unmapped}}` (at most 20 rows per class). 403 for a non-admin, 503 when no `lms.db` is visible.
  `users` is keyed by muma's `users.username`: LMS and muma spellings that differ only in case
  count as one user. `servers` lists only databases with the core LMS schema; a stale `lms.db`
  without a `user`, `track` or `listen` table is left out, as it is for every LMS sync.
  `lms_only_insertable` counts LMS listens with no muma or unmatched listen of that user within
  600 s (the same play recorded by the app a minute after LMS saw it start).
- **POST `/api/scrobble/reconcile/lms`**: body `{"username"?, "apply_shifted": bool,
  "insert_lms_only": bool}`; at least one must be true (400 otherwise). Starts the apply in the
  background (409 while one runs); one transaction per user, UNIQUE collisions skipped and counted,
  refused when `zones.consistent` is false. Response `{message, last}`. Since bug report 075 the
  `lms-listen-backfill` loop inserts recent lost listens (last 48 h) by itself; this call with
  `insert_lms_only` is the one-off path for the older backlog, and the only way to apply `shifted`.
- **GET `/api/scrobble/reconcile/lms/status`**: `{running, last, error}`; `last` holds
  `{found, written: {shifted_fixed, lms_only_inserted, collisions, changed_since_read}, users, zones, ...}`.

### 📥 ListenBrainz import
- **POST `/api/scrobble/import/listenbrainz`**: body `{"username", "lb_username"?, "token"?}`. Imports
  into `username`'s history, so an ordinary account may only name itself (403 otherwise); an admin or
  the system key may name anyone.
- **GET `/api/scrobble/import/latest`**: the last ten import rows -- every account's for an admin or
  the system key, only the caller's own (`username` = its account) for any other account
  (**changed in issue #38**: every account used to see everyone's rows, ListenBrainz names and error
  texts included; same response shape). `status` is one of `pending`,
  `running`, `completed`, `truncated` or `failed`. A run fetches at most 100 pages of 100 listens; one
  that stops at that cap ends as `truncated` (it used to report `completed`). `oldest_listened_ts` is
  the Unix timestamp of the oldest listen a run reached; the next import for the same
  `username`/`lb_username` after a `truncated` or `failed` run continues strictly below it.

### 📻 Live stations (`/api/radio/stations`)
Broadcasters a device plays directly. The server never opens a `stream_url`. See
[designs/live-radio-stations/technical.md](designs/live-radio-stations/technical.md).
- **GET `/api/radio/stations`**: any authenticated account. Response: `{"stations": [{"slug", "name",
  "stream_url", "sort_order", "enabled"}]}`, by `sort_order`, then `name`. `?include_disabled=true`
  also lists the disabled stations and needs `radio.manage` (403 without it).
- **POST `/api/radio/stations`** (`radio.manage`): `slug`, `name`, `stream_url`, optional `sort_order`
  and `enabled`. Answers 201 with the station, 409 for a slug that exists, 400 for an invalid value.
- **PUT `/api/radio/stations/{slug}`** (`radio.manage`): any of `name`, `stream_url`, `sort_order`,
  `enabled`. Answers the station, 404 for an unknown slug, 400 for an invalid value or no field.
- **DELETE `/api/radio/stations/{slug}`** (`radio.manage`): answers `{"deleted": slug}`, 404 for an
  unknown slug.
- `stream_url` must be `https://` with a host: Android refuses cleartext and a browser blocks it as
  mixed content.

### 🟢 Spotify playlist export (`/api/spotify`)
Copies a list into the signed-in user's own Spotify account. Every route except the callback needs
the user's own API key; the system key gets 403. See
[designs/spotify-playlist-export/technical.md](designs/spotify-playlist-export/technical.md).
- **GET `/account`**: `{configured, connected, display_name, spotify_user_id}`.
- **POST `/connect`** `{return_to}` (a path on this site): `{authorize_url}`. 400 for another
  address, 503 when `spotify_client_id` or `spotify_redirect_uri` is empty.
- **GET `/callback`**: Spotify's redirect. 302 to `return_to` with `spotify=connected`,
  `cancelled`, `not_allowed`, `expired` or `failed`.
- **DELETE `/account`**: 204. Spotify keeps its playlists.
- **GET `/exports/last?source=&ref=`**: the earlier export of this list
  (`spotify_playlist_url`, `public`, `total`, `added`, `exported_at`, `source_name`), 404 if none.
  For a `list`, `ref` is the definition as JSON or its SHA-256.
- **POST `/exports`** `{source: "lms"|"dynamic", ref}` or `{source: "list", definition, name,
  lms_track_ids}`: 202 `{job_id}`. A running job of the user gives its own id. 403, 404, 400 (no ids
  or over 10,000), 409 `spotify_not_connected`.
- **GET `/jobs/current`**, **GET `/jobs/{job_id}`**: `phase` (`matching`, `waiting`, `ready`,
  `writing`, `done`, `failed`), `progress`, `total`, `message`, and the `report` from `ready` on.
- **PUT `/matches/{track_uid}`** `{action: "accept"|"pick"|"link"|"reject", spotify_track_id?,
  url?}`: the updated report row. Kept for every later export.
- **POST `/jobs/{job_id}/write`** `{name, public}`: 202. 409 when the report is not ready, 400 on a
  name of 0 or over 100 characters.

### 🎉 Jam sessions (`/api/jams`)
Guests without an account add songs to the queue that plays on the owner's device. The full
contract (the State and Song shapes, the command kinds, the host report) is in
[designs/jam/technical.md](designs/jam/technical.md). A refusal is `{"detail": "<code>"}` with the
status below. Polling sends `since=<revision>` and gets 204 when nothing changed.

Owner, with the user's own API key; the system key gets 403, another user's jam 403:
- **POST `/api/jams`** `{device_id, device_name?, queue: [Song item], current_index, guest_playback?}`:
  201 State with `pin`, `qr_url` (shown once) and `occurrences` (one per queue item from the
  current one, at most 100). 409 `{"detail": "already_active", "jam_id"}`, 422 when
  `current_index` is outside the queue.
- **GET `/active?device_id=`**: the State of the active jam with `is_host_device`, or 204.
- **GET `/{jam_id}/state?since=`**: the State with `guests` and `pin`, or 204.
- **PATCH `/{jam_id}`** `{guest_playback}`: the State. 410 `ended`.
- **POST `/{jam_id}/invite`**: `{pin, qr_url}`; the old PIN and QR link stop working.
- **DELETE `/{jam_id}/guests/{guest_id}`**: 204; the guest's secret stops working.
- **POST `/{jam_id}/end`**: 204, also when the jam already ended.
- **POST `/{jam_id}/commands`** `{idempotency_key, kind, target_occurrence?, track_uid?}`: 202
  `{seq}`, as for a guest, but never `playback_off` and any song may be removed.

Host device, with the owner's key:
- **GET `/{jam_id}/host/commands?device_id=&after=`**: `{commands: [{seq, kind,
  target_occurrence, song?}], status}`, at most 100. 409 `not_host_device`, 410 `ended`.
- **POST `/{jam_id}/host/report`** `{device_id, applied: [{seq, result}], queue_offset, queue,
  status, position_ms}`: `{revision, occurrences}`. The revision goes up only when the queue, the
  current song or the status changed.

Guests:
- **POST `/join`** `{pin}` or `{token}`, and `{nickname}` (1 to 32 characters after trimming):
  `{jam_id, guest_id, secret}`. 404 `not_found` for every wrong, old or ended PIN or token,
  409 `jam_full`, 422, 429 after 5 wrong tries a minute from one address (200 an hour for the
  server).
- The other guest routes need `X-Jam-Guest: <guest_id>.<secret>`; 401 when it is wrong or the
  guest was removed, 410 `ended` once the jam ended.
- **GET `/{jam_id}/guest/state?since=`**: the State with `me: {guest_id, nickname, queued,
  limit}`, or 204.
- **GET `/{jam_id}/guest/search?q=`** (2 or more characters): `{results: [{track_uid, title,
  artist, duration, cover_url, in_queue}]}`, songs only, at most 25. 429 after 30 a minute.
- **POST `/{jam_id}/guest/commands`** `{idempotency_key, kind: play|pause|next|previous|add|remove,
  target_occurrence?, track_uid?}`: 202 `{seq}`; a repeated key gives the first `seq`. 403
  `playback_off` or `not_yours`, 409 `guest_limit`, `duplicate`, `not_playable` or
  `not_removable`, 429 after 10 adds a minute.
- **POST `/{jam_id}/guest/leave`**: 204, also after the jam ended.
- **GET `/{jam_id}/guest/cover/{occurrence}`**, **GET `/{jam_id}/guest/cover/t/{track_uid}`**:
  the cover image. They also take the credential as `?g=`, for an `<img>`.

### 📻 News bulletins
See [news-mode.md](news-mode.md).
- **GET `/api/news/sources`**, **GET `/api/news/bulletins?source=&limit=`** (limit 1–100),
  **GET `/api/news/bulletins/latest?source=`** (404 when nothing is recorded yet): any authenticated
  account.
- **GET `/api/news/bulletins/{id}/stream`**: the audio, with `Range` support. A range that selects no
  byte of the file — start past the end, `start > end` such as `bytes=10-5`, or `bytes=-0` — is a 416
  with `Content-Range: bytes */<size>`; it used to produce a negative `Content-Length`.
- **POST `/api/news/sources`**, **PUT `/api/news/sources/{slug}`** (`news.manage`): out-of-range
  settings are a 422 — `minute_of_hour` 0–59, `duration_seconds` 60–3600, `lead_seconds` 0–300,
  `retention_count` 1–1000, `name` 1–128 and `stream_url` 1–512 characters.
- **DELETE `/api/news/sources/{slug}`** (`news.manage`): removes the source, its bulletin rows and their
  audio files; a file that cannot be deleted is logged, not an error.
- **POST `/api/news/sources/{slug}/record-now`** (`news.manage`): starts a capture in the background and
  answers at once; 409 while that source is already recording.
