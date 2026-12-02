import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/svelte";
import { get } from "svelte/store";
import { tick } from "svelte";
import TrackList from "../../src/lib/TrackList.svelte";
import { resetRatings } from "../../src/lib/ratings.js";
import {
  currentTrack,
  isMobile,
  playerState,
  playlist,
  trackListHiddenColumns,
} from "../../src/lib/store.js";
import { WIDTHS_STORAGE_KEY } from "../../src/lib/trackTableColumns.js";

const track = (id, title, album, extra = {}) => ({
  id,
  title,
  artist: "Artist",
  album,
  albumId: `al-${id}`,
  duration: 200,
  ...extra,
});

const B = track("b", "Bravo", "Zulu");
const A = track("a", "Alpha", "Mike");
const C = track("c", "Charlie", "Alpha");

/** The titles of the rendered rows, in order. */
function rowTitles() {
  return [...document.querySelectorAll("tbody tr")].map((tr) =>
    tr.querySelector("span.font-medium").textContent.trim(),
  );
}

describe("TrackList header controls", () => {
  beforeEach(() => {
    resetRatings();
    isMobile.set(false);
    trackListHiddenColumns.set([]);
    playlist.set([]);
    currentTrack.set(null);
    playerState.set({ playing: false });
    localStorage.removeItem(WIDTHS_STORAGE_KEY);
  });

  afterEach(() => {
    trackListHiddenColumns.set([]);
  });

  it("sorts on a heading, reverses on a second click and restores the list order on a third", async () => {
    render(TrackList, { tracks: [B, A, C], onnavigate: vi.fn() });
    const album = screen.getByTestId("sort-album");

    await fireEvent.click(album);
    expect(rowTitles()).toEqual(["Charlie", "Alpha", "Bravo"]);
    expect(album.closest("th").getAttribute("aria-sort")).toBe("ascending");

    await fireEvent.click(album);
    expect(rowTitles()).toEqual(["Bravo", "Alpha", "Charlie"]);
    expect(album.closest("th").getAttribute("aria-sort")).toBe("descending");

    await fireEvent.click(album);
    expect(rowTitles()).toEqual(["Bravo", "Alpha", "Charlie"]);
    expect(album.closest("th").getAttribute("aria-sort")).toBeNull();
    expect(screen.queryByTestId("sort-arrow")).toBeNull();
  });

  it("clears the sort for another list and keeps it for a next page", async () => {
    const { rerender } = render(TrackList, { tracks: [B, A], onnavigate: vi.fn() });
    await fireEvent.click(screen.getByTestId("sort-title"));
    expect(rowTitles()).toEqual(["Alpha", "Bravo"]);

    await rerender({ tracks: [B, A, C], onnavigate: vi.fn() });
    expect(rowTitles()).toEqual(["Alpha", "Bravo", "Charlie"]);

    await rerender({ tracks: [C, B], onnavigate: vi.fn() });
    expect(rowTitles()).toEqual(["Charlie", "Bravo"]);
  });

  it("plays a sorted list in the sorted order, without topping up from the list", async () => {
    const fetchNext = vi.fn();
    render(TrackList, {
      tracks: [B, A, C],
      onnavigate: vi.fn(),
      continuation: { kind: "test", cursor: 3, fetchNext },
    });
    await fireEvent.click(screen.getByTestId("sort-title"));
    expect(screen.getByTestId("sort-loaded-only")).toBeTruthy();

    await fireEvent.dblClick(document.querySelectorAll("tbody tr")[0]);
    expect(get(playlist).map((t) => t.id)).toEqual(["a", "b", "c"]);
    expect(get(currentTrack).id).toBe("a");
  });

  it("removes the right song from a sorted playlist", async () => {
    const onremove = vi.fn();
    render(TrackList, { tracks: [B, A, C], playlistId: "pl-1", onremove, onnavigate: vi.fn() });
    await fireEvent.click(screen.getByTestId("sort-title"));

    // Alpha is the first row now, and the second song of the playlist.
    await fireEvent.click(screen.getAllByTitle("Verwijderen")[0]);
    expect(onremove).toHaveBeenCalledWith(1);
  });

  it("gives the queue no sort, no handles and no gear", () => {
    render(TrackList, { tracks: [B, A], isQueue: true, onnavigate: vi.fn() });
    expect(screen.queryByTestId("sort-title")).toBeNull();
    expect(screen.queryByTestId("columns-button")).toBeNull();
    expect(document.querySelector('[data-testid^="resize-"]')).toBeNull();
  });

  it("gives a touch screen no header controls", () => {
    isMobile.set(true);
    render(TrackList, { tracks: [B, A], onnavigate: vi.fn() });
    expect(screen.queryByTestId("sort-album")).toBeNull();
    expect(screen.queryByTestId("columns-button")).toBeNull();
  });

  it("puts the column gear above the table, not in the header row", () => {
    render(TrackList, { tracks: [B, A], onnavigate: vi.fn() });
    const gear = screen.getByTestId("columns-button");
    expect(gear.closest("thead")).toBeNull();
    expect(gear.closest("table")).toBeNull();
    expect(gear.closest('[data-testid="track-table-toolbar"]')).toBeTruthy();
  });

  it("gives the queue and a touch screen no bar above the table", () => {
    const { unmount } = render(TrackList, { tracks: [B], isQueue: true, onnavigate: vi.fn() });
    expect(screen.queryByTestId("track-table-toolbar")).toBeNull();
    unmount();
    isMobile.set(true);
    render(TrackList, { tracks: [B], onnavigate: vi.fn() });
    expect(screen.queryByTestId("track-table-toolbar")).toBeNull();
  });

  it("leaves out a column the listener hid, heading and cells", async () => {
    trackListHiddenColumns.set(["album"]);
    render(TrackList, { tracks: [B], onnavigate: vi.fn() });
    expect(screen.queryByTestId("sort-album")).toBeNull();
    expect(screen.queryByTitle("Zulu")).toBeNull();
    expect(screen.getByTestId("sort-date")).toBeTruthy();
  });

  it("hides a column from the gear dialog, and stops a sort on it", async () => {
    render(TrackList, { tracks: [B, A, C], onnavigate: vi.fn() });
    await fireEvent.click(screen.getByTestId("sort-album"));
    expect(rowTitles()).toEqual(["Charlie", "Alpha", "Bravo"]);

    await fireEvent.click(screen.getByTestId("columns-button"));
    const checkbox = screen.getByTestId("column-album");
    expect(checkbox.checked).toBe(true);
    await fireEvent.click(checkbox);

    expect(get(trackListHiddenColumns)).toEqual(["album"]);
    expect(screen.queryByTestId("sort-album")).toBeNull();
    expect(rowTitles()).toEqual(["Bravo", "Alpha", "Charlie"]);
  });

  it("stores a width set with the keyboard and drops it on a double-click", async () => {
    render(TrackList, { tracks: [B], onnavigate: vi.fn() });
    const handle = screen.getByTestId("resize-album");

    await fireEvent.keyDown(handle, { key: "ArrowRight" });
    await tick();
    const stored = JSON.parse(localStorage.getItem(WIDTHS_STORAGE_KEY));
    expect(stored.album).toBeGreaterThanOrEqual(48);
    expect(handle.closest("th").style.width).toBe(`${stored.album}px`);

    await fireEvent.dblClick(handle);
    expect(JSON.parse(localStorage.getItem(WIDTHS_STORAGE_KEY))).toEqual({});
    expect(handle.closest("th").style.width).toBe("");
  });

  it("starts with the stored widths", () => {
    localStorage.setItem(WIDTHS_STORAGE_KEY, JSON.stringify({ genres: 260 }));
    render(TrackList, { tracks: [B], onnavigate: vi.fn() });
    expect(screen.getByTestId("resize-genres").closest("th").style.width).toBe("260px");
  });
});
