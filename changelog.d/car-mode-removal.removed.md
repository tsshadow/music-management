- **The phone's car mode screen is gone; Now Playing has a microphone instead.** The driving screen
  opened by itself on Android Auto, a Bluetooth device marked as the car, or the manual switch. It
  showed less than Now Playing (no album, no year) and covered the phone while the car display
  already offered more. Nothing opens in the car any more, and the "Carmodus" menu entry, the
  "Car mode" notification and the full-screen permission row in Settings > Device are removed.
  The microphone button now sits in the row under the transport on Now Playing, wherever the phone
  has speech recognition. The car settings stay: a listen in the car is still sent with the car as
  its source. `platform.system.carConnected`, `carState` and `requestCarModeFullScreenPermission`
  are removed from the web-to-app bridge, together with the app's matching plugin methods. Design:
  `docs/designs/car-mode-removal/`.

<!-- release notes -->

- **Car mode is gone; Now Playing has a microphone.** Connecting the phone to the car no longer
  opens a separate screen. The normal app stays, with album and year. Tap the microphone on Now
  Playing to ask for music by voice. Listens in the car still count as car listens.
