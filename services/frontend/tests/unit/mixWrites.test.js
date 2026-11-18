/**
 * The writes behind the daily-mix editor (docs/designs/custom-daily-mixes/): each one goes to
 * `/api/feeds/mixes`, a success makes every screen read the listing again, and a refusal comes
 * back with the reason the editor names.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { get } from "svelte/store";

import {
  createMix,
  deleteMix,
  feedsVersion,
  isFeedSlug,
  loadFeedListing,
  mixErrorKey,
  reorderMixes,
  resetFeedsCache,
  updateMix,
} from "../../src/lib/feeds.js";
import { MumaHttpError } from "../../src/lib/mumaApi.js";

vi.mock("../../src/lib/mumaApi.js", () => {
  class MumaHttpError extends Error {
    constructor(status, body) {
      super(`status ${status}`);
      this.status = status;
      this.body = body;
    }
  }
  return {
    MumaHttpError,
    apiBase: () => "http://muma",
    fetchMumaJson: (...args) => globalThis.__fetchMumaJson(...args),
    gatedFetch: (...args) => globalThis.__gatedFetch(...args),
    getHeaders: () => ({ "X-API-Key": "k" }),
    jsonHeaders: () => ({ "X-API-Key": "k", "Content-Type": "application/json" }),
    restUrl: (path) => path,
  };
});

/** A fetch answer with a JSON body. */
function answer(status, body) {
  return { ok: status >= 200 && status < 300, status, json: async () => body };
}

describe("mix writes", () => {
  beforeEach(() => {
    globalThis.__fetchMumaJson = vi.fn(async () => ({ feeds: [], limit: 10 }));
    globalThis.__gatedFetch = vi.fn(async () => answer(200, { slug: "mix-7" }));
  });

  afterEach(() => resetFeedsCache());

  it("creates a mix with POST and the whole body", async () => {
    const created = await createMix({ kind: "band", name: "Mijn mix", params: { pools: ["any"] } });

    expect(created).toEqual({ slug: "mix-7" });
    const [url, options] = globalThis.__gatedFetch.mock.calls[0];
    expect(url).toBe("http://muma/api/feeds/mixes");
    expect(options.method).toBe("POST");
    expect(JSON.parse(options.body)).toEqual({
      kind: "band",
      name: "Mijn mix",
      params: { pools: ["any"] },
    });
  });

  it("changes, deletes and reorders at their own paths", async () => {
    await updateMix("mix-7", { name: "Nieuw" });
    globalThis.__gatedFetch.mockResolvedValueOnce({
      ok: true,
      status: 204,
      json: async () => {
        throw new Error("no body");
      },
    });
    await deleteMix("daily-mix-soft");
    await reorderMixes(["mix-7", "old-hits"]);

    const calls = globalThis.__gatedFetch.mock.calls.map(([url, options]) => [url, options.method]);
    expect(calls).toEqual([
      ["http://muma/api/feeds/mixes/mix-7", "PUT"],
      ["http://muma/api/feeds/mixes/daily-mix-soft", "DELETE"],
      ["http://muma/api/feeds/mixes/order", "PUT"],
    ]);
    expect(JSON.parse(globalThis.__gatedFetch.mock.calls[2][1].body)).toEqual({
      slugs: ["mix-7", "old-hits"],
    });
  });

  it("forgets the listing after a write, so the next read asks MuMa again", async () => {
    await loadFeedListing();
    const before = get(feedsVersion);

    await updateMix("mix-7", { name: "Nieuw" });
    await loadFeedListing();

    expect(get(feedsVersion)).toBe(before + 1);
    expect(globalThis.__fetchMumaJson).toHaveBeenCalledTimes(2);
  });

  it("throws the server's refusal and keeps the listing", async () => {
    globalThis.__gatedFetch = vi.fn(async () => answer(409, { detail: "mix_limit_reached" }));
    const before = get(feedsVersion);

    const err = await createMix({ kind: "artist", name: "x", params: {} }).catch((e) => e);

    expect(err).toBeInstanceOf(MumaHttpError);
    expect(mixErrorKey(err)).toBe("mixEditor.errors.limit");
    expect(get(feedsVersion)).toBe(before);
  });
});

describe("loadFeedListing", () => {
  afterEach(() => resetFeedsCache());

  it("carries the listener's limit, and 10 when the server names none", async () => {
    globalThis.__fetchMumaJson = vi.fn(async () => ({ feeds: [], limit: 8 }));
    expect((await loadFeedListing()).limit).toBe(8);

    resetFeedsCache();
    globalThis.__fetchMumaJson = vi.fn(async () => ({ feeds: [] }));
    expect((await loadFeedListing()).limit).toBe(10);
  });
});

describe("mixErrorKey", () => {
  it.each([
    [new MumaHttpError(409, { detail: "mix_limit_reached" }), "mixEditor.errors.limit"],
    [new MumaHttpError(409, { detail: "mix_kind_exists" }), "mixEditor.errors.kindExists"],
    [new MumaHttpError(404, { detail: "unknown_feed" }), "mixEditor.errors.gone"],
    [new MumaHttpError(422, { detail: [{ msg: "bad" }] }), "mixEditor.errors.invalid"],
    [new Error("offline"), "mixEditor.errors.generic"],
  ])("names the reason of %s", (err, key) => {
    expect(mixErrorKey(err)).toBe(key);
  });
});

describe("isFeedSlug", () => {
  it.each(["release-radar", "daily-mix", "daily-mix-soft", "old-hits", "mix-7", "mix-120"])(
    "knows %s as a feed page",
    (slug) => {
      expect(isFeedSlug(slug)).toBe(true);
    },
  );

  it.each(["daily-mixes", "mix-", "mix-abc", "songs", undefined])("does not take %s", (slug) => {
    expect(isFeedSlug(slug)).toBe(false);
  });
});
