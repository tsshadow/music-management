/**
 * Helpers for Beheer > Bronnen: the overview of every source and the page of one source.
 *
 * The API (`/api/sources`) gives one row per followed account, with its forms (a YouTube
 * channel can be followed for audio and for video) and the sums over them. Filtering and
 * sorting happen here, on the client: 1.100 SoundCloud rows is a list, not a dataset.
 */

import { get, writable } from "svelte/store";
import { t } from "../i18n/index.js";
import { isCounted } from "./downloaderCoverage.js";

/** The source keys, in the order of the sidebar. */
export const SOURCE_KEYS = ["youtube", "soundcloud", "telegram"];

/** The management tab of one source. */
export function sourceTab(source) {
  return `sources-${source}`;
}

export const FILTERS = ["all", "backlog", "complete", "uncounted", "paused"];
export const SORTS = ["name", "remaining", "coverage", "lastDownload", "lastChecked"];

/**
 * A channel a source page asked the Links page to open with, for a link by hand.
 * The Links page takes it once and clears it; it is a one-off request, not a place.
 */
export const linkChannelRequest = writable(/** @type {object|null} */ (null));

export { isCounted };

/** Keep the rows the chosen filter and search term ask for. */
export function filterRows(rows, filter, query = "") {
  const needle = (query || "").trim().toLowerCase();
  return (rows || []).filter((row) => {
    if (
      needle &&
      !String(row.name || "")
        .toLowerCase()
        .includes(needle)
    )
      return false;
    if (filter === "paused") return !row.active;
    if (filter === "backlog") return isCounted(row) && Number(row.remaining || 0) > 0;
    if (filter === "complete") return isCounted(row) && Number(row.remaining || 0) === 0;
    if (filter === "uncounted") return !isCounted(row);
    return true;
  });
}

function stamp(value) {
  return value ? Date.parse(value) || 0 : 0;
}

/**
 * Order the rows. For the number sorts, an account that was never counted sinks to the
 * bottom: a row with no numbers cannot be ranked among rows that have them.
 */
export function sortRows(rows, sort) {
  const byName = (a, b) =>
    String(a.name).localeCompare(String(b.name), undefined, { sensitivity: "base" });
  const compare =
    {
      remaining: (a, b) => Number(b.remaining || 0) - Number(a.remaining || 0) || byName(a, b),
      coverage: (a, b) => Number(a.coverage ?? 2) - Number(b.coverage ?? 2) || byName(a, b),
      lastDownload: (a, b) => stamp(b.last_download_at) - stamp(a.last_download_at) || byName(a, b),
      lastChecked: (a, b) => stamp(b.last_checked_at) - stamp(a.last_checked_at) || byName(a, b),
    }[sort] || byName;
  const counts = sort === "remaining" || sort === "coverage";
  return [...(rows || [])].sort((a, b) => {
    const counted = counts ? Number(isCounted(b)) - Number(isCounted(a)) : 0;
    return counted || compare(a, b);
  });
}

/** Whether a check request still waits for the worker or runs. */
export function checkIsOpen(check) {
  return Boolean(check) && (check.state === "queued" || check.state === "running");
}

/**
 * What the "Nu checken" cell says about the last request of an account, or null when
 * there was none. A skipped request names why: the source was parked.
 */
export function describeCheck(check) {
  if (!check) return null;
  const tr = get(t);
  const known = ["queued", "running", "done", "failed", "skipped"];
  if (!known.includes(check.state)) return check.state;
  const label = tr(`management.sources.check.${check.state}`);
  if (check.state === "failed" && check.detail) return `${label}: ${check.detail}`;
  return label;
}

/**
 * The message for a refused "Nu checken". A 409 means the source is parked after a
 * rate limit; anything else is the API's own explanation.
 */
export function checkRefusal(status, body) {
  const detail = body?.detail;
  const tr = get(t);
  if (status === 409 && detail?.reason === "parked") {
    const minutes = Math.max(1, Math.ceil(Number(detail.cooldown_remaining || 0) / 60));
    return tr("management.sources.check.parked", { minutes });
  }
  if (typeof detail === "string") return detail;
  return `HTTP ${status}`;
}

/** The toast after adding accounts: how many were added, already followed, or not understood. */
export function addSummary(result) {
  const tr = get(t);
  const parts = [];
  const added = result?.added?.length || 0;
  const known = result?.known?.length || 0;
  const invalid = result?.invalid || [];
  if (added) parts.push(tr("management.sources.add.added", { count: added }));
  if (known) parts.push(tr("management.sources.add.known", { count: known }));
  if (invalid.length)
    parts.push(tr("management.sources.add.invalid", { names: invalid.join(", ") }));
  return parts.join(" ") || tr("management.sources.add.nothing");
}

/** Whole minutes for a duration field that the API keeps in seconds. */
export function secondsToMinutes(seconds) {
  if (seconds === null || seconds === undefined) return "";
  return Math.round(Number(seconds) / 60);
}
