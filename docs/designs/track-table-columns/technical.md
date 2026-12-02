# Track Table Columns - Technical Design

Implements [functional.md](functional.md). The change is in the web frontend only
(`services/frontend`). The app shows the same bundle, so it gets the change with its next build.

## Data Model

No database change. Two stored values:

| Value | Where | Shape |
|---|---|---|
| Hidden columns | account setting `trackListHiddenColumns` in the `frontend` blob, through `accountSetting()` in `store.js` | array of column keys, default `[]` |
| Column widths | `localStorage` key `muma.trackListWidths`, read and written in try/catch | object `{ columnKey: pixels }`, default `{}` |

A list of hidden columns, not of shown ones, so a column added later is on for every account.

The sort is component state in `TrackList.svelte` and is not stored. It resets when the `tracks`
prop gets a new first row or a shorter array (a new list or a reload), and stays when rows are only
added at the end (a next page).

## Module: `trackTableColumns.js`

Pure functions, so the logic is tested without a component:

- `COLUMNS`: one entry per optional column: key (`index`, `album`, `genres`, `date`, `plays`,
  `rating`), i18n label key, standard width, container breakpoint class, `sortValue(track, ctx)`.
  Title and duration have a `sortValue` too, but are not in the chooser.
- `nextSort(current, key)`: ascending, then descending, then `null`. `index` always gives `null`.
- `sortTracks(tracks, sort, ctx)`: returns a new array with a stable sort. Empty values (`null`,
  `undefined`, `''`) go last in both directions. Text compares with
  `Intl.Collator(locale, { numeric: true, sensitivity: 'base' })`. `ctx` has the locale, the
  rating lookup (`ratingFor` from `ratings.js`, so a star you just set counts) and `showDate`.
- `clampWidths(widths, tableWidth, minTitle = 200)`: drops unknown keys and keeps each width
  between 48 pixels and what leaves the title its minimum.

Sort values: title `track.title`, album `track.album`, genres the first `genreSegments` name, date
`track.listenedAt` when `showDate` is set, else the date `preferredReleaseDate` picks, plays
`track.globalPlayCount`, rating the lookup, duration `track.duration`.

## Component Changes

- `TrackListHeader.svelte` (new): the `<thead>` row, with the sort buttons, the resize handles and
  the gear. `TrackList.svelte` is 848 lines and does not take the header logic as well.
- `TrackListColumnsDialog.svelte` (new): checkboxes on `Modal.svelte`, writes
  `trackListHiddenColumns`.
- `TrackList.svelte`: renders `sortedTracks` in place of `tracks`, and a cell only when its column
  is not hidden. A heading is a `<button>` with `aria-sort` on the `<th>`. Widths go on the `<th>`
  as an inline `width` style. The container breakpoint classes stay, so a column still needs room
  to show.
- Play while sorted: `playTrack` passes `sortedTracks` and `continuation: null` to `startQueue`.
- Move buttons (`moveTrack`) are not rendered when `playlistId` is set and a sort is active.
- `isQueue`: no sort buttons, no gear, no handles.
- Resize: pointer events on a handle, only when `matchMedia('(pointer: fine)')` matches. The width
  is written to `localStorage` on `pointerup`, not on each move. The handle is focusable
  (`role="separator"`, `aria-orientation="vertical"`, `aria-valuenow`) and takes the arrow keys.
- Hint line under the header when a sort is active and `continuation` is set, i18n key
  `trackList.sortLoadedOnly`.

New i18n keys in `nl` and `en`: sort labels for screen readers, the dialog title and text, the hint.

## API Contract

No endpoint change. The hidden columns use the existing
`PATCH /api/users/{id}/settings/frontend` through `accountSetting()`.

| Endpoint | Request | Response | Error cases |
|---|---|---|---|
| none | | | |

## Cross-App Impact

Frontend only. MuMa Mobile shows the web bundle, so the phone gets it with the next app version
bump. The phone layout has no header row, so nothing changes there.

## Style Guide

Before the code: add to `docs/styleguide.md` the sort arrow (heading color, 12 pixel chevron after
the label), the resize handle (4 pixel hit area, 1 pixel `white/20` line on hover) and the gear
(same size and color as the other header icons).

## Technical Acceptance Criteria

1. `nextSort` cycles `null`, `asc`, `desc`, `null`; `index` always gives `null`.
2. `sortTracks` keeps empty values last for `asc` and `desc`, and is stable for equal values.
3. `sortTracks` puts "Track 2" before "Track 10" and treats "abc" and "ABC" as equal.
4. `sortTracks` on `date` uses `listenedAt` when `showDate` is true.
5. `clampWidths` never leaves the title under 200 pixels and drops unknown keys.
6. Component test: a click on the album heading sorts the rows and sets `aria-sort`; a third
   click gives the prop order.
7. Component test: a new `tracks` prop with another first row clears the sort; a longer array with
   the same rows at the start keeps it.
8. Component test: with `playlistId` and a sort, no move buttons; without a sort, move buttons.
9. Component test: with `isQueue`, no sort buttons and no gear.
10. Component test: a column in `trackListHiddenColumns` has no `<th>` and no `<td>`.
11. Component test: playing a row of a sorted list calls `startQueue` with the sorted array and
    `continuation: null`.
12. A broken or missing `localStorage` gives the standard widths and no error.

## Related Docs

- [list-continuation](../list-continuation/technical.md): the paged lists and `startQueue`.
- [account-settings-merge](../account-settings-merge/technical.md): the per-key `frontend` settings.
- [library-search-sort](../library-search-sort/technical.md): the server-side sort of the search API, which this
  design does not change.
