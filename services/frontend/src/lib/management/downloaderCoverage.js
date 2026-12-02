/**
 * Formatting helpers for the completeness of a followed account (Beheer > Bronnen).
 *
 * The API gives one snapshot per account (held / excluded / remaining over listed);
 * these turn it into a percentage, an age, the bar widths and the labels.
 */

import { get } from "svelte/store";
import { t } from "../i18n/index.js";

const HOUR = 3600 * 1000;
const DAY = 24 * HOUR;

/** Whether a row has ever been counted by a deep pass. */
export function isCounted(row) {
  return row && row.listed !== null && row.listed !== undefined;
}

/** `0.3` → `30%`; nothing to say → an em dash. */
export function formatPercent(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "—";
  return `${Math.round(Number(value) * 100)}%`;
}

/**
 * How long ago something happened, in the coarsest unit that still reads
 * honestly. Unknown stays unknown rather than becoming "just now".
 */
export function formatAge(iso, now = Date.now()) {
  if (!iso) return null;
  const then = Date.parse(iso);
  if (Number.isNaN(then)) return null;
  const elapsed = Math.max(0, now - then);
  const tr = get(t);
  if (elapsed < HOUR) return tr("management.downloaders.coverage.ageUnderHour");
  if (elapsed < DAY)
    return tr("management.downloaders.duration.hours", { count: Math.floor(elapsed / HOUR) });
  const days = Math.floor(elapsed / DAY);
  if (days < 60) return tr("management.downloaders.duration.days", { count: days });
  return tr("management.downloaders.coverage.ageMonths", { count: Math.floor(days / 30) });
}

/**
 * The three widths of the coverage bar, in percent of `listed`. They add up to
 * 100 for a counted row and to 0 for one that was never counted, so the bar
 * itself says "no data" by staying empty.
 */
export function barSegments(row) {
  const listed = Number(row?.listed || 0);
  if (!isCounted(row) || listed <= 0) return { held: 0, excluded: 0, remaining: 0 };
  const held = (Number(row.held || 0) / listed) * 100;
  const excluded = (Number(row.excluded || 0) / listed) * 100;
  return { held, excluded, remaining: Math.max(0, 100 - held - excluded) };
}

/** The write-off reasons the downloaders record that have a label of their own. */
export const REASONS = ["too_short", "too_long", "403", "failing", "failed"];

/** The label for a write-off reason in the active locale; an unknown reason shows as itself. */
export function reasonLabel(reason) {
  if (!REASONS.includes(String(reason))) return reason;
  return get(t)(`management.downloaders.coverage.reason.${reason}`);
}

/** How a deep pass can end. */
export const STATES = ["complete", "capped", "parked"];

/** The label for how a deep pass ended, in the active locale; no state means never counted. */
export function stateLabel(state) {
  if (!state) return get(t)("management.downloaders.coverage.uncounted");
  if (!STATES.includes(state)) return state;
  return get(t)(`management.downloaders.coverage.state.${state}`);
}
