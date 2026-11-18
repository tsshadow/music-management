- **Every listener now has their own daily mixes.** Under Bladeren (and on the web player's
  "Dagelijkse mixen" page) a pencil on each tile opens its editor: name, a hardness range slider,
  the pools, the longest track, the recent/older split and the order. A "+" tile adds a mix of
  hardness, artist of the day, label of the day or Oude hitjes, up to 10. The six existing mixes
  are the starting set and are editable too; a setting left on "Standaard" keeps following the
  server setting (`feeds_user_mixes`, `POST/PUT/DELETE /api/feeds/mixes`, issue #273).
- **Breaking for older apps:** `GET /api/feeds` now answers `{feeds, limit}` with the listener's
  mixes, and a built-in mix the listener deleted answers `404`. An app older than this release
  still opens the six old slugs, so a deleted one shows as empty there.

<!-- release notes -->

- **Stel je eigen dagelijkse mixen samen.** Onder Bladeren pas je elke mix aan met het potlood
  (naam, hardheid, lengte, verhouding nieuw/oud) en voeg je met "+" een nieuwe toe, tot 10 stuks.
