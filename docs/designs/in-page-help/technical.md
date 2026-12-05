# In-Page Help — Technical Design

Implements [functional.md](functional.md). Frontend only (`services/frontend`). No backend, no
database, no API change.

## Data Model

### Text: locale keys, not Markdown

The article text lives in the locale files, next to the manual that is already there
(`help.<sectionId>` in `src/lib/i18n/locales/{nl,en}.json`). An article is new keys under
`help.pages`:

```json
"help": {
  "pages": {
    "management-labels": {
      "title": "Labels",
      "intro": "…",
      "sections": {
        "search": { "title": "Zoeken", "body": "…" },
        "columns": { "title": "Kolommen", "body": "…" }
      }
    }
  }
}
```

Why keys and not Markdown files:

- `tests/unit/localeFiles.test.js` already fails when an `en` key has no `nl` key. Parity of the
  articles is then free.
- Sallands and Brabants fall back to Dutch per key (`src/lib/i18n/index.js`), with no extra code.
- No Markdown renderer and no `{@html}`. A body is plain text, split on blank lines by the existing
  `paragraphsOf` (`src/lib/help.js`). A paragraph whose lines all start with `- ` renders as a
  list. That is the only markup.

An article id has no dot (`management-labels`), because `$t` splits a key on dots
(`src/lib/i18n/index.js`). A test checks the ids.

### Registry: `src/lib/help.js`

`HELP_SECTIONS` (the manual) stays as it is. Two additions:

```js
/** One article per page. `sections` is the order; text is under help.pages.<id>. */
export const HELP_PAGES = [
  { id: "management", admin: true, sections: ["what", "groups", "everyone"] },
  { id: "management-labels", admin: true,
    sections: ["what", "search", "columns", "paging", "open", "prefixes", "genreRules"] },
  { id: "management-genre-curation", admin: true,
    sections: ["decisions", "queue", "advice", "genres", "rules"] },
  { id: "management-sources", admin: true, sections: ["what", "tempo", "coverage"] },
  { id: "management-source", admin: true,  // one article for the per-source tabs
    sections: ["add", "list", "pause", "checkNow", "timing"] },
];

/**
 * The help target for where the reader is: a page id, `manual-<section>` or `index`.
 * Pure, so a test can walk every view and tab.
 */
export function helpFor({ view, managementTab } = {}, reader = {}) { … }
```

`helpFor` builds a list of candidates and returns the first one that exists for the reader
(`helpTargetExists`). The last resort is the index.

1. `view === "management"`: the tab's page from `MANAGEMENT_TAB_PAGES` (`sources-youtube`,
   `sources-soundcloud` and `sources-telegram` give `management-source`), then `management`, then
   the manual section `manual-management`.
2. Any other view: its kind (the part before `:`) in `VIEW_PAGES` gives a page. `label-edit`
   opens from Labels, so it gives `management-labels`; `genre-edit` gives
   `management-genre-curation`.
3. The kind in `VIEW_SECTIONS` gives a manual section (`manual-<section>`). That map is the one
   list a new view joins. `mix-<n>` counts as `daily-mixes`.
4. Anything else gives the index.

`NO_HELP_VIEWS` (`car`, `login`, `setup`) lists the views without help.

The `admin` and `native` filters of `sectionsFor` apply to `HELP_PAGES` too: a page the reader may
not read resolves as if it did not exist.

### State: `src/lib/help/helpState.js`

A writable store `helpPanel`: `null` when closed, else `{ id, anchor }` where `id` is a resolved
target from `helpFor` or an explicit article id.

- `openHelp(id?, anchor?)`: an id the reader may not read, or no id, resolves from the current
  view stores. Does nothing in `NO_HELP_VIEWS` or while `activeModal` is set. A panel that is
  already open moves to the new article with `replaceState`, so it never adds a second entry.
- `closeHelp()`: returns a promise that settles after its `history.back()` is handled (or after
  400 ms), the same as `closeNowPlaying`. A link in an article awaits it and then navigates.
- `closeHelpAfterBack()` for `popstate`, `dropHelp()` for a view change under the panel.
- `HelpPanel` drops the panel when `activeView`, `activeManagementTab` or `activeSettingsTab`
  changes, without touching history: going back would undo that change.

## Components

| Component | Purpose |
|---|---|
| `src/lib/help/HelpButton.svelte` | The `?` button in `TopBar.svelte`, next to `ProfileButton`. One place covers every view, phone and desktop. Touch target 44 px (`docs/styleguide.md`). Hidden in the same views where `openHelp` does nothing. |
| `src/lib/help/HelpLink.svelte` | A small `?` beside one control. Props `id` and `anchor`. Calls `openHelp(id, anchor)`. |
| `src/lib/help/HelpPanel.svelte` | Mounted once in `App.svelte`. Desktop (wide layout): a sheet at the right, `w-[28rem]`, `z-[44]`, over a `bg-black/30` backdrop; a click on the backdrop closes it. The page under it stays mounted, so a typed search survives. Phone: full screen with a header (back arrow, title). `role="dialog"`, `aria-modal`, `aria-labelledby` the title, focus moves to the title on open and back to the opener on close. Scrolls the `anchor` section into view. Holds the keyboard listener. |
| `src/lib/help/HelpArticle.svelte` | Renders one target: a page article (title, intro, section chips, sections with `id="helppanel-<anchor>"`), a manual section with a button to go there, or the index (help per page, then the manual). Used by `HelpPanel` only. |

`settings/Help.svelte` keeps the manual and adds a "Help per page" list from `HELP_PAGES`,
filtered for the reader. Each row opens the panel.

