/**
 * The rules of a daily mix's settings (docs/designs/custom-daily-mixes/): what is sent for each
 * kind, what "Standaard" leaves out, and what keeps a form from being saved.
 */
import { describe, expect, it } from "vitest";

import {
  advancedOwnCount,
  bandColor,
  formError,
  formFrom,
  hardnessHasDefault,
  paramsFromForm,
  plainNumberFieldsFor,
  splitIsStandard,
} from "../../src/lib/mixParams.js";

describe("paramsFromForm", () => {
  it("leaves a setting on Standaard out of params", () => {
    const form = formFrom({ kind: "label", name: "Label", params: { max_per_artist: 4 } });

    expect(paramsFromForm(form)).toEqual({ max_per_artist: 4 });
    form.numbers.max_per_artist = null;
    expect(paramsFromForm(form)).toEqual({});
  });

  it("keeps the band of a seeded row while its hardness is on Standaard", () => {
    const form = formFrom({ kind: "band", name: "Zachter", params: { band: "soft" } });

    expect(form.hardness).toBeNull();
    expect(hardnessHasDefault(form)).toBe(true);
    expect(paramsFromForm(form)).toEqual({ band: "soft" });
  });

  it("sends the handles and drops the band once the listener sets them", () => {
    const form = formFrom({ kind: "band", name: "Zachter", params: { band: "soft" } });
    form.hardness = [0, 40];

    expect(paramsFromForm(form)).toEqual({ hardness_min: 0, hardness_max: 40 });
  });

  it("starts a new band mix with handles over the whole range, without a Standaard", () => {
    const form = formFrom({ kind: "band", name: "", params: {} });

    expect(form.hardness).toEqual([0, 100]);
    expect(hardnessHasDefault(form)).toBe(false);
  });

  it("sends only the keys of the mix's kind", () => {
    const form = formFrom({
      kind: "artist",
      name: "A",
      params: { pools: ["unheard"], max_track_minutes: 8 },
    });
    form.numbers.max_per_artist = 3;

    expect(paramsFromForm(form)).toEqual({ pools: ["unheard"], max_track_minutes: 8 });
  });

  it("sends no params for Oude hitjes", () => {
    expect(paramsFromForm(formFrom({ kind: "old-hits", name: "Oude hitjes" }))).toEqual({});
  });
});

describe("formError", () => {
  it("refuses an empty or blank name", () => {
    expect(formError(formFrom({ kind: "artist", name: "  " }))).toBe("mixEditor.nameRequired");
  });

  it("refuses a name over 60 characters", () => {
    expect(formError(formFrom({ kind: "artist", name: "x".repeat(61) }))).toBe(
      "mixEditor.nameTooLong",
    );
  });

  it("refuses handles that do not leave a range", () => {
    const form = formFrom({ kind: "band", name: "B" });
    form.hardness = [60, 60];
    expect(formError(form)).toBe("mixEditor.hardnessOrder");
  });

  it("refuses an empty choice of pools", () => {
    expect(formError(formFrom({ kind: "label", name: "L", params: { pools: [] } }))).toBe(
      "mixEditor.poolsRequired",
    );
  });

  it("refuses a number out of its range or empty", () => {
    const form = formFrom({ kind: "band", name: "B" });
    form.numbers.older_min_rating = 6;
    expect(formError(form)).toBe("mixEditor.outOfRange");
    form.numbers.older_min_rating = Number.NaN;
    expect(formError(form)).toBe("mixEditor.outOfRange");
  });

  it("accepts a complete form", () => {
    expect(formError(formFrom({ kind: "band", name: "B", params: { band: "mid" } }))).toBeNull();
  });
});

describe("bandColor", () => {
  it("puts the middle of the range on the green-blue-red ramp", () => {
    expect(bandColor({ params: { hardness_min: 0, hardness_max: 40 } })).toBe("#1DB954");
    expect(bandColor({ params: { hardness_min: 50, hardness_max: 80 } })).toBe("#2D5AFC");
    expect(bandColor({ params: { hardness_min: 70, hardness_max: 100 } })).toBe("#E23744");
  });

  it("uses the defaults when the mix follows a band", () => {
    expect(
      bandColor({ params: { band: "hard" }, defaults: { hardness_min: 70, hardness_max: 100 } }),
    ).toBe("#E23744");
  });

  it("falls back to the band's place without numbers", () => {
    expect(bandColor({ params: { band: "soft" } })).toBe("#1DB954");
  });
});

describe("filters (docs/designs/smart-lists/)", () => {
  it("round-trips the filter lists of a hardness mix and leaves empty ones out", () => {
    const params = { band: "mid", genres: ["Raw Hardstyle"], labels: ["Dirty Workz"] };
    const form = formFrom({ kind: "band", name: "Raw", params });

    expect(form.filters).toEqual({
      genres: ["Raw Hardstyle"],
      artists: [],
      labels: ["Dirty Workz"],
    });
    expect(paramsFromForm(form)).toEqual(params);
  });

  it("keeps a seeded mix's params exactly as they were", () => {
    const form = formFrom({ kind: "band", name: "Zachter", params: { band: "soft" } });
    expect(paramsFromForm(form)).toEqual({ band: "soft" });
  });

  it("never sends a filter for another kind", () => {
    const form = formFrom({ kind: "label", name: "Label", params: {} });
    form.filters.genres = ["Raw Hardstyle"];
    expect(paramsFromForm(form)).toEqual({});
  });

  it("refuses more than 25 names in one list", () => {
    const form = formFrom({ kind: "band", name: "Veel", params: {} });
    form.filters.labels = Array.from({ length: 26 }, (_, i) => `Label ${i}`);
    expect(formError(form)).toBe("mixEditor.filterTooMany");
    form.filters.labels.pop();
    expect(formError(form)).toBeNull();
  });
});

describe("split and advanced settings", () => {
  it("shows the split keys on the slider, not as plain fields", () => {
    expect(plainNumberFieldsFor("band").map((field) => field.key)).toEqual([
      "max_per_artist",
      "max_track_minutes",
    ]);
    expect(plainNumberFieldsFor("artist").map((field) => field.key)).toEqual(["max_track_minutes"]);
  });

  it("is on Standaard only while none of its keys is the listener's own", () => {
    const form = formFrom({ kind: "label", name: "L", params: {} });
    expect(splitIsStandard(form)).toBe(true);
    form.numbers.recent_window_days = 730;
    expect(splitIsStandard(form)).toBe(false);
  });

  it("counts the split once among the listener's own advanced settings", () => {
    const form = formFrom({
      kind: "band",
      name: "B",
      params: {
        band: "mid",
        pools: ["any"],
        recent_percent: 30,
        older_min_rating: 4,
        max_per_artist: 2,
      },
    });
    expect(advancedOwnCount(form)).toBe(3);
    expect(advancedOwnCount(formFrom({ kind: "old-hits", name: "O", params: {} }))).toBe(0);
  });
});
