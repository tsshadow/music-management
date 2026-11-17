# BPM refold fails on tracks without a primary artist

# status: fixed

# reported problem

Found on 2026-11-17 during a read-only check for #151. Since 2026-11-11 12:34 UTC the bpm-analyzer
logs `bpm: recomputing the priors or refolding failed` about every 5 minutes, with
`pymysql.err.IntegrityError: (1062, "Duplicate entry 'NULL' for key 'key0'")`. The events table
holds 1,542 of these ERROR events from 2026-11-11 to 2026-11-17 11:13.

Because every refold pass fails, the measurements stored before release 0.99.0 were never decided
again by the newer octave rules (#153, #241). On production, 310,605 rows of
`library_track_bpm` still have `fold_version` 2, and 4,770 new measurements have version 4. #151
waits for this refold before the tag writeback can be switched on again.

# Possible reason

Release 0.99.0 (2026-11-11 12:30 UTC, the GetSongBPM prior) added the track's artist name to
`FOLD_INPUTS_SQL` and `EVIDENCE_SQL` in `services/music_manager/bpm/refold.py`, as a correlated
subquery keyed on `t.primary_artist_id`. On production, 10,845 of the 293,165 measured tracks have
no primary artist, so that key is NULL.

MariaDB keeps the results of a correlated subquery in a cache table with a unique key on its
parameters. With many repeated artists the cache stays on and grows. A NULL key is never found
again in that table, so each track without an artist adds another NULL entry, and the cache
fails with a duplicate NULL. The other subqueries in the query are keyed on `t.id`, which is never
NULL.

Reproduced on MariaDB 13.0.2 (production's version) with 300,000 tracks, 3.7% without an artist
and 20,000 artists in runs of seven: the old query fails after 88,000 rows with the same error. On
random artists the cache switches itself off and the query passes, which is why the same query
read through the read-only MCP tool on production also passed.

# solution

`FOLD_INPUTS_SQL` and `EVIDENCE_SQL` get the artist name with
`LEFT JOIN library_artists a ON a.id = t.primary_artist_id`. A join needs no subquery cache. On
the reproduction the new query reads all 300,000 rows. Read-only on production, it returns the same
counts as the old one (293,165 rows, 282,320 with an artist name).

`tests/integration/test_router_sql.py` runs the refold and the evidence lookup against a real
schema with a track that has no primary artist.

After the deploy, the bpm-analyzer's next pass logs `bpm: refolded N measurements`, and
`SELECT fold_version, COUNT(*) FROM library_track_bpm GROUP BY 1` shows no version 2 rows.
