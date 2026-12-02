/**
 * The Artiesten page's filters, tile text and curation tags (docs/designs/artist-browse-filters/).
 *
 * Kept out of Dashboard.svelte so the rules can be tested without mounting the page.
 */
import { apiBase, fetchMumaJson, jsonHeaders } from "./mumaApi.js";
import { SET_FORMS } from "./trackForm.js";

/**
 * The curation tags a tile shows, as the styleguide's curation state badges: pending is yellow,
 * rejected is red. A trusted or unknown name shows none.
 */
export const ARTIST_TAGS = Object.freeze({
  pending: Object.freeze({
    key: "artistBrowse.tag.pending",
    tone: "bg-yellow-500/10 text-yellow-500",
  }),
  rejected: Object.freeze({ key: "artistBrowse.tag.rejected", tone: "bg-red-500/10 text-red-500" }),
});

/** What one status call may ask, the server's MAX_STATUS_NAMES. */
export const MAX_STATUS_NAMES = 200;

/**
 * The `getArtistList` parameters for the page's filters.
 *
 * Genre and label go out only when set. In the sets view the list keeps the artists who have a
 * set, live set or podcast; the songs view sends no form, so it lists every artist as before.
 *
 * @param {Object} filters
 * @param {string} filters.sort - The `type` of getArtistList.
 * @param {string} filters.role
 * @param {string} [filters.search]
 * @param {string} [filters.genre]
 * @param {string} [filters.label]
 * @param {'songs'|'sets'} filters.viewMode
 * @param {number} filters.size
 * @param {number} filters.offset
 * @returns {Object}
 */
export function artistListParams({ sort, role, search, genre, label, viewMode, size, offset }) {
  const params = { type: sort, role, size, offset };
  if (search) params.query = search;
  if (genre) params.genre = genre;
  if (label) params.label = label;
  if (viewMode === "sets") params.form = SET_FORMS.join(",");
  return params;
}

/**
 * The line under an artist's name: "12 nummers · 3 releases", or "Artiest" when LMS sent no
 * counts (an older server, the offline answer without them).
 *
 * @param {{songCount?: number|string, albumCount?: number|string}} artist
 * @param {(key: string, values?: Object) => string} t - The i18n translate function.
 * @returns {string}
 */
export function artistTileSubtitle(artist, t) {
  const songs = Number(artist?.songCount);
  const releases = Number(artist?.albumCount);
  const parts = [];
  if (Number.isFinite(songs) && songs > 0)
    parts.push(t("artistBrowse.songCount", { count: songs }));
  if (Number.isFinite(releases) && releases > 0)
    parts.push(t("artistBrowse.releaseCount", { count: releases }));
  return parts.length ? parts.join(" · ") : t("common.artist");
}

/**
 * The tag for a curation status (its i18n key and colour classes), or null for none.
 *
 * @param {string|undefined} status - `pending`, `rejected`, `trusted` or `unknown`.
 * @returns {{key: string, tone: string}|null}
 */
export function artistTag(status) {
  return Object.hasOwn(ARTIST_TAGS, status ?? "") ? ARTIST_TAGS[status] : null;
}

/**
 * Posts `names` to a music-manager endpoint that takes `{names}`, in chunks of
 * {@link MAX_STATUS_NAMES}, and merges the `field` map of each answer. A failure stops and keeps
 * what came in so far; an abort is passed on.
 *
 * @param {string} path
 * @param {string} field
 * @param {string[]} names
 * @param {{signal?: AbortSignal, fetchJson: typeof fetchMumaJson}} options
 * @returns {Promise<Record<string, any>>}
 */
async function postNames(path, field, names, { signal, fetchJson }) {
  const unique = [...new Set((names || []).filter((name) => typeof name === "string" && name))];
  const found = {};
  for (let start = 0; start < unique.length; start += MAX_STATUS_NAMES) {
    const chunk = unique.slice(start, start + MAX_STATUS_NAMES);
    try {
      const body = await fetchJson(`${apiBase()}${path}`, {
        method: "POST",
        headers: jsonHeaders(),
        body: JSON.stringify({ names: chunk }),
        signal,
      });
      Object.assign(found, body?.[field] || {});
    } catch (e) {
      if (e?.name === "AbortError") throw e;
      console.warn("Music-manager name lookup unavailable:", path, e);
      return found;
    }
  }
  return found;
}

/**
 * The curation status of each name, from music-manager. A failure is an empty map: the tiles then
 * show without tags, and the page itself never fails over it.
 *
 * @param {string[]} names
 * @param {Object} [options]
 * @param {AbortSignal} [options.signal]
 * @param {typeof fetchMumaJson} [options.fetchJson] - Injected in tests.
 * @returns {Promise<Record<string, string>>}
 */
export function fetchArtistStatuses(names, { signal, fetchJson = fetchMumaJson } = {}) {
  return postNames("/api/rules/artists/status", "statuses", names, { signal, fetchJson });
}

/**
 * The main genres of each name (at most three, the biggest first), for the Artiesten list
 * (docs/designs/collection-list-view/). A failure is an empty map: the column stays empty.
 *
 * @param {string[]} names
 * @param {Object} [options]
 * @param {AbortSignal} [options.signal]
 * @param {typeof fetchMumaJson} [options.fetchJson] - Injected in tests.
 * @returns {Promise<Record<string, string[]>>}
 */
export function fetchArtistGenres(names, { signal, fetchJson = fetchMumaJson } = {}) {
  return postNames("/api/rules/artists/genres", "genres", names, { signal, fetchJson });
}
