# Spotify Playlist Export — Technical Design

Implements [functional.md](functional.md). Everything runs in music-manager. LMS, MuMa Mobile's
native code and the files do not change.

## Prerequisites (outside the repository)

- The Spotify app behind `spotify_client_id` (today used for artist images) stays in Development
  Mode. Since February 2026 such an app needs an owner with Spotify Premium and has at most five
  users. Each user's Spotify account goes on the app's user list in the Spotify developer dashboard
  ("User Management"). An account that is not on the list gets a refusal from Spotify, not from MuMa.
- The dashboard registers the redirect URI `https://<domain>/muma/api/spotify/callback`. Spotify
  accepts `https`, or `http` only on a loopback IP literal (`http://127.0.0.1:<port>`), never
  `localhost`. The local stack therefore uses `http://127.0.0.1:8000/api/spotify/callback`.
- `/muma/api/...` goes from nginx to music-manager directly, so the callback needs no LMS route.

## Spotify API Facts This Design Uses

Checked against Spotify's Web API reference and the February 2026 changelog on 2026-11-26.

| Need | Call |
|---|---|
| Sign-in | Authorization Code with PKCE: `GET https://accounts.spotify.com/authorize` (`response_type=code`, `code_challenge_method=S256`), then `POST https://accounts.spotify.com/api/token` with `grant_type=authorization_code` and the `code_verifier`. Refresh with `grant_type=refresh_token`. PKCE needs no client secret. |
| Scopes | `playlist-modify-private playlist-modify-public`. Both, because the visibility is chosen per export. |
| Who signed in | `GET /v1/me` (`id`, `display_name`). |
| Create a playlist | `POST /v1/me/playlists` with `name`, `public`, `description`. The old `/users/{id}/playlists` route is removed. |
| Change name and visibility | `PUT /v1/playlists/{id}` with `name`, `public`. |
| Replace the contents | `PUT /v1/playlists/{id}/items` with the first 100 `uris`, then `POST /v1/playlists/{id}/items` per further 100. The `/tracks` routes are removed. |
| Search | `GET /v1/search?type=track&q=...`, `limit` at most 10 since February 2026. The `isrc:` and `track:`/`artist:` filters work for tracks. |
| ISRC of a result | `external_ids.isrc` on the track object (removed in February 2026, restored in March 2026). |
| Throttling | HTTP 429 with `Retry-After` in seconds. |

## Data Model

All three tables are declared in `services/common/schema_tables.py`. The deploy's `schema_reconcile`
adds them; every column has a default or is `NULL`.

### `user_spotify_accounts`, one row per connected MuMa user

| Column | Type | Meaning |
|---|---|---|
| `user_id` | INT PK, FK `users.id` ON DELETE CASCADE | The MuMa user. |
| `spotify_user_id` | VARCHAR(64) | `GET /v1/me` `id`. |
| `display_name` | VARCHAR(255) NULL | Shown as "Gekoppeld als ...". |
| `refresh_token` | TEXT | Secret. Never in an API response or a log line. Stored the way `user_listenbrainz_accounts.lb_token` is. |
| `scopes` | VARCHAR(255) | The scopes Spotify granted. |
| `connected_at`, `updated_at` | DATETIME | |

The access token (one hour) lives in process memory only, per user, renewed 60 s before it expires
(the pattern of `SpotifyArtistImageProvider._get_token`). Spotify may return a new refresh token on
a refresh; it then replaces the stored one. A refresh answered `invalid_grant` deletes the row: the
user removed MuMa's access on Spotify, and the dialog offers "Koppel Spotify" again.

### `spotify_track_matches`, one row per library track ever looked up

Matches are facts about a track, not about a user, so the table has no user column: a correction
made in one export holds for every export.

