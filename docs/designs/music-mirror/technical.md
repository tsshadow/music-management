# Music Mirror: Technical Design

Implements [functional.md](functional.md), with the decisions of 2026-11-12 and 2026-11-16 listed
there. The mirror is one nightly `rsync` run from the library NAS to a second NAS, without
`--delete`, followed by a snapshot on the second NAS. A status file records each run. The
production host reads that file, writes the events and serves `/health/music-mirror`.

In this document, the **library NAS** holds the live library (the SMB share that production mounts
as `HOST_MUSIC_PATH`, see below). The **mirror NAS** is the 27 TB machine: a Synology on DSM 7, with
the copy in its own shared folder on a Btrfs volume (see "The Mirror NAS: Synology"). The job also
runs on a ZFS NAS; the snapshot step is the only part that differs. Host names are placeholders:
`library-nas.example.com`, `mirror-nas.example.com`.

## How the Library Is Reached Today

- Every container that reads or writes music mounts `${HOST_MUSIC_PATH}:/mnt/music`
  (`docker/docker-compose.yml`, `docker-compose.workers.yml`, `docker-compose.tools.yml`). The LMS
  stack mounts it read-only (`docker-compose.core.yml`).
- On production, `HOST_MUSIC_PATH` is a CIFS (SMB) mount of the library NAS. The library NAS
  stores the files on a ZFS dataset, and the client path `/mnt/music/<x>` is the dataset path
  `<dataset mount>/<x>` one for one.
- The database dumps go to `HOST_BACKUP_PATH` (default `/mnt/backups/muma`), which must be on
  another disk than the database (`scripts/backup/install-systemd.sh` checks it). music-manager
  mounts it read-only to answer `/health/backup`.

The mirror does not read through the SMB mount. A walk of about 680,000 files over SMB from the
production host is slow, and it would copy each changed file whole (rsync does not use its delta
transfer between two local paths). The mirror reads the dataset on the library NAS directly, over
SSH.

## Tool Choice

| Tool | Fits | Does not fit |
|---|---|---|
| `rsync` over SSH, no `--delete` (chosen) | Never deletes on the mirror by design. Sends only changed blocks of a changed file. On every NAS. The mirror is plain files: a restore needs no tool. | Walks the whole tree each run (both sides list 680k files). |
| ZFS send/receive | No file walk; incremental streams are cheap. | Replays every delete and every rename into the newest state, which the decision of 2026-11-12 rules out. Needs ZFS on both sides and a common snapshot kept forever. Copies the library's broken POSIX ACLs too. |
| restic or borg | Own version history, deduplication, encryption. | The version history is what the snapshots already give, at a higher cost: a 6 TB repository, an index in memory, and a restore that needs the tool and its key. |
| rclone | Many cloud backends. | No advantage on a LAN, and `sync` deletes by default. |
| Syncthing | Continuous. | Two-way by default and replays deletes. |

## Topology

The job runs on the **mirror NAS** and pulls (decision 1 of the functional design), because no key on the library side or on the production host can then write to the
mirror or remove a snapshot. A compromised production host or library NAS can at worst damage the
library itself, and every snapshot on the mirror stays out of its reach.

Two keys, both made on the mirror NAS for the job (root on the Synology, the `muma-mirror` account
on a ZFS NAS), installed on the library NAS for its `muma-mirror` account by a person:

| Key | `authorized_keys` options on the library NAS | Lets the job |
|---|---|---|
| `muma-mirror-read` | `restrict,command="rrsync -ro <library dataset mount>"` | read the library, nothing else |
| `muma-mirror-status` | `restrict,command="rrsync -wo <status directory>"` | write files into one directory |

`rrsync` is the restricted rsync wrapper that ships with rsync 3.2 and later. The status directory
is `${HOST_BACKUP_PATH}/music-mirror` on the library NAS side, next to the database dumps, so
production already sees it through its read-only `/backups` mount (below).

## The Job: `tools/music_mirror.py`

One Python file, standard library only and Python 3.8 or later, so it runs from a root-owned copy
on the mirror NAS without the rest of the repository: `/volume1/@muma-mirror/bin/` on the
Synology, `/opt/muma-mirror/bin/` on a ZFS NAS. DSM's Task Scheduler (Synology) or a cron entry
(ZFS) starts it nightly at 01:30. It holds a lock file, so two runs never overlap. Configuration
is one `KEY=VALUE` file (`env` next to `bin/`, mode 0600), parsed without a shell.

Steps of a run:

