# Jam - Functional Design

> Status: draft, 2026-12-02. The decisions below marked "agreed" were made by the owner on 2026-12-02.
> The open questions at the end are not agreed yet.

## Overview

A jam lets the people in one place share one queue. One device plays the music: the phone in the car,
or the web player on the PC at home. The other people join with a six-digit code or a QR code, on a
public page. They do not need a MuMa account. They see what plays, search for songs, add them to the
queue and control playback.

The jam replaces the sync button in the player. That button cycled through four modes (off, host,
remote, radio listener) on the play queue of one account. It worked only between devices of the same
account, and a remote erased the position of the host. MuMa Radio is not part of the jam: it stays on
the Radio page.

The model is Spotify Jam. In Spotify, the driver taps Jam on the Now Playing screen in Android Auto.
The car screen then shows a QR code, and passengers scan it with their own phones. Reviewers say that
the QR code is hard to scan in a car with glare and six people. MuMa therefore shows the code as six
large digits too, so that a passenger can type it.

## User Stories

- As a driver, I want to start a jam from Android Auto, so that my passengers can choose music without
  my phone.
- As a driver, I want to see the jam that I started in the car on my phone too, so that I can show the
  QR code or remove a guest when I stop.
- As a passenger, I want to join with a code and a nickname, so that I do not need an account or an
  app.
- As a guest, I want to search for a song and add it to the queue, so that it plays after the songs
  already in the queue.
- As a guest, I want to pause or skip, so that I do not have to ask the driver.
- As a host, I want to switch off playback control for guests, so that one guest cannot skip every
  song.
- As a host, I want to remove a guest or stop the jam, so that I keep control of my own account.
- As a host at home, I want to start a jam from the web player, so that visitors can add songs to the
  music that plays on my PC.

## Agreed Decisions (2026-12-02)

- Guests join without an account, on a public page, with a PIN or a QR code. They give a nickname.
- Guests can add songs and control playback (play, pause, next, previous) by default. The host can
  switch playback control off for the jam.
- Guests search only songs. Sets, live sets, podcasts, interviews and previews are not shown.
- The old sync button is removed in one change with the jam. There is no interim fix.

## What A Guest Can See And Do

- The song that plays: title, artist, cover, and the position.
- The queue: the next songs, and the nickname of the person who added each one.
- Search in the songs of the library, and add a result to the end of the guest songs.
- Remove a song that they added themselves, while it has not played.
- Play, pause, next and previous, when the host allows playback control.

A guest cannot hear the music through the public page. A guest cannot download a file, see a file path,
see the history or the playlists of the host, or open any other part of MuMa.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| The driver taps Jam on the Now Playing screen in Android Auto | A jam starts with the queue that plays. The car shows "Jam" in Browse with the code, for example "Jam 482 913", and the address to type. The music does not stop. |
| The driver opens the app on the phone during a jam started in the car | The player shows a jam bar. A tap opens the jam sheet with the QR code, the code, the guests and End jam. The phone does not start a second jam. |
| The host taps the Jam button in the player of the app or the web player | The jam sheet opens with a Start jam button. A tap starts the jam and shows the QR code and the code. |
| A passenger scans the QR code | The jam page opens in the browser and asks only for a nickname. |
| A passenger opens the address and types the code | The page asks for a nickname. With a wrong code it says "Code not found" and nothing else. |
| A guest adds a song | The song goes to the end of the guest songs, before the rest of the host queue. Within about two seconds it shows in the queue on the car, on the phone and on every guest page, with the nickname. |
| Two guests add a song at the same time | Both songs are added, in the order that the server got them. |
| A guest taps next | The next song plays on the car. A second tap from a slow phone that arrives late does not skip a second song. |
| The host switches off playback control | The guest pages hide play, pause, next and previous at once. Adding songs still works. |
| The driver skips a song with the button on the steering wheel | Every guest page shows the new song within about two seconds. |
| The host removes a guest | That guest page shows "You left the jam". The code still works for others. |
| The host taps New code | The old code and the old QR code stop working. Guests that joined stay in the jam. |
| The host taps End jam | Every guest page shows "The jam has ended". The music on the car plays on, with the queue as it is. |
| The phone in the car loses its connection for a short time | The guest pages show "Waiting for the host". Commands wait, and run when the phone is back within five minutes. |
| The phone stays offline for more than five minutes | The jam ends. |
| The host starts MuMa Radio or a live station during a jam | The app asks to end the jam first. |
| A jam runs for eight hours | The jam ends. |

## Acceptance Criteria

1. The player has no sync button with four modes. It has a Jam button that opens the jam sheet.
2. A jam can start from the Now Playing screen in Android Auto, from the player in the app and from the
   web player.
3. A jam started in the car shows on the phone of the same account, and the phone does not start a
   second one.
4. The car shows the six-digit code of the jam in Browse.
5. A person without an account can join with the code or the QR code and a nickname.
6. A wrong code gives the same message as an expired code. After five wrong codes in a minute from one
   address, the page asks to wait.
7. A guest can search songs only, and a search never shows a set, a live set, a podcast, an interview
   or a preview.
8. A song that a guest adds shows on every device in the jam within about two seconds.
9. A guest can play, pause and skip while the host allows it, and cannot when the host switched it off.
10. A late or repeated skip from a guest skips one song, not two.
11. A guest page never plays audio and never shows a download link or a file path.
12. End jam, the eight-hour limit, and five minutes without the host each end the jam on every guest
    page, and the music on the host plays on.
13. MuMa Radio and live stations are on the Radio page only, and not in the jam.

## Open Questions / Not Yet Decided

- Can Android Auto show the QR code itself? The plan shows the code as text in Browse, which every car
  shows. A QR image as the artwork of a Browse item is possible, but the car decides its size. Test it
  in the car before it is promised.
- The address that guests type: the domain of the installation plus `/jam`. Is a shorter address
  wanted, for example a separate subdomain?
- Can a guest add the same song twice? The proposal: no, a song that is already in the queue is refused
  with "Already in the queue".
- A limit per guest: the proposal is five songs that have not played yet.
- Does a song that a guest adds count as a listen of the host? The proposal: yes, it plays on the
  account of the host, the same as every other song.
- Voting and a request that the host must approve are not in the first version.
