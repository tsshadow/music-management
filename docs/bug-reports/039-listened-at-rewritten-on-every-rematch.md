# Every Rematch Miss Moved The Listen To "Now"

# status: fixed — `listened_at` declares its DEFAULT, and migrate_v33 removes the ON UPDATE from the existing tables

# reported problem
Once, in the first 15 minutes after 0.23.0 went out (2026-08-21), the scrobble-rematch worker
logged:

```
scrobble-rematch: pass failed: (1062, "Duplicate entry
'user-2026-08-21 21:02:05-ISAB-The Secret Camo Tower Nobody Kn...' for key 'username'")
```

The value has the shape of `scrobble_unmatched_listens`' UNIQUE key (username, listened_at,
artist_name, track_title). `scrobble_rematch.py` only DELETEs and UPDATEs that table, and both INSERT
sites carry `ON DUPLICATE KEY UPDATE`, so a plain 1062 looked unreachable. It was filed in
the GitLab issues with a guess: that the over-long key had been silently truncated to a prefix.

# Possible reason
The guess was wrong; the key is not truncated. Past InnoDB's index length limit MariaDB builds it as a
`USING HASH` long unique key, which compares the full values.

The real cause is the `listened_at` column itself. `routers/scrobbler.py` created both scrobble tables
with `listened_at TIMESTAMP NOT NULL` as their first TIMESTAMP column and no DEFAULT. Under
`explicit_defaults_for_timestamp=OFF` -- the default on every MariaDB before 10.10, and the tables were
created on 10.6 on 2026-07-04 -- that column silently becomes

```
listened_at timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp()
```

and the attribute stays through any later server upgrade. From then on every UPDATE that changes a
row also rewrites the moment the listen happened:

- `scrobble_rematch.rematch_once` stamps each miss with
  `SET attempts = attempts + 1, last_attempt_at = NOW()` -- so every unmatched listen was moved to the
  time of its latest miss, once per retry window;
- the `ON DUPLICATE KEY UPDATE` in `routers/scrobbler.py` (played_secs top-up) and in
  `scrobble_rematch.record_match` (match method/score) fire it on `scrobble_listens` whenever the new
  values differ;
- the account merge in `routers/users.py` repoints `username`, which moves every listen of the merged
  account to the moment of the merge.

The 1062 is the visible corner of this. Two unmatched listens of the same track by the same user,
stamped as misses within the same second, both become `listened_at = NOW()` and collide on the UNIQUE
key. The failed UPDATE rolls back, the pass aborts, and the next pass (a different second) succeeds --
with the time rewritten. So the error is rare and self-healing, and the damage it signals is silent.

Reproduced on `mariadb:10.6`, the image `scripts/test/db-integration.sh` uses: the new integration test
below fails without the fix with
`IntegrityError: (1062, "Duplicate entry 'user-2026-09-23 14:25:21-ISAB-The Secret Camo Tower' for key 'username'")`.

# solution
- `routers/scrobbler.py` creates both tables with `listened_at TIMESTAMP NOT NULL DEFAULT
  CURRENT_TIMESTAMP` -- an explicit DEFAULT and no ON UPDATE -- and `init_db` removes the attribute
  from an existing table on start-up.
- `migrate_v33_listened_at_no_on_update.sql` does the same on production. It only runs the `MODIFY`
  while `information_schema.columns.EXTRA` still says `on update`: the hash key rules out an in-place
  ALTER, so an unconditional one would copy the table on every deploy.
- No other table has the trap: every other first TIMESTAMP column declares a DEFAULT or NULL, and each
  remaining `ON UPDATE CURRENT_TIMESTAMP` in the schema (`updated_at`, `last_seen`, `last_processed`,
  `last_used_at`) is written out on purpose.
- Tests: `tests/integration/test_scrobble_rematch.py::test_a_miss_leaves_the_moment_of_the_listen_alone`
  (two same-track misses, both `listened_at` unchanged, no 1062), and in `tests/integration/test_schema.py`
  a check that neither `listened_at` carries `on update`, plus one each proving that migrate_v33 and
  `init_db` repair a table put back into production's shape.

This stops further damage; it does not repair values already rewritten. No repair script is part of
this change, because the right source for each row differs.

## Estimating the damage (production, read-only)
First confirm production has the attribute at all:

```sql
SHOW CREATE TABLE scrobble_listens;
SHOW CREATE TABLE scrobble_unmatched_listens;
```

Unmatched listens moved by a miss. Both columns are set by the same `NOW()` in the same statement, so
an exact match is the signature; the second query is the looser bound:

```sql
SELECT COUNT(*) FROM scrobble_unmatched_listens WHERE listened_at = last_attempt_at;
SELECT COUNT(*) FROM scrobble_unmatched_listens WHERE attempts > 0 AND listened_at > created_at;
```

Matched listens rewritten after insert (played_secs top-up, re-match):

```sql
SELECT COUNT(*) FROM scrobble_listens WHERE listened_at > created_at;
```

Listens the rematch linked *after* a miss carry the time of that miss, which is earlier than their
`created_at` and so escapes the query above. Rewritten rows cluster, though -- one rematch pass or one
account merge stamps many rows in the same second, and nobody listens to several tracks in one second:

```sql
SELECT username, listened_at, COUNT(*) AS n
FROM scrobble_listens GROUP BY username, listened_at HAVING n > 2 ORDER BY n DESC;
```

What the real time was: for live rows (`source` in `lms`, `lms-web`, `frontend`, `mobile`, `auto`,
`manual`), `created_at` was written when the scrobble arrived, so it approximates the listen to within
the client's delay. For `source = 'listenbrainz'` rows `created_at` is the import time and says nothing
about the listen; those can only be recovered from ListenBrainz itself.

