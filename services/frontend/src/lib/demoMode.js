/**
 * Demo mode: the web player shows made-up names and generated covers, so screenshots of a real
 * library give nothing away (docs/designs/demo-mode/).
 *
 * It works in the browser only and changes no data. `installDemoMode` wraps `fetch` once at boot:
 * every JSON answer from the music server or the MuMa API is rewritten before the app reads it, and
 * every outgoing request has the made-up names it carries put back to the real ones, so a click on
 * a fake label still opens that label. Genres and radio stations stay real.
 *
 * A made-up name depends only on the real name and its kind, so the same artist has the same fake
 * name on every page and after a reload. `realName` reads the other direction from what this page
 * has seen so far.
 */
import { get } from "svelte/store";

import { demoCover, hash } from "./demoCover.js";
import { credentials, currentTrack, demoMode, playlist } from "./store.js";

export { demoCover };

const FIRST = [
  "Mira",
  "Kade",
  "Juno",
  "Tarvo",
  "Velda",
  "Ostin",
  "Lena",
  "Rafe",
  "Noor",
  "Ilse",
  "Dax",
  "Sela",
  "Bram",
  "Yara",
  "Teo",
  "Liv",
  "Oren",
  "Fenna",
  "Cato",
  "Rio",
  "Esme",
  "Jules",
  "Mats",
  "Zora",
];
const LAST = [
  "Solenne",
  "Ferrow",
  "Brask",
  "Marsh",
  "Reyes",
  "Lindqvist",
  "Hale",
  "Okafor",
  "Drift",
  "Vance",
  "Morrow",
  "Kestrel",
  "Aalders",
  "Quill",
  "Strand",
  "Bellamy",
  "Voss",
  "Harlan",
  "Ember",
  "North",
];
const ADJECTIVES = [
  "Golden",
  "Paper",
  "Slow",
  "Neon",
  "Silent",
  "Open",
  "Static",
  "Midnight",
  "Northern",
  "Copper",
  "Wild",
  "Small",
  "Glass",
  "Velvet",
  "Hollow",
  "Bright",
  "Distant",
  "Electric",
  "Quiet",
  "Crystal",
  "Broken",
  "Endless",
  "Burning",
  "Frozen",
];
const NOUNS = [
  "Hour",
  "Skies",
  "Satellite",
  "Rain",
  "Road",
  "Hearts",
  "Ferry",
  "Tide",
  "Lights",
  "Garden",
  "Valley",
  "Signal",
  "Harbour",
  "Engine",
  "Shore",
  "Echo",
  "Horizon",
  "Machine",
  "River",
  "Dream",
  "Pulse",
  "Fire",
  "Storm",
  "Mirror",
];
const LABEL_WORDS = [
  "Amberline",
  "Arcwell",
  "Ashgrove",
  "Bayside",
  "Beacon",
  "Birchwood",
  "Copperline",
  "Fernhill",
  "Greyharbour",
  "Lowfield",
  "Meadowlark",
  "Northfield",
  "Paperlantern",
  "Saltmarsh",
  "Tidewell",
  "Upland",
  "Westbrook",
  "Kingsmoor",
  "Redcliff",
  "Silverline",
];
const LABEL_SUFFIX = ["Records", "Audio", "Music", "Recordings", "Sound", "Tapes"];
const FESTIVAL_SUFFIX = ["Festival", "Open Air", "Weekender", "Indoor", "Gathering"];
const PODCAST_SUFFIX = ["Radio", "Podcast", "Sessions", "Show"];

/** A version marker kept as it is, such as "(Extended Mix)" or "(Radio Edit)". */
const VERSION =
  /^(extended|radio|original|club|short|long|dub|vip|instrumental|acapella)?\s*(mix|edit|version|remaster(ed)?)?$/i;
const ARTIST_SEPARATOR = /(\s*,\s*|\s+&\s+|\s+feat\.?\s+|\s+ft\.?\s+|\s+x\s+|\s+vs\.?\s+)/i;

/** fake name -> real name, per kind, for what this page has seen. */
const reverse = new Map();
/** `${kind}\u0000${real}` -> fake name. */
const forward = new Map();

function pick(list, h, salt) {
  return list[(Math.imul(h ^ salt, 0x9e3779b1) >>> 0) % list.length];
}