| Column | Type | Meaning |
|---|---|---|
| `track_uid` | VARCHAR(255) PK | `library_tracks.track_uid`, which survives a rebuild and a file move. |
| `status` | ENUM('matched','review','not_found','skipped','rejected') | `skipped`: a form that is never searched. `rejected`: a person said "Niet op Spotify". |
| `method` | ENUM('isrc','search','manual') NULL | How the match was made. `manual` is a person's choice and is never replaced by a search. |
| `spotify_track_id` | CHAR(22) NULL | Set for `matched`, and for `review` (the best guess). |
| `spotify_title`, `spotify_artists` | VARCHAR(512) NULL | For the report, so it needs no Spotify call. |
| `spotify_duration_ms` | INT NULL | |
| `confidence` | DECIMAL(3,2) NULL | See [Score](#score). |
| `other_version` | BOOLEAN DEFAULT 0 | The match is another cut than MuMa's ("andere versie"). |
| `candidates` | JSON NULL | Up to three guesses for the review row: id, title, artists, duration, confidence. |
| `basis` | CHAR(64) | SHA-256 of the normalized artist, title, version kind and the duration rounded to 5 s. A track whose basis changed is looked up again, `manual` and `rejected` rows too. |
| `decided_by` | INT NULL | The user who made a `manual` or `rejected` decision. |
| `looked_up_at` | DATETIME | A `not_found` is looked up again after 30 days. |

### `spotify_playlist_exports`, one row per exported MuMa playlist and user

| Column | Type | Meaning |
|---|---|---|
| `id` | INT PK AUTO_INCREMENT | |
| `user_id` | INT, FK `users.id` ON DELETE CASCADE | |
| `source` | ENUM('lms','dynamic','view') | |
| `source_playlist_id` | VARCHAR(64) | LMS `tracklist.id`, `dynamic_playlists.id`, or for a `view` the SHA-256 of its `view_key`. |
| `source_name` | VARCHAR(255) NULL | The list's title when it was exported, for a `view` the only readable name. |
| `spotify_playlist_id` | CHAR(22) | |
| `public` | BOOLEAN | |
| `total`, `added` | INT | The last export's counts. |
| `exported_at` | DATETIME | |
| | UNIQUE (`user_id`, `source`, `source_playlist_id`) | One Spotify playlist per MuMa playlist and user. |

### The OAuth `state`

The pending sign-in (state, PKCE verifier, user id, 10-minute expiry) is kept in process memory.
music-manager runs one uvicorn process (`docker/Dockerfile.music-manager`), so the callback reaches
the process that started the sign-in. A restart during the sign-in makes the callback answer "expired,
try again".

## Reading A Playlist

`services/music_manager/spotify/playlist_source.py` turns a source into an ordered list of
`library_tracks` rows (`track_uid`, title, artist names, `duration_secs`, `form`, `version_kind`,
file path).

- **`lms`**: read `lms.db` directly, as the hourly sync already does. `tracklist` with `type = 0`,
  entries from `tracklist_entry` ordered by `id`, joined to `track.absolute_file_path`. The path goes
  through `library_paths.local_path` and is matched to `library_media_files.file_path`. A playlist is
  readable when its `user_id` is the requester's `users.server_user_id`, or when its visibility is
  public. An entry whose file has no `library_media_files` row is reported as "niet in de
  bibliotheek" and not searched.
- **`view`**: a song list of the web player: a lineup, genre, label, festival, year or search,
  with its filters and sort. LMS builds these lists (`getSpotifyTracks`, the MuMa list endpoint,
  which has nothing to do with Spotify), and music-manager cannot rebuild their filters without
  copying LMS's logic. So the frontend sends the list: it pages through the same query the page
  shows (`fetchSpotifyTracksPage` in `trackPages.js`, with the page's version folding) up to 10,000
  tracks, and posts the LMS track ids in order. The backend reads `track.absolute_file_path` for
  each id from `lms.db` and maps it as for `lms`. The `view_key` is the query without `offset` and
  `count`, keys sorted, as JSON: the same lineup with other filters is another list.
- **`dynamic`**: the SQL of `get_playlist_tracks` (`routers/users.py`) moves into a function that
  the endpoint and the export both call, so a dynamic playlist exports exactly the tracks its page
  shows. The export reads it once, at the start of the job.

The list keeps duplicates and order. Spotify playlists allow a track twice, and the export does the
same.

## Matching

`services/music_manager/spotify/matching.py`, one track at a time, stopping at the first rung that
decides.

1. **Form.** `form` in `set`, `liveset`, `podcast`, `interview`, `preview`: status `skipped`, no
   request.
2. **Cache.** A row with the same `basis`: `matched`, `manual`, `skipped` and `rejected` are used as
   they are. `review` is used as it is (no new search). `not_found` younger than 30 days too.
3. **ISRC.** The file's ISRC tag is read with mutagen at export time (ID3 `TSRC`, MP4
   `----:com.apple.iTunes:ISRC`, Vorbis `ISRC`). No table stores it: LMS reads the tag but does not
   keep it, and the scanner ignores it. Search `q=isrc:<ISRC>`. One result with a matching artist:
   `matched`, method `isrc`, confidence 1.00. Several results: the version rules below pick, still
   with confidence 1.00 for the same cut.
4. **Search.** Clean the title, then search `q=track:"<clean title>" artist:"<first artist>"`,
   `limit=10`. No result: search once more without the `artist:` filter and the artist in the free
   text (collaborations are credited in other orders). Score every result, see [Score](#score).
5. **Version.** Among results with confidence at or above `REVIEW_MIN`, a result with the same cut
   as MuMa's (`song_versions.version_kind` on both titles, with `original` and `none` counted as
   equal) wins. With none of the same cut, the best result in `song_versions.KIND_ORDER` wins and
   gets `other_version = 1`. The duration term only counts for a result of the same cut: a radio
   edit is shorter than an extended mix by design.
6. **Decide.** Confidence at or above `MATCH_MIN`: `matched`. At or above `REVIEW_MIN`: `review`,
   with the top three in `candidates`. Below: `not_found`.

Title cleaning reuses what exists, it does not add a third normalizer:
`ArtistEvidence.strip_packaging` (Premiere, Free Download, Out Now, Official Video, a "... Records"
tail) and `song_versions.version_free_title` (the mix bracket). A download title still holding the
artist ("Artist - Title") is split by the tagger already; the export uses the tags.

### Score

```
title    = 1.0 when the clean, normalized titles are equal, else difflib ratio (0 below 0.80)
artist   = share of MuMa's credited artists found in the result's artists, normalized (0 when none)
duration = same cut: 1.0 within 3 s, falling to 0.0 at 15 s; other cut: 0.5
confidence = 0.45 * title + 0.35 * artist + 0.20 * duration
```

Normalized means `scrobble_matching.normalize`: accents folded, lower case, punctuation dropped.
A result with `title` or `artist` at 0 is never a candidate.

`MATCH_MIN = 0.85` and `REVIEW_MIN = 0.60` are first values. The measurement below sets them.

### Rate and cost

One process-wide pace of 3 requests a second for all Spotify calls of the export. On a 429 the job
sleeps `Retry-After` (bounded 1 to 600 s by `parse_retry_after`, already used by the artist image
provider) and sets its status text to "Spotify vraagt om even te wachten". A first export costs up
to three searches per track: about 3 minutes for 200 tracks. A repeat costs no search for tracks in
the cache, only the playlist writes (one per 100 tracks).

### Shared code with the artist image provider

`services/music_manager/spotify/client.py` holds the HTTP part both use: the bearer request with
one renewal on a 401, the 429 handling through `parse_retry_after`, the User-Agent from
`build_user_agent`. `SpotifyArtistImageProvider` keeps its client-credentials token and moves to
this client for its requests, with no change in behavior. The export uses the user's token for
search and writes, so one Spotify quota counts against one sign-in.

## Jobs

An export is a `JobStore` job (`services/music_manager/job_store.py`, the pattern of
`routers/genre_curation.py`), run by FastAPI `BackgroundTasks`. The job lives in memory: a restart
loses it, and the cache keeps every track already looked up, so a retry continues where it
stopped. One job per user at a time; a second start returns the running job's id.

Job state: `phase` (`matching`, `waiting`, `ready`, `writing`, `done`, `failed`), `progress`,
`total`, `message`, and in `ready` and `done` the report:

```json
{
  "total": 120, "matched": 98, "review": 4, "not_found": 14, "skipped": 3, "not_in_library": 1,
  "tracks": [
    {"position": 1, "track_uid": "...", "artist": "...", "title": "...", "source": "label",
     "status": "matched", "other_version": false, "spotify_track_id": "...",
     "spotify_title": "...", "spotify_artists": "...", "candidates": []}
  ]
}
```

`source` is `label`, `soundcloud`, `youtube` or `other`, from the file's library root.

## API Contract

New router `services/music_manager/routers/spotify.py`, mounted at `/api/spotify`. Every endpoint
except the callback takes `auth: dict = Depends(verify_api_key)` and acts for the signed-in user
only. The system key gets 403: an export belongs to a person.

| Endpoint | Request | Response | Error cases |
|---|---|---|---|
| `GET /api/spotify/account` | | `{connected, display_name, spotify_user_id}` | 503 when `spotify_client_id` is empty. |
| `POST /api/spotify/connect` | `{return_to}` (a frontend path) | `{authorize_url}` | 503 when `spotify_client_id` or `spotify_redirect_uri` is empty. 400 when `return_to` is not a path on this site. |
| `GET /api/spotify/callback` | `code`, `state`, or `error` (query, from Spotify) | 302 to `return_to` with `?spotify=connected`, `cancelled`, `not_allowed`, `expired` or `failed` | No API key: the `state` names the user. An unknown or expired state gives `expired`. Spotify's `access_denied` gives `cancelled`. A token exchange answered 403 (account not on the app's user list) gives `not_allowed`. |
| `DELETE /api/spotify/account` | | 204 | Deletes the row; Spotify offers no revoke call, so the dialog tells the user where to remove the access on Spotify too. |
| `GET /api/spotify/exports` | `source`, `playlist_id` (for `view`: `view_key`) | The `spotify_playlist_exports` row, or 404 | 400 on an unknown `source`. |
| `POST /api/spotify/exports` | `{source, playlist_id}`, or for `view`: `{source: "view", view_key, name, lms_track_ids: [...]}` | 202 `{job_id}` | 403 when the playlist is not readable for the user. 404 on an unknown playlist. 400 on a `view` with no ids or over 10,000. 409 `spotify_not_connected`. |
| `GET /api/spotify/jobs/{job_id}` | | The job state | 404 on an unknown job, or a job of another user. |
| `PUT /api/spotify/matches/{track_uid}` | `{action: "accept"}`, `{action: "pick", spotify_track_id}`, `{action: "link", url}` or `{action: "reject"}` | The updated row | 400 on a link that is not `open.spotify.com/track/<id>` or `spotify:track:<id>`. 404 when Spotify does not know the id (`link` and `pick` look the track up once). |
| `POST /api/spotify/jobs/{job_id}/write` | `{name, public}` | 202; the job goes `writing`, then `done` with `spotify_playlist_url` | 409 when the job is not `ready`. 400 on an empty name or a name over 100 characters. |

