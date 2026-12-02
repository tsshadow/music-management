import { describe, expect, it, vi } from "vitest";

import {
  MAX_STATUS_NAMES,
  artistListParams,
  artistTag,
  artistTileSubtitle,
  fetchArtistGenres,
  fetchArtistStatuses,
} from "../../src/lib/artistBrowse.js";

const base = { sort: "alphabetical", role: "all", size: 50, offset: 0 };

/** A translate stand-in that shows the key and the count it was given. */
const t = (key, values) => (values?.count !== undefined ? `${key}:${values.count}` : key);

describe("artistListParams", () => {
  it("sends only the filters that are set", () => {
    expect(
      artistListParams({ ...base, viewMode: "songs", search: "", genre: "", label: "" }),
    ).toEqual({
      type: "alphabetical",
      role: "all",
      size: 50,
      offset: 0,
    });
  });

  it("passes the search, genre and label by name", () => {
    expect(
      artistListParams({
        ...base,
        viewMode: "songs",
        search: "anger",
        genre: "Uptempo",
        label: "Barber's Bangers",
      }),
    ).toMatchObject({ query: "anger", genre: "Uptempo", label: "Barber's Bangers" });
  });

  it("keeps the artists with sets in the sets view", () => {
    expect(artistListParams({ ...base, viewMode: "sets" }).form).toBe("set,liveset,podcast");
  });

  it("does not narrow the songs view by form", () => {
    expect(artistListParams({ ...base, viewMode: "songs" })).not.toHaveProperty("form");
  });
});

describe("artistTileSubtitle", () => {
  it("names the track and release counts", () => {
    expect(artistTileSubtitle({ songCount: 12, albumCount: 3 }, t)).toBe(
      "artistBrowse.songCount:12 · artistBrowse.releaseCount:3",
    );
  });

  it("leaves out a count of zero", () => {
    expect(artistTileSubtitle({ songCount: "4", albumCount: 0 }, t)).toBe(
      "artistBrowse.songCount:4",
    );
  });

  it("falls back to the plain word without counts", () => {
    expect(artistTileSubtitle({}, t)).toBe("common.artist");
  });
});

describe("artistTag", () => {
  it("tags pending and rejected names with the curation badge colours", () => {
    expect(artistTag("pending")).toEqual({
      key: "artistBrowse.tag.pending",
      tone: "bg-yellow-500/10 text-yellow-500",
    });
    expect(artistTag("rejected").tone).toBe("bg-red-500/10 text-red-500");
  });

  it("shows no tag for a trusted, unknown or missing status", () => {
    expect(artistTag("trusted")).toBeNull();
    expect(artistTag("unknown")).toBeNull();
    expect(artistTag(undefined)).toBeNull();
    expect(artistTag("toString")).toBeNull();
  });
});

describe("fetchArtistStatuses", () => {
  it("asks once for the unique names and returns the map", async () => {
    const fetchJson = vi.fn(async () => ({
      statuses: { Angerfist: "trusted", Premiere: "pending" },
    }));
    const found = await fetchArtistStatuses(["Angerfist", "Premiere", "Angerfist", ""], {
      fetchJson,
    });
    expect(found).toEqual({ Angerfist: "trusted", Premiere: "pending" });
    expect(fetchJson).toHaveBeenCalledTimes(1);
    const [url, options] = fetchJson.mock.calls[0];
    expect(url).toMatch(/\/api\/rules\/artists\/status$/);
    expect(options.method).toBe("POST");
    expect(JSON.parse(options.body)).toEqual({ names: ["Angerfist", "Premiere"] });
  });

  it("splits a long page into calls the server accepts", async () => {
    const fetchJson = vi.fn(async (_url, options) => ({
      statuses: Object.fromEntries(JSON.parse(options.body).names.map((name) => [name, "pending"])),
    }));
    const names = Array.from({ length: MAX_STATUS_NAMES + 1 }, (_, index) => `artist ${index}`);
    const found = await fetchArtistStatuses(names, { fetchJson });
    expect(fetchJson).toHaveBeenCalledTimes(2);
    expect(Object.keys(found)).toHaveLength(MAX_STATUS_NAMES + 1);
  });

  it("asks nothing for no names", async () => {
    const fetchJson = vi.fn();
    expect(await fetchArtistStatuses([], { fetchJson })).toEqual({});
    expect(fetchJson).not.toHaveBeenCalled();
  });

  it("answers an empty map when music-manager fails", async () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    const fetchJson = vi.fn(async () => {
      throw new Error("503");
    });
    expect(await fetchArtistStatuses(["Angerfist"], { fetchJson })).toEqual({});
    warn.mockRestore();
  });

  it("passes an abort on to the caller", async () => {
    const fetchJson = vi.fn(async () => {
      throw Object.assign(new Error("aborted"), { name: "AbortError" });
    });
    await expect(fetchArtistStatuses(["Angerfist"], { fetchJson })).rejects.toThrow("aborted");
  });
});

describe("fetchArtistGenres", () => {
  it("asks the genres endpoint once for the unique names", async () => {
    const fetchJson = vi.fn(async () => ({ genres: { Angerfist: ["Hardcore", "Uptempo"] } }));
    const found = await fetchArtistGenres(["Angerfist", "Angerfist"], { fetchJson });
    expect(found).toEqual({ Angerfist: ["Hardcore", "Uptempo"] });
    const [url, options] = fetchJson.mock.calls[0];
    expect(url).toMatch(/\/api\/rules\/artists\/genres$/);
    expect(JSON.parse(options.body)).toEqual({ names: ["Angerfist"] });
  });

  it("answers an empty map when music-manager fails", async () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    const fetchJson = vi.fn(async () => {
      throw new Error("503");
    });
    expect(await fetchArtistGenres(["Angerfist"], { fetchJson })).toEqual({});
    warn.mockRestore();
  });
});