function invent(kind, h) {
  switch (kind) {
    case "artist":
      return h % 5 === 0
        ? `The ${pick(ADJECTIVES, h, 1)} ${pick(NOUNS, h, 2)}s`
        : `${pick(FIRST, h, 3)} ${pick(LAST, h, 4)}`;
    case "label":
      return `${pick(LABEL_WORDS, h, 5)} ${pick(LABEL_SUFFIX, h, 6)}`;
    case "festival":
      return `${pick(ADJECTIVES, h, 7)} ${pick(NOUNS, h, 8)} ${pick(FESTIVAL_SUFFIX, h, 9)}`;
    case "podcast":
      return `${pick(NOUNS, h, 10)} ${pick(PODCAST_SUFFIX, h, 11)}`;
    case "playlist":
      return `${pick(ADJECTIVES, h, 12)} ${pick(NOUNS, h, 13)} Mix`;
    case "user":
      return `listener${(h % 900) + 100}`;
    case "folder":
      return `${pick(ADJECTIVES, h, 14)}${pick(NOUNS, h, 15)}`;
    default:
      return `${pick(ADJECTIVES, h, 16)} ${pick(NOUNS, h, 17)}`;
  }
}

/**
 * The made-up name for one real name of one kind, without splitting it into parts.
 * Two real names that land on the same made-up name get a number, so the way back stays exact.
 */
function fakeWhole(kind, real) {
  const key = `${kind}\u0000${real}`;
  const known = forward.get(key);
  if (known !== undefined) return known;
  const base =
    kind === "user" && real === get(credentials).username ? "demo" : invent(kind, hash(key));
  let fake = base;
  for (let n = 2; reverse.has(fake) && reverse.get(fake) !== real; n++) fake = `${base} ${n}`;
  forward.set(key, fake);
  reverse.set(fake, real);
  return fake;
}

/** The made-up form of a list of artists: each name on its own, the separators kept. */
function fakeArtists(real) {
  return real
    .split(ARTIST_SEPARATOR)
    .map((part, i) => (i % 2 === 1 || !part.trim() ? part : fakeWhole("artist", part.trim())))
    .join("");
}

/** A title with its version or remix marker: "Song (Extended Mix)", "Song (Someone Remix)". */
function fakeTitle(real) {
  const marker = real.match(/^(.*?)\s*([([])([^)\]]+)([)\]])\s*$/);
  if (!marker || !marker[1]) return fakeWhole("work", real);
  const [, head, open, inner, close] = marker;
  const remix = inner.match(/^(.*?)\s+(remix|edit|mix|bootleg|rework|vip|flip)$/i);
  let tail = inner;
  if (!VERSION.test(inner)) {
    tail =
      remix && !VERSION.test(remix[1])
        ? `${fakeArtists(remix[1])} ${remix[2]}`
        : fakeWhole("work", inner);
  }
  return `${fakeWhole("work", head)} ${open}${tail}${close}`;
}

/** A file path: every folder and the file name made up, the extension kept. */
function fakePath(real) {
  return real
    .split("/")
    .map((segment) => {
      if (!segment) return segment;
      const ext = segment.match(/^(.*)(\.[a-z0-9]{2,5})$/i);
      return ext ? `${fakeWhole("work", ext[1])}${ext[2]}` : fakeWhole("folder", segment);
    })
    .join("/");
}

/**
 * The made-up name for `real` of `kind`: artist, work (a title or an album), label, festival,
 * podcast, playlist, user, path. Anything that is not a non-empty string comes back unchanged.
 *
 * @param {string} kind
 * @param {unknown} real
 * @returns {unknown}
 */
export function fakeName(kind, real) {
  // An index letter ("A", "#") is not a name.
  if (typeof real !== "string" || real.trim().length < 2) return real;
  if (kind === "artist") return fakeArtists(real);
  if (kind === "work") return fakeTitle(real);
  if (kind === "path") return fakePath(real);
  return fakeWhole(kind, real);
}

