# Release Sort Date: Functional Design

## Overview

"Recently released" lists tracks with the newest release first. It is the home shelf and the
"Recent uitgebracht" sort in the web player and the app, the release-date sort in the car, the
voice search without a spoken order, and Release Radar. All of them ask the server for the same
order.

A release that only has a year ("2026") sorted below every 2026 release with a full date. On
2026-11-17, 4,108 releases on production had only the year 2026, and 7,007 releases with a full
2026 date sorted above them. A release from last week with only a year therefore came after a
release from January.

With this change a track files under the most exact day the server knows. When only the year is
known, the server uses the day the file arrived in the library, if that day falls in the same year.

## User Stories

- As a listener, I want a release that arrived this week to show near the top of "recently
  released", also when its files carry only a year.
- As a listener, I want a reissue to keep its original year, so an old album does not show as new.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| ORIGINALDATE has a day (the tagger's date ladder, `DATE_SOURCE`) | The track files under that day, as before. |
| ORIGINALDATE has only a year, DATE has a day in that year | The track files under DATE's day. |
| Only a year (or a year and month) is known, and the file arrived in that year (or month) | The track files under its arrival day. A release in the import queue dated "2026" that arrived on 2026-11-16 files under 2026-11-16. |
| Only a year is known, and the file arrived in a later year | The track keeps the bare year and sorts below every full date of that year, as before. |
| ORIGINALDATE 1995 and DATE 2026-10-01 (a reissue) | The track files under 1995, as before. |
| No date at all | The track sorts last, as before. |
| A file with a full date | Nothing changes. |

The year or date shown next to a track does not change. Only the order changes.

## Acceptance Criteria

1. In "recently released", a release dated only "2026" that arrived on 2026-11-16 shows above a
   release dated 2026-11-01.
2. A reissue with ORIGINALDATE 1995 and a new DATE does not show among this year's releases.
3. A track without a date still shows at the end of the list.
4. Web player, app, car and Release Radar show the same order.

## Open Questions / Not Yet Decided

- A track without any date sorts last. It could instead file under its arrival day, but then a
  back catalogue without dates (795 Monstercat tracks on production) would show as new. Kept last.
- A release with only a year that arrived in a later year keeps the bare year. The arrival says
  nothing about its day then.
