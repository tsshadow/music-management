/**
 * The daily-mix editor and the tiles that open it (docs/designs/custom-daily-mixes/).
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/svelte";

import DailyMixEditor from "../../src/lib/DailyMixEditor.svelte";
import DailyMixTiles from "../../src/lib/DailyMixTiles.svelte";
import { credentials } from "../../src/lib/store.js";

vi.mock("../../src/lib/feeds.js", async (importOriginal) => {
  const actual = await importOriginal();
  return {
    ...actual,
    createMix: (...args) => globalThis.__createMix(...args),
    updateMix: (...args) => globalThis.__updateMix(...args),
    deleteMix: (...args) => globalThis.__deleteMix(...args),
    reorderMixes: (...args) => globalThis.__reorderMixes(...args),
  };
});

vi.mock("../../src/lib/dailyMixes.js", () => ({
  loadDailyMixCards: (...args) => globalThis.__loadDailyMixCards(...args),
}));

const LABEL_ENTRY = {
  slug: "mix-7",
  title: "Neophyte Records",
  subtitle: "Mijn label",
  kind: "label",
  name: "Mijn label",
  position: 0,
  editable: true,
  params: { max_per_artist: 4 },
  defaults: {
    pools: ["loved", "unheard"],
    recent_percent: 50,
    recent_window_days: 365,
    older_min_rating: 3,
    max_per_artist: 3,
    max_track_minutes: 10,
  },
};

/** A tile for one mix, as `loadDailyMixCards` builds it. */
function cardOf(index) {
  const entry = { ...LABEL_ENTRY, slug: `mix-${index}`, name: `Mix ${index}`, position: index };
  return {
    slug: entry.slug,
    title: entry.name,
    subtitle: null,
    color: "#7358FF",
    cover: null,
    kind: "label",
    entry,
  };
}

function saveButton() {
  return screen.getByRole("button", { name: "Opslaan" });
}

beforeEach(() => {
  credentials.set({ url: "", username: "demo-user", password: "pw" });
  globalThis.__createMix = vi.fn(async () => ({}));
  globalThis.__updateMix = vi.fn(async () => ({}));
  globalThis.__deleteMix = vi.fn(async () => {});
  globalThis.__reorderMixes = vi.fn(async () => ({}));
});

