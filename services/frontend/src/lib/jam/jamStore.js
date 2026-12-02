/**
 * The jam as the signed-in app sees it (docs/designs/jam/): the active jam of the account, the
 * QR address, and the calls of the jam sheet.
 *
 * Two kinds of device show a jam:
 *
 * - The host device plays it. In a browser that is this page, with `jamHost.js` as its loop; in
 *   the app it is the native `PlaybackService`, reached through `platform.player.jam*`.
 * - Any other device of the account shows it with "Playing on <device>" and sends commands as a
 *   controller.
 *
 * `Player.svelte` calls `initJam` once it is mounted and registers its transport through
 * `registerJamPlayer`, so the loop drives the same functions as the player's own buttons.
 */
import { get, writable } from "svelte/store";

import { currentTrack, playlist } from "../store.js";
import { platform } from "../platform/index.js";
import { jamApi, newIdempotencyKey } from "./jamApi.js";
import { createJamHost } from "./jamHost.js";
import { browserName, jamDeviceId } from "./jamDevice.js";
import {
  assignOccurrences,
  currentIndexOf,
  occurrencesOfState,
  reportWindow,
  toQueueItem,
} from "./jamQueue.js";

/** How often the owner state is read while a jam is known, in ms. */
export const STATE_POLL_MS = 2000;
/** How often a device without a jam asks whether another device started one, in ms. */
export const ACTIVE_CHECK_MS = 60000;
/** The sessionStorage key prefix of the QR address of a jam. */
export const QR_KEY_PREFIX = "muma_jam_qr_";

/**
 * The active jam: the owner State of the contract plus `is_host_device`, or null.
 *
 * @type {import('svelte/store').Writable<object|null>}
 */
export const activeJam = writable(null);

/** The QR address of the active jam, or null when this device never got one. */
export const jamQrUrl = writable(null);

/** Whether the jam sheet is open. */
export const jamSheetOpen = writable(false);

/** The functions of the player the host loop drives, from `registerJamPlayer`. */
let playerControls = null;
/** The host loop while this browser hosts a jam. */
let host = null;
/** The poll timer of the owner state. */
let watchTimer = null;
let lastActiveCheck = 0;
let watching = false;
/** True while the app reads its jam from the native service. */
let nativeJam = false;

/**
 * Makes the player's transport available to the host loop.
 *
 * @param {{next: Function, previous: Function, play: Function, pause: Function,
 *   status: function(): string, positionMs: function(): number}} controls
 * @returns {function(): void} Removes them again, for `onMount`.
 */
export function registerJamPlayer(controls) {
  playerControls = controls;
  return () => {
    if (playerControls === controls) playerControls = null;
  };
}

/**
 * Completes a QR address the server gave without an origin.
 *
 * @param {string|null|undefined} url
 * @param {string} origin
 * @returns {string|null}
 */
