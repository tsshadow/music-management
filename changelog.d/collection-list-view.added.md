- **Albums and Artiesten can show a list instead of the card grid.** A toggle at the top right of
  each page switches between grid and list, and each page keeps its own choice per account. The
  Albums list shows cover, title, artist, year, tracks and genre; the Artiesten list shows image,
  name with the curation tag, albums, tracks and genres. A click on a heading sorts the loaded
  rows in place, as in the song table. The phone keeps the grid. The artist genres come from a
  new endpoint, `POST /api/rules/artists/genres`: per name the three genres with the most tracks
  (`docs/designs/collection-list-view/`, issue #295).
<!-- release notes -->
- Albums and Artiesten can show a list instead of the cards. Use the toggle at the top right; each
  page remembers its own choice. Click a heading to sort.