A `PUT /matches` during a `ready` job updates that job's report as well, so the dialog needs no
new search. `write` takes the report's `matched` tracks, `manual` included, in playlist order. It
uses the stored `spotify_playlist_id` when there is one: `PUT /v1/playlists/{id}` for name and
visibility, then the item replace. A 403 or 404 on that playlist (deleted, or no longer owned)
creates a new one and updates the row.

New config fields in `config_store.py`, group "3rd Party APIs": `spotify_redirect_uri` (string,
env `SPOTIFY_REDIRECT_URI`). The client id is the existing `spotify_client_id`. PKCE needs no
secret, so `spotify_client_secret` stays the artist image provider's only.

No existing endpoint changes shape. `GET /api/users/{id}/dynamic-playlists/{pid}/tracks` keeps its
response; only its SQL moves into a function.

## Frontend

Following [docs/styleguide.md](../../styleguide.md): Tailwind tokens, `Modal.svelte`, every string
through `$t` in `src/lib/i18n/locales/*.json` (Dutch and English), dates through `$format`.

- `PlaylistView.svelte`: a "Spotify" button in the action row next to play, visible by itself, not
  inside the "···" menu, which nobody opens. Shown when `GET /api/spotify/account` does not answer
  503 and the playlist is the user's own or public.
