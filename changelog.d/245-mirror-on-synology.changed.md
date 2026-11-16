- **The music mirror runs on a Synology as well as on a ZFS NAS.** The mirror NAS is the Synology
  (DSM 7, Btrfs), which has no `zfs`, so `install.sh` refused it. `MIRROR_SNAPSHOT=synology` makes
  `tools/music_mirror.py` take the snapshot after a good run through DSM's own shared-folder
  snapshot API, with the job's `mirror-<stamp>` name in the snapshot's description, and remove old
  ones by the same 14/8/12 retention. A snapshot without that name is never removed. Each snapshot
  can be immutable for 7 days (DSM 7.2), so not even root on the NAS can remove it early.
  `install.sh synology` checks DSM, Btrfs and the API, takes and removes one probe snapshot, and
  prints the DSM steps. Every rsync pass now skips `#snapshot`, `#recycle` and `@eaDir`. The job
  runs on Python 3.8, which DSM 7 ships (#245).
<!-- release notes -->
- The music mirror can run on a Synology NAS, with a DSM snapshot after each good run.
