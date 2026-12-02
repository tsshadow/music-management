import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/svelte";
import { createRawSnippet, tick } from "svelte";
import CollectionListTable from "../../src/lib/CollectionListTable.svelte";
import LayoutToggle from "../../src/lib/LayoutToggle.svelte";
import { ARTIST_COLUMNS, artistValue } from "../../src/lib/collectionListView.js";

const row = createRawSnippet((artist) => ({
  render: () => `<td class="name">${artist().name}</td>`,
}));

const artist = (id, name, songCount, albumCount) => ({ id, name, songCount, albumCount });
const DOVA = artist("1", "Dova", 5, 2);
const ALFA = artist("2", "Alfa", 50, 1);
const CRUX = artist("3", "crux", null, 9);

/** The names of the rendered rows, in order. */
function names() {
  return [...document.querySelectorAll("tbody tr td.name")].map((td) => td.textContent);
}

/** Renders the list over `items` with the artist columns. */
function renderList(items, extra = {}) {
  return render(CollectionListTable, {
    props: {
      items,
      columns: ARTIST_COLUMNS,
      valueOf: artistValue,
      row,
      testid: "artist-list",
      ...extra,
    },
  });
}

describe("CollectionListTable", () => {
  it("shows the server order until a heading is clicked", () => {
    renderList([DOVA, ALFA, CRUX]);
    expect(names()).toEqual(["Dova", "Alfa", "crux"]);
    expect(screen.queryByTestId("list-sort-image")).toBeNull();
  });

  it("cycles a heading through ascending, descending and the server order", async () => {
    renderList([DOVA, ALFA, CRUX]);
    const heading = screen.getByTestId("list-sort-name");
    await fireEvent.click(heading);
    expect(names()).toEqual(["Alfa", "crux", "Dova"]);
    expect(heading.closest("th").getAttribute("aria-sort")).toBe("ascending");
    await fireEvent.click(heading);
    expect(names()).toEqual(["Dova", "crux", "Alfa"]);
    expect(heading.closest("th").getAttribute("aria-sort")).toBe("descending");
    await fireEvent.click(heading);
    expect(names()).toEqual(["Dova", "Alfa", "crux"]);
    expect(screen.queryByTestId("list-sort-arrow")).toBeNull();
  });

  it("puts a row without a count last in both directions", async () => {
    renderList([CRUX, DOVA, ALFA]);
    const heading = screen.getByTestId("list-sort-tracks");
    await fireEvent.click(heading);
    expect(names()).toEqual(["Dova", "Alfa", "crux"]);
    await fireEvent.click(heading);
    expect(names()).toEqual(["Alfa", "Dova", "crux"]);
  });

  it("keeps the sort for a next page and drops it for a new list", async () => {
    const view = renderList([DOVA, ALFA], { hasMore: true });
    await fireEvent.click(screen.getByTestId("list-sort-name"));
    expect(screen.getByTestId("list-sort-loaded-only")).toBeTruthy();

    await view.rerender({ items: [DOVA, ALFA, CRUX] });
    await tick();
    expect(names()).toEqual(["Alfa", "crux", "Dova"]);

    await view.rerender({ items: [CRUX, ALFA] });
    await tick();
    expect(names()).toEqual(["crux", "Alfa"]);
    expect(screen.queryByTestId("list-sort-loaded-only")).toBeNull();
  });

  it("opens the clicked item, also with Enter, and reports the press", async () => {
    const onopen = vi.fn();
    const onpress = vi.fn();
    renderList([DOVA, ALFA], { onopen, onpress });
    await fireEvent.click(screen.getByTestId("list-sort-name"));
    const rows = screen.getAllByTestId("artist-list-row");
    await fireEvent.pointerDown(rows[0]);
    await fireEvent.click(rows[0]);
    expect(onpress).toHaveBeenCalledWith(ALFA);
    expect(onopen).toHaveBeenCalledWith(ALFA);
    await fireEvent.keyDown(rows[1], { key: "Enter" });
    expect(onopen).toHaveBeenLastCalledWith(DOVA);
  });
});

describe("LayoutToggle", () => {
  it("marks the active layout and reports a switch", async () => {
    const onchange = vi.fn();
    render(LayoutToggle, { props: { value: "grid", onchange } });
    expect(screen.getByTestId("layout-grid").getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByTestId("layout-list").getAttribute("aria-pressed")).toBe("false");
    await fireEvent.click(screen.getByTestId("layout-grid"));
    expect(onchange).not.toHaveBeenCalled();
    await fireEvent.click(screen.getByTestId("layout-list"));
    expect(onchange).toHaveBeenCalledWith("list");
  });
});
