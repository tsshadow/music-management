# Car Mode Removal — Technical Design

Functional design: [functional.md](functional.md).

## Data Model

No database change. Three device settings stay, with a new meaning in their labels only:

| Setting (`Settings.kt`) | Meaning now |
|---|---|
| `carModeManual` | The manual "in the car" switch: plays count as car plays. |
| `carModeDevices` | Bluetooth addresses that count as the car. |
| `carModeDevicesChosen` | Whether the user picked the devices, so `CarPresence` does not re-fill them. |

The keys keep their names, so a phone that set them before keeps its choice.

## What is removed

Web player (`services/frontend`):

- `CarModeView.svelte`, `carMode.js`, the `car` lazy view, the `car` route in `router.js` and
  `shellRoutes.js`, and the "Carmodus" entry in `ProfileButton.svelte`.
- The `carConnected` subscription and `carState()` read in `App.svelte`, and the back-press and
  deep-link branches for the car screen.
- From the platform interface: `system.carConnected`, `system.carState` and
  `system.requestCarModeFullScreenPermission`, in both shells.
- The full-screen permission row in `DeviceSettings.svelte` and the `help.car` and
  `help.carMode` sections.

App (`services/muma-mobile`):

- `car/CarModeSession.kt`, `car/CarModeNotifier.kt`, `car/MixSeed.kt` and the
  `ic_menu_car_mode` drawable and `car_mode.*` strings.
- `CapacitorActivity.watchCarPresence()`, `ROUTE_CAR` and the `EXTRA_OPEN_CAR_MODE` route.
- `MumaSystemPlugin`: the `carConnected` event, `carState`, `requestCarModeFullScreenPermission`
  and `carModeFullScreenGranted` in `getSettings`.

## What stays

- `CarPresence`, `CarConnectionWatcher`, `BondedDevice` and `BluetoothIntentReceiver`'s presence
  calls. `CarPresence` ORs projection, a marked Bluetooth device and the manual switch.
- `setKeepScreenOn`, with its lock-screen flags. The split-screen player uses `keepOn`.
- `platform.player.next`/`previous`: the native transport and the jam host use them.

## Scrobble source

`Scrobbler` read `CarModeSession.inCar`, which `CapacitorActivity` updated while it collected
presence. It now reads `CarPresence.isInCar.value`. The answer is the same while the activity
runs. With Android Auto alone, when no activity runs, a play is now labelled as a car play, where
before it was labelled as a phone play.

## Microphone on Now Playing

`NowPlaying.svelte` takes `voiceAvailable` (default `false`). `Player.svelte` passes
`platform.speech?.supported === true`, the same test the Search tab uses. The button sits first in
the actions row, in `text-brand`, and calls `navigate('voice')`: Now Playing closes, then the voice
view opens.

## Notification channel

A phone that had the old screen keeps its `car_mode` notification channel in the system settings.
`CapacitorActivity.onCreate` deletes it (`OLD_CAR_MODE_CHANNEL_ID`). Deleting a channel that does
not exist does nothing.

## API Contract

No REST change. The web-to-app bridge loses three members (above). The web bundle and the APK ship
together (the APK bakes the bundle), so no installed app has the new bundle with the old plugin, or
the other way round. A system-held `PendingIntent` from the old notification still opens the app;
its extra is ignored and the app opens on its normal screen.

## Cross-App Impact

Frontend and `muma-mobile` change in the same commit. The next app release carries the bundle.
Android Auto is not changed.

## Technical Acceptance Criteria

1. `npm run lint`, `svelte-check`, the vite build and `vitest` pass.
2. `nowPlaying.test.js` covers the microphone with and without speech support.
3. `shellRoutes.test.js` sends the old `car` route home.
4. `android-unit.sh`, ktlint, detekt and Android lint pass.

## Related Docs

- [docs/designs/universal-ui/](../universal-ui/technical.md): where the web car screen came from.
- [docs/designs/car-rating-state/](../car-rating-state/technical.md): the Android Auto rating
  button, not changed.
