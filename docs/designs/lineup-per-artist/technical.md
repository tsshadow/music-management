# Lineup Match Per Artist — Technical Design

Implements [functional.md](functional.md).

## Data Model

No schema change. The match uses two existing LMS tables: `track_artist_link` (one row per track,
artist and role) and `artist` (`name`). The muma tagger writes the ARTIST tag as a list, so a
collaboration has one `track_artist_link` row of type `Artist` (0) per name.

`Track::find_advanced` (`src/libs/database/impl/objects/Track.cpp`) builds the lineup condition from
`FindParameters::allowedArtists`. The condition becomes:

```sql
AND (LOWER(t.artist_display_name) IN (?, ...)
     OR EXISTS (SELECT 1 FROM track_artist_link l_al
                JOIN artist a_al ON a_al.id = l_al.artist_id
                WHERE l_al.track_id = t.id AND l_al.type = ?
                  AND LOWER(a_al.name) IN (?, ...)))
```

`EXISTS` keeps one row per track, so a track with two lineup artists is not counted twice and a page
of N is N tracks. The first half keeps a lineup line that names a whole credit working. The binds
follow the order of the placeholders in the text: the names, the link type, the names again.

`LOWER` in SQLite folds ASCII only, the same as the display-name match it extends.

## API Contract

No change in shape. Two endpoints return more tracks for the same lineup:

| Endpoint | Request | Response | Error cases |
|---|---|---|---|
| `getSongs` | `festivalLineup=<id>` | Also the tracks where one linked artist is on the lineup | Unchanged |
| `getSpotifyTracks` | `lineup=<id>` | Same | Unchanged |

The lineup check in music-manager (`routers/lineups.py`, `known_artists()`) and
`scripts/import_festival_lineup.py` read the names a lineup can match from LMS. That list becomes the
display names plus `artist.name`, so "Controleren" counts a member of a collaboration as matched.

## Cross-App Impact

The web player and MuMa Mobile call the same endpoints and need no change. Not a breaking change.

## Technical Acceptance Criteria

1. `Track_findAdvanced_byAllowedArtistNames` (database unit test): a lineup with one member of a
   collaboration finds the collaboration, once.
2. A lineup that names the whole credit still finds the track.
3. A track that links the lineup artist as `Remixer` only is not found.
4. `countAdvanced` agrees with the number of tracks `find_advanced` returns.
5. `test_lineups_router.py`: `known_artists()` returns the names in `artist.name` from a mounted
   `lms.db`.

## Related Docs

- [docs/festival-lineups.md](../../festival-lineups.md)
