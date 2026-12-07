/**
 * The settings of one daily mix, as the editor holds them and as `/api/feeds/mixes` takes them
 * (docs/designs/custom-daily-mixes/). Pure functions only, so the rules can be tested without a
 * component.
 *
 * A setting is either a value or `null`. `null` is "Standaard": the key is left out of `params`,
 * and the server uses its own setting, shown to the listener from the entry's `defaults`.
 */

/** The four kinds of mix, in the order the "+" sheet offers them. */
export const MIX_KINDS = ["band", "artist", "label", "old-hits"];

/** The i18n key of each kind's name. */
export const KIND_LABEL_KEYS = {
  band: "mixEditor.kinds.band",
  artist: "mixEditor.kinds.artist",
  label: "mixEditor.kinds.label",
  "old-hits": "mixEditor.kinds.oldHits",
};

/** The longest name a mix may have. */
export const NAME_MAX = 60;

/** The song pools a mix may draw from. */
export const POOLS = ["any", "unheard", "loved"];

/**
 * The number settings: their range and the kinds they apply to. `split` marks the three the
 * split slider edits together (docs/designs/smart-lists/); the others are plain number fields.
 */
export const NUMBER_FIELDS = [
  { key: "recent_percent", min: 0, max: 100, kinds: ["band", "label"], split: true },
  { key: "recent_window_days", min: 7, max: 3650, kinds: ["band", "label"], split: true },
  { key: "older_min_rating", min: 1, max: 5, kinds: ["band", "label"], split: true },
  { key: "max_per_artist", min: 1, max: 20, kinds: ["band", "label"] },
  { key: "max_track_minutes", min: 1, max: 60, kinds: ["band", "artist", "label"] },
];

/** The keys of the split slider, in the order of `NUMBER_FIELDS`. */
export const SPLIT_KEYS = NUMBER_FIELDS.filter((field) => field.split).map((field) => field.key);

/** The periods the split slider offers for "recent", in days. */
export const SPLIT_PERIODS = [30, 90, 180, 365, 730, 1825];

/** The step the split slider's handle moves in, in percent. */
export const SPLIT_STEP = 5;

/** A hardness mix's own filter: lists of names, as `/api/feeds/mixes` takes them. */
export const FILTER_KEYS = ["genres", "artists", "labels"];

/** The most names one filter list may hold (the server's `MAX_FILTER_NAMES`). */
export const FILTER_MAX_NAMES = 25;

/**
 * The starting mixes, offered again by the "+" sheet. A band seed keeps its band name, so it
 * follows the hardness edges in Beheer > Config as the seeded row does.
 */
export const SEED_CHOICES = [
  { kind: "band", name: "Zachter", params: { band: "soft" } },
  { kind: "band", name: "Middenin", params: { band: "mid" } },
  { kind: "band", name: "Harder", params: { band: "hard" } },
  { kind: "artist", name: "Artiest van de dag", params: {} },
  { kind: "label", name: "Label van de dag", params: {} },
  { kind: "old-hits", name: "Oude hitjes", params: {} },
];

/** The hardness range a new band mix starts with when it has no band to follow. */
const NEW_BAND_RANGE = [0, 100];

/**
 * Whether a kind has the hardness handles.
 *
 * @param {string|null} kind
 */
export function hasHardness(kind) {
  return kind === "band";
}

/**
 * Whether a kind has the "songs from" choice.
 *
 * @param {string|null} kind
 */
export function hasPools(kind) {
  return kind === "band" || kind === "artist" || kind === "label";
}

/**
 * The number settings a kind has.
 *
 * @param {string|null} kind
 */
export function numberFieldsFor(kind) {
  return NUMBER_FIELDS.filter((field) => field.kinds.includes(kind));
}

/**
 * The number settings a kind shows as plain fields: all but the split slider's.
 *
 * @param {string|null} kind
 */
export function plainNumberFieldsFor(kind) {
  return numberFieldsFor(kind).filter((field) => !field.split);
}

/**
 * Whether a kind has the split slider (recent against older).
 *
 * @param {string|null} kind
 */
export function hasSplit(kind) {
  return kind === "band" || kind === "label";
}

/**
 * Whether a kind takes a filter on genres, artists and labels. Only a hardness mix does: the
 * artist and label of the day pick their own artist or label.
 *
 * @param {string|null} kind
 */
export function hasFilters(kind) {
  return kind === "band";
}

/** A list of non-empty strings, or an empty list. */
function namesOrEmpty(value) {
  return Array.isArray(value) ? value.filter((name) => typeof name === "string" && name) : [];
}

/**
 * Whether the split slider follows the server: none of its three keys is the listener's own.
 *
 * @param {{numbers: Record<string, number|null>}} form
 */
export function splitIsStandard(form) {
  return SPLIT_KEYS.every((key) => form.numbers[key] === null || form.numbers[key] === undefined);
}

/**
 * How many settings behind "Geavanceerd" are the listener's own: songs from, the split (one
 * setting), and each plain number field.
 *
 * @param {ReturnType<typeof formFrom>} form
 */
export function advancedOwnCount(form) {
  let count = 0;
  if (hasPools(form.kind) && form.pools !== null) count += 1;
  if (hasSplit(form.kind) && !splitIsStandard(form)) count += 1;
  for (const field of plainNumberFieldsFor(form.kind)) {
    if (form.numbers[field.key] !== null && form.numbers[field.key] !== undefined) count += 1;
  }
  return count;
}

