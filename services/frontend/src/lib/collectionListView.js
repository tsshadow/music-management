/**
 * The list view of the Albums and Artiesten pages: which columns each page shows, what a sort
 * on each heading compares, and the click cycle of a heading
 * (docs/designs/collection-list-view/). Kept free of Svelte so it is tested without a component.
 */

/**
 * A column of the list: its key, its i18n label (none for the picture), whether a heading click
 * sorts it, and the classes of its heading and cells.
 *
 * @typedef {{key: string, label?: string, sortable: boolean, className: string}} ListColumn
 */

/** @type {ListColumn[]} */
export const ALBUM_COLUMNS = [
  { key: "cover", sortable: false, className: "w-16" },
  { key: "title", label: "collectionList.title", sortable: true, className: "" },
  { key: "artist", label: "common.artist", sortable: true, className: "w-[24%]" },
  { key: "year", label: "collectionList.year", sortable: true, className: "w-20" },
  { key: "tracks", label: "collectionList.tracks", sortable: true, className: "w-24 text-right" },
  {
    key: "genre",
    label: "collectionList.genre",
    sortable: true,
    className: "w-[18%] hidden @3xl:table-cell",
  },
];

/** @type {ListColumn[]} */
export const ARTIST_COLUMNS = [
  { key: "image", sortable: false, className: "w-16" },
  { key: "name", label: "collectionList.name", sortable: true, className: "" },
  { key: "albums", label: "collectionList.albums", sortable: true, className: "w-24 text-right" },
  { key: "tracks", label: "collectionList.tracks", sortable: true, className: "w-24 text-right" },
  {
    key: "genres",
    label: "nav.genres",
    sortable: true,
    className: "w-[30%] hidden @3xl:table-cell",
  },
];

/**
 * A count as a number, or null when the server sent none, so the row sorts last.
 *
 * @param {any} value
 * @returns {number|null}
 */
function count(value) {
  if (value === null || value === undefined || value === "") return null;
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

/**
 * The value a sort on `key` compares for an album of `getAlbumList2`.
 *
 * @param {Object} album
 * @param {string} key
 * @returns {string|number|null}
 */
export function albumValue(album, key) {
  switch (key) {
    case "title":
      return album.name ?? null;
    case "artist":
      return album.artist ?? null;
    case "year": {
      const year = count(album.year);
      return year && year > 0 ? year : null;
    }
    case "tracks":
      return count(album.songCount);
    case "genre":
      return album.genre || null;
    default:
      return null;
  }
}

/**
 * The value a sort on `key` compares for an artist of `getArtistList`. `genresOf` gives the
 * artist's genres from music-manager; a genre sort compares the first.
 *
 * @param {Object} artist
 * @param {string} key
 * @param {(artist: Object) => string[]} [genresOf]
 * @returns {string|number|null}
 */
export function artistValue(artist, key, genresOf = () => []) {
  switch (key) {
    case "name":
      return artist.name ?? null;
    case "albums":
      return count(artist.albumCount);
    case "tracks":
      return count(artist.songCount);
    case "genres":
      return genresOf(artist)[0] || null;
    default:
      return null;
  }
}

/**
 * The sort after a click on the heading of `key`: ascending, then descending, then none. Another
 * column starts at ascending; a column that does not sort gives none.
 *
 * @param {{key: string, dir: 'asc'|'desc'}|null} current
 * @param {string} key
 * @param {ListColumn[]} columns
 * @returns {{key: string, dir: 'asc'|'desc'}|null}
 */
export function nextListSort(current, key, columns) {
  if (!columns.some((column) => column.key === key && column.sortable)) return null;
  if (!current || current.key !== key) return { key, dir: "asc" };
  if (current.dir === "asc") return { key, dir: "desc" };
  return null;
}
