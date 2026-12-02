import { describe, it, expect } from "vitest";
import {
  formatPercent,
  formatAge,
  barSegments,
  reasonLabel,
  stateLabel,
} from "../../src/lib/management/downloaderCoverage";

const NOW = Date.parse("2026-09-21T12:00:00Z");

function row(overrides = {}) {
  return {
    account: "dj_a",
    key: "dj_a",
    listed: 100,
    held: 60,
    excluded: 10,
    remaining: 30,
    coverage: 0.6,
    state: "capped",
    snapshot_at: "2026-09-20T12:00:00Z",
    last_download_at: null,
    ...overrides,
  };
}

const UNCOUNTED = row({
  account: "dj_new",
  key: "dj_new",
  listed: null,
  held: null,
  excluded: null,
  remaining: null,
  coverage: null,
  state: null,
  snapshot_at: null,
});

describe("formatting", () => {
  it("renders coverage as a whole percentage, or a dash", () => {
    expect(formatPercent(0.3)).toBe("30%");
    expect(formatPercent(0.999)).toBe("100%");
    expect(formatPercent(null)).toBe("—");
  });

  it("renders an age in the coarsest honest unit", () => {
    expect(formatAge("2026-09-21T11:30:00Z", NOW)).toBe("< 1 uur");
    expect(formatAge("2026-09-21T05:00:00Z", NOW)).toBe("7 uur");
    expect(formatAge("2026-09-20T05:00:00Z", NOW)).toBe("1 dag");
    expect(formatAge("2026-09-10T05:00:00Z", NOW)).toBe("11 dagen");
    expect(formatAge("2026-06-10T05:00:00Z", NOW)).toBe("3 mnd");
  });

  it("keeps unknown unknown rather than calling it just now", () => {
    expect(formatAge(null, NOW)).toBeNull();
    expect(formatAge("not a date", NOW)).toBeNull();
  });

  it("splits the bar into held, excluded and remaining that add up to 100", () => {
    const bar = barSegments(row());
    expect(bar).toEqual({ held: 60, excluded: 10, remaining: 30 });
  });

  it("leaves the bar empty for an uncounted channel", () => {
    expect(barSegments(UNCOUNTED)).toEqual({ held: 0, excluded: 0, remaining: 0 });
  });

  it("names the write-off reasons and pass states in Dutch, unknown ones verbatim", () => {
    expect(reasonLabel("too_short")).toBe("te kort");
    expect(reasonLabel("quarantined")).toBe("quarantined");
    expect(stateLabel("parked")).toBe("onderbroken");
    expect(stateLabel(null)).toBe("nog niet geteld");
  });
});
