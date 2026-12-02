import { describe, it, expect } from "vitest";
import {
  ALBUM_COLUMNS,
  ARTIST_COLUMNS,
  albumValue,
  artistValue,
  nextListSort,
} from "../../src/lib/collectionListView.js";
import { sortByValue } from "../../src/lib/trackTableColumns.js";

describe("albumValue", () => {
  const album = {
    name: "Kill Them All",
    artist: "Angerfist",
    year: 2023,
    songCount: "14",
    genre: "Hardcore",
  };

  it("reads each sortable column", () => {
    expect(albumValue(album, "title")).toBe("Kill Them All");
    expect(albumValue(album, "artist")).toBe("Angerfist");
    expect(albumValue(album, "year")).toBe(2023);
    expect(albumValue(album, "tracks")).toBe(14);
    expect(albumValue(album, "genre")).toBe("Hardcore");
    expect(albumValue(album, "cover")).toBeNull();
  });

  it("gives null for a missing year, count or genre, so the row sorts last", () => {
    const bare = { name: "Untitled", year: 0, genre: "" };
    expect(albumValue(bare, "year")).toBeNull();
    expect(albumValue(bare, "tracks")).toBeNull();
    expect(albumValue(bare, "genre")).toBeNull();
    expect(albumValue({ songCount: "n/a" }, "tracks")).toBeNull();
  });
});

describe("artistValue", () => {
  const artist = { name: "Ran-D", albumCount: 7, songCount: 120 };

  it("reads each sortable column, the genres through genresOf", () => {
    expect(artistValue(artist, "name")).toBe("Ran-D");
    expect(artistValue(artist, "albums")).toBe(7);
    expect(artistValue(artist, "tracks")).toBe(120);
    expect(artistValue(artist, "genres", () => ["Hardstyle", "Raw"])).toBe("Hardstyle");
    expect(artistValue(artist, "genres")).toBeNull();
    expect(artistValue(artist, "image")).toBeNull();
  });
});

describe("nextListSort", () => {
  it("cycles ascending, descending, none", () => {
    const first = nextListSort(null, "year", ALBUM_COLUMNS);
    expect(first).toEqual({ key: "year", dir: "asc" });
    const second = nextListSort(first, "year", ALBUM_COLUMNS);
    expect(second).toEqual({ key: "year", dir: "desc" });
    expect(nextListSort(second, "year", ALBUM_COLUMNS)).toBeNull();
  });

  it("starts another column at ascending", () => {
    expect(nextListSort({ key: "name", dir: "desc" }, "tracks", ARTIST_COLUMNS)).toEqual({
      key: "tracks",
      dir: "asc",
    });
  });

  it("does not sort the picture or an unknown column", () => {
    expect(nextListSort(null, "cover", ALBUM_COLUMNS)).toBeNull();
    expect(nextListSort(null, "plays", ARTIST_COLUMNS)).toBeNull();
  });
});

describe("sortByValue on albums", () => {
  it("orders numbers as numbers and keeps empty values last in both directions", () => {
    const albums = [
      { id: 1, year: 2010 },
      { id: 2, year: 0 },
      { id: 3, year: 1999 },
      { id: 4, year: 2024 },
    ];
    const ids = (dir) =>
      sortByValue(albums, (album) => albumValue(album, "year"), dir).map(({ item }) => item.id);
    expect(ids("asc")).toEqual([3, 1, 4, 2]);
    expect(ids("desc")).toEqual([4, 1, 3, 2]);
  });
});
