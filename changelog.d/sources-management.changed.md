- **Beheer > Downloaders is now Beheer > Bronnen.** The sidebar group has Alle bronnen, one page
  per source (YouTube, SoundCloud, Telegram) and Koppelingen. A source page has the backoff state,
  the timing settings, an Add box that takes profile URLs, and one table with completeness,
  activity, channel link, pause and "Nu checken" per account. A YouTube channel followed as audio
  and video is one row with both forms as switches. The old route `/management/downloaders` opens
  the new overview (`/api/sources`, `docs/designs/sources/`).
- **"Nu checken" downloads one account within about 15 seconds of an idle worker.** The API stores
  a request in `downloads_check_requests` and the worker of that source claims it between rounds.
  A parked source refuses the request with 409 and the minutes left.
- **Telegram channels are kept in the database** (`downloads_telegram_accounts`). The
  `telegram_accounts` environment variable is read only while that table is empty.
- **A SoundCloud account can be paused** (`downloads_soundcloud_accounts.active`) without losing its
  coverage or history.

<!-- release notes -->

- **Beheer > Downloaders is now Beheer > Bronnen**: one page per source with accounts, completeness,
  links, timing and a "Nu checken" button that starts a download of one account right away.
- **Telegram channels are managed in the interface**, and SoundCloud accounts can be paused.
