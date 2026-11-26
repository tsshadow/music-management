# Lineup Match Per Artist — Functional Design

## Overview

A festival lineup is a list of artist names. A lineup page shows the tracks of those artists. The
page compares each name with the whole artist credit of a track, so a track by "Invaderz,
Cardination, MC Pez" does not show on a lineup that lists "Invaderz". A collaboration is a large
part of a hardstyle and hardcore collection, so the lineup pages show fewer tracks than the
festival played.

After this change, a track shows on a lineup when one of its artists is on that lineup. The whole
credit still matches too, so the lineup files that already list a collaboration as one line keep
working.

## User Stories

- As a listener, I want a lineup to include the collaborations of the artists on it, so that the
  lineup page has the tracks those artists played.
- As a curator, I want to type the bill as the festival prints it, so that I do not have to add
  every collaboration of every artist by hand.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| The lineup lists "Invaderz", a track is by "Invaderz, Cardination, MC Pez" | The track shows on the lineup |
| The lineup lists "Invaderz", a track is by "Invaderz" | The track shows on the lineup (as before) |
| The lineup lists "Angerfist & Outsiders", a track has that whole credit | The track shows on the lineup (as before) |
| The lineup lists "Invaderz", a track has Invaderz as remixer only | The track does not show |
| The lineup lists "Cardination", the same collaboration | The track shows on that lineup too |
| A curator pastes a bill and clicks "Controleren" | A line that names one artist of a collaboration counts as matched |

## Acceptance Criteria

1. The Invaderz lineup shows "Heatwaves" by Invaderz, Cardination and MC Pez.
2. A track shows once on a lineup, also when two of its artists are on that lineup.
3. A lineup file that lists a whole collaboration credit shows the same tracks as before.
4. A remix shows on the lineup of its main artists, not on the lineup of its remixer.
5. "Controleren" reports a line as matched when it names an artist of the library, also when that
   artist only has collaborations.

## Open Questions / Not Yet Decided

- Remixers stay out: a remix belongs to the lineup of its main artists. If a remixer's lineup must
  include the remixes, that is one more link type in the same query.
