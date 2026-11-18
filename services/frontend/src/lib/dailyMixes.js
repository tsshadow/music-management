/**
 * The Home cards for the personalised feeds: the release radar and the listener's mixes, each a
 * colour, an optional cover, and the title/subtitle MuMa already computed. Worked out once here
 * so the desktop shelf, the phone's overview shelf and the phone's own "Daily mixes" page draw
 * the same cards.
 *
 * Built from `GET /api/feeds` alone. Home never asks for a feed's tracks: a card is a door, and
 * what is behind it is fetched when it is opened (`FeedView`). The three band cards used to fetch
 * ten tracks each to pick a genre tint, which was three full feed builds per Home load for three
 * hex values -- docs/designs/feeds/home-load.md. The ramp is the colour now.
 */
import {
  DAILY_MIX_ARTIST,
  DAILY_MIX_BANDS,
  DAILY_MIX_LABEL,
  OLD_HITS,
  RELEASE_RADAR,
  SHELF_FEEDS,
  loadFeedListing,
} from "./feeds.js";
import { bandColor } from "./mixParams.js";
import { gatedFetch } from "./mumaGate.js";
import { getArtistImageUrl } from "./utils.js";

/** The radar's own blue -- the same one the phone's quick-access tile has always used. */
export const RADAR_COLOR = "#0D73EC";

/** A small, fixed palette for a name with no image of its own -- an artist or a label. */
const HASH_PALETTE = [
  "#E13300",
  "#7358FF",
  "#0D73EC",
  "#148A08",
  "#8C1932",
  "#503750",
  "#B06E00",
  "#1E3264",
];

/**
 * A small, stable colour for a name, so the same artist or label draws the same tile every day.
 *
 * @param {string} name
 * @returns {string} A hex colour from the fixed palette.
 */
export function hashColor(name) {
  const value = String(name ?? "");
  let hash = 0;
  for (let i = 0; i < value.length; i++) hash = (hash * 31 + value.charCodeAt(i)) | 0;
  return HASH_PALETTE[Math.abs(hash) % HASH_PALETTE.length];
}

/**
 * Whether an image actually loads, rather than 404ing -- an artist may have no photo at all.
 *
 * Asked with `fetch` rather than an `Image`: the artist-image endpoint sits behind the LMS proxy
 * gate alongside the other LMS-owned routes, and a refusal there is a 503 an `Image` can only
 * report as "failed to load". Going through `gatedFetch` takes a slot like the rest, retries
 * a refusal, and holds nothing open when the answer never comes. The browser keeps the body
 * in its HTTP cache, so the `<img>` drawn afterwards from the same URL does not fetch twice.
 *
 * @param {string} url
 * @returns {Promise<boolean>}
 */
export async function imageLoads(url) {
  try {
    const response = await gatedFetch(url);
    return Boolean(response?.ok);
  } catch {
    return false;
  }
}

/**
 * The listener's mixes in the listing: the entries with `editable: true`, in their order. A
 * server from before the custom mixes sends no `editable` at all; then the six fixed slugs are
 * the mixes, as they were.
 *
 * @param {Object[]} feeds - The `feeds` of `GET /api/feeds`.
 * @returns {Object[]}
 */
export function mixesOf(feeds) {
  if (feeds.some((feed) => feed && "editable" in feed)) {
    return feeds.filter((feed) => feed?.editable === true);
  }
  const bySlug = new Map(feeds.map((feed) => [feed.slug, feed]));
  return SHELF_FEEDS.filter((slug) => bySlug.has(slug)).map((slug) => bySlug.get(slug));
}

/** The kind of a listing entry, with the fixed slugs of an older server read as their kind. */
function kindOf(entry) {
  if (entry.kind) return entry.kind;
  if (DAILY_MIX_BANDS.includes(entry.slug)) return "band";
  if (entry.slug === DAILY_MIX_ARTIST) return "artist";
  if (entry.slug === DAILY_MIX_LABEL) return "label";
  if (entry.slug === OLD_HITS) return "old-hits";
  return null;
}

/** A band entry of an older server: its fixed slug says which band it is. */
function legacyBand(entry) {
  const index = DAILY_MIX_BANDS.indexOf(entry.slug);
  return index >= 0 ? { ...entry, params: { band: ["soft", "mid", "hard"][index] } } : entry;
}

/**
 * One card for a listing entry.
 *
 * @param {Object} entry
 * @returns {{slug: string, title: string, subtitle: string|null, color: string,
 *   cover: string|null, kind: string|null, entry: Object}}
 */
export function cardFor(entry) {
  const kind = kindOf(entry);
  const title = entry.title ?? entry.name ?? entry.slug;
  let color;
  if (entry.slug === RELEASE_RADAR) color = RADAR_COLOR;
  else if (kind === "band") color = bandColor(entry.params ? entry : legacyBand(entry));
  else if (kind === "artist" || kind === "label") color = hashColor(title);
  else color = hashColor(entry.name ?? title);
  return {
    slug: entry.slug,
    title,
    subtitle: entry.subtitle ?? null,
    color,
    cover: null,
    kind,
    entry,
  };
}

/**
 * The cards, in display order: the radar first when asked for, then the listener's mixes in
 * their order. Publish `cards` at once; then call `refine(onRefine)`, which hands back a
 * replacement card (keyed by slug) for the one decoration that arrives later. `limit` is how
 * many mixes the listener may keep, and `mixes` how many they have.
 *
 * @param {string} authParams - Subsonic credentials, for the artist-image probe.
 * @param {{radar?: boolean}} [options] - Whether the release radar leads the row.
 * @returns {Promise<{cards: Object[], limit: number, mixes: number,
 *   refine: (onRefine: (card: Object) => void) => Promise<void>}>}
 */
export async function loadDailyMixCards(authParams, { radar = false } = {}) {
  const { feeds, limit } = await loadFeedListing();
  const mixes = mixesOf(feeds);
  const radarEntry = feeds.find((feed) => feed.slug === RELEASE_RADAR) ?? {
    slug: RELEASE_RADAR,
    title: RELEASE_RADAR,
    subtitle: null,
  };
  const cards = (radar ? [radarEntry, ...mixes] : mixes).map(cardFor);

  /**
   * The one lookup a card still makes after it is on screen: the day's artist may have a photo.
   * Never a feed, never tracks. A failed probe leaves the card as it was.
   */
  async function refine(onRefine) {
    if (!authParams) return;
    const artists = cards.filter((card) => card.kind === "artist" && card.title);
    await Promise.all(
      artists.map(async (artist) => {
        try {
          const cover = getArtistImageUrl({ name: artist.title }, authParams);
          if (await imageLoads(cover)) onRefine({ ...artist, cover });
        } catch {
          // Optional decoration must never hide an otherwise playable card.
        }
      }),
    );
  }
  return { cards, limit, mixes: mixes.length, refine };
}