1. **Preflight.** The mirror's file system is there (ZFS: the dataset is mounted; Synology: the
   shared folder exists) and its snapshots list. The SSH connection to the library NAS answers.
   The source root lists, and every folder in `MIRROR_EXPECTED_DIRS` (for example
   `EPs,Soundcloud,Youtube`) exists in it. Pool use is below `MIRROR_POOL_WARN_PERCENT`
   (default 80; the Synology role writes 95, because the first full copy fills that volume to
   about 92%), else a push after the run (the run still goes on).
2. **Dry run.** `rsync` with the flags below plus `--dry-run --itemize-changes --stats`. From its
   output: the number of files in the library, the files to transfer and their bytes.
3. **Change guard.** The run is refused (`result: refused`, nothing copied) when:
   - the library has fewer than 90% of the files of the last good run, or
   - the files to transfer are more than `MIRROR_MAX_CHANGED_PERCENT` (default 5) of the files, or
     their bytes are more than `MIRROR_MAX_CHANGED_GB` (default 200).

   `--allow-large-change` lifts the second limit for one run, for a person after a mass retag.
   `--initial` lifts both for the first full copy.
4. **Copy.**

   ```
   rsync -rltH --inplace --partial --numeric-ids \
         --info=stats2,progress0 --itemize-changes \
         -e "ssh -i <muma-mirror-read key> -o BatchMode=yes" \
         muma-mirror@library-nas.example.com:./ <mirror dataset mount>/
   ```

   - No `--delete` in any form. A test pins that (see Tests).
   - `--exclude=/#snapshot/ --exclude=/#recycle/ --exclude=@eaDir/` on every pass: DSM's snapshot
     folder and recycle bin and its index folders are not library content. An excluded name on
     the mirror is also out of reach of the `--delete` of `--prune`.
   - `-rltH`: content, symlinks, times and hard links. No owner, group, mode or ACL: the library
     NAS has POSIX ACLs that lock files in unexpected ways, and copying them would make the mirror
     as hard to read as the library was. A restore sets ownership and mode for the target.
   - `--inplace` writes changed blocks into the existing file instead of a new copy. ZFS and
     Btrfs then keep only the changed blocks in the snapshot of the night before, not a second copy of the
     whole file. The cost: a run that stops halfway leaves a half-written file in the mirror head.
     The snapshot before it has the good version, and the next run finishes the file.
   - Exit code 0 is `ok`. Exit code 24 (files vanished during the run, for example an import in
     progress) is `ok` with `files_vanished` set. Any other code is `failed`.
5. **Manifest.** The job saves the list of library files at this run (an `rsync -r --list-only`
   call against the library, through the same read key) as `manifest-<stamp>.txt.gz` on the mirror, outside the copied tree. A full
   restore uses it, so that files deleted or moved in the library do not come back (see Restore).
   It keeps the manifests of the last 30 runs.
6. **Snapshot.** After an `ok` run only, named `mirror-<UTC stamp>`. `MIRROR_SNAPSHOT` picks how:
   - `zfs`: `zfs snapshot <mirror dataset>@mirror-<UTC stamp>`.
   - `synology`: DSM's shared-folder snapshot API, called locally as root:
     `synowebapi --exec api=SYNO.Core.Share.Snapshot method=create version=1 name=<share>
     snapinfo={"desc":"mirror-<UTC stamp>","lock":false}`. DSM names the snapshot after its time
     (`GMT+01-2026.11.16-01.30.00`), so the job's name goes in the description and DSM's name is
     the handle for the removal. With `MIRROR_SNAPSHOT_IMMUTABLE_DAYS` above 0 (DSM 7.2 and later)
     the snapshot also gets `"worm_lock":true,"worm_lock_day":<days>`.
7. **Retention.** Of the snapshots named `mirror-*` (on DSM: described so), keep the newest of
   each of the last 14 days, of each of the last 8 ISO weeks and of each of the last 12 months, and
   remove the rest. It never removes the newest snapshot, and never a snapshot without the
   `mirror-` name: one that a person or a DSM schedule made stays. A snapshot that DSM will not
   remove yet (immutable) is logged and tried again after the next run.
8. **Sample check.** `rsync --checksum --dry-run --files-from=<sample>` against the library, for
   200 files: up to 100 from tonight's transfers, the rest random. rsync reads both sides in full
   and lists every file that differs, which `rrsync -ro` allows. A difference is `ERROR`.
9. **Monthly items**, on the first run of a month:
   - Orphan count: `rsync --dry-run --delete --itemize-changes` lists what a delete would remove.
     Nothing is removed. The job counts those files and sums their size on the mirror side.
   - Full checksum compare over all files (decision 5). `MIRROR_FULL_CHECKSUM_MONTHLY=0` turns it
     off.
