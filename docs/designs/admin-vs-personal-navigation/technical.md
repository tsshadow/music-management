# Where A Screen Lives — Technical Design

See [functional.md](functional.md). Web frontend only (`services/frontend`), which the phone app
loads too. No backend change.

## Data Model

None. The settings stay where they were stored:

- LMS user settings (`/rest/getUser`, `/rest/updateUser`). LMS changes only the fields a request
  names (`handleUpdateUserRequest`), so Account and Weergave each save their own fields.
  `settings/lmsUserSettings.js` reads and writes a named subset.
- Browser stores in `store.js` (sort options, demo mode).
- The Kotlin preferences behind `platform.system` (Dit apparaat).

## API Contract

No change. Account uses two endpoints that already accept a user's own account:

- `POST /api/scrobble/import/listenbrainz` with `{username, lb_username?}`: 403 for someone else's
  history unless admin (`_may_write_history_for`).
- `GET /api/scrobble/import/latest`: an admin gets every account's imports, a user only their own.
  Account filters on its own user name, so an admin sees only theirs there too.

## Frontend

- `router.js`: `SETTINGS_TABS = ["account", "general", "device", "about", "help"]`, plus
  `SETTINGS_TAB_ALIASES = {advanced: "account"}` applied when a path is parsed and when a stored
  tab is read.
- `lazyViews.js`: `settingsTabs` gets `account` (`settings/AccountSettings.svelte`), loses
  `advanced`. `visibleSettingsTabs(native, admin)` shows `device` when native, or when `admin` or
  demo mode is on.
- `SettingsSidebar.svelte`: the tabs `about` and `help` sit under the heading "Over en hulp".
- `settings/DemoModeSetting.svelte`: the demo-mode row, used by `DeviceSettings.svelte`. In a
  browser, `DeviceSettings` renders only that row.
- `settings/ListenBrainzImport.svelte`: the own-history import form, used by Account.
- `navigation.js`: the `downloads` entry keeps its id; its label key is `nav.downloads` with the
  new text.
- `management/ManagementSidebar.svelte`: label keys only.
- `RadioView.svelte`, `DailyMixesPage.svelte`: a link that sets `activeManagementTab` and
  `activeView = 'management'`, behind `hasPermission`.
- `TopBar.svelte`: the badge and the amber line while `activeView === 'management'`.

## Cross-App Impact

The phone app shows the same web bundle, so it gets the change with the next APK that bundles it
(`web_release_needs_app_bump`: the release bumps muma-mobile). The Kotlin code reads no label and
no settings tab id.

## Technical Acceptance Criteria

1. `router.test.js`: `/settings/advanced` parses to the `account` tab.
2. `settingsNavigation.test.js`: the sidebar order and the Over en hulp heading; the device tab on
   the web for an admin only.
3. `accountSettings.test.js`: password change (moved from `advancedSettings.test.js`), the save
   sends only the Account fields, the import posts the own user name.
4. Every new label exists in `nl.json` and `en.json`.

## Related Docs

- [docs/styleguide.md](../../styleguide.md), section "Where a screen lives".
- Issue #274.
