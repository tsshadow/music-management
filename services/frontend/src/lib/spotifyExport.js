import { writable } from "svelte/store";
import { apiBase, getHeaders, jsonHeaders } from "./mumaApi.js";
import { fetchSpotifyTracksPage } from "./trackPages.js";

/**
 * The web side of "Exporteren naar Spotify" (docs/designs/spotify-playlist-export/): the calls to
 * music-manager's `/api/spotify` router and the pure functions the dialog and its buttons share.
 *
 * Every helper takes an optional `fetchImpl`, so the tests need no global fetch.
 */

/** The job phases during which the dialog polls the job every second. */
export const RUNNING_PHASES = new Set(["collecting", "matching", "waiting", "writing"]);

/** The most tracks a `list` export may post; the backend answers 400 above it. */
export const LIST_EXPORT_LIMIT = 10000;

/** How many tracks one `getSpotifyTracks` call asks for while a list is collected. */
export const LIST_PAGE_SIZE = 500;

/** The longest name Spotify's playlist gets; the backend answers 400 above it. */
export const NAME_MAX_LENGTH = 100;

/** The `?spotify=` words the OAuth callback adds to `return_to`. */
export const RETURN_STATUSES = ["connected", "cancelled", "not_allowed", "expired", "failed"];

const PENDING_KEY = "muma.spotifyExport.pending";

/**
 * An error the export API answered with. `code` is the backend's `detail` when it is a string,
 * such as `spotify_not_connected`.
 */
export class SpotifyExportError extends Error {
  /**
   * @param {number} status - The HTTP status.
   * @param {string|null} code - The `detail` word, when there was one.
   */
  constructor(status, code) {
    super(`Spotify export answered ${status}${code ? ` (${code})` : ""}`);
    this.name = "SpotifyExportError";
    this.status = status;
    this.code = code;
  }
}

/**
 * Throws a {@link SpotifyExportError} for a non-2xx response, else parses its JSON body.
 *
 * @param {Response} response
 * @returns {Promise<any>} The parsed body, or null for a 202/204 without one.
 */
async function bodyOf(response) {
  let body;
  try {
    body = await response.json();
  } catch {
    body = null;
  }
  if (!response.ok) {
    const detail = typeof body?.detail === "string" ? body.detail : null;
    throw new SpotifyExportError(response.status, detail);
  }
  return body;
}

/**
 * The signed-in user's Spotify state. An answer that is not 2xx (503: the server has no Spotify
 * client id) reads as not configured, so the buttons stay hidden.
 *
 * @param {{fetchImpl?: typeof fetch}} [options]
 * @returns {Promise<{configured: boolean, connected: boolean, display_name: string|null, spotify_user_id: string|null}>}
 */
export async function fetchSpotifyAccount({ fetchImpl = fetch } = {}) {
  const notConfigured = {
    configured: false,
    connected: false,
    display_name: null,
    spotify_user_id: null,
  };
  try {
    const response = await fetchImpl(`${apiBase()}/api/spotify/account`, {
      headers: getHeaders(),
    });
    if (!response.ok) return notConfigured;
    const body = await response.json();
    return {
      configured: body?.configured === true,
      connected: body?.connected === true,
      display_name: body?.display_name ?? null,
      spotify_user_id: body?.spotify_user_id ?? null,
    };
  } catch (error) {
    console.warn("Could not read the Spotify account state", error);
    return notConfigured;
  }
}

/** The last known Spotify account state, null until {@link loadSpotifyAccount} answered. */
export const spotifyAccount = writable(null);

let accountRequest = null;

/**
 * Loads the account state into {@link spotifyAccount}, once per page unless `force` is set. Every
 * export button calls it, so one request serves them all.
 *
 * @param {{force?: boolean, fetchImpl?: typeof fetch}} [options]
 * @returns {Promise<object>} The account state.
 */
export function loadSpotifyAccount({ force = false, fetchImpl = fetch } = {}) {
  if (!accountRequest || force) {
    accountRequest = fetchSpotifyAccount({ fetchImpl }).then((account) => {
      spotifyAccount.set(account);
      return account;
    });
  }
  return accountRequest;
}

/** Forgets the cached account request; for the tests. */
export function resetSpotifyAccountCache() {
  accountRequest = null;
  spotifyAccount.set(null);
}

/**
 * Starts the Spotify sign-in. Returns the URL of Spotify's own consent page.
 *
 * @param {string} returnTo - The frontend path the callback sends the browser back to.
 * @param {{fetchImpl?: typeof fetch}} [options]
 * @returns {Promise<string>}
 */
