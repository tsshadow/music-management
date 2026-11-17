# Demo Mode — Functional Design

## Overview

Demo mode shows the web player with made-up names and generated cover art in place of the real
library. An admin switches it on for one device, then takes screenshots or shows the app to someone
without showing whose collection it is. The music itself still plays, and everything still works:
open an artist, play an album, rate a track.

Genres stay real, because a genre says nothing about the owner and the app is hard to judge without
them. Demo mode changes only what the web player shows. The server, the database and the other
devices see no difference.

## User Stories

- As an admin, I want to hide every artist, label, album, track and user name on my screen, so that
  I can share screenshots of the app.
- As an admin, I want the made-up names to stay the same between pages, so that the screenshots look
  like one library.
- As an admin, I want to switch demo mode off again and find my settings and favorites unchanged.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| An admin opens Settings > General | A "Demo mode" switch is there. Other users do not see it. |
| The admin switches demo mode on | The page reloads on the settings page. Artist, album, track, label, festival, podcast, playlist, folder and user names are made up. Covers and artist images are generated patterns. |
| The admin opens an artist with a made-up name | The page shows that artist's real tracks under made-up names. |
| The same real name shows on two pages | It has the same made-up name on both, also after a reload. |
| A track title has a version, such as "(Extended Mix)" | The version stays, the title around it is made up. |
| The admin marks a made-up label as a favorite | The real label is stored as the favorite. |
| The admin switches demo mode off | The page reloads with the real names. The current track and the queue are the real ones. |
| The phone app with the same account | Shows real names. The switch is stored per device. |

## Acceptance Criteria

1. Only an admin sees the switch, unless demo mode is already on on that device.
2. With demo mode on, no real artist, album, track, label, festival, podcast, playlist, folder or user
   name shows in the web player's lists, details, player bar or menus.
3. The signed-in user shows as "demo".
4. Genre names are the real ones.
5. Every link and button works the same as with demo mode off.
6. Favorites and settings saved in demo mode hold real names.
7. After demo mode is switched off, nothing on the device holds a made-up name.

## Open Questions / Not Yet Decided

- The Android notification, the lock screen and Android Auto keep real names: their data comes from
  the native player, not the web player. Decided with the requester: web player only.
- Station logos, free-text descriptions and file downloads stay real.
