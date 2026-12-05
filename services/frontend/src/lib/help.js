/**
 * The in-app manual: one section per thing a listener can do, each with the
 * place it lives so the reader can go and try it.
 *
 * The text itself is in the locale files under `help.<id>` (`title` and `body`,
 * the body as paragraphs separated by a blank line), so the manual reads in the
 * interface language like everything else. What lives here is the *shape*: the
 * order, which view a section opens, and which sections only apply inside the
 * phone shell (`native`) or to an administrator (`admin`). `Help.svelte` renders
 * the list; the setup tour's last step points at it.
 *
 * @typedef {Object} HelpSection
 * @property {string} id - Also the locale key under `help.`.
 * @property {string} [view] - The view `onnavigate` opens for "go there".
 * @property {boolean} [native] - Only inside the phone shell.
 * @property {boolean} [admin] - Only for administrators.
 */

/** @type {HelpSection[]} */
export const HELP_SECTIONS = [
  { id: "home", view: "home" },
  { id: "mode" },
  { id: "browse", view: "genres" },
  { id: "search", view: "new-preset" },
  { id: "favorites", view: "favorites" },
  { id: "feeds", view: "daily-mixes" },
  { id: "memories", view: "memories" },
  { id: "stats", view: "listening" },
  { id: "queue" },
  { id: "downloads", view: "downloads", native: true },
  { id: "car", view: "car", native: true },
  // How car mode turns on. Not phone-only: Android Auto is mentioned nowhere else on the web.
  { id: "carMode" },
  { id: "voice", view: "voice", native: true },
  { id: "settings" },
  { id: "management", view: "management", admin: true },
];

/**
 * The sections that apply to this reader.
 *
 * @param {{native?: boolean, admin?: boolean}} reader
 * @returns {HelpSection[]}
 */
export function sectionsFor({ native = false, admin = false } = {}) {
  return HELP_SECTIONS.filter(
    (section) => (!section.native || native) && (!section.admin || admin),
  );
}

/**
 * Splits a section body into its paragraphs. The locale files keep a body as
 * one string with blank lines between paragraphs, which reads naturally in the
 * JSON and keeps the key count down; this is the one place that shape is known.
 *
 * @param {string} body
 * @returns {string[]}
 */
export function paragraphsOf(body) {
  return String(body ?? "")
    .split(/\n\s*\n/)
    .map((paragraph) => paragraph.trim())
    .filter(Boolean);
}

/**
 * One article per page, for the help panel (docs/designs/in-page-help/). The text
 * is under `help.pages.<id>` in the locale files: `title`, `intro`, and per entry
 * of `sections` a `title` and a `body`. An id has no dot, because `$t` splits a
 * key on dots. `admin` and `native` filter the same way as in `HELP_SECTIONS`.
 *
 * @typedef {Object} HelpPage
 * @property {string} id
 * @property {string[]} sections - Section ids, in reading order; also the anchors.
 * @property {boolean} [admin]
 * @property {boolean} [native]
 */

/** @type {HelpPage[]} */
export const HELP_PAGES = [
  // The fallback for every Beheer page without its own article.
  { id: "management", admin: true, sections: ["what", "groups", "everyone"] },
  {
    id: "management-labels",
    admin: true,
    sections: ["what", "search", "columns", "paging", "open", "prefixes", "genreRules"],
  },
  {
    id: "management-genre-curation",
    admin: true,
    sections: ["decisions", "queue", "advice", "genres", "rules"],
  },
  { id: "management-sources", admin: true, sections: ["what", "tempo", "coverage"] },
  // One article for the three per-source pages: they are one component (SourceTab).
  {
    id: "management-source",
    admin: true,
    sections: ["add", "list", "pause", "checkNow", "timing"],
  },
];

/** Prefix of a help target that is a section of the manual rather than a page article. */
export const MANUAL_PREFIX = "manual-";

/** The help target that shows the index: the manual's sections and every page article. */
export const HELP_INDEX = "index";

/** Management tabs with an article of their own. A tab not listed here gets `management`. */
const MANAGEMENT_TAB_PAGES = {
  labels: "management-labels",
  "genre-curation": "management-genre-curation",
  sources: "management-sources",
  "sources-youtube": "management-source",
  "sources-soundcloud": "management-source",
  "sources-telegram": "management-source",
};

/**
 * Views outside Beheer that have a page article of their own: the admin edit pages
 * that a Beheer list opens. Checked before `VIEW_SECTIONS`.
 */
const VIEW_PAGES = {
  "label-edit": "management-labels",
  "genre-edit": "management-genre-curation",
};

