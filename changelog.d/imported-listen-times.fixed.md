- **Wrapped put most imported listens at 03:00 at night.** Bug 039 had moved 22,574 imported
  listens onto a few seconds of the ListenBrainz import night (2026-07-05) and the LMS history
  import (2026-07-23). `tools/redistribute_imported_listen_times.py` puts back the real time where
  the ListenBrainz listen is still stored (19,365 listens), deletes the copies the later import
  already holds, and gives the others a time of day drawn from the user's own listening on that
  weekday. Dry run by default; `--apply` writes a backup first and `--rollback` undoes it.
<!-- release notes -->
- Imported listens no longer pile up at 03:00 in Wrapped once the repair tool has run.
