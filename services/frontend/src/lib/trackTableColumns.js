/**
 * The header logic of the song table (`TrackList.svelte`): which columns a listener can hide,
 * how a click on a heading sorts the rows, and how wide a dragged column may get.
 * Kept free of Svelte so it is tested without a component (docs/designs/track-table-columns/).
 */

import { genreSegments } from "./genreSegments.js";
import { preferredReleaseDate } from "./trackDate.js";

/** The `localStorage` key of the column widths; they belong to the device, not the account. */
export const WIDTHS_STORAGE_KEY = "muma.trackListWidths";

/** The narrowest a dragged column gets, in pixels. */
export const MIN_COLUMN_WIDTH = 48;

/** The narrowest a drag leaves the title column, in pixels. */
export const MIN_TITLE_WIDTH = 200;

/** One keyboard step on a resize handle, in pixels. */
export const KEYBOARD_STEP = 16;

/**
 * The first genre of a track, the one a genre sort compares.
 *
 * @param {Object} track
 * @returns {string|null}
 */
function firstGenre(track) {
  const segment = genreSegments(track.genre).find((s) => s.name);
  return segment ? segment.name : null;
}

/**
 * The value a sort on each column compares, per column key. `ctx.showDate` makes the date the
 * listen date (the history), and `ctx.ratingOf` reads the shared rating store, so a star set a
 * moment ago counts.
 */
const SORT_VALUES = {
  title: (track) => track.title,
  album: (track) => track.album,
  genres: (track) => firstGenre(track),
  date: (track, ctx) =>
    ctx.showDate
      ? track.listenedAt
      : preferredReleaseDate(track.date, track.originalDate) ||
        (track.year ? String(track.year) : null),
  plays: (track) => track.globalPlayCount,
  rating: (track, ctx) => {
    const rating = ctx.ratingOf ? ctx.ratingOf(track) : track.userRating;
    return rating > 0 ? rating : null;
  },
  duration: (track) => track.duration,
};

/** Every column a heading can sort by. */
export const SORTABLE = Object.keys(SORT_VALUES);

/**
 * The columns the listener can hide, in table order, with their i18n label key. Title and
 * duration are always shown, so they are not here.
 */
export const OPTIONAL_COLUMNS = [
  { key: "index", label: "trackTable.columnIndex" },
  { key: "album", label: "common.album" },
  { key: "genres", label: "nav.genres" },
  { key: "date", label: "track.date" },
  { key: "plays", label: "track.plays" },
  { key: "rating", label: "filter.rating" },
];

/** The optional columns a drag can resize; `index` has a fixed width. */
export const RESIZABLE = ["album", "genres", "date", "plays", "rating"];

/**
 * The sort after a click on the heading of `key`: ascending, then descending, then none.
 * Another column starts at ascending; `index` (the `#` heading) always gives none.
 *
 * @param {{key: string, dir: 'asc'|'desc'}|null} current
 * @param {string} key
 * @returns {{key: string, dir: 'asc'|'desc'}|null}
 */
export function nextSort(current, key) {
  if (key === "index" || !SORTABLE.includes(key)) return null;
  if (!current || current.key !== key) return { key, dir: "asc" };
  if (current.dir === "asc") return { key, dir: "desc" };
  return null;
}

/**
 * True for a value that counts as empty: such a row goes to the bottom in either direction.
 *
 * @param {any} value
 * @returns {boolean}
 */
function isEmpty(value) {
  return value === null || value === undefined || value === "";
}

/**
 * `items` in the order of `valueOf`, each with the index it has in `items`, so an action on a row
 * (remove from a playlist) still names the right one. Stable: equal values keep the list's own
 * order, and an empty value goes to the bottom in either direction. Text compares as a person
 * reads it: case does not count and "Track 2" comes before "Track 10". The song table and the
 * Albums and Artiesten lists (docs/designs/collection-list-view/) share it.
 *
 * @template T
 * @param {T[]} items
 * @param {(item: T) => any} valueOf
 * @param {'asc'|'desc'} dir
 * @param {string} [locale]
 * @returns {{item: T, index: number}[]}
 */