/** A finite number, or null. */
function numberOrNull(value) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

/**
 * The editor's form for an existing entry, or for a new mix of `kind` from `seed`.
 *
 * @param {{kind?: string|null, name?: string|null, params?: Object|null}} [source]
 * @returns {{kind: string|null, name: string, band: string|null,
 *   hardness: [number, number]|null, pools: string[]|null, numbers: Record<string, number|null>,
 *   filters: Record<string, string[]>}}
 */
export function formFrom(source = {}) {
  const kind = source.kind ?? null;
  const params = source.params && typeof source.params === "object" ? source.params : {};
  const lo = numberOrNull(params.hardness_min);
  const hi = numberOrNull(params.hardness_max);
  const band = typeof params.band === "string" ? params.band : null;
  let hardness = lo !== null && hi !== null ? [lo, hi] : null;
  // A new band mix with no band to follow has no "Standaard" range: it starts with handles.
  if (hasHardness(kind) && hardness === null && band === null) hardness = [...NEW_BAND_RANGE];
  const numbers = {};
  for (const field of NUMBER_FIELDS) numbers[field.key] = numberOrNull(params[field.key]);
  const filters = {};
  for (const key of FILTER_KEYS) filters[key] = namesOrEmpty(params[key]);
  return {
    kind,
    name: source.name ?? "",
    band,
    hardness,
    pools: Array.isArray(params.pools) ? [...params.pools] : null,
    numbers,
    filters,
  };
}

/**
 * Whether the hardness setting can go back to "Standaard": only a mix that follows a band does.
 *
 * @param {{band: string|null}} form
 */
export function hardnessHasDefault(form) {
  return form.band !== null;
}

/**
 * The `params` object the form stands for. A setting on "Standaard" is left out; a band mix
 * whose handles are on "Standaard" keeps its `band`.
 *
 * @param {ReturnType<typeof formFrom>} form
 * @returns {Object}
 */
export function paramsFromForm(form) {
  const params = {};
  if (hasHardness(form.kind)) {
    if (form.hardness) {
      params.hardness_min = form.hardness[0];
      params.hardness_max = form.hardness[1];
    } else if (form.band) {
      params.band = form.band;
    }
  }
  if (hasFilters(form.kind)) {
    for (const key of FILTER_KEYS) {
      const names = form.filters?.[key] ?? [];
      if (names.length > 0) params[key] = [...names];
    }
  }
  if (hasPools(form.kind) && form.pools !== null) params.pools = [...form.pools];
  for (const field of numberFieldsFor(form.kind)) {
    const value = form.numbers[field.key];
    if (value !== null && value !== undefined) params[field.key] = value;
  }
  return params;
}

/**
 * The i18n key of the first thing that keeps the form from being saved, or null.
 *
 * @param {ReturnType<typeof formFrom>} form
 * @returns {string|null}
 */
export function formError(form) {
  const name = form.name.trim();
  if (name.length === 0) return "mixEditor.nameRequired";
  if (name.length > NAME_MAX) return "mixEditor.nameTooLong";
  if (!form.kind) return "mixEditor.kindRequired";
  if (hasHardness(form.kind) && form.hardness && form.hardness[0] >= form.hardness[1])
    return "mixEditor.hardnessOrder";
  if (hasPools(form.kind) && form.pools !== null && form.pools.length === 0)
    return "mixEditor.poolsRequired";
  if (
    hasFilters(form.kind) &&
    FILTER_KEYS.some((key) => (form.filters?.[key] ?? []).length > FILTER_MAX_NAMES)
  )
    return "mixEditor.filterTooMany";
  for (const field of numberFieldsFor(form.kind)) {
    const value = form.numbers[field.key];
    if (value === null || value === undefined) continue;
    if (!Number.isInteger(value) || value < field.min || value > field.max)
      return "mixEditor.outOfRange";
  }
  return null;
}

/** soft green, mid brand blue, hard red: the ramp a band card takes its colour from. */
export const BAND_RAMP = ["#1DB954", "#2D5AFC", "#E23744"];

/** Where a seeded band sits on the ramp when no numbers are known. */
const BAND_INDEX = { soft: 0, mid: 1, hard: 2 };

/**
 * A band mix's card colour: the middle of its range on the green-blue-red ramp. The range is
 * the stored one, else the "Standaard" one from `defaults`, else the seeded band's place.
 *
 * @param {{params?: Object|null, defaults?: Object|null}} entry
 * @returns {string}
 */
export function bandColor(entry) {
  const params = entry?.params ?? {};
  const defaults = entry?.defaults ?? {};
  const lo = numberOrNull(params.hardness_min) ?? numberOrNull(defaults.hardness_min);
  const hi = numberOrNull(params.hardness_max) ?? numberOrNull(defaults.hardness_max);
  if (lo !== null && hi !== null) {
    const middle = (lo + hi) / 2;
    if (middle <= 50) return BAND_RAMP[0];
    if (middle <= 75) return BAND_RAMP[1];
    return BAND_RAMP[2];
  }
  return BAND_RAMP[BAND_INDEX[params.band] ?? 1];
}
