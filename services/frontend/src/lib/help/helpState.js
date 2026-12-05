/**
 * The help panel's state: which article is open, and the one history entry the
 * panel adds so that Back closes it (docs/designs/in-page-help/technical.md).
 *
 * `helpPanel` is null while the panel is closed, else `{ id, anchor }`: `id` is a
 * help target (`helpFor` in `../help.js`), `anchor` a section of it or null.
 */

import { writable, get } from "svelte/store";
import {
  activeView,
  activeManagementTab,
  activeSettingsTab,
  activeModal,
  isAdmin,
  pushedHistoryEntries,
} from "../store.js";
import { platform } from "../platform/index.js";
import { helpFor, helpTargetExists, NO_HELP_VIEWS } from "../help.js";

/** @type {import('svelte/store').Writable<{id: string, anchor: string|null} | null>} */
export const helpPanel = writable(null);

/** The query parameter a help link carries: `?help=<id>#<anchor>`. */
export const HELP_PARAM = "help";

/** Upper bound on how long `closeHelp` waits for its `popstate`. */
export const HELP_CLOSE_TIMEOUT_MS = 400;

/** Whether the entry under the open panel was pushed by `openHelp`. */
let pushedEntry = false;

/**
 * The reader as `help.js` filters it: admin and phone shell.
 *
 * @returns {{admin: boolean, native: boolean}}
 */
export function currentReader() {
  return { admin: get(isAdmin) === true, native: platform.system.isNative === true };
}

/**
 * Whether help can open now: not in car mode, sign-in or the setup tour, and not
 * over a dialog.
 *
 * @returns {boolean}
 */
export function helpAvailable() {
  return !NO_HELP_VIEWS.includes(get(activeView)) && !get(activeModal);
}

/**
 * The help target for the view and tab that are open now.
 *
 * @returns {string}
 */
export function currentHelpTarget() {
  return helpFor(
    {
      view: get(activeView),
      managementTab: get(activeManagementTab),
      settingsTab: get(activeSettingsTab),
    },
    currentReader(),
  );
}

/**
 * The address of the page with the panel open: the current path, `?help=<id>`
 * and the anchor as the hash.
 *
 * @param {string} id
 * @param {string|null} anchor
 * @returns {string}
 */
export function helpUrl(id, anchor) {
  const params = new URLSearchParams(window.location.search);
  params.set(HELP_PARAM, id);
  return `${window.location.pathname}?${params}${anchor ? `#${anchor}` : ""}`;
}

/**
 * Opens the panel. Without an id it opens the article for the current page.
 * Does nothing where help is not available. A panel that is already open moves
 * to the new article without a second history entry.
 *
 * @param {string} [id]
 * @param {string|null} [anchor]
 * @returns {boolean} Whether the panel is open afterwards.
 */
export function openHelp(id, anchor = null) {
  if (!helpAvailable()) return false;
  const target = id && helpTargetExists(id, currentReader()) ? id : currentHelpTarget();
  const wasOpen = get(helpPanel) !== null;
  helpPanel.set({ id: target, anchor });
  if (wasOpen) {
    window.history.replaceState(window.history.state, "", helpUrl(target, anchor));
  } else {
    window.history.pushState({}, "", helpUrl(target, anchor));
    pushedHistoryEntries.update((n) => n + 1);
    pushedEntry = true;
  }
  return true;
}

/**
 * Opens the panel from a link, without a new history entry: the address already
 * says `?help=`. An id this reader may not read removes the query instead.
 *
 * @param {string|null} id
 * @param {string|null} anchor
 * @returns {boolean} Whether the panel opened.
 */
export function openHelpFromLink(id, anchor) {
  if (id && helpAvailable() && helpTargetExists(id, currentReader())) {
    helpPanel.set({ id, anchor: anchor || null });
    pushedEntry = false;
    return true;
  }
  window.history.replaceState(window.history.state, "", window.location.pathname);
  return false;
}

/**
 * Reads `?help=` and the hash of an address.
 *
 * @param {{search: string, hash: string}} location
 * @returns {{id: string|null, anchor: string|null}}
 */
export function helpLinkOf(location) {
  const id = new URLSearchParams(location.search).get(HELP_PARAM);
  const anchor = location.hash ? decodeURIComponent(location.hash.slice(1)) : null;
  return { id, anchor: id ? anchor : null };
}

/**
 * Closes the panel: the close button, Escape, a link in the article. When the
 * panel pushed a history entry it also calls `history.back()` to consume it, so
 * the next Back press does not land on an empty step. The promise settles once
 * that `popstate` is handled, so a caller can navigate straight after, the same
 * as `closeNowPlaying` in `../store.js`.
 *
 * @returns {Promise<void>}
 */
export function closeHelp() {
  if (get(helpPanel) === null) return Promise.resolve();
  helpPanel.set(null);
  if (!pushedEntry || get(pushedHistoryEntries) <= 0) {
    if (!pushedEntry)
      window.history.replaceState(window.history.state, "", window.location.pathname);
    pushedEntry = false;
    return Promise.resolve();
  }
  pushedEntry = false;
  return new Promise((resolve) => {
    let timer = null;
    const settle = () => {
      window.removeEventListener("popstate", settle);
      clearTimeout(timer);
      resolve();
    };
    window.addEventListener("popstate", settle);
    timer = setTimeout(settle, HELP_CLOSE_TIMEOUT_MS);
    window.history.back();
  });
}

/**
 * For the `popstate` handler in `App.svelte`: the browser's Back already removed
 * the panel's entry, so the panel only has to close. Returns whether it was open.
 *
 * @returns {boolean}
 */
export function closeHelpAfterBack() {
  if (get(helpPanel) === null) return false;
  helpPanel.set(null);
  pushedEntry = false;
  return true;
}

/**
 * Closes the panel without touching history, for a view change that happened
 * under it: going back would undo that change.
 */
export function dropHelp() {
  helpPanel.set(null);
  pushedEntry = false;
}

/**
 * Whether a key press is the help key: F1 always, `?` only outside a text field
 * and without Ctrl, Alt or Meta.
 *
 * @param {KeyboardEvent} event
 * @returns {boolean}
 */
export function isHelpKey(event) {
  if (event.isComposing) return false;
  if (event.key === "F1") return true;
  if (event.key !== "?" || event.ctrlKey || event.altKey || event.metaKey) return false;
  const target = /** @type {HTMLElement|null} */ (event.target);
  if (!target || typeof target.closest !== "function") return true;
  return !target.closest(
    "input, textarea, select, [contenteditable]:not([contenteditable='false'])",
  );
}

/**
 * Opens a help link once the app knows whether the reader is an admin: at start-up
 * `isAdmin` is null until the account is loaded, and an admin article checked
 * before then would look forbidden.
 *
 * @param {{id: string|null, anchor: string|null}} link
 * @returns {() => void} Stops waiting.
 */
export function openHelpLinkWhenReady(link) {
  if (!link.id) return () => {};
  let done = false;
  let stop = () => {};
  stop = isAdmin.subscribe((admin) => {
    if (done || (admin !== true && admin !== false)) return;
    done = true;
    openHelpFromLink(link.id, link.anchor);
    queueMicrotask(() => stop());
  });
  return () => {
    done = true;
    stop();
  };
}