export async function connectSpotify(returnTo, { fetchImpl = fetch } = {}) {
  const response = await fetchImpl(`${apiBase()}/api/spotify/connect`, {
    method: "POST",
    headers: jsonHeaders(),
    body: JSON.stringify({ return_to: returnTo }),
  });
  const body = await bodyOf(response);
  return body.authorize_url;
}

/**
 * Deletes MuMa's access to the user's Spotify account. Playlists on Spotify stay.
 *
 * @param {{fetchImpl?: typeof fetch}} [options]
 * @returns {Promise<void>}
 */
export async function disconnectSpotify({ fetchImpl = fetch } = {}) {
  const response = await fetchImpl(`${apiBase()}/api/spotify/account`, {
    method: "DELETE",
    headers: getHeaders(),
  });
  await bodyOf(response);
}

/**
 * The last export of one MuMa list by this user, or null when it was never exported.
 *
 * @param {string} source - `lms`, `dynamic` or `list`.
 * @param {string} ref - The playlist id, or for a `list` its canonical definition string.
 * @param {{fetchImpl?: typeof fetch}} [options]
 * @returns {Promise<{spotify_playlist_url: string, public: boolean, total: number, added: number, exported_at: string, source_name: string}|null>}
 */
export async function fetchLastExport(source, ref, { fetchImpl = fetch } = {}) {
  const query = new URLSearchParams({ source, ref: String(ref) });
  const response = await fetchImpl(`${apiBase()}/api/spotify/exports/last?${query}`, {
    headers: getHeaders(),
  });
  if (response.status === 404) return null;
  return bodyOf(response);
}

/**
 * Starts an export job. A running job of the user answers with that job's id.
 *
 * @param {{source: string, ref?: string, definition?: object, name?: string, lms_track_ids?: string[]}} request
 * @param {{fetchImpl?: typeof fetch}} [options]
 * @returns {Promise<string>} The job id.
 * @throws {SpotifyExportError} With code `spotify_not_connected` on a 409.
 */
export async function startExport(request, { fetchImpl = fetch } = {}) {
  const response = await fetchImpl(`${apiBase()}/api/spotify/exports`, {
    method: "POST",
    headers: jsonHeaders(),
    body: JSON.stringify(request),
  });
  const body = await bodyOf(response);
  return body.job_id;
}

/**
 * One job's state.
 *
 * @param {string} jobId
 * @param {{fetchImpl?: typeof fetch}} [options]
 * @returns {Promise<object>}
 */
export async function fetchJob(jobId, { fetchImpl = fetch } = {}) {
  const response = await fetchImpl(`${apiBase()}/api/spotify/jobs/${encodeURIComponent(jobId)}`, {
    headers: getHeaders(),
  });
  return bodyOf(response);
}

/**
 * The user's running or last job, or null when there is none.
 *
 * @param {{fetchImpl?: typeof fetch}} [options]
 * @returns {Promise<object|null>}
 */
export async function fetchCurrentJob({ fetchImpl = fetch } = {}) {
  const response = await fetchImpl(`${apiBase()}/api/spotify/jobs/current`, {
    headers: getHeaders(),
  });
  if (response.status === 404) return null;
  return bodyOf(response);
}

/**
 * A person's decision on one track's match: `accept`, `pick` (with `spotify_track_id`), `link`
 * (with `url`) or `reject`.
 *
 * @param {string} trackUid
 * @param {{action: string, spotify_track_id?: string, url?: string}} decision
 * @param {{fetchImpl?: typeof fetch}} [options]
 * @returns {Promise<object>} The updated report row.
 */
export async function updateMatch(trackUid, decision, { fetchImpl = fetch } = {}) {
  const response = await fetchImpl(
    `${apiBase()}/api/spotify/matches/${encodeURIComponent(trackUid)}`,
    { method: "PUT", headers: jsonHeaders(), body: JSON.stringify(decision) },
  );
  return bodyOf(response);
}

/**
 * Writes the matched tracks of a `ready` job to the Spotify playlist.
 *
 * @param {string} jobId
 * @param {{name: string, public: boolean}} options
 * @param {{fetchImpl?: typeof fetch}} [fetchOptions]
 * @returns {Promise<void>}
 */
export async function writePlaylist(jobId, { name, public: isPublic }, { fetchImpl = fetch } = {}) {
  const response = await fetchImpl(
    `${apiBase()}/api/spotify/jobs/${encodeURIComponent(jobId)}/write`,
    {
      method: "POST",
      headers: jsonHeaders(),
      body: JSON.stringify({ name, public: isPublic }),
    },
  );
  await bodyOf(response);
}

/**
 * A song list's query as the export stores it: without `offset` and `count`, without keys whose
 * value is undefined, null or empty, keys sorted. Two queries that differ only in key order give the
 * same definition, so they update the same Spotify playlist.
 *
 * @param {Record<string, unknown>} params - The page's `trackQueryParams()`.
 * @returns {Record<string, unknown>}
 */