describe("DailyMixEditor", () => {
  it("asks for the kind first, then disables Save while the name is empty", async () => {
    render(DailyMixEditor, { entry: null, mixes: [], onclose: vi.fn() });

    await fireEvent.click(screen.getByRole("button", { name: "Hardheid" }));

    expect(saveButton()).toBeDisabled();
    expect(screen.getByText("Geef de mix een naam")).toBeTruthy();

    await fireEvent.input(screen.getByRole("textbox"), { target: { value: "Mijn artiest" } });

    expect(saveButton()).not.toBeDisabled();
    expect(screen.queryByText("Geef de mix een naam")).toBeNull();
  });

  it("names an artist mix after its starting mix", async () => {
    render(DailyMixEditor, { entry: null, mixes: [], onclose: vi.fn() });

    await fireEvent.click(screen.getByRole("button", { name: "Artiest van de dag" }));

    expect(screen.getByRole("textbox")).toHaveValue("Artiest van de dag");
  });

  it("does not offer a second Oude hitjes", () => {
    const oldHits = { ...LABEL_ENTRY, slug: "old-hits", kind: "old-hits" };
    render(DailyMixEditor, { entry: null, mixes: [oldHits], onclose: vi.fn() });

    expect(screen.getByRole("button", { name: "Oude hitjes" })).toBeDisabled();
  });

  it("creates a starting mix from its quick choice", async () => {
    const onclose = vi.fn();
    render(DailyMixEditor, { entry: null, mixes: [], onclose });

    await fireEvent.click(screen.getByRole("button", { name: "Zachter" }));
    await fireEvent.click(saveButton());

    await waitFor(() => expect(onclose).toHaveBeenCalled());
    expect(globalThis.__createMix).toHaveBeenCalledWith({
      kind: "band",
      name: "Zachter",
      params: { band: "soft" },
    });
  });

  it("sends a setting put back on Serverstandaard as absent", async () => {
    const onclose = vi.fn();
    render(DailyMixEditor, { entry: LABEL_ENTRY, mixes: [LABEL_ENTRY], onclose });

    // Every chip but the one of "Nummers per artiest" is pressed; that one is the listener's own.
    const own = screen
      .getAllByRole("button", { pressed: false })
      .filter((button) => button.textContent.trim() === "Serverstandaard");
    expect(own).toHaveLength(1);
    await fireEvent.click(own[0]);
    await fireEvent.click(saveButton());

    await waitFor(() => expect(onclose).toHaveBeenCalled());
    expect(globalThis.__updateMix).toHaveBeenCalledWith("mix-7", {
      name: "Mijn label",
      params: {},
    });
  });

  it("shows the server default value in a field on Serverstandaard", () => {
    render(DailyMixEditor, { entry: LABEL_ENTRY, mixes: [LABEL_ENTRY], onclose: vi.fn() });

    expect(screen.getByRole("button", { name: "Serverstandaard: 365" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  it("asks before it deletes, and deletes after yes", async () => {
    const onclose = vi.fn();
    render(DailyMixEditor, { entry: LABEL_ENTRY, mixes: [LABEL_ENTRY], onclose });

    await fireEvent.click(screen.getByRole("button", { name: "Mix verwijderen" }));
    expect(screen.getByText("Mix verwijderen?")).toBeTruthy();
    expect(globalThis.__deleteMix).not.toHaveBeenCalled();

    await fireEvent.click(screen.getByRole("button", { name: "Verwijderen" }));
    await waitFor(() => expect(onclose).toHaveBeenCalled());
    expect(globalThis.__deleteMix).toHaveBeenCalledWith("mix-7");
  });

  it("shows why the server refused", async () => {
    const { MumaHttpError } = await import("../../src/lib/mumaApi.js");
    globalThis.__createMix = vi.fn(async () => {
      throw new MumaHttpError(409, { detail: "mix_limit_reached" });
    });
    const onclose = vi.fn();
    render(DailyMixEditor, { entry: null, mixes: [], onclose });

    await fireEvent.click(screen.getByRole("button", { name: "Harder" }));
    await fireEvent.click(saveButton());

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent("Je hebt al het maximum aantal mixen"),
    );
    expect(onclose).not.toHaveBeenCalled();
  });

  it("moves a mix one place with the whole order", async () => {
    const second = { ...LABEL_ENTRY, slug: "old-hits", kind: "old-hits", name: "Oude hitjes" };
    render(DailyMixEditor, { entry: second, mixes: [LABEL_ENTRY, second], onclose: vi.fn() });

    await fireEvent.click(screen.getByRole("button", { name: "Naar voren" }));

    await waitFor(() =>
      expect(globalThis.__reorderMixes).toHaveBeenCalledWith(["old-hits", "mix-7"]),
    );
  });
});

describe("DailyMixTiles", () => {
  it("offers the + tile while under the limit, and opens the editor from a pencil", async () => {
    globalThis.__loadDailyMixCards = vi.fn(async () => ({
      cards: [cardOf(1), cardOf(2)],
      limit: 10,
      refine: async () => {},
    }));
    render(DailyMixTiles, { onnavigate: vi.fn() });

    await waitFor(() => expect(screen.getByTestId("mix-add")).toBeTruthy());
    expect(screen.queryByTestId("mix-count")).toBeNull();

    await fireEvent.click(screen.getByRole("button", { name: "Mix 2 aanpassen" }));
    expect(screen.getByTestId("mix-editor")).toBeTruthy();
    expect(screen.getByRole("textbox")).toHaveValue("Mix 2");
  });

  it("hides the + tile at the limit and says 10 van 10", async () => {
    globalThis.__loadDailyMixCards = vi.fn(async () => ({
      cards: Array.from({ length: 10 }, (_, i) => cardOf(i + 1)),
      limit: 10,
      refine: async () => {},
    }));
    render(DailyMixTiles, { onnavigate: vi.fn() });

    await waitFor(() => expect(screen.getByTestId("mix-count")).toHaveTextContent("10 van 10"));
    expect(screen.queryByTestId("mix-add")).toBeNull();
  });

  it("opens the mix when its tile is tapped", async () => {
    globalThis.__loadDailyMixCards = vi.fn(async () => ({
      cards: [cardOf(7)],
      limit: 10,
      refine: async () => {},
    }));
    const onnavigate = vi.fn();
    render(DailyMixTiles, { onnavigate });

    await waitFor(() => expect(screen.getByText("Mix 7")).toBeTruthy());
    await fireEvent.click(screen.getByText("Mix 7"));

    expect(onnavigate).toHaveBeenCalledWith("mix-7");
  });
});
