import { describe, it, expect, vi, beforeEach } from "vitest";
import { get } from "svelte/store";
import {
  LIST_EXPORT_LIMIT,
  SpotifyExportError,
  canonicalDefinition,
  collectListTrackIds,
  connectSpotify,
  consumeSpotifyReturn,
  definitionRef,
  disconnectSpotify,
  fetchCurrentJob,
  fetchJob,
  fetchLastExport,
  fetchSpotifyAccount,
  formatLength,
  groupReport,
  jobBelongsTo,
  loadSpotifyAccount,
  notFoundText,
  parseSpotifyTrackLink,
  rememberPendingExport,
  replaceReportRow,
  resetSpotifyAccountCache,
  spotifyAccount,
  spotifyTrackUrl,
  startExport,
  summaryCounts,
  takePendingExport,
  updateMatch,
  writePlaylist,
} from "../../src/lib/spotifyExport.js";

/** A fetch stub that answers once with `status` and `body`. */
function answer(status, body) {
  return vi.fn(async () => ({
    ok: status >= 200 && status < 300,
    status,
    json: async () => {
      if (body === undefined) throw new Error("no body");
      return body;
    },
  }));
}

/** A small in-memory Storage. */
function memoryStorage() {
  const data = new Map();
  return {
    getItem: (key) => (data.has(key) ? data.get(key) : null),
    setItem: (key, value) => data.set(key, String(value)),
    removeItem: (key) => data.delete(key),
  };
}

const TRACKS = [
  { position: 1, track_uid: "a", artist: "D-Sturb", title: "Kut Uptempo", status: "matched" },
  { position: 2, track_uid: "b", artist: "Rejecta", title: "Summoning Ritual", status: "review" },
  { position: 3, track_uid: "c", artist: "ijgenweis", title: "THE DEVIL", status: "not_found" },
  { position: 4, track_uid: "d", artist: "Warface", title: "Live @ Defqon", status: "skipped" },
  { position: 5, track_uid: "e", artist: "Unknown", title: "Gone", status: "not_in_library" },
  { position: 6, track_uid: "f", artist: "Sub Zero", title: "Fire", status: "rejected" },
  {
    position: 7,
    track_uid: "g",
    artist: "Phuture Noize",
    title: "Black Mirror (Extended Mix)",
    status: "matched",
    other_version: true,
    spotify_title: "Black Mirror (Radio Edit)",
  },
];

describe("canonicalDefinition", () => {
  it("drops offset, count and undefined values and sorts the keys", () => {
    const definition = canonicalDefinition({
      sort: "recent",
      offset: 50,
      count: 50,
      lineup: "Friction/2026/Bound by Noise",
      genre: undefined,
      minRating: "2",
      includeUnrated: "true",
      seed: null,
    });
    expect(Object.keys(definition)).toEqual(["includeUnrated", "lineup", "minRating", "sort"]);
    expect(definition.lineup).toBe("Friction/2026/Bound by Noise");
  });

  it("gives the same ref for queries that differ only in key order", () => {
    expect(definitionRef({ b: 1, a: "x" })).toBe(definitionRef({ a: "x", b: 1 }));
    expect(definitionRef({ a: "x" })).toBe('{"a":"x"}');
  });

  it("drops an empty string and keeps zero, as the backend does", () => {
    expect(canonicalDefinition({ query: "", maxDuration: 0 })).toEqual({ maxDuration: 0 });
  });

  it("reads a missing query as empty", () => {
    expect(canonicalDefinition(undefined)).toEqual({});
  });
});

describe("summaryCounts", () => {
  it("counts from the rows: found, review, and the rest as not found", () => {
    expect(summaryCounts({ total: 99, tracks: TRACKS })).toEqual({
      total: 7,
      found: 2,
      review: 1,
      notFound: 4,
    });
  });

  it("falls back to the report's own counts without rows", () => {
    expect(summaryCounts({ total: 120, matched: 98, review: 4 })).toEqual({
      total: 120,
      found: 98,
      review: 4,
      notFound: 18,
    });
  });

  it("is all zero without a report", () => {
    expect(summaryCounts(null)).toEqual({ total: 0, found: 0, review: 0, notFound: 0 });
  });
});