10. **Status.** Write `latest.json` through a `.partial` name and a rename (the pattern of
    `tools/db_backup.py`), and push it with the status key. Keep a copy on the mirror.
11. **Push on failure.** On `failed` or `refused` the job posts to the alerts topic of ntfy
    directly, so the phone hears it at night. It does not wait for the production check. The
    ntfy URL and topic are in the env file. A token, when the ntfy server needs one, is referenced
    by name and filled in by the person.

`--prune` is a separate mode that a person starts. It takes a snapshot first, then runs the copy
with `--delete`, and writes the removed count into the status. Without the snapshot it refuses.

### `latest.json`

```json
{
  "run_id": "20261113T003000Z",
  "started_at": "2026-11-13T00:30:00+00:00",
  "finished_at": "2026-11-13T01:12:44+00:00",
  "result": "ok",
  "reason": null,
  "rsync_exit": 0,
  "files_total": 681479,
  "files_transferred": 412,
  "bytes_transferred": 3221225472,
  "files_vanished": 0,
  "snapshot": "mirror-20261113T011244Z",
  "sample": {"checked": 200, "differing": []},
  "orphans": {"files": 1530, "bytes": 21474836480, "measured_at": "2026-11-01T01:40:00+00:00"},
  "full_checksum": {"at": null, "differing": null},
  "pool_used_percent": 31
}
```

`result` is `ok`, `failed` or `refused`. The numbers are an example.

## The Mirror NAS: Synology

The owner chose the Synology on 2026-11-16 (functional design, decisions of 2026-11-16). It runs
DSM 7 on a 27 TB Btrfs volume and has no ZFS. The copy goes into a new shared folder,
`music-mirror`, on that volume.

### How the snapshot is taken

| Option | For | Against |
|---|---|---|
| The run calls DSM's snapshot API (`synowebapi`, chosen) | A snapshot only after a good run, as on ZFS, and its name in `latest.json`, so a manifest and its snapshot pair up for a restore. DSM knows the snapshot: Snapshot Replication shows, browses and restores it. Immutable snapshots are one flag. | The call needs root, so the job runs as root. The API is DSM's internal one: the same call the web UI makes, with no published reference. `install.sh synology` takes and removes a probe snapshot, so a DSM that answers differently stops the install, not a night. |
| A Snapshot Replication schedule in DSM | No code. DSM's own retention (daily, weekly, monthly counts) and immutable option. | It fires at a clock time, not after a run. The first copy takes about 28 hours and a nightly run has no measured length yet, so a schedule can catch a run halfway, and it also snapshots after a refused or failed run. Nothing records which snapshot belongs to which run. |
| `btrfs subvolume snapshot -r` as root | The plain Btrfs tool. | DSM does not know such a snapshot: it is not in Snapshot Replication, not in its space report, and DSM's own handling of the share's subvolume may not expect it. |

### What DSM changes for the job

- **Root.** DSM's snapshot API needs root, so the job runs as root from DSM's Task Scheduler, not
  as `muma-mirror` from cron. DSM rewrites `/etc/crontab`, so a cron file would not survive.
- **Location.** The root file system of DSM is small and an update may reset it, so the job lives
  on the data volume: `/volume1/@muma-mirror/` with `bin/`, `keys/` (the two SSH keys),
  `state/` (status, manifests, `run.log`), `env` and `known_hosts` (the library NAS's pinned host
  key, `MIRROR_KNOWN_HOSTS`). All of it is root-only (mode 0700/0600).
- **Python.** DSM 7 ships Python 3.8. The job uses nothing newer; a test parses it as 3.8.
- **Pool use** is the volume's, from `statvfs` on the shared folder: other shared folders fill the
  same volume.

### The shared folder

Made in DSM (Control Panel > Shared Folder), because DSM keeps its own record of every shared
folder: name `music-mirror` on the Btrfs volume, recycle bin off (a pruned file must free its
space), "Enable data checksum for advanced data integrity" on (Btrfs then finds a damaged block on
read), file compression off (audio does not compress). No SMB write access for any account: only
the job writes, as root. Snapshot Replication (Package Center) must be installed for the API.

### Security property

Nothing on the library side or on the production host holds a key to the Synology, as on ZFS: the
Synology pulls. The job runs as root there, so the job itself could remove snapshots; immutable
snapshots (`MIRROR_SNAPSHOT_IMMUTABLE_DAYS`, 7 by default in `install.sh synology`) close that
for the last 7 days: DSM refuses to remove one, also for root, until its protection ends. The
retention only removes snapshots older than 14 days, so it never meets a protected one, except the
extra snapshot of a second run on the same day, which it removes after the protection ends.