- `management/tabs/PlaylistsTab.svelte`: the same button on each dynamic playlist row.
- `Dashboard.svelte`, the song list with its filter bar (lineups, genres, labels, festivals, years,
  search): the same button at the end of the filter bar. It collects the whole list before the
  dialog starts the job, and the dialog says "Lijst ophalen: 400 van 1.200" while it does.
- New `SpotifyExportDialog.svelte`: the states of the functional flows (connect, name and
  visibility, progress, summary, review rows, not-found list with "Kopieer lijst", link to the
  result). It polls `GET /api/spotify/jobs/{id}` every second while the job runs, and finds a
  running job again after the dialog was closed.
- Account settings: "Spotify ontkoppelen" when connected.
- In the Capacitor app the authorize URL opens in the system browser; the dialog checks
  `GET /api/spotify/account` again on `visibilitychange`. The callback's redirect lands in the
  browser, which shows "Gekoppeld, ga terug naar de app".

The web bundle ships inside the APK, so the app gets the dialog with its next version bump.

## Cross-App Impact

music-manager (router, tables, matching) and the frontend (dialog and buttons) change together in
one merge request. LMS and the Android app's native code do not change. The Android app gets the
frontend change through its bundled web build, which needs a `versionCode` bump to reach phones.

## Measurement Before The Build