describe("groupReport", () => {
  it("sorts the rows by why they are not in the playlist", () => {
    const groups = groupReport(TRACKS);
    expect(groups.review.map((t) => t.track_uid)).toEqual(["b"]);
    expect(groups.skipped.map((t) => t.track_uid)).toEqual(["d"]);
    expect(groups.notFound.map((t) => t.track_uid)).toEqual(["c", "f"]);
    expect(groups.notInLibrary.map((t) => t.track_uid)).toEqual(["e"]);
    expect(groups.otherVersion.map((t) => t.track_uid)).toEqual(["g"]);
  });

  it("is empty for no rows", () => {
    expect(groupReport(undefined).review).toEqual([]);
  });
});

describe("notFoundText", () => {
  it("lists the searched and rejected tracks as artist - title", () => {
    expect(notFoundText(TRACKS)).toBe("ijgenweis - THE DEVIL\nSub Zero - Fire");
  });

  it("leaves out a missing artist", () => {
    expect(notFoundText([{ status: "not_found", title: "Untitled" }])).toBe("Untitled");
    expect(notFoundText(undefined)).toBe("");
  });
});

describe("replaceReportRow", () => {
  it("replaces every row of the track and keeps its position", () => {
    const report = {
      tracks: [
        { position: 1, track_uid: "a", status: "review" },
        { position: 2, track_uid: "b", status: "matched" },
        { position: 3, track_uid: "a", status: "review" },
      ],
    };
    const next = replaceReportRow(report, { position: 9, track_uid: "a", status: "matched" });
    expect(next.tracks.map((t) => [t.position, t.status])).toEqual([
      [1, "matched"],
      [2, "matched"],
      [3, "matched"],
    ]);
    expect(report.tracks[0].status).toBe("review");
  });

  it("returns the report as it was without a row", () => {
    const report = { tracks: [] };
    expect(replaceReportRow(report, null)).toBe(report);
  });
});

describe("parseSpotifyTrackLink", () => {
  const id = "4uLU6hMCjMI75M1A2tKUQC";
  it.each([
    [`https://open.spotify.com/track/${id}`],
    [`https://open.spotify.com/track/${id}?si=abc`],
    [`https://open.spotify.com/intl-nl/track/${id}`],
    [`  spotify:track:${id} `],
  ])("reads the id from %s", (link) => {
    expect(parseSpotifyTrackLink(link)).toBe(id);
  });

  it.each([
    [`https://open.spotify.com/album/${id}`],
    ["https://example.com/track/4uLU6hMCjMI75M1A2tKUQC"],
    ["spotify:track:short"],
    [""],
    [null],
  ])("refuses %s", (link) => {
    expect(parseSpotifyTrackLink(link)).toBeNull();
  });

  it("builds the listen link", () => {
    expect(spotifyTrackUrl(id)).toBe(`https://open.spotify.com/track/${id}`);
  });
});

describe("formatLength", () => {
  it("formats seconds and milliseconds as m:ss", () => {
    expect(formatLength(225)).toBe("3:45");
    expect(formatLength(225400, { ms: true })).toBe("3:45");
    expect(formatLength(61)).toBe("1:01");
  });

  it("is empty when unknown", () => {
    expect(formatLength(null)).toBe("");
    expect(formatLength(0)).toBe("");
    expect(formatLength("x")).toBe("");
  });
});

describe("jobBelongsTo", () => {
  it("takes a running job of any list", () => {
    expect(jobBelongsTo({ phase: "matching", source: "lms", ref: "9" }, "dynamic", "1")).toBe(true);
  });

  it("takes a finished job only of the same list", () => {
    const job = { phase: "ready", source: "lms", ref: 12 };
    expect(jobBelongsTo(job, "lms", "12")).toBe(true);
    expect(jobBelongsTo(job, "lms", "13")).toBe(false);
    expect(jobBelongsTo(null, "lms", "12")).toBe(false);
  });
});

