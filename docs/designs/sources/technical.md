# Sources (Beheer > Bronnen) — Technical Design

Implements [functional.md](functional.md).

## Data Model

The account tables stay. Two new tables and one new column:

- `downloads_soundcloud_accounts.active` (`tinyint(1) DEFAULT 1`). A paused account has `0`.
  `SoundcloudDownloader.get_accounts_from_db` reads `COALESCE(active, 1) = 1`. YouTube already had
  `downloads_youtube_accounts.active`.
- `downloads_telegram_accounts` (`name` PK, `active`, `added_at`). The Telegram worker reads the
  active names (`services/downloader/telegram_channels.py`). While the table has no row at all, it
  reads the `telegram_accounts` environment variable, as before. A read error also falls back to
  the variable.
- `downloads_check_requests` (`id`, `source`, `account`, `state`, `requested_by`, `requested_at`,
  `started_at`, `finished_at`, `detail`). One row per "Nu checken". States: `queued`, `running`,
  `done`, `failed`, `skipped`. The API inserts the row; the worker of that source claims it with a
  guarded `UPDATE ... WHERE state = 'queued'`, so two workers cannot both take one request. A second
  request for an account that has an open one returns the open one. A `running` row older than six
  hours counts as abandoned and no longer blocks a new request.

A YouTube channel is one account with one or two forms: the rows `(name, 'audio')` and
`(name, 'video')` of `downloads_youtube_accounts`. The schedule key of the video form stays
`name#video`. The account is active when one of its forms is active, and a pause or resume sets
`active` on every form.

The schema is declared in `services/common/schema_tables.py`. The two tables are listed in
`NEW_TABLES` and the column in `ONLY_ON_FRESH` of `tests/integration/test_schema_snapshot.py` until
the production snapshot is refreshed.

## The Check Loop

The managers and the workers share only MariaDB. A worker sleeps between rounds in
`check_now.wait_serving`: it claims the queued requests of its own sources every 15 seconds and
runs each one as a single-account download (`DownloaderService.download(source, account=...)`). An
account named explicitly bypasses its cooldown, as `--account` always did. A request is `skipped`
with detail `parked:<seconds>` while the source's backoff is in force, so a click cannot turn a
429 into a ban. During a round the worker does not look; the request waits until the round ends.

## API Contract

All routes are under `/api/sources`. Reads need an API key, writes the admin role. A name is in the
body or the query string, never in the path: a YouTube name such as `channel/UC...` has a slash.

| Endpoint | Request | Response | Error cases |
|---|---|---|---|
| `GET /api/sources` | none | `{sources: [{key, label, url_template, add_example, coverage, modes, links, rate_state, totals, error, open_proposals}]}` | A source whose accounts cannot be read has `totals: null` and `error` set; the others still answer. |
| `GET /api/sources/{source}` | none | `{source: descriptor, rate_state, totals, accounts: [row]}`; a row has `name, active, modes, min_duration, soundcloud_id, url, forms, listed, held, excluded, remaining, coverage, counted, last_checked_at, last_download_at, last_deep_sweep_at, channel, check` | 404 unknown source; 503 when the accounts cannot be read. |
| `POST /api/sources/{source}/accounts` | `{input, modes?}`; `input` is free text, split on lines, spaces and commas | `{added, known, invalid}` | 400 more than 200 names, an empty `modes`, or a mode the source does not have; 404 unknown source. |
| `PATCH /api/sources/{source}/accounts` | `{name, active?, modes?, min_duration?}`; `min_duration` is `{mode: seconds}`, YouTube only, 0 to 86400 | the account | 400 empty or unknown mode, `min_duration` outside YouTube or out of range; 404 account not followed. |
| `DELETE /api/sources/{source}/accounts?name=` | none | `{status: "ok"}` | 404 account not followed. The schedule, archive and coverage rows stay. |
| `POST /api/sources/{source}/check` | `{name}` | the request: `{id, source, account, state, requested_by, requested_at, started_at, finished_at, detail}` | 404 account not followed; 409 `{reason: "parked", cooldown_remaining, cooldown_until}` while the source is parked; 503 when the request cannot be stored. |

The parsers in `services/music_manager/sources/accounts.py` accept these inputs:

- YouTube: `@handle`, `channel/UC...`, `c/name` and `user/name`. Each can be a full URL, and a
  trailing tab such as `/videos` is dropped. A bare `UC...` id also works.
- SoundCloud: a profile or track URL, or a bare slug, in lower case. Pages such as `discover` are
  refused.
- Telegram: `t.me/name`, `t.me/s/name`, `@name` or `name`.

No existing endpoint changes. `/api/soundcloud`, `/api/youtube` and `/api/downloaders/*` stay for
scripts and older clients; the web player no longer calls the first two.

## Cross-App Impact

- music-manager: the new router and `services/music_manager/sources/`.
- Downloader workers: the check loop, the Telegram table and the SoundCloud `active` filter. A
  worker from before this change ignores the request table, so a request stays `queued` until the
  new image runs.
- Frontend: the Bronnen group replaces the Downloaders tab. The route `/management/downloaders`
  and a persisted tab `downloaders` map to `sources` (`MANAGEMENT_TAB_ALIASES` in `router.js`).
- MuMa Mobile and LMS: none.

## Technical Acceptance Criteria

1. `GET /api/sources/youtube` returns one row for a channel with an audio and a video row, with
   `modes: ["audio", "video"]` and the coverage summed over both forms.
2. `POST .../accounts` with a URL that is already followed returns it in `known` and writes nothing.
3. `POST .../check` on a parked source returns 409 and stores no request.
4. A queued request is claimed once, run once, and ends as `done`, `failed` with the error, or
   `skipped` with `parked:<seconds>`.
5. `PATCH` with `modes: []` returns 400. Removing a form deletes its row. Adding one inserts it with
   the default minimum duration: 60 seconds for audio, 1200 for video.
6. The Telegram worker follows the active rows of `downloads_telegram_accounts`, and the
   environment variable only while the table is empty.
7. `/management/downloaders` opens `/management/sources`.

## Next Steps

The registry (`services/music_manager/sources/registry.py`) describes each source in one place:
its URL template, its forms, and whether it has coverage and channel links. The page reads that
description and does not hard-code a source. Two steps remain before a downloader can be a separate
module:

1. A source adapter protocol: the parse function, the account store and the download entry point
   behind one interface per source.
2. One package per source that registers its adapter.

A new source then needs its own package and no change to the page.

## Related Docs

- [Downloader](../downloader/) for the sweep, the cooldown and the backoff.
- [Channel coverage](../channel-coverage/) for the completeness numbers.
- [Channel links](../channel-links/functional.md) for Koppelingen.
