import { describe, it, expect } from "vitest";
import {
  cleanWidths,
  dragWidth,
  isNewList,
  loadWidths,
  MIN_COLUMN_WIDTH,
  nextSort,
  saveWidths,
  sortTracks,
  WIDTHS_STORAGE_KEY,
} from "../../src/lib/trackTableColumns.js";

const titles = (rows) => rows.map((row) => row.track.title);

describe("nextSort", () => {
  it("cycles ascending, descending, none on the same column", () => {
    let sort = nextSort(null, "album");
    expect(sort).toEqual({ key: "album", dir: "asc" });
    sort = nextSort(sort, "album");
    expect(sort).toEqual({ key: "album", dir: "desc" });
    expect(nextSort(sort, "album")).toBeNull();
  });

  it("starts another column at ascending", () => {
    expect(nextSort({ key: "album", dir: "desc" }, "date")).toEqual({ key: "date", dir: "asc" });
  });

  it("goes back to the list order on #", () => {
    expect(nextSort({ key: "album", dir: "asc" }, "index")).toBeNull();
  });
});

describe("sortTracks", () => {
  it("keeps the list order and the indexes without a sort", () => {
    const rows = sortTracks([{ title: "b" }, { title: "a" }], null);
    expect(titles(rows)).toEqual(["b", "a"]);
    expect(rows.map((r) => r.index)).toEqual([0, 1]);
  });

  it("compares numbers inside text as a person reads them", () => {
    const rows = sortTracks([{ title: "Track 10" }, { title: "Track 2" }], {
      key: "title",
      dir: "asc",
    });
    expect(titles(rows)).toEqual(["Track 2", "Track 10"]);
  });

  it("ignores case and keeps equal values in list order", () => {
    const rows = sortTracks(
      [
        { title: "abc", id: 1 },
        { title: "ABC", id: 2 },
        { title: "Abc", id: 3 },
      ],
      { key: "title", dir: "desc" },
    );
    expect(rows.map((r) => r.track.id)).toEqual([1, 2, 3]);
  });

  it("puts empty values last in both directions", () => {
    const tracks = [
      { title: "none" },
      { title: "b", album: "B" },
      { title: "empty", album: "" },
      { title: "a", album: "A" },
    ];
    expect(titles(sortTracks(tracks, { key: "album", dir: "asc" }))).toEqual([
      "a",
      "b",
      "none",
      "empty",
    ]);
    expect(titles(sortTracks(tracks, { key: "album", dir: "desc" }))).toEqual([
      "b",
      "a",
      "none",
      "empty",
    ]);
  });

  it("remembers the index each row has in the list", () => {
    const rows = sortTracks([{ title: "b" }, { title: "a" }], { key: "title", dir: "asc" });
    expect(rows.map((r) => r.index)).toEqual([1, 0]);
  });

  it("sorts numbers as numbers", () => {
    const tracks = [
      { title: "x", globalPlayCount: 9 },
      { title: "y", globalPlayCount: 10 },
    ];
    expect(titles(sortTracks(tracks, { key: "plays", dir: "desc" }))).toEqual(["y", "x"]);
  });

  it("sorts on the listen date in the history", () => {
    const tracks = [
      { title: "old release, heard today", date: "1999-01-01", listenedAt: "2026-12-02T10:00:00" },
      {
        title: "new release, heard last week",
        date: "2026-11-01",
        listenedAt: "2026-11-25T10:00:00",
      },
    ];
    expect(titles(sortTracks(tracks, { key: "date", dir: "desc" }, { showDate: true }))[0]).toBe(
      "old release, heard today",
    );
    expect(titles(sortTracks(tracks, { key: "date", dir: "desc" }))[0]).toBe(
      "new release, heard last week",
    );
  });

  it("sorts on the first genre", () => {
    const tracks = [
      { title: "x", genre: "Uptempo, Hardcore" },
      { title: "y", genre: "Hardstyle" },
    ];
    expect(titles(sortTracks(tracks, { key: "genres", dir: "asc" }))).toEqual(["y", "x"]);
  });

  it("reads the rating through the lookup and counts unrated as empty", () => {
    const tracks = [
      { title: "x", id: 1 },
      { title: "y", id: 2 },
      { title: "z", id: 3 },
    ];
    const ratingOf = (track) => ({ 1: 2, 2: 5, 3: 0 })[track.id];
    expect(titles(sortTracks(tracks, { key: "rating", dir: "desc" }, { ratingOf }))).toEqual([
      "y",
      "x",
      "z",
    ]);
    expect(titles(sortTracks(tracks, { key: "rating", dir: "asc" }, { ratingOf }))).toEqual([
      "x",
      "y",
      "z",
    ]);
  });
});

describe("dragWidth", () => {
  it("follows the pointer", () => {
    expect(dragWidth(150, 30, 600)).toBe(180);
  });

  it("never leaves the title under 200 pixels", () => {
    expect(dragWidth(150, 500, 300)).toBe(250);
  });

  it("never goes under the minimum width", () => {
    expect(dragWidth(150, -500, 600)).toBe(MIN_COLUMN_WIDTH);
  });

  it("lets a column shrink when the title is already narrow", () => {
    expect(dragWidth(150, -20, 150)).toBe(130);
  });
});

describe("stored widths", () => {
  const memoryStorage = () => {
    const data = {};
    return { getItem: (k) => data[k] ?? null, setItem: (k, v) => (data[k] = v), data };
  };

  it("drops unknown columns and odd values", () => {
    expect(cleanWidths({ album: 300, title: 400, genres: "wide", date: 10, plays: 80.4 })).toEqual({
      album: 300,
      plays: 80,
    });
    expect(cleanWidths(null)).toEqual({});
  });

  it("round-trips through storage", () => {
    const storage = memoryStorage();
    saveWidths({ album: 320 }, storage);
    expect(JSON.parse(storage.data[WIDTHS_STORAGE_KEY])).toEqual({ album: 320 });
    expect(loadWidths(storage)).toEqual({ album: 320 });
  });

  it("gives the standard widths when storage is broken", () => {
    const broken = {
      getItem: () => {
        throw new Error("blocked");
      },
      setItem: () => {
        throw new Error("blocked");
      },
    };
    expect(loadWidths(broken)).toEqual({});
    expect(() => saveWidths({ album: 300 }, broken)).not.toThrow();
    expect(loadWidths({ getItem: () => "not json", setItem() {} })).toEqual({});
  });
});

describe("isNewList", () => {
  const a = { id: "a" };
  const b = { id: "b" };
  const c = { id: "c" };

  it("keeps a list that only grew at the end", () => {
    expect(isNewList([a, b], [a, b, c])).toBe(false);
  });

  it("sees another first row as another list", () => {
    expect(isNewList([a, b], [b, c])).toBe(true);
  });

  it("sees a shorter list as another list", () => {
    expect(isNewList([a, b, c], [a, b])).toBe(true);
  });
});
