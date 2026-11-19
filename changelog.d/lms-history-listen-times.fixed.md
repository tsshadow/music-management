- **Wrapped counted most LMS listens twice, one or two hours early.** The LMS history import of
  2026-07-23 read LMS's UTC times as Amsterdam time. ListenBrainz already held almost every one of
  those plays at the right time, but the shifted copies did not look like duplicates. Bug 039
  also moved thousands of them onto the import afternoon. `tools/restore_lms_history_listen_times.py`
  reads the LMS database the import read and pairs each imported listen with its LMS listen. It
  puts back the real time, and it deletes the copy when another listen already holds that play
  (it keeps the copy that is matched to a library track). On production (2026-11-19) it pairs
  11,032 of 11,114 listens: about 10,250 duplicates and about 800 restored times. Dry run by
  default; `--apply` writes a backup first, and `--rollback` undoes it. The apply runs once: a
  second run would pair the listens the first left alone with the LMS listens it freed.
<!-- release notes -->
- Listens from the old LMS history import are no longer counted twice, and 2026-07-23 is no
  longer a very busy day in Wrapped, once the repair tool has run.
