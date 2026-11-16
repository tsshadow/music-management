# Music Mirror

A nightly copy of the music library on a second NAS, which never deletes and keeps a snapshot of
each good run: a DSM snapshot on a Synology, a ZFS snapshot on a ZFS NAS.
The design and the reasons are in
[docs/designs/music-mirror/](../../docs/designs/music-mirror/technical.md). This page is the
manual.

| Part | Runs on | When |
|---|---|---|
| `tools/music_mirror.py`, copied to `/volume1/@muma-mirror/bin/` | Synology, as root | 01:30, from DSM's Task Scheduler |
| `tools/music_mirror.py`, copied to `/opt/muma-mirror/bin/` | ZFS NAS, as `muma-mirror` | 01:30, from `/etc/cron.d/muma-mirror` |
| `tools/music_mirror_check.py` | production, `muma-music-mirror-check.timer` | 09:42 |
| `GET /health/music-mirror` | production, music-manager | on request |

## Install

Do these steps in this order. Each install step shows its changes and waits for you to type `yes`.

1. On the mirror NAS, make the place for the copy.
   - Synology, in the DSM web UI:
     1. Package Center: install Snapshot Replication.
     2. Control Panel > Shared Folder > Create: name `music-mirror`, on the Btrfs volume. Recycle
        bin off. "Enable data checksum for advanced data integrity" on, file compression off.
        Give no account write access over SMB: only the job writes, as root.
     3. Control Panel > Terminal & SNMP: enable SSH, for the install and the first copy.
   - ZFS NAS: a dataset for the copy, with compression off (audio does not compress).
2. On the mirror NAS, as root, from a checkout of this repository. On the Synology:

   ```
   scripts/music-mirror/install.sh synology --source muma-mirror@<library NAS> \
       --share music-mirror --expected-dirs EPs,Soundcloud,Youtube
   ```

   It checks DSM, Btrfs and the snapshot API, makes the two keys under `/volume1/@muma-mirror/`,
   takes and removes one probe snapshot, and prints the Task Scheduler entry to add by hand.
   Snapshots are immutable for 7 days (DSM 7.2 and later; `--immutable-days 0` turns that off).
   On a ZFS NAS:

   ```
   scripts/music-mirror/install.sh mirror --source muma-mirror@<library NAS> \
       --dataset <pool>/<dataset> --expected-dirs EPs,Soundcloud,Youtube
   ```

   This makes the `muma-mirror` account, its two keys and the cron entry. Both roles pin the
   library NAS's host key, so compare the fingerprint they print with that NAS.
3. Copy the two public keys (`keys/muma-mirror-{read,status}.pub` under `/volume1/@muma-mirror/`
   or `/opt/muma-mirror/`) to the library NAS.
4. On the library NAS, as root:

   ```
   scripts/music-mirror/install.sh library --library <library dataset mount> \
       --status-dir <HOST_BACKUP_PATH>/music-mirror --from <mirror NAS address> \
       --read-key muma-mirror-read.pub --status-key muma-mirror-status.pub
   ```

   The read key can only run `rrsync -ro` on the library. The status key can only write into the
   status directory. Both work only from the mirror NAS's address. The status directory must be
   the directory that production mounts as `/backups`, plus `music-mirror`.
5. On the mirror NAS, fill `MIRROR_NTFY_URL`, `MIRROR_NTFY_TOPIC` and, if the server needs one,
   `MIRROR_NTFY_TOKEN` in the `env` file. Use the alerts topic.
6. On production, set `MIRROR_STATUS_PATH=/backups/music-mirror` in the `.env` and deploy. Then
   run `scripts/backup/install-systemd.sh` again: it installs the check timer when that variable
   is set.
7. Add an Uptime Kuma monitor on `https://<domain>/health/music-mirror`.
8. Start the first copy on a weekend and watch it, in tmux or screen. It takes about 28 hours at
   510 Mbit/s:

   ```
   # Synology, as root
   /usr/bin/python3 /volume1/@muma-mirror/bin/music_mirror.py --env /volume1/@muma-mirror/env --initial
   # ZFS NAS
   sudo -u muma-mirror /opt/muma-mirror/bin/music_mirror.py --initial
   ```

9. Do the restore drill in the design: restore one release folder to a scratch directory and
   compare the checksums.

## When It Alerts

| Status | What it means | What you do |
|---|---|---|
| `refused`, fewer files | The library lists fewer than 90% of the files of the last good run. | Find out why the library shrank. Do not override this until you know. |
| `refused`, too much changes | More than 5% of the files or 200 GB would be copied. | If a mass retag or a folder move explains it, run once with `--allow-large-change`. |
| `failed` | rsync, SSH or the snapshot (ZFS or DSM) failed. The reason names the step. | Read `state/run.log` on the mirror NAS (`/volume1/@muma-mirror/` or `/opt/muma-mirror/`). |
| `stale` | No good run in 36 hours. | Check that the mirror NAS is on and that cron ran. |
| `differing` | A copied file has another checksum than the library's. | The alert names the files. Compare them by hand before you trust either side. |
| `missing`, `unconfigured` | Production cannot see the status file. | Check `MIRROR_STATUS_PATH` and the status directory of step 4. |

Exit codes of the job: 0 ok, 1 failed, 2 refused, 3 another run holds the lock, 4 a bad env file.

## Files Only On The Mirror

The mirror keeps every file the library loses, so it grows. The monthly pass counts them
(`orphans` in `/health/music-mirror`). To remove them, run:

```
/usr/bin/python3 /volume1/@muma-mirror/bin/music_mirror.py --env /volume1/@muma-mirror/env --prune   # Synology
sudo -u muma-mirror /opt/muma-mirror/bin/music_mirror.py --prune                                     # ZFS NAS
```

It takes a snapshot first, so the removed files stay in that snapshot until the retention removes
it. Without the snapshot it removes nothing.

## Restore

See "Restore" in the [technical design](../../docs/designs/music-mirror/technical.md#restore).
On the Synology, Snapshot Replication > Snapshots > `music-mirror` lists every snapshot with its
`mirror-<stamp>` description and can browse or restore it. On a ZFS NAS every snapshot is readable at
`<mirror dataset mount>/.zfs/snapshot/mirror-<stamp>/`. The file lists of the last 30 runs are in
`state/manifests/`.