export function canonicalDefinition(params) {
  const definition = {};
  for (const key of Object.keys(params ?? {}).sort()) {
    if (key === "offset" || key === "count") continue;
    const value = params[key];
    if (value === undefined || value === null || value === "") continue;
    definition[key] = value;
  }
  return definition;
}

/**
 * The `ref` of a `list` export: its canonical definition as a JSON string.
 *
 * @param {Record<string, unknown>} params
 * @returns {string}
 */
export function definitionRef(params) {
  return JSON.stringify(canonicalDefinition(params));
}

/**
 * Pages through a song list to the end, or to {@link LIST_EXPORT_LIMIT} tracks, folding versions
 * together as the page does when `dedupe` is set. Returns the LMS track ids in the list's order.
 *
 * @param {Record<string, unknown>} params - The list's query, without `offset`/`count`.
 * @param {object} [options]
 * @param {boolean} [options.dedupe] - Fold versions of a song together, as the page does.
 * @param {(count: number) => void} [options.onProgress] - Called with the ids collected so far.
 * @param {AbortSignal} [options.signal]
 * @param {number} [options.limit]
 * @param {number} [options.pageSize]
 * @param {typeof fetchSpotifyTracksPage} [options.fetchPage] - Injected by the tests.
 * @returns {Promise<string[]>}
 */
export async function collectListTrackIds(
  params,
  {
    dedupe = false,
    onProgress = () => {},
    signal,
    limit = LIST_EXPORT_LIMIT,
    pageSize = LIST_PAGE_SIZE,
    fetchPage = fetchSpotifyTracksPage,
  } = {},
) {
  const query = canonicalDefinition(params);
  const seen = dedupe ? new Map() : null;
  const ids = [];
  let offset = 0;
  let hasMore = true;
  while (hasMore && ids.length < limit) {
    if (signal?.aborted) throw new DOMException("Aborted", "AbortError");
    const page = await fetchPage(query, offset, { pageSize, seen, signal });
    for (const track of page.tracks) {
      if (ids.length >= limit) break;
      if (track?.id !== undefined && track?.id !== null) ids.push(String(track.id));
    }
    onProgress(ids.length);
    hasMore = page.hasMore && page.nextOffset > offset;
    offset = page.nextOffset;
  }
  return ids;
}

/**
 * The rows of a report that are not in the Spotify playlist, by why.
 *
 * `notFound` holds the rows MuMa searched for and did not find, plus the ones a person marked
 * "Niet op Spotify": both can still get a pasted link.
 *
 * @param {object[]} tracks - `report.tracks`.
 * @returns {{review: object[], skipped: object[], notFound: object[], notInLibrary: object[], otherVersion: object[]}}
 */
export function groupReport(tracks) {
  const groups = { review: [], skipped: [], notFound: [], notInLibrary: [], otherVersion: [] };
  for (const track of tracks ?? []) {
    if (track.status === "review") groups.review.push(track);
    else if (track.status === "skipped") groups.skipped.push(track);
    else if (track.status === "not_found" || track.status === "rejected")
      groups.notFound.push(track);
    else if (track.status === "not_in_library") groups.notInLibrary.push(track);
    else if (track.status === "matched" && track.other_version) groups.otherVersion.push(track);
  }
  return groups;
}

/**
 * The summary line's three numbers: found, to review, and everything else ("niet gevonden"), out
 * of the total. Counted from the rows when the report has them, so a decision made in the dialog
 * shows at once; else from the report's own counts.
 *
 * @param {object|null|undefined} report
 * @returns {{total: number, found: number, review: number, notFound: number}}
 */
export function summaryCounts(report) {
  if (!report) return { total: 0, found: 0, review: 0, notFound: 0 };
  const tracks = Array.isArray(report.tracks) ? report.tracks : null;
  const total = tracks ? tracks.length : Number(report.total) || 0;
  const found = tracks
    ? tracks.filter((track) => track.status === "matched").length
    : Number(report.matched) || 0;
  const review = tracks
    ? tracks.filter((track) => track.status === "review").length
    : Number(report.review) || 0;
  return { total, found, review, notFound: Math.max(0, total - found - review) };
}

/**
 * The "Kopieer lijst" text: one line per track that was searched and not found (or marked "Niet op
 * Spotify"), "Artist - Title", in playlist order.
 *
 * @param {object[]} tracks - `report.tracks`.
 * @returns {string}
 */
export function notFoundText(tracks) {
  return (tracks ?? [])
    .filter((track) => track.status === "not_found" || track.status === "rejected")
    .map((track) => [track.artist, track.title].filter(Boolean).join(" - "))
    .join("\n");
}

