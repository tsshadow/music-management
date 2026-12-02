# Track Table Columns - Functional Design

## Overview

The song table in the web player (album, playlist, favorites, history, search, feeds, BPM and the
other song lists) gets three controls in its header row:

1. Sort: click a column heading to sort the rows you see by that column.
2. Width: drag the edge of a column heading to make that column wider or narrower.
3. Columns: a gear at the top right, above the table, opens a dialog where you choose which columns
   the table shows.

Sorting is a quick look, not a setting. It applies to the list on screen, and the list is back in
its own order when you open another list. The column choice follows the account. The widths stay
with the device.

The first version covers the song table only. The tables in Beheer keep their current header.

## User Stories

- As a listener, I want to sort search results by date, so that I see the newest release first.
- As a listener, I want to sort a playlist by rating for a moment, so that I can find the songs I
  rated low without changing the playlist.
- As a listener, I want to hide the plays and genres columns, so that the title and album get more
  room.
- As a listener on a wide screen, I want to make the album column wider, so that long album names
  are not cut off.

## Sorting

| Situation | Observable outcome |
|---|---|
| You click a sortable heading | The rows sort ascending by that column. An arrow up shows next to the heading. |
| You click the same heading again | The rows sort descending. The arrow points down. |
| You click it a third time | The rows are back in the list's own order. The arrow goes away. |
| You click another heading | That column becomes the sort. Only one column sorts at a time. |
| You click `#` | The rows are back in the list's own order. |
| A row has no value for the column (no album, no date, not rated) | It goes to the bottom, in both directions. |
| You open another list, or the list loads again (a new search) | The list shows in its own order. Nothing is remembered. |
| The list loads more rows while you scroll | The new rows join the sort. A line above the table says that the sort applies to the songs loaded so far. |
| You play a row of a sorted list | The queue gets the songs in the sorted order. The queue does not add more songs from the list when it ends, because those would come in the list's own order. |

Sortable columns: title, album, genres (by the first genre), date (the date the row shows: the
release date, or the listen date in the history), plays, rating and duration. Text sorts as a
person would: case does not matter and "Track 2" comes before "Track 10".

The controls need a mouse. A touch screen (a phone, and a tablet in the desktop layout) shows
the header as it does now: the phone has no header row, and a tablet has no hover to find a
resize edge with.

## Playlists

| Situation | Observable outcome |
|---|---|
| You sort a playlist | Only the view changes. The playlist on the server keeps its order. |
| You remove a song from a sorted playlist | The song you clicked goes, not the song that had that place in the playlist's own order. |
| You click the heading until the arrow goes away | The playlist shows in its own order again. |

Saving a sorted order as the new playlist order is not in this version.

## The Queue

The queue table does not sort and has no gear. Its order is the play order.

## Column Choice

| Situation | Observable outcome |
|---|---|
| You click the gear at the top right, above the table | A dialog opens with a checkbox per column: `#`, album, genres, date, plays, rating. |
| You clear a checkbox and close the dialog | That column is gone from every song table, on every device where you are signed in. |
| You turn a column on, but the table is too narrow for it | The column stays hidden until the table has room, as it does now. The dialog says this. |
| A new account | Every column is on, so the table looks as it does now. |
| The column you sort by is hidden | The sort stops and the list is back in its own order. |

Title and duration are always shown and are not in the dialog.

## Column Width

| Situation | Observable outcome |
|---|---|
| You move the mouse over the right edge of a heading | The cursor changes to a resize cursor and a thin line shows. |
| You drag the edge | The column gets wider or narrower. The title column takes what is left. |
| You drag so far that the title column would get narrower than 200 pixels | The drag stops at that point. |
| You double-click the edge | The column goes back to its standard width. |
| You focus the edge with the keyboard and push the left or right arrow | The column gets 16 pixels narrower or wider. |
| You reload the page on the same device | The widths are the same as before. |
| You open the player on another device | That device has its own widths. |

The widths are the same for every song table on the device. On a touch screen the edges cannot be
dragged.

## Acceptance Criteria

1. In a search result on a desktop screen, a click on "Datum" puts the newest or the oldest song at
   the top, and a third click gives the order of the search again.
2. Songs without a date are at the bottom after a sort on date, ascending and descending.
3. After a sort in a playlist and a reload of the page, the playlist has its old order.
4. In a sorted playlist, remove on the first row removes that song.
5. A play of the third row of a list sorted on title plays the songs in title order.
6. When you turn "Plays" off in the dialog in the web player, it is also off in the web player on a
   second computer after sign-in.
7. A dragged album column has the same width after a reload, and its standard width after a
   double-click on the edge.
8. A drag never makes the title column narrower than 200 pixels.
9. The queue has no sort arrows and no gear.
10. On a phone or a tablet the song list looks and works as it does now.

## Open Questions / Not Yet Decided

- Saving a sorted playlist as its new order: left out on purpose. Add it later if the view-only
  sort turns out to be not enough.
- Sorting by artist: the artist is part of the title cell, so there is no artist heading. An
  "Artist" column that you can turn on would give one. Left for later.
- The tables in Beheer: they can use the same header controls once the song table has them.
