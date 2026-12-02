# Jam Guest Browser - Functional Design

> Status: agreed on 2026-12-02 in chat (filters genre and label, one value per filter, guest page
> only). Builds on [the jam design](../jam/functional.md).

## Overview

A jam guest picks songs on the public `/jam` page. The first version had one search field: it
answered after two characters, sorted the results by title, and showed only the title and the
artist. A guest who did not know a title could not find anything.

The guest browser turns that field into a small song browser. Songs show before the guest types,
two filters (genre and label) narrow the list, and each word of a search can match the title or the
artist. Each row shows the cover and the duration.

The host side (the jam sheet in the app and the web player) does not change.

## User Stories

- As a guest, I want to see songs before I type, so that I can pick one without knowing a title.
- As a guest, I want to pick a genre, so that I see only the music that fits the party.
- As a guest, I want to pick a label, so that I can browse the releases of a label that I like.
- As a guest, I want to type an artist and a part of a title together, so that I find a song the
  same way as in the songs view of the app.
- As a guest, I want to see the cover and the length of a song, so that I add the version I want.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| A guest opens the search part of the jam page | The page shows the search field, a Genre chip, a Label chip, and the 25 songs that came into the library last. |
| A guest taps the Genre chip | A sheet opens with the genres that have songs, the genre with the most songs first, and a field to filter the list. A tap on a genre closes the sheet. |
| A guest picks a genre | The chip shows the genre name and a cross. The list shows the newest songs of that genre. |
| A guest taps the cross on a chip | The filter goes away and the list updates. |
| A guest picks a genre and a label | The list shows songs that have both. |
| A guest types "angerfist raise" | The list shows songs where each word is in the title or in the artist. A title or an artist that starts with the text comes first. |
| A guest types one character | Nothing new is asked yet. The list stays as it was. |
| Nothing matches | The page says "No songs found" and offers to clear the filters when a filter is on. |
| A guest scrolls to the end of the list | A "More songs" button loads the next 25, up to 200 songs. |
| A guest taps Add | The button shows "Adding" and cannot be tapped again. Then it shows "In the queue". |

## Acceptance Criteria

1. Before a guest types, the list shows the newest songs, filtered by the chips that are on.
2. The Genre and Label chips each take one value. A chip with a value shows that value and can be
   cleared with one tap.
3. Genre and label filters together show only songs that have both.
4. A search with more than one word shows only songs where every word is in the title or the
   artist.
5. Every row shows the cover (or a placeholder), the title, the artist and the duration.
6. The list never shows a set, a live set, a podcast, an interview or a preview, with or without a
   filter.
7. A genre that a curator blocked does not show in the Genre sheet.
8. The guest page still shows no file path, no rating and no play history of the host.

## Open Questions / Not Yet Decided

- A hardness filter and a BPM filter: not in this version.
- Several values per chip: not in this version.
- The same browser in the host's jam sheet: not in this version.