/**
 * Replaces one row of a report by the row `PUT /matches` returned, matched on `track_uid` (a track
 * that is in the list twice changes in both places) and returns a new report.
 *
 * @param {object} report
 * @param {object} row - The updated row.
 * @returns {object}
 */
export function replaceReportRow(report, row) {
  if (!report || !row) return report;
  const tracks = (report.tracks ?? []).map((track) =>
    track.track_uid === row.track_uid ? { ...track, ...row, position: track.position } : track,
  );
  return { ...report, tracks };
}

/**
 * The Spotify track id in a pasted link: `https://open.spotify.com/track/<id>` (with or without a
 * locale segment or query) or `spotify:track:<id>`. Null for anything else. The backend checks
 * again; this only keeps the button disabled for text that cannot be a link.
 *
 * @param {string} text
 * @returns {string|null}
 */
export function parseSpotifyTrackLink(text) {
  const value = String(text ?? "").trim();
  const uri = /^spotify:track:([A-Za-z0-9]{22})$/.exec(value);
  if (uri) return uri[1];
  const url =
    /^https?:\/\/open\.spotify\.com\/(?:intl-[a-z]{2}(?:-[A-Za-z]{2})?\/)?track\/([A-Za-z0-9]{22})(?:[/?#].*)?$/.exec(
      value,
    );
  return url ? url[1] : null;
}

/**
 * The page on Spotify that plays a track.
 *
 * @param {string} id - A Spotify track id.
 * @returns {string}
 */
export function spotifyTrackUrl(id) {
  return `https://open.spotify.com/track/${id}`;
}

/**
 * A length as `m:ss`, from seconds or (with `ms`) milliseconds. An empty string when unknown.
 *
 * @param {number|null|undefined} value
 * @param {{ms?: boolean}} [options]
 * @returns {string}
 */
export function formatLength(value, { ms = false } = {}) {
  const number = Number(value);
  if (value === null || value === undefined || !Number.isFinite(number) || number <= 0) return "";
  const seconds = Math.round(ms ? number / 1000 : number);
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(seconds % 60).padStart(2, "0")}`;
}

/**
 * Whether a job found on opening the dialog belongs to this dialog. A running job always does,
 * because the backend runs one job per user and a new start would return it anyway. A finished
 * one only when it is the same source and ref.
 *
 * @param {object|null} job
 * @param {string} source
 * @param {string} ref
 * @returns {boolean}
 */
export function jobBelongsTo(job, source, ref) {
  if (!job) return false;
  if (RUNNING_PHASES.has(job.phase)) return true;
  return job.source === source && String(job.ref) === String(ref);
}

/**
 * Reads and removes the `?spotify=` word the OAuth callback added to the address, so a reload
 * does not show the notice again.
 *
 * @param {{location?: Location, history?: History}} [win]
 * @returns {string|null} One of {@link RETURN_STATUSES}, or null.
 */
export function consumeSpotifyReturn(win = typeof window === "undefined" ? {} : window) {
  const location = win.location;
  if (!location?.search) return null;
  const params = new URLSearchParams(location.search);
  const status = params.get("spotify");
  if (status === null) return null;
  params.delete("spotify");
  const rest = params.toString();
  const url = `${location.pathname}${rest ? `?${rest}` : ""}${location.hash ?? ""}`;
  try {
    win.history?.replaceState(win.history.state, "", url);
  } catch (error) {
    console.warn("Could not remove the spotify parameter from the address", error);
  }
  return RETURN_STATUSES.includes(status) ? status : "failed";
}

/** The `?spotify=` word of this page load, set once by `App.svelte`. */
export const spotifyReturn = writable(null);

/**
 * Remembers which export the user was about to start before the Spotify sign-in, so the button of
 * that list can open its dialog again when the browser comes back.
 *
 * @param {{source: string, ref: string}} pending
 * @param {Storage} [storage]
 */
export function rememberPendingExport(pending, storage = globalThis.sessionStorage) {
  try {
    storage?.setItem(PENDING_KEY, JSON.stringify({ source: pending.source, ref: pending.ref }));
  } catch {
    // A blocked storage only costs the reopen.
  }
}

/**
 * Takes the remembered export when it is the given one, and forgets it.
 *
 * @param {string} source
 * @param {string} ref
 * @param {Storage} [storage]
 * @returns {boolean} Whether this list was the one waiting.
 */
export function takePendingExport(source, ref, storage = globalThis.sessionStorage) {
  try {
    const raw = storage?.getItem(PENDING_KEY);
    if (!raw) return false;
    const pending = JSON.parse(raw);
    if (pending?.source !== source || String(pending?.ref) !== String(ref)) return false;
    storage.removeItem(PENDING_KEY);
    return true;
  } catch {
    return false;
  }
}
