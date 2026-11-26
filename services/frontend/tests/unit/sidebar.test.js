import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/svelte";
import { get } from "svelte/store";
import Sidebar from "../../src/lib/Sidebar.svelte";
import { credentials, favoriteGenres, viewMode, subsonicToken } from "../../src/lib/store.js";

const GENRES = [
  { value: "Hardcore", songCount: 1200 },
  { value: "Uptempo", songCount: 400 },
  { value: "Obscure", songCount: 2 },
];

function subsonic(genres = GENRES) {
  return vi.fn(async () => ({
    ok: true,
    json: async () => ({ "subsonic-response": { status: "ok", genres: { genre: genres } } }),
  }));
}

async function renderLoaded(props = {}) {
  const rendered = render(Sidebar, { activeView: "home", onnavigate: vi.fn(), ...props });
  await waitFor(() => expect(screen.getByText("Hardcore")).toBeTruthy());
  return rendered;
}

describe("Sidebar", () => {
  beforeEach(() => {
    credentials.set({ url: "", username: "demo-user", password: "pw" });
    subsonicToken.set({ username: "demo-user", token: "test-subsonic-token" });
    viewMode.set("songs");
    favoriteGenres.set([]);
    localStorage.clear();
    globalThis.fetch = subsonic();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("lists the genres the library has", async () => {
    await renderLoaded();

    expect(screen.getByText("Uptempo")).toBeTruthy();
  });

  it("leaves out genres with almost nothing in them", async () => {
    await renderLoaded();

    expect(screen.queryByText("Obscure")).toBeNull();
  });

  it("shows only the favourites once some are marked", async () => {
    favoriteGenres.set(["Uptempo"]);

    render(Sidebar, { activeView: "home", onnavigate: vi.fn() });

    await waitFor(() => expect(screen.getByText("Uptempo")).toBeTruthy());
    expect(screen.queryByText("Hardcore")).toBeNull();
  });

  it("navigating to a genre is reported to the parent", async () => {
    const onnavigate = vi.fn();
    await renderLoaded({ onnavigate });

    await fireEvent.click(screen.getByText("Hardcore"));

    expect(onnavigate).toHaveBeenCalledWith("genre:Hardcore");
  });

  it("offers three destinations and nothing else", async () => {
    await renderLoaded();

    const labels = screen
      .getAllByRole("listitem")
      .slice(0, 3)
      .map((item) => item.textContent.trim());
    expect(labels).toEqual(["Home", "Nummers", "Bibliotheek"]);
  });

  it.each([
    "Afspeellijsten",
    "Favorieten",
    "Geschiedenis",
    "Albums",
    "Wrapped",
    "Dagelijkse mixen",
  ])("leaves %s to the Bibliotheek page", async (label) => {
    await renderLoaded();

    expect(screen.queryByText(label)).toBeNull();
  });

  it("opens the Bibliotheek page", async () => {
    const onnavigate = vi.fn();
    await renderLoaded({ onnavigate });

    await fireEvent.click(screen.getByText("Bibliotheek"));

    expect(onnavigate).toHaveBeenCalledWith("browse");
  });

  it.each(["browse", "labels", "starred", "album:42", "wrapped"])(
    "keeps Bibliotheek lit on %s",
    async (view) => {
      await renderLoaded({ activeView: view });

      expect(screen.getByText("Bibliotheek").closest("button").getAttribute("aria-current")).toBe(
        "page",
      );
    },
  );

  it("lights the songs list, not Bibliotheek, on the songs page", async () => {
    await renderLoaded({ activeView: "songs" });

    expect(
      screen.getByText("Bibliotheek").closest("button").getAttribute("aria-current"),
    ).toBeNull();
    expect(screen.getAllByText("Nummers")[1].closest("button").getAttribute("aria-current")).toBe(
      "page",
    );
  });

  it("no longer offers the release radar", async () => {
    await renderLoaded();

    expect(screen.queryByText("Release Radar")).toBeNull();
  });

  it("keeps the songs list reachable next to the mode switch", async () => {
    const onnavigate = vi.fn();
    await renderLoaded({ onnavigate });

    await fireEvent.click(screen.getAllByText("Nummers")[1]);

    expect(onnavigate).toHaveBeenCalledWith("songs");
    expect(get(viewMode)).toBe("songs");
  });

  it("switching to sets changes the mode", async () => {
    await renderLoaded();

    await fireEvent.click(screen.getByText("Sets"));

    expect(get(viewMode)).toBe("sets");
  });

  it("switching back to songs changes the mode", async () => {
    viewMode.set("sets");
    await renderLoaded();

    await fireEvent.click(screen.getByText("Nummers"));

    expect(get(viewMode)).toBe("songs");
  });

  it("survives a genre list that fails to load", async () => {
    globalThis.fetch = vi.fn(async () => {
      throw new Error("network down");
    });

    render(Sidebar, { activeView: "home", onnavigate: vi.fn() });

    await waitFor(() => expect(screen.getByText("Bibliotheek")).toBeTruthy());
  });

  it("copes with a server that returns a single genre rather than a list", async () => {
    globalThis.fetch = subsonic({ value: "Hardcore", songCount: 1200 });

    await renderLoaded();

    expect(screen.getByText("Hardcore")).toBeTruthy();
  });
});
