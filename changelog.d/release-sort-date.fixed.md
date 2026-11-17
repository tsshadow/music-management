- **A release with only a year sorted below every dated release of that year in "recently
  released".** The server ordered on `COALESCE(original_date, date)` as text, and `2026` sorts
  below `2026-01-01`. On production 4,108 releases had only the year 2026, 3,284 of them in the
  import queue, and all sorted after 7,007 releases with a full 2026 date. A track now files under
  its ORIGINALDATE day, else a DATE day in the same year, else the day the file arrived when that
  falls in the known year. A reissue keeps its original year and an undated track still sorts
  last. The releases dated 2026-05-17 or later go from 3,637 to 7,196. No rescan or retag is
  needed (docs/designs/release-sort-date/).

<!-- release notes -->

- **"Recent uitgebracht" puts new releases at the top, also when they only carry a year.** Such a
  release now sorts on the day it arrived in the library instead of below everything from that
  year.
