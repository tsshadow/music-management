/**
 * The colours and covers behind the daily-mix cards.
 *
 * The spectrum bands should draw a genre's own colour when the mix actually plays one, and a
 * fixed soft/mid/hard ramp otherwise; the rotating mixes should try the artist's photo and fall
 * back to a colour from the name. None of this should ever throw when MuMa is unreachable -- a
 * card with no data is still a card.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { RADAR_COLOR, hashColor, imageLoads, loadDailyMixCards } from "../../src/lib/dailyMixes.js";
import {
  DAILY_MIX_ARTIST,
  DAILY_MIX_HARD,
  DAILY_MIX_LABEL,
  DAILY_MIX_MID,
  DAILY_MIX_SOFT,
  OLD_HITS,
  RELEASE_RADAR,
} from "../../src/lib/feeds.js";

vi.mock("../../src/lib/feeds.js", async (importOriginal) => {
  const actual = await importOriginal();
  return {
    ...actual,
    listFeeds: (...args) => globalThis.__listFeeds(...args),
    loadFeedListing: async () => ({ feeds: await globalThis.__listFeeds(), limit: 10 }),
    fetchFeed: (...args) => globalThis.__fetchFeed(...args),
  };
});

vi.mock("../../src/lib/mumaApi.js", () => ({
  apiBase: () => "http://muma",
}));

describe("hashColor", () => {
  it("is stable for the same name", () => {
    expect(hashColor("Angerfist")).toBe(hashColor("Angerfist"));
  });

  it("differs for most names, so tiles do not all draw the same colour", () => {
    expect(hashColor("Angerfist")).not.toBe(hashColor("Rebelion"));
  });
});

describe("imageLoads", () => {
  const realFetch = globalThis.fetch;

  afterEach(() => {
    globalThis.fetch = realFetch;
  });

  it("resolves true when the image loads", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200 }));

    expect(await imageLoads("https://muma.example/exists.jpg")).toBe(true);
  });

  it("resolves false when the image 404s", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: false, status: 404 }));

    expect(await imageLoads("https://muma.example/missing.jpg")).toBe(false);
  });

  it("resolves false when the request itself fails, rather than throwing", async () => {
    globalThis.fetch = vi.fn(async () => {
      throw new Error("network down");
    });

    expect(await imageLoads("https://muma.example/missing.jpg")).toBe(false);
  });
});

describe("loadDailyMixCards", () => {
  const AUTH = "u=demo-user&p=secret&v=1.16.1&c=test&f=json";

  beforeEach(() => {
    globalThis.__listFeeds = vi.fn(async () => [
      { slug: DAILY_MIX_SOFT, title: "Zachter", subtitle: "≤ 42 hardheid" },
      { slug: DAILY_MIX_MID, title: "Middenin", subtitle: "42–70 hardheid" },
      { slug: DAILY_MIX_HARD, title: "Harder", subtitle: "≥ 70 hardheid" },
      { slug: DAILY_MIX_ARTIST, title: "Angerfist", subtitle: "Een artiest uit jouw top 10" },
      { slug: DAILY_MIX_LABEL, title: "Neophyte Records", subtitle: "Een label uit jouw top 10" },
      { slug: OLD_HITS, title: "Oude hitjes", subtitle: "Oude favorieten die je minder draait" },
    ]);
    globalThis.__fetchFeed = vi.fn(async () => ({ tracks: [] }));
    globalThis.fetch = vi.fn(async () => ({ ok: false, status: 404 }));
  });

  it("builds one card per mix, in soft/mid/hard/artist/label order, then Oude hitjes", async () => {
    const { cards } = await loadDailyMixCards(AUTH);

    expect(cards.map((c) => c.slug)).toEqual([
      DAILY_MIX_SOFT,
      DAILY_MIX_MID,
      DAILY_MIX_HARD,
      DAILY_MIX_ARTIST,
      DAILY_MIX_LABEL,
      OLD_HITS,
    ]);
    expect(cards.map((c) => c.title)).toEqual([
      "Zachter",
      "Middenin",
      "Harder",
      "Angerfist",
      "Neophyte Records",
      "Oude hitjes",
    ]);
    // Coloured from its name like the rotating mixes: stable, from the fixed palette.
    expect(cards[5].color).toBe(hashColor("Oude hitjes"));
  });

  it("colours a band by the ramp when its tracks carry no genre a tint answers for", async () => {
    const { cards, refine } = await loadDailyMixCards(AUTH);
    const updated = vi.fn();
    await refine(updated);
    expect(updated).not.toHaveBeenCalled();
    const [soft, mid, hard] = cards;

    expect(soft.color).toBe("#1DB954");
    expect(mid.color).toBe("#2D5AFC");
    expect(hard.color).toBe("#E23744");
    expect(soft.cover).toBeNull();
  });

  it("never fetches a feed for a card -- Home does not read tracks", async () => {
    const { cards, refine } = await loadDailyMixCards(AUTH);
    await refine(vi.fn());
    expect(cards).toHaveLength(6);
    expect(globalThis.__fetchFeed).not.toHaveBeenCalled();
  });

  it("leads with the release radar when asked, in its own blue", async () => {
    globalThis.__listFeeds = vi.fn(async () => [
      { slug: RELEASE_RADAR, title: "Release Radar", subtitle: null },
      { slug: DAILY_MIX_SOFT, title: "Zachter", subtitle: "≤ 42 hardheid" },
    ]);
    const { cards } = await loadDailyMixCards(AUTH, { radar: true });
    // An older server without `editable`: the fixed slugs it lists are the mixes.
    expect(cards.map((c) => c.slug)).toEqual([RELEASE_RADAR, DAILY_MIX_SOFT]);
    expect(cards[0]).toMatchObject({
      title: "Release Radar",
      subtitle: null,
      color: RADAR_COLOR,
      cover: null,
    });
    expect(globalThis.__fetchFeed).not.toHaveBeenCalled();
  });

  it("gives the artist card its photo when one loads", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200 }));

    const { refine } = await loadDailyMixCards(AUTH);
    const updates = [];
    await refine((card) => updates.push(card));
    const artist = updates.find((c) => c.slug === DAILY_MIX_ARTIST);

    expect(artist.cover).toBe(
      `http://muma/api/artists/${encodeURIComponent("Angerfist")}/image?${AUTH}`,
    );
  });

  it("falls back to a name-based colour for the artist when there is no photo", async () => {
    const { cards, refine } = await loadDailyMixCards(AUTH);
    const updated = vi.fn();
    await refine(updated);
    expect(updated).not.toHaveBeenCalled();
    const artist = cards.find((c) => c.slug === DAILY_MIX_ARTIST);

    expect(artist.cover).toBeNull();
    expect(artist.color).toBe(hashColor("Angerfist"));
  });

  it("never tries a photo for the label -- there is no label-image endpoint", async () => {
    const { cards, refine } = await loadDailyMixCards(AUTH);
    const updated = vi.fn();
    await refine(updated);
    expect(updated).not.toHaveBeenCalled();
    const label = cards.find((c) => c.slug === DAILY_MIX_LABEL);

    expect(label.cover).toBeNull();
    expect(label.color).toBe(hashColor("Neophyte Records"));
  });

  it("builds no mix cards when MuMa never answers the list at all", async () => {
    globalThis.__listFeeds = vi.fn(async () => []);

    const { cards } = await loadDailyMixCards(AUTH);

    expect(cards).toEqual([]);
  });

  it("keeps the card when the photo probe throws", async () => {
    globalThis.fetch = vi.fn(async () => {
      throw new Error("offline");
    });
    const { cards, refine } = await loadDailyMixCards(AUTH);
    const updated = vi.fn();
    await refine(updated);
    expect(updated).not.toHaveBeenCalled();
    expect(cards.find((c) => c.slug === DAILY_MIX_ARTIST).cover).toBeNull();
  });

  it("skips the artist-image check without credentials", async () => {
    const { cards, refine } = await loadDailyMixCards("");
    const updated = vi.fn();
    await refine(updated);
    expect(updated).not.toHaveBeenCalled();
    const artist = cards.find((c) => c.slug === DAILY_MIX_ARTIST);

    expect(artist.cover).toBeNull();
  });
});

describe("loadDailyMixCards from a listing with the listener's own mixes", () => {
  const AUTH = "u=demo-user&p=secret&v=1.16.1&c=test&f=json";
  const LISTING = [
    { slug: RELEASE_RADAR, title: "Release Radar", subtitle: null, editable: false, kind: null },
    { slug: "daily-mix", title: "Daily mix", subtitle: null, editable: false, kind: null },
    {
      slug: "mix-7",
      title: "Mijn hardcore",
      subtitle: "80–100 hardheid",
      kind: "band",
      name: "Mijn hardcore",
      position: 0,
      editable: true,
      params: { hardness_min: 80, hardness_max: 100 },
      defaults: { hardness_min: 0, hardness_max: 50 },
    },
    {
      slug: DAILY_MIX_SOFT,
      title: "Zachter",
      subtitle: "≤ 50 hardheid",
      kind: "band",
      name: "Zachter",
      position: 1,
      editable: true,
      params: { band: "soft" },
      defaults: { hardness_min: 0, hardness_max: 50 },
    },
    {
      slug: "mix-9",
      title: "Angerfist",
      subtitle: "Tweede artiest",
      kind: "artist",
      name: "Tweede artiest",
      position: 2,
      editable: true,
      params: {},
      defaults: {},
    },
    {
      slug: "mix-12",
      title: "Midden",
      subtitle: "50–70 hardheid",
      kind: "band",
      name: "Midden",
      position: 3,
      editable: true,
      params: { hardness_min: 50, hardness_max: 70 },
      defaults: {},
    },
  ];

  beforeEach(() => {
    globalThis.__listFeeds = vi.fn(async () => LISTING);
    globalThis.fetch = vi.fn(async () => ({ ok: false, status: 404 }));
  });

  it("draws one card per editable entry, in the listing's order, mix-7 included", async () => {
    const { cards, limit, mixes } = await loadDailyMixCards(AUTH);

    expect(cards.map((c) => c.slug)).toEqual(["mix-7", DAILY_MIX_SOFT, "mix-9", "mix-12"]);
    expect(cards[0]).toMatchObject({ title: "Mijn hardcore", subtitle: "80–100 hardheid" });
    expect(cards[0].entry.editable).toBe(true);
    expect(limit).toBe(10);
    expect(mixes).toBe(4);
  });

  it("colours a band card by the middle of its range: stored first, else the defaults", async () => {
    const { cards } = await loadDailyMixCards(AUTH);

    expect(cards.find((c) => c.slug === "mix-7").color).toBe("#E23744");
    expect(cards.find((c) => c.slug === DAILY_MIX_SOFT).color).toBe("#1DB954");
    expect(cards.find((c) => c.slug === "mix-12").color).toBe("#2D5AFC");
  });

  it("leads with the radar when asked, and never shows the classic daily mix as a card", async () => {
    const { cards } = await loadDailyMixCards(AUTH, { radar: true });

    expect(cards.map((c) => c.slug)).toEqual([
      RELEASE_RADAR,
      "mix-7",
      DAILY_MIX_SOFT,
      "mix-9",
      "mix-12",
    ]);
  });

  it("tries a photo for every artist-kind mix, not only the seeded slug", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200 }));
    const { refine } = await loadDailyMixCards(AUTH);
    const updates = [];
    await refine((card) => updates.push(card));

    expect(updates.map((c) => c.slug)).toEqual(["mix-9"]);
  });
});
