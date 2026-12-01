# Spotify Playlist Export — Functional Design

## Overview

A listener can copy a MuMa playlist to a playlist in their own Spotify account. MuMa looks up each
track on Spotify, puts the ones it finds in the Spotify playlist, and shows which tracks it did not
find. The library itself does not change, and Spotify gets only the search terms and the list of
Spotify tracks.

The export is a copy at one moment. Export the same MuMa playlist again and its Spotify playlist
gets the new contents. Nothing runs in the background between two exports.

Three kinds of list can be exported: a playlist, a dynamic playlist, and a song list with its
filters, such as a festival lineup ("Friction/2026/Bound by Noise"), a genre, a label or a year. A
lineup is a dynamic list over an array of artists: the names on the bill, with the filters you set
on the page. A dynamic playlist and a filtered list are exported as the tracks they show when you
press the button. MuMa remembers the list's definition with the export, so the next export of the
same lineup with the same filters updates the same Spotify playlist.

Expect gaps. The collection is mostly hardstyle and hardcore, and a large part of it is SoundCloud
and YouTube downloads: edits, bootlegs, premieres and live sets that are not on Spotify. Label
releases are usually on Spotify. Live sets, DJ sets, podcasts, interviews and previews are never
looked up. The section [Expected match rate](#expected-match-rate) has the numbers to measure before
this is built.

## User Stories

- As a listener, I want to export a playlist to Spotify, so that I can play it where MuMa is not
  available, such as a friend's car or a party with a Spotify speaker.
- As a listener, I want to see which tracks MuMa did not find, so that I know the Spotify playlist is
  not complete and can add a track by hand.
- As a listener, I want to check a doubtful match before it goes in, so that a wrong remix or a
  different song with the same name does not end up in my playlist.
- As a listener, I want the same cut of a track as in MuMa (the extended mix when my playlist has the
  extended mix), so that the Spotify playlist sounds like my own.
- As a listener, I want to choose per export if the Spotify playlist is private or public.
- As a listener, I want a correction I made once to stay, so that the next export of any playlist
  with that track uses it.

## Functional Flows

### Connect a Spotify account

| Situation | Observable outcome |
|---|---|
| You press "Exporteren naar Spotify" and no Spotify account is connected | The dialog says that MuMa needs access to your Spotify playlists and has a "Koppel Spotify" button. |
| You press "Koppel Spotify" | Spotify's own sign-in page opens. It asks if MuMa may create and change your playlists. MuMa never sees your Spotify password. |
| You allow it | You come back to MuMa. The dialog shows "Gekoppeld als <Spotify name>" and continues with the export. |
| You refuse on Spotify's page | You come back to MuMa with "Spotify-koppeling geannuleerd". Nothing is stored. |
| Your Spotify account is not on the app's user list | You come back with "Dit Spotify-account heeft geen toegang tot de MuMa-app op Spotify. Vraag de beheerder om je toe te voegen." |
| In the Android app | "Koppel Spotify" opens the sign-in page in the phone's browser. When you go back to the app, the dialog checks the connection again. |
| You press "Spotify ontkoppelen" in your account settings | MuMa deletes its access to your Spotify account. Playlists already on Spotify stay there. |
| You remove MuMa's access on Spotify's own website | The next export shows the "Koppel Spotify" button again. |

### Export a playlist

| Situation | Observable outcome |
|---|---|
| You open a playlist, or a dynamic playlist in Beheer > Playlists | A "Spotify" button sits next to the play button. |
| You open a song list: a lineup, genre, label, festival or year, with or without filters | A "Spotify" button sits in the filter bar. The default name is the list's title, for example "Friction/2026/Bound by Noise". |
| You press it | A dialog opens with the name (the MuMa name, which you can change) and a "Privé / Openbaar" choice. Private is the default. |
| You press "Zoeken op Spotify" | A progress bar shows "Track 37 van 120". Tracks MuMa looked up before come from memory and take no time. You can close the dialog: the search continues, and the dialog shows the result when you open it again. |
| The search is done | A summary: "98 van 120 gevonden, 4 om na te kijken, 18 niet gevonden". |
| No doubtful matches | "Playlist maken op Spotify" writes the playlist. The dialog shows a link that opens it in Spotify. |
| There are doubtful matches | The dialog lists them first, see [Check a doubtful match](#check-a-doubtful-match). You can also write the playlist at once: doubtful tracks then stay out. |
| A track is a live set, DJ set, podcast, interview or preview | Not looked up. It shows under "Niet gezocht: set of liveset". |
| A track is not on Spotify | It shows under "Niet gevonden", with artist, title and where it came from (label, SoundCloud, YouTube). "Kopieer lijst" copies the list as text. |
| A dynamic playlist | Exported as the tracks it holds now. A later change to its rules does not change the Spotify playlist until you export again. |
| A song list with filters (rating 2+, unrated included, sorted by release date) | Exported as the tracks the list shows with those filters, in that order, all pages and not only the ones loaded on screen. Versions folded together on the page are folded in the export too. |
| The same lineup exported again with other filters | A separate Spotify playlist: the list and its filters together are what "the same list" means. |
| You export a playlist that you exported before | The dialog says "Eerder geëxporteerd op 12 november" with the link. Writing replaces the contents of that same Spotify playlist, and the private/public choice and the name are applied again. |
| You deleted that Spotify playlist on Spotify | The export makes a new one. |
| Spotify is busy (too many requests) | The search waits as long as Spotify asks and continues. The progress bar says "Spotify vraagt om even te wachten". |
| Spotify cannot be reached | The search stops with "Spotify is niet bereikbaar". Tracks already found are remembered, so a retry continues where it stopped. |
| The playlist is someone else's private playlist | No Spotify button. |

### Which version goes in

| Situation | Observable outcome |
|---|---|
| Spotify has the same cut as MuMa (extended in MuMa, extended on Spotify) | That cut goes in. |
| "Original Mix" in MuMa and no mix name on Spotify, or the reverse | Counted as the same cut. |
| Spotify does not have the cut MuMa has | The best other cut in the order MuMa uses for its own "best version": pro, radio, edit, original, extended. The match shows "andere versie: Radio Edit" in the summary. |
| Words such as "Premiere", "Free Download" or "Out Now" in a download title | Ignored during the search. |

### Check a doubtful match

| Situation | Observable outcome |
|---|---|
| A doubtful match | One row with your track (artist, title, length) next to Spotify's best guess (artist, title, length, a link to listen on Spotify) and up to two other guesses. |
| You press "Klopt" | The track goes in, and MuMa remembers the match for every later export. |
| You pick another guess | That one goes in and is remembered. |
| You press "Niet op Spotify" | The track stays out, and MuMa does not ask about it again. |
| You paste a Spotify track link on a row, also on a "Niet gevonden" row | That track goes in and is remembered. |
| A track you corrected gets new tags (other artist or title) | Its match is looked up again at the next export. |
| You want to undo a "Niet op Spotify" | Paste the right Spotify link on the track's row in a later export. |

## Acceptance Criteria

1. Without a connected Spotify account, no playlist is written and the dialog offers "Koppel
   Spotify".
2. After connecting, the dialog shows the Spotify display name, and the account settings have
   "Spotify ontkoppelen".
3. Exporting a playlist of 20 label tracks that are on Spotify gives a private Spotify playlist with
   those tracks in the MuMa order, and the dialog links to it.
4. Choosing "Openbaar" gives a public playlist; exporting again with "Privé" makes it private.
5. Exporting the same playlist twice gives one Spotify playlist, with the contents of the second
   export.
6. A live set in the playlist is listed under "Niet gezocht" and no search is made for it.
7. An extended mix that is on Spotify as extended mix goes in as extended mix, not as radio edit.
8. A track whose only Spotify version is a radio edit goes in as the radio edit, marked "andere
   versie".
9. A match accepted, picked or pasted once is used in the next export of any playlist with that
   track, without a new search.
10. "Niet op Spotify" keeps a track out of every later export until a Spotify link is pasted for it.
11. The summary count ("N van M gevonden") equals the number of tracks in the Spotify playlist.
12. The export of a 200-track playlist that was exported before finishes within 10 seconds.
13. A dynamic playlist exports the tracks it shows at that moment.
14. The lineup "Friction/2026/Bound by Noise" with "2+ sterren" and "Zonder rating" exports the
    tracks the page lists with those filters, in the page's order.

## Expected Match Rate

No number is measured yet. The expectation, by where a track came from:

- Label releases (EPs root, imported promo releases): most are on Spotify. The ISRC in the file,
  when there is one, gives an exact match.
- SoundCloud and YouTube downloads: many are edits, bootlegs, mashups and premieres of tracks that
  appear on Spotify weeks later or never. A premiere that came out on a label later matches on
  artist and title.
- Live sets, DJ sets, podcasts: never looked up.

The measurement was decided on 2026-11-26: read-only, on production, with the lineup list
"Friction/2026/Bound by Noise" (2+ stars, unrated included, sorted by release date). Its first
rows mix label releases ("Kut Uptempo (Extended Mix)", "Summoning Ritual (Original Mix)"),
SoundCloud downloads and a SoundCloud bootleg ("THE DEVIL (ijgenweis Bootleg)"). The curator asked to build
and release at once, so the first export of that list after the release is the measurement. Its
report gives the counts per source, and they set the thresholds in the technical design.

## Open Questions / Not Yet Decided

None. The five decisions this design needed were made on 2026-11-26: a one-off export that can be
repeated, dynamic playlists and filtered song lists as a snapshot, the same cut as in MuMa first, private or public per
export, and the measurement on production with the sample above. Lineups are dynamic lists over an
artist array.