## Repair (2026-09-24)
For every listen that was played through LMS the real time still exists: LMS's own `listen` table
records `date_time` at the moment it relays the scrobble to muma, and nothing in LMS rewrites it.
`services/music_manager/scrobble_reconcile.py` compares the two per user and track and classifies
every listen as `exact` (within 5 s), `shifted` (a live, rewritten muma row later than an unclaimed
LMS listen of the same track -- this bug's signature), `muma_only` (ListenBrainz, manual, pre-LMS;
left alone) or `lms_only` (a listen muma lost). The rules, and the LMS-to-muma track join by file
path, are in the 2026-09-24 section of
[the technical design](../designs/ratings-scrobbling/technical.md). Admin only:

1. Dry run, writes nothing: `GET /api/scrobble/reconcile/lms` (optionally `?username=user`).
   Check `zones.consistent` is `true` -- if the process and the database session disagree about
   the local zone, every stored time is off by a constant and the apply refuses to run. Read the
   totals and the `sample.shifted` rows: `delta_seconds` should be positive and
   `listened_at` should cluster on a few seconds (a rematch pass, a merge).
2. Apply: `POST /api/scrobble/reconcile/lms` with `{"apply_shifted": true}` first;
   `insert_lms_only` only after the `lms_only` sample has been checked by hand. It runs in the
   background, one transaction per user; the outcome is on `GET /api/scrobble/reconcile/lms/status`
   and as an INFO event "Listens reconciled against LMS". UNIQUE collisions are skipped and counted.
3. Verify: the dry run again shows `shifted: 0`, and `GET /api/listening/timeline` for an affected
   user no longer shows plays piled onto the rematch/merge seconds.

Listens that never went through LMS (`source = 'listenbrainz'`, pre-LMS history) are not touched;
those can only be recovered from ListenBrainz itself.

## Repair of imported listens (2026-11)
The LMS reconcile above leaves imported listens alone. They took the worst of the damage: on
production (2026-11-17) 22,574 imported listens sat at 02:00-03:59 Amsterdam time, against 590
genuine ones. Most of them are the ListenBrainz import of the night of 2026-07-05: 17,971
unmatched and 3,632 matched listens on 337 seconds between 00:49 and 01:13 UTC. The LMS history
import of 2026-07-23 left 3,148 more on 17:20-17:27 UTC.

`tools/redistribute_imported_listen_times.py` repairs what can be repaired and makes the rest
believable:

- An unmatched ListenBrainz listen keeps the listen ListenBrainz sent in its `data` column. Its
  `$.listened_at` is the real time, and the tool puts it back (19,365 rows on 2026-11-17).
- A restored listen that another row already holds (the later `listenbrainz` import stored the
  same play at the right time) is a duplicate and is deleted. 3,752 such pairs share the exact
  UNIQUE key; the tool also counts a listen of the same user within 5 seconds.
- Any other imported listen on a stamped second (three or more listens of one user in one second)
  has no real time anywhere in this database. It gets a time of day drawn from the user's genuine
  listens on that weekday. A matched ListenBrainz listen takes the day of an unmatched listen
  restored from the same stamped second; an LMS history listen keeps its own (wrong) day.

The tool reads both tables and writes nothing without `--apply --backup FILE`. The backup is a
JSON-lines file with every old time and every deleted row in full, and `--rollback FILE` puts
them back. Apply and rollback both delete the stored Wrapped tabs of the users they touched and
the Library tab. Run it in the music-manager container; the operator script in the operations
repository does the dry run, the confirmation, the backup and the apply.

## LMS history import listens (2026-11, issue #268)
The repair above left the LMS history import listens on their own day, and that day was wrong
for more of them than bug 039 explains. `scripts/migrate_lms_history.py` read LMS's
`listen.date_time`, which is UTC without a zone, as local time. Every imported listen landed one
hour (winter) or two hours (summer) before its real time. LMS had also scrobbled to ListenBrainz
since 2025, so the ListenBrainz imports already held most of those plays at the right time. Two
hours apart, the copies did not look like the same play, and Wrapped counted them twice.

`tools/restore_lms_history_listen_times.py` reads the LMS backup the import read
(`lms_20260723_155726.db`) and pairs each `lms-history-import-lms` listen with one LMS listen of
the same user:

1. A listen already on its LMS time stays. So does a matched listen whose title changed since,
   when that time holds only one unclaimed LMS listen.
2. A listen on the stamp of an LMS listen (the time the import made of it) gets the LMS time.
3. Any other listen gets the first unclaimed LMS listen of the same track. For an unmatched
   listen that is the same artist and title. For a matched listen it is the same library track
   (by file path) or the same title.
4. A matched listen whose title changed since gets the LMS listen it sits on, when that stamp
   holds only one unclaimed LMS listen.

A paired listen that would land within 5 seconds of another listen of the same user and track
is a duplicate and is deleted. When the imported copy is matched to a library track and the
other copy is not, the imported copy keeps the play and the other copy is deleted. On
production (dry run, 2026-11-19) the tool pairs 11,032 of the 11,114 listens and finds 10,254
duplicates. Almost all of those are copies of ListenBrainz listens. It restores 823 times, and
2026-07-23 is no longer among the busiest days. The 82 listens it cannot pair stay as they are.
Backup, apply and rollback are those of the redistribute tool, which this tool imports.

The apply ran on 2026-11-19 and wrote exactly the dry run. It runs once. The import copy of a
play ListenBrainz holds is deleted, which frees its LMS listen. A second run pairs one of the
listens the first run left alone with that freed LMS listen, and calls it a duplicate: on
production that was 15 listens of a different play, such as a listen on 2025-09-13 paired with a
play on 2025-12-06. The operator script therefore stops when an earlier apply's backup exists.
