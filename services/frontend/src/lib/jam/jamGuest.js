/**
 * The guest side of a jam: the calls of the public `/jam` page and the pure helpers it shows
 * with (docs/designs/jam/technical.md, "Guest").
 *
 * A guest has no account. `join` gives a guest id and a secret once; the page keeps them in
 * sessionStorage and sends them as `X-Jam-Guest: <guest_id>.<secret>`. A cover image cannot send
 * a header, so its address carries the same value as `?g=`.
 */
import { apiBase } from "../mumaApi.js";
import { detailOf, JamApiError, newIdempotencyKey } from "./jamApi.js";

/** The path of the guest page. */
export const JAM_PATH = "/jam";
/** The sessionStorage key of the guest session. */
export const GUEST_SESSION_KEY = "muma_jam_guest";
/** How often the guest page reads the state, in ms. */
export const GUEST_POLL_MS = 2000;
/** How long search waits after the last key press, in ms. */
export const SEARCH_DEBOUNCE_MS = 300;
/** The shortest search the server answers. */
export const MIN_SEARCH_LENGTH = 2;
/** The longest nickname, after trim. */
export const MAX_NICKNAME_LENGTH = 32;

/**
 * Whether a path is the guest page.
 *
 * @param {string} pathname
 * @returns {boolean}
 */
export function isJamGuestPath(pathname) {
  return /^\/jam\/?$/.test(String(pathname ?? ""));
}

/**
 * The invite token in a URL fragment such as `#t=<token>`, or null.
 *
 * @param {string} hash
 * @returns {string|null}
 */
