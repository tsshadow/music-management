# Custom Daily Mixes — Functional Design

## Overview

Each listener keeps their own list of daily mixes and can change it. The list starts with the six
mixes every listener has today: Zachter, Middenin, Harder, the artist of the day, the label of the
day and Oude hitjes. A listener can rename, change, move and delete any of them, and add new ones,
up to 10 mixes in total.

The mixes are managed on the "Dagelijkse mixen" page. On the phone a "Dagelijkse mixen" tile on
the Bladeren tab opens it, on the desktop an item in the sidebar. A pencil on a mix opens its
settings. An empty tile with a "+" adds a mix. Home shows the same list, without the pencil and
the "+".

The first version offers only the settings the mixes already have inside MuMa (issue #273). A
release-year range, chosen genres, sets only and "not a favorite" come later.

## User Stories

- As a listener, I want to rename a daily mix, so that its tile says what it is for me.
- As a listener, I want to set the hardness range of a mix with two handles, so that "zachter"
  means my own idea of soft.
- As a listener, I want a mix with only songs I never heard, so that I find new music.
- As a listener, I want to delete a mix I never play, so that Home shows only what I use.
- As a listener, I want to add a second artist-of-the-day mix with other settings, so that I can
  keep one for recent releases and one for older songs.
- As a listener, I want my mixes to be the same in the web player, the app and the car.

## What A Mix Has

| Setting | Values | Applies to |
|---|---|---|
| Name | Free text, 1-60 characters | every kind |
| Kind | Hardness range, Artist of the day, Label of the day, Oude hitjes | chosen when the mix is made, fixed after |
| Hardness | Two handles on 0-100 | Hardness range |
| Songs from | Any combination of: never heard, favorites (rated 4 or 5), everything | every kind except Oude hitjes |
| Recent share | 0-100 % of the mix from the last N days | Hardness range, Label of the day |
| Recent window | 7-3650 days | Hardness range, Label of the day |
| Older songs at least | Rating 1-5, unrated songs always count | Hardness range, Label of the day |
| Songs per artist | 1-20 | Hardness range, Label of the day |
| Longest song | 1-60 minutes | every kind except Oude hitjes |

Every setting except the name and the kind has a "Standaard" choice. A mix on "Standaard" follows
the server setting in Beheer > Config, so when an admin changes that setting, the mix changes with
it. The six starting mixes have every setting on "Standaard", so they stay exactly as they are
today until the listener changes something.

Oude hitjes has its own way to pick songs. In the first version a listener can rename, move and
delete it, and add it back. Its other settings stay in Beheer > Config.

The length of a mix (100 songs) stays one server setting for all mixes.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| A listener opens the "Dagelijkse mixen" page for the first time after the release | The page shows the six mixes they had before, in the same order, with the same names, then an empty "+" tile. |
| The listener taps the pencil on Zachter | A settings sheet opens with the name, the hardness handles at 0 and 50 marked "Standaard", and the other settings on "Standaard". |
| The listener moves the upper handle to 40 and saves | The tile keeps its place. The next time the mix opens, it holds songs with hardness 40 or lower. Home and the car show the same mix. |
| The listener taps "+" | A sheet asks for the kind first, then shows the settings for that kind with "Standaard" filled in. |
| The listener saves a new mix | The new tile appears at the end of the list, on the "Dagelijkse mixen" page, on Home and in the car's "Daily mixes" folder. |
| The listener has 10 mixes | The "+" tile is gone. The heading says "10 van 10". |
| The listener deletes a mix | The sheet asks "Mix verwijderen?" first. After yes, the tile is gone everywhere. |
| The listener deleted all six starting mixes and wants them back | The "+" sheet offers the starting mixes as choices ("Zachter", "Middenin", "Harder", "Artiest van de dag", "Label van de dag", "Oude hitjes"). |
| The listener moves a mix forward or back in its editor | Home and the car list the mixes in the new order. |
| A setting leaves fewer songs than the mix length | The mix plays what there is, as an empty band does today. |
| The listener empties the name | Save is not possible. The field says "Geef de mix een naam". |
| The car is driving while a mix is changed on the phone | The car shows the new list the next time it opens the folder. A queue that plays stays as it is. |

## Acceptance Criteria

1. After the release, every listener sees the same six mixes as before, in the same order, with
   the same songs on the same day.
2. A listener can rename, change, move and delete each of the six starting mixes.
3. A listener can add a mix of each of the four kinds, until they have 10 mixes.
4. A change to a mix shows in the web player, the app and the car without a sign-out.
5. A change to one listener's mixes does not change another listener's mixes.
6. A setting on "Standaard" follows the server setting when an admin changes it.
7. The pencil and the "+" tile are on the "Dagelijkse mixen" page only. Home and Bladeren have
   no edit controls.
8. A deleted mix is gone from Home, the "Dagelijkse mixen" page and the car the next time each
   opens.

## Open Questions / Not Yet Decided

- Later filters, not in this version: release-year range, chosen genres, sets only, "not a
  favorite". Each one needs a new query and gets its own change.
- Release Radar and the hidden classic "daily-mix" stay as they are. They are not in the list and
  cannot be changed.
- Decided: the edit controls are on the "Dagelijkse mixen" page only. Bladeren has a tile that
  opens it, so the Bladeren tab stays a list of places.
