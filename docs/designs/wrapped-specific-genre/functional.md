# Wrapped Counts the Most Specific Genre — Functional Design

## Overview

The Wrapped cards "Top genres" and "Seasons" count each listen once for its most specific genre.
A track tagged Uptempo Hardcore also has the tag Hardcore, because Uptempo Hardcore is a subgenre
of Hardcore. When Wrapped counted both, the parent always had at least as many listens as its
subgenre, so it won every season for a listener who plays almost only uptempo.

Measured on production for one listener in 2026: Hardcore won all four seasons (4,317 listens in
autumn). Counted by the most specific genre, Uptempo Hardcore wins three seasons (2,486 in autumn)
and Bouncy Uptempo wins winter.

The subgenres come from the genre hierarchy that curators already keep in Beheer. The feeds use
the same rule.

## User Stories

- As a listener of a subgenre, I want Wrapped to name that subgenre, so that it shows what I
  actually play and not the family it belongs to.

## Functional Flows

| Situation | Observable outcome |
|---|---|
| A track has Uptempo Hardcore and Hardcore | The listen counts for Uptempo Hardcore only. |
| A track has Bouncy Uptempo and Hardcore, without Uptempo Hardcore | The listen counts for Bouncy Uptempo only: the rule follows the whole chain. |
| A track has only Hardcore | The listen counts for Hardcore. |
| A track has Hardstyle and Techno, which are not related | The listen counts for both, as before. |
| A curator adds or removes a subgenre link | Open periods use it on the next computation; closed periods after "Refresh". |

## Acceptance Criteria

1. In "Top genres" and "Seasons", no genre gets a listen from a track that also has one of its
   subgenres.
2. A listen of a track with two unrelated genres still counts for both.
3. The Stats page (Luisterstatistieken) is unchanged: it still counts a listen for every genre.
4. "New genres" is unchanged: a genre heard for the first time is new, whether or not it is a
   parent.
5. The first time a stored Wrapped tab is opened after the release, it is computed again, also
   for closed periods.

## Open Questions / Not Yet Decided

- None.
