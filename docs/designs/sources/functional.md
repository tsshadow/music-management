# Sources (Beheer > Bronnen) — Functional Design

## Overview

Beheer > Bronnen replaces Beheer > Downloaders. A curator manages everything the downloaders follow
from one place per source: YouTube, SoundCloud and Telegram. Each source page has the accounts, how
complete each account is, its channel link, the pacing settings and the backoff state. The old page
had a tab per source next to tabs for timing, coverage and links, so the facts about one account
were spread over three screens, and Telegram channels could only be set in an environment variable.

The sidebar group Bronnen has an overview, one entry per source and Koppelingen. The source entries
come from one list of sources, so a new source adds one entry, not a new screen.

## User Stories

- As a curator, I want to see per source at a glance whether it runs, is slowed down or is parked,
  so that I know where to look first.
- As a curator, I want to paste one or more profile URLs to follow them, so that I do not have to
  work out the account slug myself.
- As a curator, I want one row per YouTube channel with audio and video as switches, so that a
  channel I follow in both forms is not two unrelated rows.
- As a curator, I want to check an account now, so that a new upload or a new account does not wait
  for its place in the schedule.
- As a curator, I want to pause an account without deleting it, so that its history and coverage
  stay.
- As a curator, I want to manage the Telegram channels in the interface, not in the deployment.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| Curator opens Bronnen | One card per source: status (running, slowed, parked), accounts followed and paused, downloads in the last 7 days, accounts with a backlog, open link proposals. A card opens its source page. |
| Curator opens a source page | A header with the backoff status, a settings button that opens the timing panel, an Add button, search, filters and the account table. |
| Curator pastes URLs into Add | Every line is read as a URL or a bare name. The result says which lines were added, which were already followed and which were not understood. For YouTube the curator chooses audio, video or both. |
| Curator clicks "Nu checken" | The row shows "Wacht op de worker", then "Bezig", then the result ("Gecheckt", "Mislukt" with the reason). The worker of that source picks the request up within about 15 seconds when it is idle, or after its current round. |
| The source is parked | "Nu checken" is refused with a message that says how many minutes the source stays parked. A request that reaches a worker while the source is parked ends as "Overgeslagen: bron geparkeerd". |
| Curator pauses an account | The row shows "gepauzeerd", the scheduled rounds skip it, and "Nu checken" is disabled. Coverage and history stay. |
| Curator switches YouTube video on for an audio channel | The channel also becomes a video source with the video minimum duration (20 minutes). Switching a form off stops it; switching both off is not possible, delete the channel instead. |
| Curator opens a row | A panel with the full coverage per form, the last deep sweep, the identifiers, the minimum duration (YouTube) and the channel link with a button to link by hand. |
| Curator opens Koppelingen | The link proposals of every source, as before. |
| Telegram has no channels in the database | The downloader still reads the `telegram_accounts` environment variable. The page says so and asks to add the channels here. |
| An old link to /management/downloaders | Opens Bronnen > Alle bronnen. |

## Acceptance Criteria

1. The sidebar has a group Bronnen with Alle bronnen, YouTube, SoundCloud, Telegram and Koppelingen.
2. A YouTube channel followed as audio and video is one row with both forms switched on.
3. Adding `https://soundcloud.com/brainimpact/tracks`, `https://www.youtube.com/@qdance/videos` and
   `https://t.me/somechannel` on their source pages follows `brainimpact`, `@qdance` and
   `somechannel`.
4. "Nu checken" on an idle, unparked source downloads that account within a minute, whatever its
   cooldown.
5. A paused account is not checked by a scheduled round and keeps its coverage row.
6. Telegram channels added in the interface are the ones the Telegram worker reads.
7. The timing settings and the backoff reset work as on the old Timing tab, per source.

## Open Questions / Not Yet Decided

- Pluggable downloader packages (one folder per source with its own adapter) are the direction, but
  not part of this change: the registry and the generic page are the first step. See the technical
  design, "Next steps".