## Production Side

### `/health/music-mirror`

A new endpoint in `services/music_manager/main.py`, next to `/health/backup` and with the same
shape of answer. It reads `${MIRROR_STATUS_PATH}/latest.json`.

| Condition | Status code | `status` |
|---|---|---|
| `MIRROR_STATUS_PATH` not set | 503 | `unconfigured` |
| No `latest.json` | 503 | `missing` |
| `latest.json` does not parse, has no time zone, or an unknown `result` | 503 | `unreadable` |
| Last run `failed` or `refused` | 503 | `failed` / `refused`, with `reason` |
| Last good run older than `MIRROR_STALE_AFTER_HOURS` (default 36) | 503 | `stale` |
| Sample or monthly checksum found differing files | 503 | `differing` |
| Otherwise | 200 | `ok` |

The body adds `finished_at`, `age_hours`, `files_total`, `orphans` and `pool_used_percent`. It
needs no key, so it never names a file: `differing` gives a count, and the file names go only into
the daily check's alert. It is
separate from `/health` for the reason `scripts/backup/README.md` gives: a stale backup is a real
problem, but not an outage of the service. An Uptime Kuma monitor points at it.

No new mount: music-manager already mounts `${HOST_BACKUP_PATH}` read-only at `/backups` for
`/health/backup`. `docker/docker-compose.yml` passes `MIRROR_STATUS_PATH` (empty by default), and
the operator sets it to `/backups/music-mirror` once the mirror runs.

### The daily check

`tools/music_mirror_check.py` in the tools image, run in the existing `db-restore-check` service
of `docker/docker-compose.backup.yml`, which has the read-only `/backups`, the database and ntfy. A systemd timer `muma-music-mirror-check.timer` starts it daily
at 09:42 (the database staleness check runs at 09:12). `scripts/backup/install-systemd.sh` installs
it when `MIRROR_STATUS_PATH` is set.

It reads the same file and applies the same table. Every non-`ok` row gives an `ERROR` event with
source `music-mirror` and a push, through the `alert()` path of `tools/db_backup.py` (push through
`NtfySink` first, then the event row). An `ok` status whose run finished in the last 24 hours
gives one `INFO` event with the counts and no push. This check is the one that writes the event
row, because the mirror NAS has no database access. It is also the check that fires when the job
on the mirror NAS did not run at all.

## Schedule and Duration

| Job | When |
|---|---|
| Mirror run (mirror NAS) | nightly 01:30 |
| Database dump (production) | nightly 03:12 |
| Disk janitor, downloader refresh (production) | 04:00 and 04:17 |
| Mirror check (production) | daily 09:42 |

The first full copy is about 6 TB. At the 510 Mbit/s measured to the library NAS on 2026-09-18
that is about 28 hours; at full gigabit it is about 15 hours. Run it with `--initial` on a
weekend, with the mirror NAS on the same switch as the library NAS. A nightly run is the walk of
both trees plus the changes of one day. Its duration is not measured yet: the first week records
it in `latest.json`, and the staleness limit stays at 36 hours until then.

## Restore

**One file or one folder.** On the mirror NAS, every snapshot is readable. ZFS:
`<mirror dataset mount>/.zfs/snapshot/mirror-<stamp>/<path>`. Synology: Snapshot Replication >
Snapshots > `music-mirror` > Browse, or, with "Make snapshot visible" on for the share,
`/volume1/music-mirror/#snapshot/<DSM name>/<path>`; the description gives the `mirror-<stamp>`. A person copies the file to the
library with their own access, not with a mirror key:

```
rsync -rlt --dry-run <snapshot path>/<folder>/ <library dataset mount>/<folder>/
rsync -rlt           <snapshot path>/<folder>/ <library dataset mount>/<folder>/
```

Then `POST /api/scanner/scan/file?path=...` per file, or wait for the scanner's next walk.

**The whole library.**

1. Stop the writers: the downloader and importer workers, and music-manager (its tagger and
   scanner loops write to and read from the library).
2. Pick the manifest of the last good run before the loss (`manifest-<stamp>.txt.gz`).
3. Copy with `--files-from` that manifest, from the matching snapshot, to the new library volume.
   Dry run first. Without the manifest, the files that were only on the mirror (deleted or moved
   in the library) would come back as duplicates.
4. Set ownership and mode the way the SMB share needs them.
5. Start music-manager and run a full scan (`POST /api/scanner/scan/all`). If the restore
   missed folders, the scanner's vanished-file guard (`services/common/vanished_files.py`) stops
   before it deletes more than 10% of the media rows.

