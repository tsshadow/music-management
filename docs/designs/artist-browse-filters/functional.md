# Artist Browse Filters — Functional Design

## Overview

The Artiesten page shows a grid of artist portraits. Under each name it says "Artiest", which tells
the listener nothing. The page can only narrow the list by search text and credit role, so "which
artists do I have on Scantraxx" or "who makes Uptempo" needs a detour through the track list.

This change keeps the grid and makes it useful:

- a genre filter and a label filter,
- the Nummers/Sets switch also applies to artists,
- each tile shows how much music the artist has,
- an artist whose name is still in the curation queue carries a "pending" tag.

It is step 1 of a larger artist browser. The research behind it, and the later steps (list view,
A-Z index, personal sorts, hardness and BPM ranges, artist page sections), are summarized under
"Later steps" below.

## User Stories

- As a listener, I want to pick a genre on the Artiesten page, so that I see only the artists who
  have music in that genre.
- As a listener, I want to pick a label, so that I see the artists who released on it.
- As a listener in Sets mode, I want the Artiesten page to list the artists who have sets, so that
  the switch means the same on every page.
- As a listener, I want to see under each artist how many tracks and releases I have, so that I can
  tell a main artist from a name with one track.
- As a curator, I want artists that nobody approved yet to be marked, so that I can see which names
  in the browser are still unchecked.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| The listener picks a genre | The grid shows only artists with at least one track in that genre. |
| The listener picks a genre and a label | The grid shows only artists with at least one track that is in that genre *and* on that label. An artist with a Hardcore track on one label and a Scantraxx track in another genre does not match. |
| The listener picks a label | The grid shows only artists credited on at least one track of a release on that label. |
| The listener clears a filter (chip × on the phone, "Alle" in the list on the desktop) | The grid shows the unfiltered list again. |
| The page is in Sets mode | The grid shows only artists with at least one set, live set or podcast. Genre, label, role, search and sort still apply. |
| The page is in Nummers mode | The grid shows every artist, as before. |
| A tile is shown | Under the name: "N nummers · N releases" instead of "Artiest". |
| The artist name is pending in curation (scanned, never approved, not in the library before curation started) | The tile has a small "pending" tag. Tapping the tile still opens the artist. |
| The artist name was rejected in curation | The tile has a "rejected" tag. |
| The pending status cannot be read (music-manager down, offline) | The tiles show without tags. The page does not fail. |
| The phone is offline | Genre and label filter the downloaded artists. Sets mode does not narrow the offline list. |

## Acceptance Criteria

1. The desktop filter row on Artiesten has a Genre select and a Label select next to Rol and
   Sorteer op. The phone chip row has a Genre chip and a Label chip.
2. Genre and label lists offer only entries with at least 10 tracks, the same threshold the track
   page uses for genres.
3. Picking a genre and a label together returns only artists with a track that matches both.
4. In Sets mode the page lists only artists with a set, live set or podcast.
5. Every tile shows its track and release counts.
6. A pending artist shows a "pending" tag; a rejected artist shows a "rejected" tag; an approved or
   grandfathered artist shows no tag.
7. The grid stays the only view on this page.

## Later Steps

The research compared Spotify, Deezer, Apple Music, YouTube Music, Tidal, Plex, Roon, Navidrome,
Jellyfin, Lyrion, foobar2000, MusicBee, Beatport, rekordbox and Discogs. The later steps, ranked
by value against effort:

1. An optional list and compact view (the grid stays the default), and an A-Z index when sorted
   alphabetically.
2. Several genres at once, a form filter in Sets mode (set / live set / podcast), and a "For me"
   mode: most played in 30 days, never heard, favorites not played for a long time.
3. Hardness and BPM ranges, festival filters that keep "played a set at" apart from "was on the
   lineup of", saved filters.
4. The artist page split into releases, remixes, collaborations, sets per festival edition, and
   labels.
5. One shared filter bar for the genres, labels, albums, playlists and festivals pages.

Each later step gets its own issue and, where it changes behavior, its own design.

## Open Questions / Not Yet Decided

- None for step 1. Decided on 2026-12-02: pending artists stay in the browser with a tag, and the
  grid stays the default view.
