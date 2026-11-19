/**
 * The account's settings that LMS keeps (`/rest/getUser`, `/rest/updateUser`).
 *
 * Two settings tabs show them: Account the external-app and service fields, Weergave the
 * artist-page fields. LMS changes only the fields a request names, so each tab reads and
 * saves its own subset and cannot overwrite the other's (docs/designs/admin-vs-personal-navigation/).
 */

import { get } from "svelte/store";
import { authParams, credentials, restUrl } from "../store.js";

/** Server default for uiArtistReleaseSortMethod (ReleaseSortMethod::OriginalDateDesc). */
export const DEFAULT_SORT_METHOD = 8;

/**
 * Reads an integer attribute, falling back only when it is absent or
 * unparseable -- a legitimate 0 must survive.
 *
 * @param {unknown} value
 * @param {number} fallback
 * @returns {number}
 */
function toInt(value, fallback) {
  const parsed = parseInt(/** @type {string} */ (value));
  return Number.isNaN(parsed) ? fallback : parsed;
}

/** LMS sends a boolean attribute as a boolean or as the text "true". */
function toBool(value) {
  return value === true || value === "true";
}

/** How each field is read from a `getUser` answer, and its value when LMS sends none. */
const READERS = {
  uiArtistReleaseSortMethod: (u) => toInt(u.uiArtistReleaseSortMethod, DEFAULT_SORT_METHOD),
  uiEnableInlineArtistRelationships: (u) => toBool(u.uiEnableInlineArtistRelationships),
  uiInlineArtistRelationships: (u) =>
    String(u.uiInlineArtistRelationships || "")
      .split(",")
      .map((s) => parseInt(s))
      .filter((n) => !isNaN(n)),
  feedbackBackend: (u) => toInt(u.feedbackBackend, 0),
  listenbrainzToken: (u) => u.listenbrainzToken || "",
  subsonicEnableTranscodingByDefault: (u) => toBool(u.subsonicEnableTranscodingByDefault),
  subsonicDefaultTranscodeFormat: (u) => toInt(u.subsonicDefaultTranscodeFormat, 2),
  subsonicDefaultTranscodeBitrate: (u) => toInt(u.subsonicDefaultTranscodeBitrate, 128000),
  subsonicArtistListMode: (u) => toInt(u.subsonicArtistListMode, 0),
};

/** The fields the Weergave tab shows. */
export const DISPLAY_FIELDS = [
  "uiArtistReleaseSortMethod",
  "uiEnableInlineArtistRelationships",
  "uiInlineArtistRelationships",
];

/** The fields the Account tab shows. */
export const ACCOUNT_FIELDS = [
  "feedbackBackend",
  "listenbrainzToken",
  "subsonicEnableTranscodingByDefault",
  "subsonicDefaultTranscodeFormat",
  "subsonicDefaultTranscodeBitrate",
  "subsonicArtistListMode",
];

/**
 * The given fields with the value LMS gives when it sends nothing.
 *
 * @param {string[]} fields
 * @returns {Record<string, any>}
 */
export function defaultsFor(fields) {
  return Object.fromEntries(fields.map((field) => [field, READERS[field]({})]));
}

/**
 * Reads the given fields of the signed-in account from LMS.
 *
 * @param {string[]} fields
 * @returns {Promise<Record<string, any>|null>} Null when LMS sent no user.
 */
export async function loadLmsUserSettings(fields) {
  const username = get(credentials).username;
  const resp = await fetch(
    restUrl(`/rest/getUser?${get(authParams)}&username=${encodeURIComponent(username)}`),
  );
  const data = await resp.json();
  const user = data["subsonic-response"]?.user;
  if (!user) return null;
  return Object.fromEntries(fields.map((field) => [field, READERS[field](user)]));
}

/**
 * Saves the given values for the signed-in account. Only these fields are sent, so LMS
 * leaves every other setting of the account as it is.
 *
 * @param {Record<string, any>} values
 * @returns {Promise<{ok: boolean, message?: string}>} `message` is LMS's own error text.
 */
export async function saveLmsUserSettings(values) {
  const params = new URLSearchParams();
  params.append("username", get(credentials).username);
  for (const [key, value] of Object.entries(values)) {
    params.append(key, Array.isArray(value) ? value.join(",") : String(value));
  }
  const resp = await fetch(restUrl(`/rest/updateUser?${get(authParams)}&${params.toString()}`));
  const data = await resp.json();
  if (data["subsonic-response"]?.status === "ok") return { ok: true };
  return { ok: false, message: data["subsonic-response"]?.error?.message };
}