Decided on 2026-11-26: on production, read-only, sample: the lineup list "Friction/2026/Bound by
Noise" with 2+ stars, unrated included, sorted by release date.

A script `tools/spotify_match_sample.py` (written as the first step of the build, kept for later
tuning) takes a file of library paths, one per line, and runs [Matching](#matching) steps 1 and 3 to 6 with the
client-credentials token of the artist image provider. It reads `lms.db`, the database and the files,
and writes nothing: no cache rows, no tags, no Spotify playlist. It prints per track the rung that
decided, the confidence and the best guess, and per source the counts found / review / not found /
skipped, plus how many files had an ISRC tag.

The sample's path list comes from a read-only `getSpotifyTracks` call with the page's query
(`lineup`, rating 2+ with unrated, sort by release date), mapped to library paths through `lms.db`. Its first rows already mix label releases
with an extended or original mix, SoundCloud downloads and a SoundCloud bootleg, so one run gives
numbers per source. They set `MATCH_MIN` and `REVIEW_MIN`.

## Technical Acceptance Criteria

1. `schema_tables.py` declares the three tables, and `tests/integration/test_schema.py` and
   `test_schema_snapshot.py` pass with a refreshed `production.tsv` after the release.
2. `POST /connect` returns an authorize URL with `code_challenge_method=S256`, both scopes and a
   `state` of at least 128 bits; the callback with that state stores the refresh token and redirects
   with `spotify=connected`.
3. A callback with an unknown, reused or expired state stores nothing and redirects with
   `spotify=expired`. A `return_to` with a scheme or host gives 400.
4. No response body and no log line holds a refresh or access token (unit test over the router and
   a log capture).
5. A refresh answered `invalid_grant` deletes the account row, and the next `POST /exports` answers
   409 `spotify_not_connected`.
6. A track with form `set` makes no Spotify request and gets status `skipped`.
7. A track with an ISRC tag whose search returns one track gets method `isrc`, confidence 1.00.
8. With results "Title (Extended Mix)" and "Title (Radio Edit)" for an extended mix in MuMa, the
   extended mix wins; with only the radio edit, it wins with `other_version = 1` and no duration
   penalty.
9. "Original Mix" against no mix name counts as the same cut.
10. A `manual` or `rejected` row is never replaced by a search while its `basis` is unchanged, and is
    looked up again when the title tag changes.
11. A 429 with `Retry-After: 5` makes the job wait 5 s and continue; `Retry-After: 86400` waits 600 s.
12. `write` on a playlist of 250 matched tracks makes one `PUT` with 100 URIs and two `POST`s (100
    and 50), in playlist order, duplicates kept.
13. A second `write` for the same source uses the stored playlist; a 404 on it creates a new one and
    updates `spotify_playlist_exports`.
14. An LMS playlist of another user with private visibility gives 403 on `POST /exports`.
15. The dynamic playlist endpoint and the export return the same track list for the same playlist
    (one shared function, one test).
16. A `view` export keeps the posted order and duplicates; an LMS id with no library file is
    reported as "niet in de bibliotheek"; two `view_key`s that differ only in key order are the same
    export row.
17. The artist image provider's tests pass unchanged after it moves to the shared client.
18. Every new endpoint that reads the database is in `tests/integration/test_router_sql.py`.

## Related Docs

- [song-versions](../song-versions/) and `services/music_manager/song_versions.py`: version kinds
  and `KIND_ORDER`.
- [track-form](../track-form/functional.md): the forms that are never searched.
- [getsongbpm-prior](../getsongbpm-prior/technical.md): the same pattern of a paced outside lookup
  with a cache table.
- Spotify: [authorization code with PKCE](https://developer.spotify.com/documentation/web-api/tutorials/code-pkce-flow),
  [redirect URIs](https://developer.spotify.com/documentation/web-api/concepts/redirect_uri),
  [February 2026 changes](https://developer.spotify.com/documentation/web-api/references/changes/february-2026).
