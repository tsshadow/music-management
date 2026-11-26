import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/svelte";
import LibraryPage from "../../src/lib/LibraryPage.svelte";
import { viewMode } from "../../src/lib/store.js";

const BROWSER = { storage: { supported: false } };

describe("LibraryPage", () => {
  beforeEach(() => {
    viewMode.set("songs");
    localStorage.clear();
  });

  it("is headed Bibliotheek", () => {
    render(LibraryPage, { onnavigate: vi.fn(), platform: BROWSER });

    expect(screen.getByRole("heading", { level: 1, name: "Bibliotheek" })).toBeTruthy();
  });

  it.each([
    "Afspeellijsten",
    "Favorieten",
    "Geschiedenis",
    "Albums",
    "Dagelijkse mixen",
    "Memories",
    "Luisterstatistieken",
    "Wrapped",
  ])("has a tile for %s, which the sidebar no longer lists", (label) => {
    render(LibraryPage, { onnavigate: vi.fn(), platform: BROWSER });

    expect(screen.getByRole("button", { name: label })).toBeTruthy();
  });

  it("opens the page a tile names", async () => {
    const onnavigate = vi.fn();
    render(LibraryPage, { onnavigate, platform: BROWSER });

    await fireEvent.click(screen.getByRole("button", { name: "Favorieten" }));

    expect(onnavigate).toHaveBeenCalledWith("starred");
  });
});
