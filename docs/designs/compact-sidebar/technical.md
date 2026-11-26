# Compact Sidebar — Technical Design

Implements [functional.md](functional.md).

## Data Model

None. The folding library group stored its state in `localStorage` key
`muma_sidebar_library_open`; nothing reads that key now, and a stale value is harmless.

## API Contract

None. Only the frontend changes.

| Endpoint | Request | Response | Error cases |
|---|---|---|---|
| — | — | — | — |

## Cross-App Impact

Frontend only (`services/frontend`). The phone layout does not render the sidebar, so the app
shows no change apart from the help text.

- `navigation.js` gets `LIBRARY_PAGE_SECTION` (`id: "browse"`, label `sidebar.library`). The
  existing `browseSections(mode, platform)` stays the one list of tiles.
- `Sidebar.svelte` renders Home, `MODE_SECTIONS[mode]` and `LIBRARY_PAGE_SECTION`. Bibliotheek is
  active when `phoneTabForView(view) === "browse"` and `modeForView(view) === null`, the rule the
  phone uses to keep its Bladeren tab lit, minus the songs and sets lists.
- `LibraryPage.svelte` is the `browse` view at `md` and up: a heading, `RecentPlacesRow` and
  `BrowseGrid`. Below `md`, `MobileSearchView` renders the same view, as before.
- `BrowseGrid` uses an auto-fill grid from `md` up (tiles of at least 180 px).

## Technical Acceptance Criteria

1. `tests/unit/sidebar.test.js`: the sidebar lists Home, Nummers, Bibliotheek in that order and
   none of the pages that moved; Bibliotheek navigates to `browse`; it has `aria-current="page"`
   on `browse`, `labels`, `starred`, `album:42` and `wrapped`, and not on `songs`.
2. `tests/unit/navigation.test.js`: in both modes the sidebar's Bibliotheek leads to the page
   whose tiles equal `browseSections(mode)`, read from the rendered DOM.
3. `tests/unit/libraryPage.test.js`: the page has a level-1 heading Bibliotheek and a tile for
   every page that left the sidebar.
4. `tests/browser/lazy-views.spec.js`: the statistics page is reached through Bibliotheek.

## Related Docs

- [docs/styleguide.md](../../styleguide.md), Navigation.
- [docs/designs/admin-vs-personal-navigation/](../admin-vs-personal-navigation/functional.md).
