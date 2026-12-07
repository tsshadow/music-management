- **A hardness mix can now be narrowed to genres, artists and labels.** "Raw hardstyle under 40"
  was a preset with a fixed sort before; it is now a daily mix with the same day-stable picks,
  split and per-artist limit as Zachter or Harder. The editor gets three pickers for it (exact
  names, an artist in any credited role), and a "Geavanceerd" section, closed by default, holds
  "Nummers uit", the per-artist limit, the longest song and the new split slider: one handle for
  the recent share in steps of 5 %, chips for the period (1 maand to 5 jaar) and for the lowest
  rating of the older songs. Recent is the release date, not the date a song arrived. A mix
  without a filter sends the database the same statement as before, so the six starting mixes
  keep their songs and their cached snapshot. `/api/feeds/mixes` takes the new keys on `band`
  mixes only; nothing else changes in the API. Design: `docs/designs/smart-lists/`, issue #306.
<!-- release notes -->
- **Daily mixes on hardness can be narrowed to genres, artists and labels.** The mix editor has
  a "Geavanceerd" section with a slider for how much of the mix is recent (by release date).
  Your current mixes stay as they are.
