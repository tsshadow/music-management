# Car Mode Removal — Functional Design

## Overview

The phone app had a separate driving screen ("Carmodus"). It opened by itself when the phone was in
the car: Android Auto, a Bluetooth device marked as the car, or the manual switch. It showed four mix
tiles, a big microphone, the title and artist, the transport buttons and five stars.

The screen did not earn its place. It showed less than Now Playing (no album, no year, no label), the
transport is already on the steering wheel, the car display and the notification, and with Android
Auto it covered the phone while the car display already offered more. The only part that did
something the rest of the app did not offer at arm's length was the microphone.

This change removes the driving screen and puts a microphone button on Now Playing. The app still
knows when it is in the car, because a listen is labelled with where it happened.

## User Stories

- As a listener in the car, I want the phone to keep showing the normal app, so that I see album and
  year when I glance at it.
- As a listener in the car, I want a microphone button on Now Playing, so that I can ask for music by
  voice without looking for the Search tab.
- As a listener, I want my listens in the car still labelled as car listens, so that my statistics
  stay correct.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| The phone connects to Android Auto or to a Bluetooth device marked as the car | Nothing opens on the phone. No "Car mode" notification appears. |
| The manual "in the car" switch is turned on | Listens are labelled as car listens. No screen opens. |
| Now Playing is open in the phone app | A microphone button is in the row under the transport. A tap closes Now Playing and opens the voice screen. |
| Now Playing is open in a browser tab | No microphone button. |
| The profile menu on the phone | There is no "Carmodus" entry. |
| Settings > Device > Car | The manual switch and the device choice stay. The row for "raise the screen automatically" is gone. |
| A listen plays while the phone is in the car | The listen is labelled as a car listen, as before. |

## Acceptance Criteria

1. Connecting the phone to the car never opens a screen or posts a notification.
2. Now Playing in the phone app has a microphone button that opens the voice screen.
3. Now Playing in a browser has no microphone button.
4. The profile menu has no car mode entry, and the help panel has no car mode topics.
5. Settings > Device > Car keeps the manual switch and the device choice, with text that says they
   label listens, and has no full-screen permission row.
6. A listen played in the car is still sent with the car as its source.

## Open Questions / Not Yet Decided

- None. Agreed with the owner on 2026-12-06.
