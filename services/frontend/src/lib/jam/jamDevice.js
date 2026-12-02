/**
 * Who this browser is to the jam API: a stable random device id and a readable device name
 * (docs/designs/jam/technical.md, `POST /api/jams`).
 */

/** The localStorage key of the device id. */
export const DEVICE_ID_KEY = "muma_jam_device_id";

/** The id of a browser without storage, for the life of the page. */
let sessionFallback = null;

/**
 * A random id: 16 bytes as hex.
 *
 * @returns {string}
 */
function randomId() {
  const bytes = new Uint8Array(16);
  if (globalThis.crypto?.getRandomValues) globalThis.crypto.getRandomValues(bytes);
  else for (let i = 0; i < bytes.length; i++) bytes[i] = Math.floor(Math.random() * 256);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

/**
 * The device id of this browser: made once and kept in localStorage, so a reload is the same
 * host device. A browser that refuses storage gets an id for this page only.
 *
 * @param {Storage|undefined} [storage]
 * @returns {string}
 */
export function jamDeviceId(storage = globalThis.localStorage) {
  try {
    const stored = storage?.getItem(DEVICE_ID_KEY);
    if (stored) return stored;
    const fresh = `web-${randomId()}`;
    storage?.setItem(DEVICE_ID_KEY, fresh);
    return fresh;
  } catch {
    sessionFallback ??= `web-${randomId()}`;
    return sessionFallback;
  }
}

/**
 * A short name for the browser, such as "Firefox (Linux)", for "Playing on <device>".
 *
 * @param {string} [userAgent]
 * @returns {string}
 */
export function browserName(userAgent = globalThis.navigator?.userAgent ?? "") {
  const ua = String(userAgent);
  let browser = "Browser";
  if (/Edg\//.test(ua)) browser = "Edge";
  else if (/OPR\//.test(ua)) browser = "Opera";
  else if (/Firefox\//.test(ua)) browser = "Firefox";
  else if (/Chrome\//.test(ua)) browser = "Chrome";
  else if (/Safari\//.test(ua)) browser = "Safari";

  let system = "";
  if (/Android/.test(ua)) system = "Android";
  else if (/iPhone|iPad|iPod/.test(ua)) system = "iOS";
  else if (/Windows/.test(ua)) system = "Windows";
  else if (/Mac OS X|Macintosh/.test(ua)) system = "macOS";
  else if (/CrOS/.test(ua)) system = "ChromeOS";
  else if (/Linux/.test(ua)) system = "Linux";

  return system ? `${browser} (${system})` : browser;
}
