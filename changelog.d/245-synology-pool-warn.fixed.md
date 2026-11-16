- **The Synology mirror warned about space every night.** The first full copy fills the Synology volume to about 92%, and the pool warning started at 80%. `install.sh synology` now writes `MIRROR_POOL_WARN_PERCENT=95`; the ZFS role keeps 80 (#245).
<!-- release notes -->
- The music mirror on the Synology no longer warns about disk space every night.