export function absoluteJamUrl(url, origin) {
  if (!url) return null;
  if (/^https?:\/\//i.test(url)) return url;
  return `${origin.replace(/\/+$/, "")}${url.startsWith("/") ? "" : "/"}${url}`;
}

/**
 * The public origin guests open: the page's own in a browser, the server address in the app.
 *
 * @returns {string}
 */
export function publicOrigin() {
  if (platform.system.isNative) {
    const server = platform.system.serverUrl?.()?.subsonic;
    try {
      if (server) return new URL(server).origin;
    } catch {
      // A server address that is not a URL falls back to the page.
    }
  }
  return globalThis.location?.origin ?? "";
}

/**
 * Reads the QR address kept for a jam in this tab.
 *
 * @param {string} jamId
 * @returns {string|null}
 */
function storedQrUrl(jamId) {
  try {
    return globalThis.sessionStorage?.getItem(QR_KEY_PREFIX + jamId) ?? null;
  } catch {
    return null;
  }
}

/**
 * Keeps the QR address of a jam: the server keeps only its hash.
 *
 * @param {string} jamId
 * @param {string|null|undefined} url
 */
function rememberQrUrl(jamId, url) {
  const absolute = absoluteJamUrl(url, publicOrigin());
  if (!absolute) return;
  jamQrUrl.set(absolute);
  try {
    globalThis.sessionStorage?.setItem(QR_KEY_PREFIX + jamId, absolute);
  } catch {
    // The address still shows until a reload.
  }
}

/**
 * A native state in the contract's shape, or null. The plugin may wrap it in `{jam}`.
 *
 * @param {unknown} payload
 * @returns {object|null}
 */
export function normalizeNativeJam(payload) {
  if (!payload || typeof payload !== "object") return null;
  const raw = /** @type {any} */ (payload);
  const jam = raw.jam ?? raw.state ?? raw;
  if (!jam || typeof jam !== "object" || !jam.jam_id || jam.status === "ended") return null;
  // The native service sends `active: false` when its jam ended.
  if (jam.active === false) return null;
  return { ...jam, is_host_device: jam.is_host_device ?? true, qr_url: raw.qr_url ?? jam.qr_url };
}

/**
 * Puts a state into the stores, or clears them. Starts or stops the host loop to match.
 *
 * @param {object|null} state
 */
export function applyJamState(state) {
  if (!state?.jam_id || state.status === "ended") {
    stopHost();
    activeJam.set(null);
    jamQrUrl.set(null);
    return;
  }
  const previous = get(activeJam);
  const isHostDevice =
    state.is_host_device ??
    (previous?.jam_id === state.jam_id ? previous.is_host_device : undefined) ??
    false;
  const next = { ...state, is_host_device: isHostDevice };
  activeJam.set(next);
  if (state.qr_url) rememberQrUrl(state.jam_id, state.qr_url);
  else if (previous?.jam_id !== state.jam_id) jamQrUrl.set(storedQrUrl(state.jam_id));
  if (isHostDevice && !platform.player.hostsJam) startHost(state.jam_id);
  else stopHost();
}

/**
 * Starts the host loop of this browser for a jam, once.
 *
 * @param {string} jamId
 */
function startHost(jamId) {
  if (host?.jamId === jamId && host.loop.running()) return;
  stopHost();
  const loop = createJamHost({
    api: jamApi,
    jamId,
    deviceId: jamDeviceId(),
    queue: { get: () => get(playlist), set: (tracks) => playlist.set(tracks) },
    current: { get: () => get(currentTrack) },
    player: {
      status: () => playerControls?.status() ?? platform.player.state().status,
      positionMs: () =>
        playerControls?.positionMs() ?? Math.round(platform.player.state().position * 1000),
      next: () => playerControls?.next(),
      previous: () => playerControls?.previous(),
      play: () => playerControls?.play(),
      pause: () => playerControls?.pause(),
    },
    onEnd: (reason) => {
      if (get(activeJam)?.jam_id !== jamId) return;
      if (reason === "not_host_device") {
        activeJam.update((jam) => (jam ? { ...jam, is_host_device: false } : jam));
      } else {
        applyJamState(null);
      }
    },
  });
  host = { jamId, loop };
  loop.start();
}

/** Stops the host loop, when one runs. */
function stopHost() {
  host?.loop.stop();
  host = null;
}

/**
 * Reads the owner state once, or asks whether a jam is active when none is known.
 */
export async function refreshJam() {
  const jam = get(activeJam);
  try {
    if (jam) {
      const state = await jamApi.state(jam.jam_id, jam.revision ?? null);
      if (state && get(activeJam)?.jam_id === jam.jam_id) applyJamState(state);
      return;
    }
    if (nativeJam) return;
    lastActiveCheck = Date.now();
    const active = await jamApi.active(jamDeviceId());
    // A jam started on this device while the question was out wins over its "none".
    if (active || !get(activeJam)) applyJamState(active);
  } catch (error) {
    const status = /** @type {any} */ (error)?.status;
    if (jam && (status === 403 || status === 404 || status === 410)) {
      if (get(activeJam)?.jam_id === jam.jam_id) applyJamState(null);
      return;
    }
    console.warn("Could not read the jam", error);
  }
}

/** One poll round: the owner state while a jam is known, else the rare active check. */
async function watchRound() {
  if (get(activeJam) || Date.now() - lastActiveCheck >= ACTIVE_CHECK_MS) await refreshJam();
}

/**
 * Starts following the jam of the account. Called once the player is mounted; returns the
 * function that stops it.
 *
 * @returns {function(): void}
 */
export function initJam() {
  if (watching) return () => {};
  watching = true;
  const unsubscribes = [];
  if (platform.player.hostsJam) {
    unsubscribes.push(
      platform.player.onJamChanged((payload) => {
        nativeJam = true;
        applyJamState(normalizeNativeJam(payload));
      }),
    );
    platform.player
      .jamState()
      .then((payload) => {
        nativeJam = true;
        const state = normalizeNativeJam(payload);
        if (state) applyJamState(state);
        else refreshJam();
      })
      .catch(() => refreshJam());
  } else {
    refreshJam();
  }
  watchTimer = setInterval(() => {
    watchRound();
  }, STATE_POLL_MS);
  return () => {
    watching = false;
    for (const unsubscribe of unsubscribes) unsubscribe();
    if (watchTimer) clearInterval(watchTimer);
    watchTimer = null;
    stopHost();
  };
}

/**
 * Starts a jam on this device with the queue that plays.
 *
 * @returns {Promise<object|null>} The state, or null when nothing started.
 * @throws {Error} When the server or the native service refused.
 */
export async function startJam() {
  if (platform.player.hostsJam) {
    const state = normalizeNativeJam(await platform.player.startJam({}));
    nativeJam = true;
    applyJamState(state);
    return state;
  }
  const entries = get(playlist) ?? [];
  const { tracks } = reportWindow(entries, currentIndexOf(entries, get(currentTrack)));
  try {
    const state = await jamApi.start({
      device_id: jamDeviceId(),
      device_name: browserName(),
      queue: tracks.map(toQueueItem),
      current_index: 0,
    });
    assignOccurrences(tracks, occurrencesOfState(state));
    applyJamState({ ...state, is_host_device: true });
    return state;
  } catch (error) {
    if (/** @type {any} */ (error)?.detail === "already_active") {
      await refreshJam();
      return get(activeJam);
    }
    throw error;
  }
}

/**
 * Ends the active jam. The stores clear at once, so a radio start right after it is not asked
 * again; the request runs behind.
 *
 * @returns {Promise<void>}
 */
export async function endJam() {
  const jam = get(activeJam);
  if (!jam) return;
  applyJamState(null);
  if (platform.player.hostsJam && jam.is_host_device) {
    try {
      await platform.player.endJam();
      return;
    } catch {
      // An APK without the jam methods: music-manager ends it, and the service learns it from
      // its next poll.
    }
  }
  await jamApi.end(jam.jam_id);
}

/**
 * Replaces the code and the QR address; the old ones stop working.
 *
 * @returns {Promise<void>}
 */
export async function newJamCode() {
  const jam = get(activeJam);
  if (!jam) return;
  const invite = await jamApi.newInvite(jam.jam_id);
  activeJam.update((current) =>
    current?.jam_id === jam.jam_id ? { ...current, pin: invite.pin } : current,
  );
  rememberQrUrl(jam.jam_id, invite.qr_url);
}

/**
 * Switches playback control for guests.
 *
 * @param {boolean} on
 */
export async function setGuestPlayback(on) {
  const jam = get(activeJam);
  if (!jam) return;
  applyJamState(await jamApi.setGuestPlayback(jam.jam_id, on));
}

/**
 * Removes a guest; their page says "You left the jam".
 *
 * @param {string} guestId
 */
export async function removeJamGuest(guestId) {
  const jam = get(activeJam);
  if (!jam) return;
  await jamApi.removeGuest(jam.jam_id, guestId);
  activeJam.update((current) =>
    current?.jam_id === jam.jam_id
      ? { ...current, guests: (current.guests ?? []).filter((g) => g.guest_id !== guestId) }
      : current,
  );
}

/**
 * Sends a transport command as the owner, from a device that is not the host device.
 *
 * @param {'play'|'pause'|'next'|'previous'} kind
 * @returns {Promise<void>}
 */
export async function sendJamCommand(kind) {
  const jam = get(activeJam);
  if (!jam) return;
  const command = { idempotency_key: newIdempotencyKey(), kind };
  if (kind === "next" || kind === "previous") {
    command.target_occurrence = jam.now_playing?.occurrence ?? null;
  }
  await jamApi.command(jam.jam_id, command);
}

/**
 * Whether this device plays an active jam, so radio, a station or the news would end it.
 *
 * @returns {boolean}
 */
export function hostsActiveJam() {
  const jam = get(activeJam);
  return Boolean(jam && jam.is_host_device);
}

/** Forgets everything, for a test. */
export function resetJamForTests() {
  stopHost();
  if (watchTimer) clearInterval(watchTimer);
  watchTimer = null;
  watching = false;
  nativeJam = false;
  lastActiveCheck = 0;
  playerControls = null;
  activeJam.set(null);
  jamQrUrl.set(null);
  jamSheetOpen.set(false);
}
