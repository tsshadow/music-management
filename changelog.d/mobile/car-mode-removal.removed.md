- **Car mode is gone; Now Playing has a microphone.** The app no longer opens a driving screen or
  posts a "Car mode" notification when the phone is in the car, and deletes that notification
  channel on start. `CarModeSession`, `CarModeNotifier`, `MixSeed` and the plugin methods
  `carState` and `requestCarModeFullScreenPermission` are removed, with the `carConnected` event.
  `CarPresence` stays: the scrobbler now reads it directly, so a play counts as one in the car
  also when only Android Auto runs and no activity does. Design: `docs/designs/car-mode-removal/`.

<!-- release notes -->

- **Car mode is gone; Now Playing has a microphone.** Connecting the phone to the car no longer
  opens a separate screen. Tap the microphone on Now Playing to ask for music by voice. Listens in
  the car still count as car listens.
