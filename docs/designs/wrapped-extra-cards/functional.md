# Wrapped Extra Cards — Functional Design

## Overview

Five new cards for the User tab of MuMa Wrapped. They take the ideas of Spotify Wrapped 2026 that
the MuMa data can carry: Time Machine, Listening Age, Sound Status, Listening Place and the artist
trading card. Each card follows the rules of the Wrapped page
([../wrapped-page/functional.md](../wrapped-page/functional.md)): one headline, one sentence, left
out with a reason when the data is too thin.

Two Spotify ideas are not taken:

- **Audio Twin** matches you with an anonymous listener who has the same taste. MuMa has five
  accounts, so no match can stay anonymous. Decision 7 of the Wrapped page already forbids naming
  another listener.
- **Your Year as a Book** is built on audiobook listening, which MuMa does not have.

## What the data supports

From the Wrapped page measurements of 2026-11-12: linked listens exist for 2024 (4.779) and 2025
(7.329), for one account only, from the ListenBrainz import. 2026 has 20.532 linked listens by five
accounts. Only 31% of the 2026 listens have a known origin (web, phone, car), because the origin is
recorded since August 2026.

So Time Machine and the comparison on Listening Age show for one account in 2026. The other
accounts get them in 2027. The cards are left out until then, and the coverage card says why.

## User Stories

- As a listener, I want to see how my taste changed over the years, so that I see my own history.
- As a listener, I want to guess whether my music got older or younger before I see the answer, so
  that the card is a small game.
- As a listener, I want to know if I stick to a few artists or spread my listening, so that I learn
  something about how I listen.
- As a listener, I want to see what I play where (in the car, on my phone, on the web), so that I
  recognise my own habits.
- As a listener, I want one card about my top artist with all its numbers, so that I can share it.

## The cards

| Card | What it says | Shows when |
|---|---|---|
| Time Machine | Per earlier calendar year (at most five) and for this period: your listens, your top artist and your top genre | At least one earlier year with 50 linked listens, and 50 in this period |
| Listening Age | How old the music you played was: the period's last year minus the median release year of your plays. With a year before, the card first asks "Older or younger than last year?" and shows the answer after a tap | 50 linked listens with a release year |
| Sound Status | Which share of your plays went to your top 5 artists, and the status that gives: Devoted (50% or more), Balanced (20% to 50%), Explorer (under 20%) | 50 linked listens with an artist, at least 5 artists |
| Listening Place | Per place (web, phone, car): the genre you played most there | 2 places with 20 listens of a tagged track each |
| Artist card | Your top artist as a trading card: plays, listening time, share of your plays, months you played them, first play of the period, distinct tracks and their most played track | The Top artists card shows, and the artist has 5 plays |

The cards sit next to the card they extend: the artist card after Top artists, Sound Status after
The loyal one, Listening Age after Release-year spread, Listening Place after Where you listened,
Time Machine after Discovery of the year.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| A listener with listens in 2024, 2025 and 2026 opens Wrapped 2026 | Time Machine shows three rows: 2024, 2025 and 2026, each with its top artist and genre |
| A listener whose first listen is in 2026 | Time Machine is left out; the coverage card says it needs an earlier year |
| Listening Age with a year before | The card shows the question and two buttons. A tap shows the age, the change and whether the guess was right |
| Listening Age without a year before | The card shows the age at once, without the question |
| A shared Listening Age card | The image shows the age, also when nobody tapped a button |
| A listener with only imported listens (no origin) | Listening Place is left out |
| The top artist has fewer than 5 plays | The artist card is left out |

## Acceptance Criteria

1. Time Machine never counts a listen of the period itself in an earlier year, and never shows a
   year with fewer than 50 linked listens.
2. Time Machine and Listening Age use the reader's time zone for the year of a listen, as the rest
   of the User tab.
3. Listening Age counts a track's release year as the Release-year spread card does.
4. The guess on Listening Age is kept nowhere: a reload asks again.
5. Sound Status uses the same top 5 artists as the Top artists card.
6. Listening Place counts each listen for the most specific genres of its track, as Top genres.
7. No new card names another listener or counts the listens of another account.
8. The Library tab does not change.
9. A stored Wrapped tab is computed again the first time it is opened after the release, also for
   closed periods, so the new cards appear.

## Open Questions / Not Yet Decided

- None. Agreed with the owner on 2026-12-02: the five cards above, no Audio Twin, no book.
