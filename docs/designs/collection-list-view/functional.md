# Collection List View - Functional Design

Status: agreed with Teun on 2026-12-02 (issue #295).

## Overview

The Albums and Artiesten pages in the web player show cards in a grid. A toggle at the top right
of each page switches between that grid and a list: one row per album or artist, with columns you
can sort by a click on the heading, the same way as in the song table
([track-table-columns](../track-table-columns/functional.md)).

Each page remembers its own choice, per account. Albums can be a list while Artiesten stays a
grid. The toggle and the list are for mouse layouts only. The phone keeps the grid.

## User Stories

- As a listener, I want to see albums as a list, so that I can scan years and track counts fast.
- As a listener, I want to sort the loaded artists by track count, so that I find the big names
  in a filtered list.
- As a listener, I want each page to keep my choice, so that I do not switch it every visit.

## Columns

| Page | Columns, in order | Sortable |
|---|---|---|
| Albums | cover (40 px), title, artist, year, tracks, genre | all except the cover |
| Artiesten | image (40 px, round), name with the curation tag, albums, tracks, genres | all except the image |

The genres of an artist are the three genres with the most of the artist's tracks. A sort on
genres compares the first one.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| You click the list icon on Albums | The cards become a table. The choice is kept for Albums only. |
| You open Albums on another computer with the same account | The page opens as a list. |
| You click a heading | The loaded rows sort ascending. A second click sorts descending, a third gives back the server order. |
| A row has no value in the sorted column | The row goes to the bottom in either direction. |
| You change a filter or the sort in the filter bar | The list reloads in the new server order. The heading sort is cleared. |
| You click "Meer laden" while a heading sort is on | The new rows join the sort. A note says that the sort covers the loaded rows only. |
| You click a row | The album or artist opens, as a card does. |
| You use the phone | No toggle. The page is a grid. |

## Acceptance Criteria

1. Albums and Artiesten each have a grid/list toggle at the top right, next to the page title.
2. Albums in list mode show cover, title, artist, year, tracks and genre.
3. Artiesten in list mode show image, name with tag, albums, tracks and genres.
4. A click on a sortable heading cycles ascending, descending, none, and the arrow shows the
   direction.
5. The choice of each page survives a reload and follows the account.
6. The phone layout shows no toggle and always shows the grid.

## Open Questions / Not Yet Decided

- Column choice through a gear, as in the song table, comes later. This version has fixed
  columns (issue #295 comment of 2026-12-02).
