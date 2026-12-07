# Smart Lists — Functional Design

Issue #306. Replaces two features with one: the listener's daily mixes
([custom-daily-mixes](../custom-daily-mixes/functional.md)) and the smart playlists ("presets") that
the web player, the app and Android Auto play.

## Overview

A smart list is a saved choice of songs. It has four parts:

1. **Filter**: which songs may be in it. Genres, artists, labels, festivals, years, hardness,
   rating, songs or sets, length, quality.
2. **Verdeling** (optional): which part of the list is recent and which part is older. "50 % from
   the last 12 months, 50 % older."
3. **Volgorde**: how the songs are picked and ordered. Random, newest release, recently added,
   highest rated, A-Z, or "Op mijn smaak".
4. **Verversen**: "Live" or "Dagelijks". A live list is new each time it opens. A daily list is the
   same all day and is rebuilt each night.

A daily mix is a smart list with "Dagelijks" on. The six starting mixes (Zachter, Middenin, Harder,
Artiest van de dag, Label van de dag, Oude hitjes) become ready-made smart lists. They build the
same songs as before the change. Oude hitjes keeps its own way to pick songs.

One editor makes and changes every smart list, on the web, in the app and on the desktop. One server
(music-manager) picks the songs for every smart list, so a list holds the same songs in the web
player, the app and the car.

## User Stories

- As a listener, I want one place to make a list from filters, so that I do not have to know the
  difference between a preset and a daily mix.
- As a listener, I want to turn on "Dagelijks" for any list, so that "Random Raw Hardstyle" can be a
  daily mix too.
- As a listener, I want to drag one handle to choose how much of a list is recent, so that a list is
  not only this year's releases or only old songs.
- As a listener, I want "recent" to mean the release date, so that a backlog I downloaded last week
  does not count as new.
- As a listener, I want the six starting mixes to stay as they are until I change them.
- As a listener, I want the advanced settings out of the way, so that a simple list takes one screen.

## The Editor

The editor opens from the "+" tile and from the pencil on a list. It is a bottom sheet on the phone
and a dialog on the desktop, as the daily-mix editor is today.

### Simple settings (always visible)

| Setting | Values | Default for a new list |
|---|---|---|
| Name | Free text, 1-60 characters | empty, Save is off until filled |
| Filter | Genres, artists, labels, festivals, years (each a multi-pick), songs or sets, with a form for sets | nothing chosen: the whole library |
| Volgorde | Willekeurig, Nieuwste release, Recent toegevoegd, Hoogst beoordeeld, A-Z, Op mijn smaak | Willekeurig |
| Verversen | Live, Dagelijks | Live |
| Aantal nummers | 1-2000 | 500 for Live, 100 for Dagelijks |

### Advanced settings ("Geavanceerd", closed by default)

| Setting | Values | Notes |
|---|---|---|
| Hardheid | Two handles on 0-100 | The song's own hardness. A song without a known hardness is left out while this is set. |
| Beoordeling | Two handles on 1-5 stars, plus "Ook zonder beoordeling" | Off by default. |
| Verdeling | The split slider, see below | Off by default. |
| Nummers uit | Any combination of: nooit gehoord, favorieten (4 or 5 stars), alles | Default: alles. |
| Per artiest | 1-20 songs | Default: no limit for Live, 3 for Dagelijks. |
| Langste nummer | 1-60 minutes | |
| Kwaliteit | A floor: lossless, 320, AAC, 192 | |
| Artiest of label van de dag | In the artist or label pick: "Van de dag" | The list takes one of the listener's top artists or labels each day. Only with Dagelijks. |

A setting of a ready-made list that the listener did not change shows "Standaard". It follows the
server setting in Beheer > Config, as the daily mixes do today.

### The split slider ("Verdeling")

Off, the slider is one full bar: "Alle jaren, 100 %".

"Splitsen" puts one handle on the bar and makes two parts:

```
  Laatste 12 maanden        |  Ouder
        50 %                |  50 %
  [------------------------ O ------------------------]
```

- The listener drags the handle to change the percentages, in steps of 5 %. The two parts always
  add up to 100 %.
- Under the left part, chips choose the period: 1 maand, 3 maanden, 6 maanden, 12 maanden,
  2 jaar, 5 jaar. Moving the handle never changes the period, and a chip never changes the
  percentages.