/** The real form of a string that may hold made-up names, as a whole, as a list or as a path. */
export function realName(value) {
  if (typeof value !== "string" || !value) return value;
  if (reverse.has(value)) return reverse.get(value);
  if (value.includes("/")) {
    const parts = value.split("/");
    if (parts.some((p) => reverse.has(p) || reverse.has(p.replace(/\.[a-z0-9]{2,5}$/i, "")))) {
      return parts
        .map((p) => {
          if (reverse.has(p)) return reverse.get(p);
          const ext = p.match(/^(.*)(\.[a-z0-9]{2,5})$/i);
          return ext && reverse.has(ext[1]) ? `${reverse.get(ext[1])}${ext[2]}` : p;
        })
        .join("/");
    }
  }
  const parts = value.split(ARTIST_SEPARATOR);
  if (parts.length > 1 && parts.some((p, i) => i % 2 === 0 && reverse.has(p.trim()))) {
    return parts
      .map((p, i) => (i % 2 === 0 && reverse.has(p.trim()) ? reverse.get(p.trim()) : p))
      .join("");
  }
  const titled = value.match(/^(.*?) ([([])(.+)([)\]])$/);
  if (titled && reverse.has(titled[1])) {
    const remix = titled[3].match(/^(.*) (\S+)$/);
    const inner =
      reverse.get(titled[3]) ?? (remix ? `${realName(remix[1])} ${remix[2]}` : titled[3]);
    return `${reverse.get(titled[1])} ${titled[2]}${inner}${titled[4]}`;
  }
  return value;
}

/** Keys whose string value is never a name: ids, counts, links, dates and states. */
const NEVER =
  /(id|ids|count|url|uri|image|img|cover|coverart|date|_at|at|time|year|type|status|source|kind|form|sort|mode|format|suffix|codec|key|token|hash|mime|contenttype|role|slug|logo|stream|level)$/i;

/** The kind a key names, from its own name: `artist`, `topLabels`, `festival_name`. */
function kindOfKey(key) {
  const k = key.toLowerCase();
  if (/genre|tag|station|mood|stage/.test(k)) return "keep";
  if (k === "path" || k.endsWith("path") || k === "folder" || k === "parent_folder") return "path";
  if (/artist|remixer|composer|performer|uploader|channel/.test(k)) return "artist";
  if (/label|publisher/.test(k)) return "label";
  if (/festival|lineup|edition/.test(k)) return "festival";
  if (/podcast|show/.test(k)) return "podcast";
  if (/playlist/.test(k)) return "playlist";
  if (/^(user|users|username|user_name|owner|listener)$/.test(k)) return "user";
  if (/album|release|^title$|track_title|tracktitle|^song$|^work$/.test(k)) return "work";
  return null;
}

/** The kind of a `name` or `value` field: from the key that holds its object, else from the URL. */
function kindOfName(parentKind, url) {
  if (parentKind) return parentKind;
  const path = url.toLowerCase();
  if (/genre|tag|station|radio/.test(path)) return "keep";
  if (/label|publisher/.test(path)) return "label";
  if (/festival|lineup/.test(path)) return "festival";
  if (/podcast/.test(path)) return "podcast";
  if (/playlist/.test(path)) return "playlist";
  if (/artist/.test(path)) return "artist";
  if (/album/.test(path)) return "work";
  return "keep";
}

/**
 * A copy of `data` with every name the rules recognise made up.
 *
 * @param {unknown} data - Parsed JSON.
 * @param {string} [url] - Where it came from; decides the kind of a bare `name` field.
 * @returns {unknown}
 */
export function anonymize(data, url = "") {
  const walk = (value, key, parentKind) => {
    if (Array.isArray(value)) return value.map((item) => walk(item, key, parentKind));
    if (value && typeof value === "object") {
      const out = {};
      for (const [k, v] of Object.entries(value))
        out[k] = walk(v, k, kindOfKey(key ?? "") ?? parentKind);
      return out;
    }
    if (typeof value !== "string" || key == null) return value;
    if (key === "name" || key === "value" || key === "displayName" || key === "display_name") {
      const kind = kindOfName(kindOfKey(String(key)) ?? parentKind, url);
      return kind === "keep" ? value : fakeName(kind, value);
    }
    if (key !== "title" && NEVER.test(key)) return value;
    const kind = kindOfKey(key);
    if (kind === "keep" || kind == null) return value;
    if (kind === "work" && parentKind && parentKind !== "work" && key === "title") {
      // A feed or a playlist object's title is its name.
      return parentKind === "keep" ? value : fakeName(parentKind, value);
    }
    return fakeName(kind, value);
  };
  return walk(data, null, null);
}

/** A copy of request data with every made-up name put back to the real one. */
export function deanonymize(data) {
  if (typeof data === "string") return realName(data);
  if (Array.isArray(data)) return data.map(deanonymize);
  if (data && typeof data === "object") {
    return Object.fromEntries(Object.entries(data).map(([k, v]) => [k, deanonymize(v)]));
  }
  return data;
}

