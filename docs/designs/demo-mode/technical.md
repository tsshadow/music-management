# Demo Mode — Technical Design

Implements [functional.md](functional.md). Frontend only (`services/frontend`).

## Data Model

No server tables. One device setting in `localStorage`: `lms_demo_mode` (`true`/`false`), the
`demoMode` store in `src/lib/store.js`.

The stores `lms_current_track`, `lms_playlist` and `lms_active_view` are persisted with the option
`keepReal`: while demo mode is on, `persist()` does not write them. At start-up `installDemoMode()`
makes up the names in the copies in memory. The device therefore never stores a made-up name, and
switching demo mode off gives the real queue back.

## API Contract

No endpoint changes. `src/lib/demoMode.js` wraps `globalThis.fetch` once at start-up (`main.js`).
With demo mode off the wrapper calls the real `fetch` and changes nothing.

With demo mode on:

| Direction | URL | What changes |
|---|---|---|
| Request | every URL | Made-up names in the path, the query and a JSON body go back to the real ones (`realUrl`, `deanonymize`). |
| Response | `/rest/` and `/api/`, JSON only | Names are made up by key (`anonymize`). A new `Response` without `content-length` and `content-encoding`. |
| Response | `/api/auth`, `/api/config`, `/settings/`, and the Subsonic calls `ping`, `getUser`, `getLicense`, `getOpenSubsonicExtensions` and `getScanStatus` | Unchanged, so settings and the login stay real. |

How a key decides the kind of name:

- Ids, counts, URLs, dates, durations and paths to images are never changed.
- `genre`, `tag`, `station`, `mood` and `stage` stay real.
- `artist`, `label`, `festival`, `podcast`, `playlist`, `user`, `path`, `album` and `title` keys give
  their own kind. An album and a track title share the kind "work", so an album and the `album` field
  of its songs get the same made-up name.
- A bare `name` takes the kind of its parent key, else the kind the URL names.

A made-up name comes from a hash (FNV-1a) of the kind and the real name, so it is the same on every
page and after a reload. A second real name with the same made-up name gets a number. A reverse map
turns every made-up name back into the real one. Artist lists are made up name by name, and version
markers such as "(Extended Mix)" or "(X Remix)" keep their shape.

Covers: `restUrl()` returns `demoCover(id)` for `/rest/getCoverArt` and `getArtistImageUrl()`
returns `demoCover(name)`, an SVG data URL with a gradient and three circles (`src/lib/demoCover.js`).

## Cross-App Impact

None. LMS, music-manager and MuMa Mobile do not change, and the phone's native player keeps real names.

## Technical Acceptance Criteria

1. `fakeName` gives the same output for the same input after `resetDemoNames()`.
2. `realName(fakeName(kind, x)) === x` for whole names, artist lists, titles with a remixer and paths.
3. `anonymize` keeps ids, `coverArt`, years and genres of a Subsonic song.
4. `wrapFetch` sends real names in the URL and body and returns made-up names, except for the
   pass-through URLs.
5. While demo mode is on, `persist()` does not write a `keepReal` store.

Tests: `services/frontend/tests/unit/demoMode.test.js`.

## Related Docs

- [docs/styleguide.md](../../styleguide.md) for the settings switch.
