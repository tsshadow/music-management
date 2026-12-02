/**
 * The owner and host-device calls of the jam API (docs/designs/jam/technical.md, "API Contract").
 *
 * Every call goes to music-manager under `/api/jams` with the account's `X-API-Key`, through the
 * same gate as every other MuMa call. The guest calls are in `jamGuest.js`: they carry a guest
 * secret and no key.
 */
import { apiBase, gatedFetch, getHeaders } from "../mumaApi.js";

/**
 * An answer of the jam API that is not a success.
 *
 * `status` is the HTTP status, `detail` the `detail` field of the body (`already_active`,
 * `not_host_device`, ...) and `body` the whole parsed body, when there was one.
 */
export class JamApiError extends Error {
  /**
   * @param {number} status
   * @param {string|null} detail
   * @param {object|null} body
   */
  constructor(status, detail, body) {
    super(`Jam request failed: ${status}${detail ? ` ${detail}` : ""}`);
    this.name = "JamApiError";
    this.status = status;
    this.detail = detail;
    this.body = body;
  }
}

/**
 * The `detail` of an error body: a plain string, or the `detail` of FastAPI's nested shape.
 *
 * @param {unknown} body
 * @returns {string|null}
 */
export function detailOf(body) {
  if (!body || typeof body !== "object") return null;
  const detail = /** @type {any} */ (body).detail;
  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object" && typeof detail.detail === "string") {
    return detail.detail;
  }
  return null;
}

/**
 * Sends one owner request and reads the answer.
 *
 * @param {string} path - After `/api/jams`, with its query.
 * @param {{method?: string, body?: object}} [options]
 * @returns {Promise<{status: number, data: any}>} `data` is null for 204.
 * @throws {JamApiError} For a status of 400 and up.
 */
export async function jamRequest(path, { method = "GET", body } = {}) {
  const init = {
    method,
    headers: getHeaders(body === undefined ? {} : { "Content-Type": "application/json" }),
  };
  if (body !== undefined) init.body = JSON.stringify(body);
  const response = await gatedFetch(`${apiBase()}/api/jams${path}`, init);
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
 * The owner and host calls, one function each. A module object, so a test can replace any of
 * them with `vi.spyOn`.
 */
export const jamApi = {
  /**
   * Starts a jam with this device as its host device.
   *
   * @param {{device_id: string, device_name: string, queue: object[], current_index: number,
   *   guest_playback?: boolean}} body
   * @returns {Promise<object>} The state, with `qr_url`.
   */
  async start(body) {
    return (await jamRequest("", { method: "POST", body })).data;
  },

  /**
   * The active jam of the account, or null.
   *
   * @param {string} deviceId
   * @returns {Promise<object|null>} The state with `is_host_device`.
   */
  async active(deviceId) {
    return (await jamRequest(`/active?device_id=${id(deviceId)}`)).data;
  },

  /**
   * The owner state, or null when the revision is still `since`.
   *
   * @param {string} jamId
   * @param {number|null} [since]
   * @returns {Promise<object|null>}
   */
  async state(jamId, since = null) {
    const query = since === null || since === undefined ? "" : `?since=${since}`;
    return (await jamRequest(`/${id(jamId)}/state${query}`)).data;
  },

  /**
   * Switches playback control for guests on or off.
   *
   * @param {string} jamId
   * @param {boolean} guestPlayback
   * @returns {Promise<object>} The state.
   */
  async setGuestPlayback(jamId, guestPlayback) {
    return (
      await jamRequest(`/${id(jamId)}`, {
        method: "PATCH",
        body: { guest_playback: guestPlayback },
      })
    ).data;
  },

  /**
   * Revokes the invite and makes a new PIN and QR address.
   *
   * @param {string} jamId
   * @returns {Promise<{pin: string, qr_url: string}>}
   */
  async newInvite(jamId) {
    return (await jamRequest(`/${id(jamId)}/invite`, { method: "POST" })).data;
  },

  /**
   * Removes a guest from the jam.
   *
   * @param {string} jamId
   * @param {string} guestId
   */
  async removeGuest(jamId, guestId) {
    await jamRequest(`/${id(jamId)}/guests/${id(guestId)}`, { method: "DELETE" });
  },

  /**
   * Ends the jam. Also answers 204 when it already ended.
   *
   * @param {string} jamId
   */
  async end(jamId) {
    await jamRequest(`/${id(jamId)}/end`, { method: "POST" });
  },

  /**
   * Sends a command as the owner, from a device that is not the host device.
   *
   * @param {string} jamId
   * @param {{idempotency_key: string, kind: string, target_occurrence?: number|null}} command
   * @returns {Promise<{seq: number}>}
   */
  async command(jamId, command) {
    return (await jamRequest(`/${id(jamId)}/commands`, { method: "POST", body: command })).data;
  },

  /**
   * The commands after `after` for the host device.
   *
   * @param {string} jamId
   * @param {string} deviceId
   * @param {number} after
   * @returns {Promise<{commands: object[], status: string}>}
   */
  async hostCommands(jamId, deviceId, after) {
    return (
      await jamRequest(`/${id(jamId)}/host/commands?device_id=${id(deviceId)}&after=${after}`)
    ).data;
  },

  /**
   * Reports the queue and the playback of the host device.
   *
   * @param {string} jamId
   * @param {object} report
   * @returns {Promise<{revision: number, occurrences: number[]}>}
   */
  async hostReport(jamId, report) {
    return (await jamRequest(`/${id(jamId)}/host/report`, { method: "POST", body: report })).data;
  },
};

/**
 * A fresh idempotency key for one command.
 *
 * @returns {string}
 */
export function newIdempotencyKey() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID();
  const hex = Array.from({ length: 32 }, () => Math.floor(Math.random() * 16).toString(16));
  return `${hex.slice(0, 8).join("")}-${hex.slice(8, 12).join("")}-4${hex
    .slice(13, 16)
    .join("")}-a${hex.slice(17, 20).join("")}-${hex.slice(20).join("")}`;
}