Colors and spacing use the existing tokens (`bg-muma-spotify-panel`, `text-muma-spotify-text`,
`bg-brand`). Per AGENTS.md rule 15 the panel goes into `docs/styleguide.md` in the same MR, before
the component.

## Keyboard

One `keydown` listener on `window`, in `HelpPanel.svelte` (`<svelte:window>`), tested by
`isHelpKey` in `helpState.js`:

- `F1`: `preventDefault()`, then `openHelp()`. A second F1 while the panel is open closes it.
- `?`: only when `event.key === "?"`, no Ctrl, Alt or Meta, `!event.isComposing`, and the target
  is not an `input`, `textarea`, `select` or `[contenteditable]`. Then `openHelp()`.
- `Escape`: closes the panel if it is the top layer. A modal handles its own Escape first.

## Back and History

Two paths, as for Now Playing:

- Browser history. `openHelp` pushes one entry with `?help=<id>` and the anchor as the hash, and
  raises `pushedHistoryEntries`. The `popstate` handler in `App.svelte` checks `helpPanel` right
  after the `nowPlayingOpen` branch: if open, close it and consume the entry. `closeHelp` from the
  close button or Escape calls `history.back()` when it pushed the entry, so the stack stays
  balanced.
- Shell Back (`handleShellBack`, synchronous, 350 ms window). The panel check goes right after the
  `car` check and before the modal check: a modal cannot open over the panel because `openHelp`
  refuses while a modal is open, and the panel is above the drawer and the queue.

The path effect in `App.svelte` compares paths only, so it leaves `?help=` alone. When the view
changes the panel closes first (see State), so a new path never carries a stale query.

Deep link: after `applyState(pathToState(location.pathname))` in `onMount`, read
`URLSearchParams(location.search).get("help")` and `location.hash` (`helpLinkOf`).
`openHelpLinkWhenReady` waits until `isAdmin` is true or false: it is null until the account
loads, and an admin article checked before then would look forbidden. If the id exists for this
reader, the panel opens without a new history entry. If not, `replaceState` drops the query.

## Content Rules

- An article states what the code does today. Before a section about a search or a button goes
  in, check the backend. Example: the Labels search is a substring match on the label name
  (`WHERE l.name LIKE '%q%'` in `services/music_manager/routers/curation.py`, `list_labels`), with
  no operators. The page asks 100 rows at a time. The article says that and nothing more.
- Plain words, short sentences, second person. English per `writing.md`, Dutch in the same voice.
- A UI change that makes an article wrong updates the article in the same MR. A new checklist line
  in `.gitlab/merge_request_templates/Default.md`, "A help article that this change makes wrong is
  updated", is the reminder. No test can check prose.

## Rollout

1. This MR set: `helpFor`, the store, the four components, keyboard, Back and deep link, the
   "Help per page" list, and the articles `management`, `management-labels`,
   `management-genre-curation`, `management-sources` and `management-source`. `HelpLink` on the
   Labels search box.
2. Articles for Config, Artist curatie, Label voorstellen and Users. Then listener pages that need
   more than their manual section.
3. Search in the help index, short tooltips that link to a section, and a "what's new" article
   built from the release notes.

## API Contract

None. No endpoint is added or changed.

| Endpoint | Request | Response | Error cases |
|---|---|---|---|
| — | — | — | — |

## Cross-App Impact

- `services/muma-mobile` bakes the web bundle into the APK. The panel reaches phones only with an
  app release that has a new `versionCode`. The shell Back path above is what makes the gesture
  close the panel there.
- Android Auto has no web view: nothing changes there.

## Technical Acceptance Criteria

1. `helpFor` returns a target for every view in `router.js`, every tab in `MANAGEMENT_TABS` and
   every tab in `SETTINGS_TABS`, for an admin and for a listener. A test walks all of them and fails
   on a target that does not exist. A new tab or view with no rule fails the test until it gets an
   article or a deliberate fallback.
2. Every `HELP_PAGES` entry has `title`, `intro` and each listed section's `title` and `body` in
   `nl.json` and `en.json` (test in `tests/unit/help.test.js`). `localeFiles.test.js` keeps the two
   files equal.
3. A test reads every `.svelte` file under `src/` and checks that each literal
   `<HelpLink id="…" anchor="…">` names an existing page and section.
4. A listener's `helpFor` never returns an `admin` page, and the "Help per page" list does not show
   one.
5. Keyboard: F1 opens and `preventDefault` is called; `?` in an `input` does not open; `?` on the
   body opens; Ctrl+`?` does not open; no key opens the panel while `activeView` is `car` or a modal
   is set.
6. Back: with the panel open, one `popstate` closes it and leaves `activeView` and the tab
   unchanged; `handleShellBack()` returns `true` and closes it; a second shell Back behaves as
   without the panel.
7. Closing with the close button or Escape leaves `history.length` net unchanged since the open.
8. Deep link: loading `/management/labels?help=management-labels#search` as an admin opens the
   panel at `help-search`; as a listener, or with an unknown id, the panel stays closed and the
   query is removed.
9. A Labels search typed before the panel opens is still in the box after it closes (component
   test on `Management.svelte` with the panel mounted).
10. `scripts/test/frontend-unit.sh` passes, coverage thresholds in `vite.config.js` unchanged or
    higher.

## Related Docs

- [docs/designs/i18n/](../i18n/) — locale files and fallback.
- [docs/designs/admin-vs-personal-navigation/](../admin-vs-personal-navigation/) — Beheer and its
  tabs.
- [docs/styleguide.md](../../styleguide.md) — tokens and touch targets.