describe("consumeSpotifyReturn", () => {
  function fakeWindow(search) {
    return {
      location: { pathname: "/playlist/7", search, hash: "" },
      history: { state: { view: "x" }, replaceState: vi.fn() },
    };
  }

  it("reads the word and strips it from the address", () => {
    const win = fakeWindow("?spotify=connected&tab=1");
    expect(consumeSpotifyReturn(win)).toBe("connected");
    expect(win.history.replaceState).toHaveBeenCalledWith({ view: "x" }, "", "/playlist/7?tab=1");
  });

  it("reads an unknown word as failed", () => {
    const win = fakeWindow("?spotify=weird");
    expect(consumeSpotifyReturn(win)).toBe("failed");
    expect(win.history.replaceState).toHaveBeenCalledWith({ view: "x" }, "", "/playlist/7");
  });

  it("does nothing without the word", () => {
    expect(consumeSpotifyReturn(fakeWindow("?tab=1"))).toBeNull();
    expect(consumeSpotifyReturn(fakeWindow(""))).toBeNull();
    expect(consumeSpotifyReturn({})).toBeNull();
  });

  it("still answers when the history refuses", () => {
    const win = fakeWindow("?spotify=cancelled");
    win.history.replaceState = () => {
      throw new Error("blocked");
    };
    vi.spyOn(console, "warn").mockImplementation(() => {});
    expect(consumeSpotifyReturn(win)).toBe("cancelled");
  });
});

describe("pending export", () => {
  it("is taken once, and only by the same list", () => {
    const storage = memoryStorage();
    rememberPendingExport({ source: "lms", ref: "7" }, storage);
    expect(takePendingExport("lms", "8", storage)).toBe(false);
    expect(takePendingExport("lms", "7", storage)).toBe(true);
    expect(takePendingExport("lms", "7", storage)).toBe(false);
  });

  it("survives a storage that throws", () => {
    const broken = {
      getItem: () => {
        throw new Error("blocked");
      },
      setItem: () => {
        throw new Error("blocked");
      },
    };
    expect(() => rememberPendingExport({ source: "lms", ref: "1" }, broken)).not.toThrow();
    expect(takePendingExport("lms", "1", broken)).toBe(false);
  });
});

describe("collectListTrackIds", () => {
  it("pages through the query in order and reports progress", async () => {
    const pages = [
      { tracks: [{ id: 1 }, { id: 2 }], nextOffset: 2, hasMore: true },
      { tracks: [{ id: 3 }], nextOffset: 3, hasMore: false },
    ];
    const fetchPage = vi.fn(async () => pages.shift());
    const onProgress = vi.fn();
    const ids = await collectListTrackIds(
      { lineup: "Friction", offset: 99, count: 5 },
      { fetchPage, onProgress, dedupe: true },
    );
    expect(ids).toEqual(["1", "2", "3"]);
    expect(onProgress).toHaveBeenLastCalledWith(3);
    const [query, offset, options] = fetchPage.mock.calls[0];
    expect(query).toEqual({ lineup: "Friction" });
    expect(offset).toBe(0);
    expect(options.pageSize).toBe(500);
    expect(options.seen).toBeInstanceOf(Map);
    expect(fetchPage.mock.calls[1][1]).toBe(2);
  });

  it("stops at the limit", async () => {
    const fetchPage = vi.fn(async (_query, offset) => ({
      tracks: [{ id: offset }, { id: offset + 1 }, { id: offset + 2 }],
      nextOffset: offset + 3,
      hasMore: true,
    }));
    const ids = await collectListTrackIds({}, { fetchPage, limit: 4 });
    expect(ids).toEqual(["0", "1", "2", "3"]);
    expect(fetchPage.mock.calls[0][2].seen).toBeNull();
  });

  it("stops on a page that does not move on", async () => {
    const fetchPage = vi.fn(async () => ({ tracks: [], nextOffset: 0, hasMore: true }));
    expect(await collectListTrackIds({}, { fetchPage })).toEqual([]);
    expect(fetchPage).toHaveBeenCalledTimes(1);
  });

  it("stops when aborted", async () => {
    const controller = new AbortController();
    controller.abort();
    await expect(
      collectListTrackIds({}, { fetchPage: vi.fn(), signal: controller.signal }),
    ).rejects.toThrow();
  });

  it("uses the backend's limit by default", () => {
    expect(LIST_EXPORT_LIMIT).toBe(10000);
  });
});

