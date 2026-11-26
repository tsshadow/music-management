# Compact Sidebar — Functional Design

## Overview

The web sidebar had grown to eleven items: Home, Nummers, Afspeellijsten, a folding Bibliotheek
group, then Dagelijkse mixen, Favorieten, Geschiedenis, Memories, Luisterstatistieken and Wrapped.
The genre list below it started off screen on a laptop.

The sidebar now has three items under the Nummers/Sets switch: Home, the mode's own list (Nummers
or Sets) and Bibliotheek. Bibliotheek opens a page with one tile per page of the library and of the
account. It is the same grid the phone shows under Bladeren, so web and phone share one model.

## User Stories

- As a listener on a laptop, I want a short sidebar, so that I see my genres without scrolling.
- As a listener who uses both the phone and the web, I want the same place for every page, so
  that I learn the layout once.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| Listener opens the web player | The sidebar shows Home, Nummers (or Sets) and Bibliotheek, then the genres. |
| Listener clicks Bibliotheek | A page titled Bibliotheek opens: the places opened lately, then one tile per page. |
| Listener clicks a tile, for example Favorieten | That page opens. Bibliotheek stays lit in the sidebar. |
| Listener opens an album, label or genre page | Bibliotheek stays lit. |
| Listener opens the songs or sets list | Nummers or Sets is lit, not Bibliotheek. |
| Listener switches to Sets | The second item is Sets; the tiles show only what set mode can answer. |
| Listener on the phone | Nothing changes: Bladeren shows the same tiles as before. |

## Acceptance Criteria

1. The web sidebar has exactly three items: Home, Nummers or Sets, Bibliotheek.
2. Afspeellijsten, Favorieten, Geschiedenis, Dagelijkse mixen, Memories, Luisterstatistieken,
   Wrapped and every browse page (Artiesten, Albums, Genres, Labels and the others) are tiles on
   the Bibliotheek page.
3. The Bibliotheek page shows the same tiles in the same order as the phone's Bladeren tab.
4. Bibliotheek is lit on every page reached from its tiles, and on artist, album, genre, label and
   playlist pages.
5. The genre list in the sidebar does not change.
6. Every page keeps its own address, so old bookmarks still work.

## Open Questions / Not Yet Decided

- Listening statistics and Wrapped could share one Statistieken page with a sidebar item of its
  own. Deferred: the listener tries the three-item sidebar first and decides after that.