export function tokenFromHash(hash) {
  const raw = String(hash ?? "").replace(/^#/, "");
  if (!raw) return null;
  const token = new URLSearchParams(raw).get("t");
  return token && token.trim() ? token.trim() : null;
}

/**
 * The digits of a typed PIN, at most six: spaces and dashes a person types are dropped.
 *
 * @param {string} value
 * @returns {string}
 */
export function cleanPin(value) {
  return String(value ?? "")
    .replace(/\D/g, "")
    .slice(0, 6);
}

/**
 * Whether a PIN is six digits.
 *
 * @param {string} pin
 * @returns {boolean}
 */
export function isValidPin(pin) {
  return /^\d{6}$/.test(String(pin ?? ""));
}

/**
 * A PIN for reading: "482 913".
 *
 * @param {string|null|undefined} pin
 * @returns {string}
 */
export function formatPin(pin) {
  const digits = String(pin ?? "");
  return digits.length === 6 ? `${digits.slice(0, 3)} ${digits.slice(3)}` : digits;
}

/**
 * The nickname to send, or null when it is empty or too long.
 *
 * @param {string} value
 * @returns {string|null}
 */
export function cleanNickname(value) {
  const nickname = String(value ?? "").trim();
  if (!nickname || nickname.length > MAX_NICKNAME_LENGTH) return null;
  return nickname;
}

/**
 * Where the song is now, in ms: the reported position plus the time since the report while it
 * plays, never past the end.
 *
 * @param {{status?: string, position_ms?: number, reported_at?: string}|null|undefined} playback
 * @param {number} nowMs
 * @param {number} [durationSeconds]
 * @returns {number}
 */
export function extrapolatePosition(playback, nowMs, durationSeconds) {
  if (!playback) return 0;
  let position = Number(playback.position_ms) || 0;
  if (playback.status === "playing" && playback.reported_at) {
    const reportedAt = Date.parse(playback.reported_at);
    if (Number.isFinite(reportedAt)) position += Math.max(0, nowMs - reportedAt);
  }
  if (Number.isFinite(durationSeconds) && durationSeconds > 0) {
    position = Math.min(position, durationSeconds * 1000);
  }
  return Math.max(0, position);
}

/**
 * Whether the guest may remove a song from the queue: one they added, which the server marks
 * `mine` (by guest id, so two guests with the same nickname do not get each other's songs). The
 * song that plays is not in the queue list, so it never gets the button.
 *
 * @param {object} song
 * @returns {boolean}
 */
export function canRemove(song) {
  if (!song || !Number.isInteger(song.occurrence)) return false;
  return song.mine === true;
}

/**
 * The i18n key for a failed guest request.
 *
 * @param {number} status
 * @param {string|null} detail
 * @returns {string}
 */
export function errorKey(status, detail) {
  if (status === 429) return "jam.guest.error.tooMany";
  if (status === 404) return "jam.guest.error.notFound";
  if (status === 410) return "jam.guest.ended";
  if (status === 401) return "jam.guest.removed";
  if (detail === "jam_full") return "jam.guest.error.full";
  if (detail === "guest_limit") return "jam.guest.error.guestLimit";
  if (detail === "duplicate") return "jam.guest.error.duplicate";
  if (detail === "not_playable") return "jam.guest.error.notPlayable";
  if (detail === "playback_off") return "jam.guest.error.playbackOff";
  if (status === 422) return "jam.guest.error.invalid";
  return "jam.guest.error.generic";
}

/**
 * Reads the guest session of this tab.
 *
 * @param {Storage|undefined} [storage]
 * @returns {{jam_id: string, guest_id: string, secret: string, nickname: string}|null}
 */
export function loadGuestSession(storage = globalThis.sessionStorage) {
  try {
    const raw = storage?.getItem(GUEST_SESSION_KEY);
    if (!raw) return null;
    const session = JSON.parse(raw);
    if (!session?.jam_id || !session?.guest_id || !session?.secret) return null;
    return session;
  } catch {
    return null;
  }
}

/**
 * Keeps the guest session for this tab, or forgets it (null).
 *
 * @param {object|null} session
 * @param {Storage|undefined} [storage]
 */
export function saveGuestSession(session, storage = globalThis.sessionStorage) {
  try {
    if (session) storage?.setItem(GUEST_SESSION_KEY, JSON.stringify(session));
    else storage?.removeItem(GUEST_SESSION_KEY);
  } catch {
    // Without storage the session lasts until the page reloads.
  }
}

/**
 * The value of `X-Jam-Guest` and of `?g=`.
 *
 * @param {{guest_id: string, secret: string}} session
 * @returns {string}
 */
export function guestCredential(session) {
  return `${session.guest_id}.${session.secret}`;
}

/**
 * The address of a cover the state names (`/api/jams/...`), with the guest secret as `?g=`.
 *
 * @param {string|null|undefined} coverUrl
 * @param {{guest_id: string, secret: string}|null} session
 * @param {string} [base] - The API base, `/muma` behind nginx.
 * @returns {string|null}
 */
export function guestCoverUrl(coverUrl, session, base = apiBase()) {
  if (!coverUrl || !session) return null;
  const absolute = /^https?:\/\//i.test(coverUrl) ? coverUrl : `${base}${coverUrl}`;
  const separator = absolute.includes("?") ? "&" : "?";
  return `${absolute}${separator}g=${encodeURIComponent(guestCredential(session))}`;
}

/**
 * Sends one guest request.
 *
 * @param {string} path - After `/api/jams`.
 * @param {{method?: string, body?: object, session?: object|null, fetchImpl?: typeof fetch}} [options]
 * @returns {Promise<{status: number, data: any}>}
 * @throws {JamApiError}
 */
async function guestRequest(
  path,
  { method = "GET", body, session = null, fetchImpl = fetch } = {},
) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (session) headers["X-Jam-Guest"] = guestCredential(session);
  const response = await fetchImpl(`${apiBase()}/api/jams${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  let data = null;
  if (response.status !== 204) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  }
  if (!response.ok) throw new JamApiError(response.status, detailOf(data), data);
  return { status: response.status, data };
}

const id = encodeURIComponent;

/**
 * The path of a guest search, after `/api/jams`. An empty value and offset 0 are left out.
 *
 * @param {string} jamId
 * @param {string} q
 * @param {{genreId?: number|null, labelId?: number|null, offset?: number}} [filters]
 * @returns {string}
 */
export function searchPath(jamId, q, { genreId = null, labelId = null, offset = 0 } = {}) {
  const params = new URLSearchParams();
  const text = String(q ?? "").trim();
  if (text) params.set("q", text);
  if (genreId) params.set("genre_id", String(genreId));
  if (labelId) params.set("label_id", String(labelId));
  if (offset) params.set("offset", String(offset));
  const query = params.toString();
  return `/${id(jamId)}/guest/search${query ? `?${query}` : ""}`;
}

/**
 * Whether a typed search is one the server answers: empty (browse) or 2 or more characters.
 *
 * @param {string} q
 * @returns {boolean}
 */
export function isSearchable(q) {
  const text = String(q ?? "").trim();
  return text.length === 0 || text.length >= MIN_SEARCH_LENGTH;
}

/**
 * The facet entries whose name contains `filter`, case-insensitive.
 *
 * @template {{name: string}} T
 * @param {T[]} entries
 * @param {string} filter
 * @returns {T[]}
 */
export function filterFacets(entries, filter) {
  const needle = String(filter ?? "")
    .trim()
    .toLowerCase();
  if (!needle) return entries;
  return entries.filter((entry) => String(entry.name).toLowerCase().includes(needle));
}

/** The guest calls, one function each; a module object so a test can replace any of them. */
export const guestApi = {
  /**
   * Joins with a PIN or a QR token.
   *
   * @param {{pin?: string, token?: string, nickname: string}} body
   * @returns {Promise<{jam_id: string, guest_id: string, secret: string}>}
   */
  async join(body) {
    return (await guestRequest("/join", { method: "POST", body })).data;
  },

  /**
   * The state, or null when the revision is still `since`.
   *
   * @param {object} session
   * @param {number|null} since
   * @returns {Promise<object|null>}
   */
  async state(session, since) {
    const query = since === null || since === undefined ? "" : `?since=${since}`;
    return (await guestRequest(`/${id(session.jam_id)}/guest/state${query}`, { session })).data;
  },

  /**
   * One page of songs: the newest when `q` is empty, else the songs that match every word.
   *
   * @param {object} session
   * @param {string} q
   * @param {{genreId?: number|null, labelId?: number|null, offset?: number}} [filters]
   * @returns {Promise<{results: object[], nextOffset: number|null}>}
   */
  async search(session, q, filters = {}) {
    const { data } = await guestRequest(searchPath(session.jam_id, q, filters), { session });
    return { results: data?.results ?? [], nextOffset: data?.next_offset ?? null };
  },

  /**
   * The genres and labels a guest can filter on.
   *
   * @param {object} session
   * @returns {Promise<{genres: {id: number, name: string, count: number}[], labels: {id: number, name: string, count: number}[]}>}
   */
  async facets(session) {
    const { data } = await guestRequest(`/${id(session.jam_id)}/guest/facets`, { session });
    return { genres: data?.genres ?? [], labels: data?.labels ?? [] };
  },

  /**
   * Sends a command: add, remove, play, pause, next or previous.
   *
   * @param {object} session
   * @param {{kind: string, target_occurrence?: number|null, track_uid?: string}} command
   * @returns {Promise<{seq: number}>}
   */
  async command(session, command) {
    const body = { idempotency_key: newIdempotencyKey(), ...command };
    return (
      await guestRequest(`/${id(session.jam_id)}/guest/commands`, {
        method: "POST",
        body,
        session,
      })
    ).data;
  },

  /**
   * Leaves the jam.
   *
   * @param {object} session
   */
  async leave(session) {
    await guestRequest(`/${id(session.jam_id)}/guest/leave`, { method: "POST", session });
  },
};