describe("API helpers", () => {
  beforeEach(() => {
    resetSpotifyAccountCache();
  });

  it("reads the account", async () => {
    const fetchImpl = answer(200, {
      configured: true,
      connected: true,
      display_name: "Listener",
      spotify_user_id: "u1",
    });
    expect(await fetchSpotifyAccount({ fetchImpl })).toEqual({
      configured: true,
      connected: true,
      display_name: "Listener",
      spotify_user_id: "u1",
    });
    expect(fetchImpl.mock.calls[0][0]).toMatch(/\/api\/spotify\/account$/);
  });

  it("reads a 503 or a network error as not configured", async () => {
    expect((await fetchSpotifyAccount({ fetchImpl: answer(503, {}) })).configured).toBe(false);
    vi.spyOn(console, "warn").mockImplementation(() => {});
    const failing = vi.fn(async () => {
      throw new Error("offline");
    });
    expect((await fetchSpotifyAccount({ fetchImpl: failing })).configured).toBe(false);
  });

  it("loads the account once into the store unless forced", async () => {
    const fetchImpl = answer(200, { configured: true, connected: false });
    await loadSpotifyAccount({ fetchImpl });
    await loadSpotifyAccount({ fetchImpl });
    expect(fetchImpl).toHaveBeenCalledTimes(1);
    expect(get(spotifyAccount).configured).toBe(true);
    await loadSpotifyAccount({ fetchImpl, force: true });
    expect(fetchImpl).toHaveBeenCalledTimes(2);
  });

  it("posts the return path to connect", async () => {
    const fetchImpl = answer(200, { authorize_url: "https://accounts.spotify.com/authorize?x" });
    expect(await connectSpotify("/playlist/7", { fetchImpl })).toBe(
      "https://accounts.spotify.com/authorize?x",
    );
    const [, init] = fetchImpl.mock.calls[0];
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body)).toEqual({ return_to: "/playlist/7" });
  });

  it("deletes the account", async () => {
    const fetchImpl = answer(204);
    await disconnectSpotify({ fetchImpl });
    expect(fetchImpl.mock.calls[0][1].method).toBe("DELETE");
  });

  it("reads the last export, or null on a 404", async () => {
    const fetchImpl = answer(200, { spotify_playlist_url: "https://open.spotify.com/playlist/x" });
    expect(
      (await fetchLastExport("list", '{"a":1}', { fetchImpl })).spotify_playlist_url,
    ).toContain("playlist");
    expect(fetchImpl.mock.calls[0][0]).toContain("source=list&ref=%7B%22a%22%3A1%7D");
    expect(
      await fetchLastExport("lms", "1", { fetchImpl: answer(404, { detail: "x" }) }),
    ).toBeNull();
  });

  it("starts an export and passes on a 409 as spotify_not_connected", async () => {
    expect(
      await startExport({ source: "lms", ref: "1" }, { fetchImpl: answer(202, { job_id: "j" }) }),
    ).toBe("j");
    const error = await startExport(
      { source: "lms", ref: "1" },
      { fetchImpl: answer(409, { detail: "spotify_not_connected" }) },
    ).catch((e) => e);
    expect(error).toBeInstanceOf(SpotifyExportError);
    expect(error.status).toBe(409);
    expect(error.code).toBe("spotify_not_connected");
  });

  it("reads a job and the current job", async () => {
    expect((await fetchJob("a b", { fetchImpl: answer(200, { phase: "done" }) })).phase).toBe(
      "done",
    );
    const fetchImpl = answer(200, { phase: "ready" });
    await fetchJob("a b", { fetchImpl });
    expect(fetchImpl.mock.calls[0][0]).toMatch(/jobs\/a%20b$/);
    expect(await fetchCurrentJob({ fetchImpl: answer(404) })).toBeNull();
    expect((await fetchCurrentJob({ fetchImpl: answer(200, { phase: "matching" }) })).phase).toBe(
      "matching",
    );
  });

  it("sends a match decision and writes the playlist", async () => {
    const fetchImpl = answer(200, { track_uid: "x", status: "matched" });
    expect((await updateMatch("x/y", { action: "accept" }, { fetchImpl })).status).toBe("matched");
    expect(fetchImpl.mock.calls[0][0]).toMatch(/matches\/x%2Fy$/);
    expect(fetchImpl.mock.calls[0][1].method).toBe("PUT");

    const write = answer(202, {});
    await writePlaylist("j", { name: "Bound by Noise", public: true }, { fetchImpl: write });
    expect(JSON.parse(write.mock.calls[0][1].body)).toEqual({
      name: "Bound by Noise",
      public: true,
    });
  });

  it("passes on an error without a JSON body", async () => {
    const error = await writePlaylist(
      "j",
      { name: "x", public: false },
      { fetchImpl: answer(500) },
    ).catch((e) => e);
    expect(error.status).toBe(500);
    expect(error.code).toBeNull();
  });
});
