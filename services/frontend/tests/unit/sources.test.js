import { describe, it, expect } from "vitest";
import {
  filterRows,
  sortRows,
  checkIsOpen,
  describeCheck,
  checkRefusal,
  addSummary,
  secondsToMinutes,
  sourceTab,
} from "../../src/lib/management/sources.js";

function row(overrides = {}) {
  return {
    name: "dj_a",
    active: true,
    listed: 100,
    held: 60,
    excluded: 10,
    remaining: 30,
    coverage: 0.7,
    last_download_at: null,
    last_checked_at: null,
    ...overrides,
  };
}

const UNCOUNTED = row({
  name: "dj_new",
  listed: null,
  held: null,
  excluded: null,
  remaining: null,
  coverage: null,
});

describe("filterRows", () => {
  const rows = [
    row(),
    row({ name: "dj_done", remaining: 0 }),
    UNCOUNTED,
    row({ name: "dj_off", active: false }),
  ];

  it("keeps everything for all", () => {
    expect(filterRows(rows, "all")).toHaveLength(4);
  });

  it("splits backlog, complete, uncounted and paused", () => {
    expect(filterRows(rows, "backlog").map((r) => r.name)).toEqual(["dj_a", "dj_off"]);
    expect(filterRows(rows, "complete").map((r) => r.name)).toEqual(["dj_done"]);
    expect(filterRows(rows, "uncounted").map((r) => r.name)).toEqual(["dj_new"]);
    expect(filterRows(rows, "paused").map((r) => r.name)).toEqual(["dj_off"]);
  });

  it("searches by name, case-insensitively", () => {
    expect(filterRows(rows, "all", "DONE").map((r) => r.name)).toEqual(["dj_done"]);
  });

  it("copes with no rows at all", () => {
    expect(filterRows(undefined, "all")).toEqual([]);
  });
});

describe("sortRows", () => {
  const rows = [
    row({ name: "b", remaining: 5, coverage: 0.9, last_download_at: "2026-09-01T00:00:00Z" }),
    UNCOUNTED,
    row({ name: "a", remaining: 50, coverage: 0.2, last_checked_at: "2026-09-20T00:00:00Z" }),
    row({ name: "c", remaining: 5, coverage: 0.5, last_download_at: "2026-09-19T00:00:00Z" }),
  ];

  it("orders by name by default, uncounted rows in their place", () => {
    expect(sortRows(rows, "name").map((r) => r.name)).toEqual(["a", "b", "c", "dj_new"]);
  });

  it("puts the biggest backlog first and sinks the uncounted", () => {
    expect(sortRows(rows, "remaining").map((r) => r.name)).toEqual(["a", "b", "c", "dj_new"]);
  });

  it("can order by lowest completeness", () => {
    expect(sortRows(rows, "coverage").map((r) => r.name)).toEqual(["a", "c", "b", "dj_new"]);
  });

  it("can order by newest download and by last check", () => {
    expect(sortRows(rows, "lastDownload").map((r) => r.name)).toEqual(["c", "b", "a", "dj_new"]);
    expect(sortRows(rows, "lastChecked")[0].name).toBe("a");
  });
});

describe("check requests", () => {
  it("is open while queued or running", () => {
    expect(checkIsOpen({ state: "queued" })).toBe(true);
    expect(checkIsOpen({ state: "running" })).toBe(true);
    expect(checkIsOpen({ state: "done" })).toBe(false);
    expect(checkIsOpen(null)).toBe(false);
  });

  it("describes each state and names why a check failed", () => {
    expect(describeCheck(null)).toBeNull();
    expect(describeCheck({ state: "queued" })).toBe("Wacht op de worker");
    expect(describeCheck({ state: "failed", detail: "boom" })).toBe("Mislukt: boom");
    expect(describeCheck({ state: "skipped", detail: "parked:60" })).toBe(
      "Overgeslagen: bron geparkeerd",
    );
  });

  it("explains a refusal of a parked source in minutes", () => {
    const message = checkRefusal(409, { detail: { reason: "parked", cooldown_remaining: 125 } });
    expect(message).toContain("3 min");
  });

  it("passes any other refusal through", () => {
    expect(checkRefusal(404, { detail: "Not followed: x" })).toBe("Not followed: x");
    expect(checkRefusal(500, {})).toBe("HTTP 500");
  });
});

describe("addSummary", () => {
  it("names what was added, known and not understood", () => {
    const text = addSummary({ added: ["a", "b"], known: ["c"], invalid: ["url!"] });
    expect(text).toBe("2 toegevoegd. 1 werd al gevolgd. Niet herkend: url!.");
  });

  it("says when nothing happened", () => {
    expect(addSummary({ added: [], known: [], invalid: [] })).toBe("Niets toegevoegd.");
  });
});

describe("small helpers", () => {
  it("turns seconds into whole minutes", () => {
    expect(secondsToMinutes(1200)).toBe(20);
    expect(secondsToMinutes(null)).toBe("");
  });

  it("names the tab of a source", () => {
    expect(sourceTab("youtube")).toBe("sources-youtube");
  });
});