/**
 * Listener views and the manual section that explains them. A view of the form
 * `kind:argument` is looked up by its kind. A view not listed here gets the index.
 * This map is the one list a new view joins.
 */
const VIEW_SECTIONS = {
  home: "home",
  browse: "browse",
  search: "browse",
  songs: "mode",
  sets: "mode",
  albums: "browse",
  genres: "browse",
  labels: "browse",
  podcasts: "browse",
  festivals: "browse",
  years: "browse",
  lineups: "browse",
  bpm: "browse",
  radio: "browse",
  artists: "browse",
  playlists: "browse",
  "playlist-detail": "browse",
  genre: "browse",
  label: "browse",
  podcast: "browse",
  festival: "browse",
  year: "browse",
  lineup: "browse",
  artist: "browse",
  album: "browse",
  song: "browse",
  "new-preset": "search",
  preset: "search",
  "preset-edit": "search",
  favorites: "favorites",
  starred: "favorites",
  "release-radar": "feeds",
  "daily-mix": "feeds",
  "daily-mix-soft": "feeds",
  "daily-mix-mid": "feeds",
  "daily-mix-hard": "feeds",
  "daily-mix-artist": "feeds",
  "daily-mix-label": "feeds",
  "old-hits": "feeds",
  "daily-mixes": "feeds",
  memories: "memories",
  listening: "stats",
  history: "stats",
  wrapped: "stats",
  downloads: "downloads",
  voice: "voice",
  settings: "settings",
  // An admin edit page without an article of its own: the manual's Beheer section.
  "artist-edit": "management",
  "label-edit": "management",
  "genre-edit": "management",
};

/** Views where help does not open: the driving screen, sign-in and the setup tour. */
export const NO_HELP_VIEWS = ["car", "login", "setup"];

/**
 * The page articles that apply to this reader.
 *
 * @param {{native?: boolean, admin?: boolean}} reader
 * @returns {HelpPage[]}
 */
export function pagesFor({ native = false, admin = false } = {}) {
  return HELP_PAGES.filter((page) => (!page.native || native) && (!page.admin || admin));
}

/**
 * Whether a help target exists for this reader: a page article, a manual section
 * or the index.
 *
 * @param {string} id
 * @param {{native?: boolean, admin?: boolean}} reader
 * @returns {boolean}
 */
export function helpTargetExists(id, reader = {}) {
  if (id === HELP_INDEX) return true;
  if (typeof id !== "string") return false;
  if (id.startsWith(MANUAL_PREFIX)) {
    const sectionId = id.slice(MANUAL_PREFIX.length);
    return sectionsFor(reader).some((section) => section.id === sectionId);
  }
  return pagesFor(reader).some((page) => page.id === id);
}

/**
 * The help target for where the reader is: a page article id, `manual-<section>`,
 * or `index`. Pure, so a test can walk every view and tab.
 *
 * @param {{view?: string, managementTab?: string, settingsTab?: string}} where
 * @param {{native?: boolean, admin?: boolean}} [reader]
 * @returns {string}
 */
export function helpFor({ view, managementTab } = {}, reader = {}) {
  const candidates = [];
  if (view === "management") {
    const page = MANAGEMENT_TAB_PAGES[managementTab];
    if (page) candidates.push(page);
    candidates.push("management", `${MANUAL_PREFIX}management`);
  } else if (typeof view === "string") {
    const kind = /^mix-\d+$/.test(view) ? "daily-mixes" : view.split(":")[0];
    if (VIEW_PAGES[kind]) candidates.push(VIEW_PAGES[kind]);
    const section = VIEW_SECTIONS[kind];
    if (section) candidates.push(`${MANUAL_PREFIX}${section}`);
  }
  return candidates.find((id) => helpTargetExists(id, reader)) ?? HELP_INDEX;
}

/**
 * Splits a body into blocks: a paragraph, or a list when every line of the block
 * starts with "- ". That is the only markup a help text has.
 *
 * @param {string} body
 * @returns {Array<{kind: "paragraph", text: string} | {kind: "list", items: string[]}>}
 */
export function blocksOf(body) {
  return paragraphsOf(body).map((block) => {
    const lines = block.split("\n").map((line) => line.trim());
    if (lines.every((line) => line.startsWith("- "))) {
      return { kind: "list", items: lines.map((line) => line.slice(2).trim()) };
    }
    return { kind: "paragraph", text: block };
  });
}

/**
 * The element id of one section of a page article in the help panel. Not
 * `help-<id>`: the manual on the settings page uses that for its own sections.
 *
 * @param {string} sectionId
 * @returns {string}
 */
export function helpAnchorId(sectionId) {
  return `helppanel-${sectionId}`;
}
