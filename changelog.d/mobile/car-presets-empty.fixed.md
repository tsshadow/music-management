- **Presets in Android Auto are no longer always empty.** R8 full mode removed the constructor and
  fields of `TileInfo`, which only Gson creates, so every preset failed to parse in a release build
  and was dropped without a log line. A keep rule fixes it, and `tests/ci/test_gson_models_kept.py`
  checks every class the app reads that way. A failed fetch is not cached for five minutes any more
  (bug report 164).
<!-- release notes -->
- The Presets folder in Android Auto shows your presets again.
