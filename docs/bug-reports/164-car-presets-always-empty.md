# Presets in Android Auto are always empty

# status: fixed

# reported problem

On 2026-11-25: the Presets folder in the Android Auto menu is always empty.

# Possible reason

`MediaLibraryDataProvider.presets()` parses each preset with Gson into `TileInfo`. No code in the
app constructs a `TileInfo`: Gson creates it by reflection. R8 full mode does not see that, and
`minify/proguard-main.pro` had no keep rule for the class. `toTileInfo()` caught the exception
and returned null without a log line, so every preset was dropped. The unit tests run without R8
and passed.

A failed fetch was also cached as an empty list for five minutes.

# solution

A keep rule for `TileInfo`. `tests/ci/test_gson_models_kept.py` finds every class that the app
passes to `fromJson` as a class literal and fails when no rule keeps it. `toTileInfo()` logs a
warning, and a failed fetch is not cached.

Measured on the release R8 output (`:app:minifyReleaseWithR8`): without the rule, `usage.txt` lists
every constructor and field of `TileInfo` as removed. With the rule, `usage.txt` has no `TileInfo`
entry and `seeds.txt` lists them as kept. The check in a real car comes after the app release.