/** A request URL with made-up names in its path and query put back. */
export function realUrl(url) {
  let parsed;
  try {
    parsed = new URL(url, globalThis.location?.origin ?? "http://localhost");
  } catch {
    return url;
  }
  let changed = false;
  const segments = parsed.pathname.split("/").map((segment) => {
    let decoded;
    try {
      decoded = decodeURIComponent(segment);
    } catch {
      return segment;
    }
    const real = realName(decoded);
    if (real === decoded) return segment;
    changed = true;
    return encodeURIComponent(real);
  });
  const query = new URLSearchParams();
  for (const [k, v] of parsed.searchParams) {
    const real = realName(v);
    if (real !== v) changed = true;
    query.append(k, real);
  }
  parsed.search = query.toString();
  if (!changed) return url;
  parsed.pathname = segments.join("/");
  return /^[a-z]+:/i.test(url)
    ? parsed.toString()
    : `${parsed.pathname}${parsed.search}${parsed.hash}`;
}

/** Answers that keep their real content: signing in, and the account's own settings. */
const PASS_THROUGH =
  /\/api\/(auth|config)\b|\/settings\/|\/rest\/(ping|getUser|getLicense|getOpenSubsonicExtensions|getScanStatus)\b/;
/** Answers this mode rewrites: the music server's Subsonic API and the MuMa API. */
const REWRITE = /\/rest\/|\/api\//;

function requestUrl(input) {
  if (typeof input === "string") return input;
  if (input instanceof URL) return input.toString();
  return input?.url ?? "";
}

/**
 * Wraps `fetch` so that, while demo mode is on, answers come back with made-up names and requests
 * go out with the real ones.
 *
 * @param {typeof globalThis} [scope]
 */
export function wrapFetch(scope = globalThis) {
  const original = scope.fetch;
  if (!original || original.demoWrapped) return;
  const wrapped = async (input, init) => {
    if (!get(demoMode)) return original.call(scope, input, init);
    const url = requestUrl(input);
    if (!REWRITE.test(url)) return original.call(scope, input, init);
    let nextInit = init;
    if (init && typeof init.body === "string") {
      try {
        nextInit = {
          ...init,
          body: JSON.stringify(deanonymize(JSON.parse(init.body))),
        };
      } catch {
        nextInit = init;
      }
    }
    const nextInput = typeof input === "string" || input instanceof URL ? realUrl(url) : input;
    const response = await original.call(scope, nextInput, nextInit);
    // A pass-through answer keeps its real names; its request above still lost the made-up ones,
    // so a saved setting never stores a fake name.
    if (PASS_THROUGH.test(url)) return response;
    if (!(response.headers?.get("content-type") ?? "").includes("json")) return response;
    let body;
    try {
      body = await response.clone().json();
    } catch {
      return response;
    }
    const headers = new Headers(response.headers);
    headers.delete("content-length");
    headers.delete("content-encoding");
    const rewritten = new Response(JSON.stringify(anonymize(body, url)), {
      status: response.status,
      statusText: response.statusText,
      headers,
    });
    Object.defineProperty(rewritten, "url", { value: response.url });
    return rewritten;
  };
  wrapped.demoWrapped = true;
  scope.fetch = wrapped;
}

/**
 * Turns demo mode on for this page: wraps `fetch` and makes up the names in the track and queue
 * restored from storage. Storage itself keeps the real ones (see `persist` in store.js).
 */
export function installDemoMode() {
  wrapFetch();
  if (!get(demoMode)) return;
  currentTrack.update((track) => (track ? anonymize(track) : track));
  playlist.update((tracks) => (Array.isArray(tracks) ? anonymize(tracks) : tracks));
}

/** Switches demo mode and reloads, so nothing already on screen keeps a real name. */
export function setDemoMode(on) {
  demoMode.set(Boolean(on));
  // Written by hand: `lms_active_view` is not written while demo mode is on, and the page should
  // come back on the settings it was switched from.
  globalThis.localStorage?.setItem("lms_active_view", JSON.stringify("settings"));
  globalThis.location?.reload();
}

/** For tests: forgets every name this page has made up. */
export function resetDemoNames() {
  reverse.clear();
  forward.clear();
}