export function sortByValue(items, valueOf, dir, locale) {
  const collator = new Intl.Collator(locale || undefined, { numeric: true, sensitivity: "base" });
  const sign = dir === "desc" ? -1 : 1;
  const keyed = items.map((item, index) => ({ item, index, value: valueOf(item) }));
  keyed.sort((a, b) => {
    const aEmpty = isEmpty(a.value);
    const bEmpty = isEmpty(b.value);
    if (aEmpty || bEmpty) return aEmpty === bEmpty ? a.index - b.index : aEmpty ? 1 : -1;
    const order =
      typeof a.value === "number" && typeof b.value === "number"
        ? a.value - b.value
        : collator.compare(String(a.value), String(b.value));
    return order === 0 ? a.index - b.index : sign * order;
  });
  return keyed.map(({ item, index }) => ({ item, index }));
}

/**
 * The rows in sort order, each with the index it has in `tracks` (see {@link sortByValue}).
 *
 * @param {Object[]} tracks
 * @param {{key: string, dir: 'asc'|'desc'}|null} sort
 * @param {{locale?: string, showDate?: boolean, ratingOf?: function(Object): number}} [ctx]
 * @returns {{track: Object, index: number}[]}
 */
export function sortTracks(tracks, sort, ctx = {}) {
  const valueOf = sort ? SORT_VALUES[sort.key] : null;
  if (!valueOf) return tracks.map((track, index) => ({ track, index }));
  return sortByValue(tracks, (track) => valueOf(track, ctx), sort.dir, ctx.locale).map(
    ({ item, index }) => ({ track: item, index }),
  );
}

/**
 * The width of a column after a drag of `delta` pixels from `startWidth`, given the title
 * column's width when the drag started: never under {@link MIN_COLUMN_WIDTH}, and never so wide
 * that the title gets less than {@link MIN_TITLE_WIDTH}.
 *
 * @param {number} startWidth
 * @param {number} delta
 * @param {number} titleWidth
 * @returns {number}
 */
export function dragWidth(startWidth, delta, titleWidth) {
  const max = Math.max(MIN_COLUMN_WIDTH, startWidth, startWidth + titleWidth - MIN_TITLE_WIDTH);
  return Math.round(Math.min(max, Math.max(MIN_COLUMN_WIDTH, startWidth + delta)));
}

/**
 * Stored widths cleaned up: unknown columns and values that are not a sane pixel width dropped.
 *
 * @param {any} widths
 * @returns {Object<string, number>}
 */
export function cleanWidths(widths) {
  const clean = {};
  if (!widths || typeof widths !== "object") return clean;
  for (const key of RESIZABLE) {
    const value = widths[key];
    if (Number.isFinite(value) && value >= MIN_COLUMN_WIDTH && value <= 2000)
      clean[key] = Math.round(value);
  }
  return clean;
}

/**
 * The column widths stored on this device; empty when there are none or storage is unavailable.
 *
 * @param {Storage} [storage]
 * @returns {Object<string, number>}
 */
export function loadWidths(storage = globalThis.localStorage) {
  try {
    return cleanWidths(JSON.parse(storage.getItem(WIDTHS_STORAGE_KEY) || "{}"));
  } catch {
    return {};
  }
}

/**
 * Stores the column widths on this device. A failure (private window, full storage) is ignored:
 * the widths then last until the page reloads.
 *
 * @param {Object<string, number>} widths
 * @param {Storage} [storage]
 */
export function saveWidths(widths, storage = globalThis.localStorage) {
  try {
    storage.setItem(WIDTHS_STORAGE_KEY, JSON.stringify(cleanWidths(widths)));
  } catch {
    // Not stored; the widths still apply until the page reloads.
  }
}

/**
 * True when the list in `next` is a different list than `prev`, not the same one with rows added
 * at the end (a next page). A sort is cleared on a new list and kept on a next page.
 *
 * @param {Object[]} prev
 * @param {Object[]} next
 * @returns {boolean}
 */
export function isNewList(prev, next) {
  if (next.length < prev.length) return true;
  if (prev.length === 0) return next.length > 0;
  return String(prev[0]?.id) !== String(next[0]?.id);
}