- Under "Ouder", "Minimaal" chooses a rating floor for the older part (1-5 stars). Songs without a
  rating always count.
- A cross on the bar removes the split. The list is then "Alle jaren" again.
- "Recent" is the release date of the song. A song added last week with a release date in 2014 is
  older. The date the song was added to the library never counts.
- While the split is on, a song without a known release date is in neither part. The editor says so
  under the bar: "Nummers zonder releasedatum doen niet mee".
- When one part has too few songs, the other part fills the places, so the list keeps its length.

The first version has one handle, so two parts. More handles (for example "this month / this year /
older") are possible later without a change to stored lists.

## Where Lists Show

| Place | Shows |
|---|---|
| Home, "Dagelijkse mixen" row | The listener's daily lists, in their order |
| Home, smart-list grid | The listener's live lists, in their order |
| "Slimme lijsten" page (was "Dagelijkse mixen") | All lists, daily first, each with a pencil, and a "+" tile |
| Android Auto, "Daily mixes" folder | The daily lists |
| Android Auto, "Afspeellijsten" | The live lists, as presets are today |
| Spotify export | Every list, as a snapshot of what it holds at the time of the export |

A listener has at most 10 daily lists, because each one is built every night. Live lists cost
nothing at night and have no limit, as presets have none today.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| A listener opens the "Slimme lijsten" page for the first time after the release | They see their six daily mixes and their presets, with the same names, in the same order. |
| The listener opens Zachter the day of the release | The same songs as the day before the release would have had. |
| The listener plays a preset the day of the release | The same filter applies. Random gives other songs than before, as it always did. "Nieuwste" is now the release date in every app (it was the date added in the management tab). |
| The listener taps "+" | A sheet offers "Lege lijst" and the six ready-made lists. |
| The listener makes "Raw hardstyle", Willekeurig, Live | The list shows in the Home grid and in the car's Afspeellijsten. Each opening gives other songs. |
| The listener turns on "Dagelijks" for that list | It moves to the "Dagelijkse mixen" row and the car's Daily mixes folder. All day it holds the same songs. |
| The listener has 10 daily lists and turns "Dagelijks" on for an eleventh | The switch stays off. The sheet says "Je hebt al 10 dagelijkse lijsten". |
| The listener taps "Splitsen" and drags the handle to 30 % | The list holds about 30 % songs released in the last 12 months and 70 % older songs. |
| The listener picks "Van de dag" for the artist on a live list | Not possible: "Van de dag" shows only while "Dagelijks" is on. |
| A filter matches fewer songs than the list length | The list plays what there is. |
| The listener deletes a list | The sheet asks "Lijst verwijderen?". After yes, it is gone in the web player, the app and the car. |
| A listener without listening history picks "Op mijn smaak" | The list follows the taste of all listeners, as a new listener's daily mixes do today. When the server has no listens at all, the list plays in random order. |

## Acceptance Criteria

1. After the release, each listener has their six daily mixes and their presets as smart lists,
   with the same names and order.
2. On the release day, each of the six starting mixes holds the same songs as without the release.
3. A preset holds the same songs as before for every sort except random. In the management tab,
   "Nieuwste" and "Oudste" now sort on the release date instead of the date added.
4. Any list can be switched between Live and Dagelijks. A daily list holds the same songs all day.
5. With a split of N % over a period, a full list holds N % songs released in that period, give or
   take the per-artist limit.
6. A song's arrival date never decides whether it is recent.
7. A list shows the same songs in the web player, the app and the car on the same day (daily) or
   the same opening (live, same page).
8. The simple settings fit on one screen of a phone without scrolling. The advanced settings are
   closed when the editor opens.
9. A listener can have at most 10 daily lists.

## Open Questions / Not Yet Decided

- Decided (Teun, 2026-12-07): one model for both, music-manager picks the songs; "recent" is the
  release date; the split is a percentage slider; a new list is Live.
- Decided in this design, open to change: Home keeps two places (the daily row and the grid); the
  split has one handle in the first version.
- LMS server playlists (synced into music-manager, issue #223) stay as they are and are not smart
  lists. They are not editable in this editor.