**Drill.** After the first full run, restore one release folder to a scratch directory and compare
checksums with the library. Record the date in the issue.

## What a Person Does

1. Bring the mirror NAS online on the LAN with a place for the copy: on the Synology, the
   `music-mirror` shared folder and Snapshot Replication (above); on a ZFS NAS, a dataset with
   compression off (audio does not compress).
2. On the mirror NAS: the job's two SSH keys, the job itself, its env file and the nightly start
   (Synology: a Task Scheduler entry as root; ZFS: the `muma-mirror` account and a cron entry).
3. On the library NAS: check that `rrsync` exists, create the `muma-mirror` account, and install
   the two keys with the forced commands above. Make sure the SSH service starts at boot.
4. On production: set `MIRROR_STATUS_PATH=/backups/music-mirror`, deploy, and install the check
   timer.
5. Add the Uptime Kuma monitor on `https://<domain>/health/music-mirror`.
6. Start the first run with `--initial` and watch it to the end. Then do the restore drill.

`scripts/music-mirror/install.sh synology` (or `mirror` on ZFS) does step 2, except the DSM web UI
parts it prints, and `install.sh library` step 3. Each prints
every change first and applies them only after the person types `yes`. Step 4 is
`scripts/backup/install-systemd.sh`, as for the database backup. An agent does not run them.

## Code Layout

| File | Runs on | Purpose |
|---|---|---|
| `tools/music_mirror.py` | mirror NAS | the nightly job and `--prune`; standard library only |
| `services/common/music_mirror_status.py` | production | reads `latest.json` and decides the status; shared by the endpoint and the check |
| `tools/music_mirror_check.py` | production, tools image | the daily check that writes the events |
| `scripts/music-mirror/install.sh` | mirror NAS, library NAS | the person's install script: `synology`, `mirror` (ZFS) or `library` role, dry run first, then confirm by typing `yes` |
| `scripts/backup/systemd/muma-music-mirror-check.{service,timer}` | production | the daily check, installed by `scripts/backup/install-systemd.sh` |

## Data Model

None. No table changes. The status lives in `latest.json`, the history in the events table.

## API Contract

| Endpoint | Request | Response | Error cases |
|---|---|---|---|
| `GET /health/music-mirror` | none, no key | `{status, reason, finished_at, age_hours, files_total, orphans, pool_used_percent}` | 503 for `unconfigured`, `missing`, `failed`, `refused`, `stale`, `differing` (table above) |

No existing endpoint changes.

## Cross-App Impact

None for the apps. music-manager gets one endpoint and one read-only mount. The tools image gets
the check. `docs/self-hosting.md` (Backups) and `scripts/backup/README.md` ("What is not covered")
change in the implementing MR, and `docs/product-goal.md` loses "has no mitigation" once the first
full run and the drill are done.

## Technical Acceptance Criteria

1. A unit test builds the rsync argument list for a normal run and asserts it contains no option
   that starts with `--delete`, `--remove-source-files` or `--max-delete`. Only `--prune` mode
   adds `--delete`, and only after the snapshot call succeeded (a fake `zfs` or `synowebapi`
   records the order).
2. The change guard refuses a run at 90% minus one file of the last count, and at the changed
   percent or bytes limit plus one. `--allow-large-change` passes the second and not the first.
3. The retention test, over a generated list of 400 daily snapshot names, keeps exactly the
   14/8/12 set, keeps the newest, and never selects a name without the `mirror-` prefix.
4. Exit code 24 maps to `ok` with `files_vanished`; 23, 12 and 255 map to `failed`.
5. `latest.json` is written through `.partial` and a rename; a killed write leaves the previous
   file in place.
6. `/health/music-mirror` returns each row of the table above, tested with files in a temporary
   directory, as `services/music_manager/tests/test_health.py` does for `/health/backup`.
7. The check emits one `ERROR` with a push for each non-`ok` status, and an `INFO` without a push
   for a recent `ok` run.
8. The restore drill restored one release folder from a snapshot with equal checksums.
9. With `MIRROR_SNAPSHOT=synology`, a good run creates one DSM snapshot whose description is the
   status's `snapshot`; a failed copy creates none; the retention removes only described
   `mirror-*` snapshots, by DSM's name; a DSM answer without `"success": true` fails the run.

## Related Docs

- [scripts/backup/README.md](../../../scripts/backup/README.md): the database backup, whose
  staleness check, status file and alert path this design reuses.
- [docs/product-goal.md](../../product-goal.md): "Risk order", where the gap is named.
- Issue #25: the decision of 2026-11-12.
