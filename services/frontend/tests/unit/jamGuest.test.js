import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import {
  GUEST_SESSION_KEY,
  canRemove,
  cleanNickname,
  cleanPin,
  errorKey,
  extrapolatePosition,
  formatPin,
  guestApi,
  guestCoverUrl,
  guestCredential,
  filterFacets,
  isJamGuestPath,
  isSearchable,
  searchPath,
  isValidPin,
  loadGuestSession,
  saveGuestSession,
  tokenFromHash,
} from "../../src/lib/jam/jamGuest.js";
import { mumaApiUrl } from "../../src/lib/store.js";

/** The pure helpers and the calls of the public guest page (docs/designs/jam/technical.md). */

const SESSION = { jam_id: "j 1", guest_id: "g1", secret: "s3cr3t", nickname: "Sanne" };

/** A fetch answer. */
function answer(status, body) {
  return {
    status,
    ok: status < 400,
    json: async () => {
      if (body === undefined) throw new Error("no body");
      return body;
    },
  };
}

describe("guest page helpers", () => {
  it("knows its path", () => {
    expect(isJamGuestPath("/jam")).toBe(true);
    expect(isJamGuestPath("/jam/")).toBe(true);
    expect(isJamGuestPath("/jams")).toBe(false);
    expect(isJamGuestPath(undefined)).toBe(false);
  });

  it("reads the token from the fragment", () => {
    expect(tokenFromHash("#t=abc")).toBe("abc");
    expect(tokenFromHash("t=abc&x=1")).toBe("abc");
    expect(tokenFromHash("#t=")).toBe(null);
    expect(tokenFromHash("")).toBe(null);
    expect(tokenFromHash("#x=1")).toBe(null);
  });

  it("cleans and checks a typed PIN", () => {
    expect(cleanPin("482 913")).toBe("482913");
    expect(cleanPin("48-29-13-77")).toBe("482913");
    expect(isValidPin("482913")).toBe(true);
    expect(isValidPin("48291")).toBe(false);
    expect(formatPin("482913")).toBe("482 913");
    expect(formatPin(null)).toBe("");
  });

  it("accepts a nickname of 1 to 32 characters after trim", () => {
    expect(cleanNickname("  Sanne ")).toBe("Sanne");
    expect(cleanNickname("   ")).toBe(null);
    expect(cleanNickname("x".repeat(33))).toBe(null);
    expect(cleanNickname("x".repeat(32))).toHaveLength(32);
  });

  it("extrapolates the position while the song plays, never past its end", () => {
    const reportedAt = "2026-12-02T10:00:00Z";
    const at = Date.parse(reportedAt);
    const playing = { status: "playing", position_ms: 60000, reported_at: reportedAt };
    expect(extrapolatePosition(playing, at + 5000)).toBe(65000);
    expect(extrapolatePosition(playing, at + 500000, 100)).toBe(100000);
    expect(extrapolatePosition({ ...playing, status: "paused" }, at + 5000)).toBe(60000);
    expect(extrapolatePosition(playing, at - 5000)).toBe(60000);
    expect(
      extrapolatePosition({ status: "playing", position_ms: 1, reported_at: "nonsense" }, at),
    ).toBe(1);
    expect(extrapolatePosition(null, at)).toBe(0);
  });

  it("lets a guest remove only the songs the server marks as theirs", () => {
    expect(canRemove({ occurrence: 1, added_by: "Sanne", mine: true })).toBe(true);
    // Same nickname, another guest: the server decides by guest id.
    expect(canRemove({ occurrence: 1, added_by: "Sanne", mine: false })).toBe(false);
    expect(canRemove({ occurrence: 1, added_by: null })).toBe(false);
    expect(canRemove({ occurrence: null, added_by: "Sanne", mine: true })).toBe(false);
    expect(canRemove(null)).toBe(false);
  });

  it("maps every error of the contract to a message", () => {
    expect(errorKey(429, null)).toBe("jam.guest.error.tooMany");
    expect(errorKey(404, "not_found")).toBe("jam.guest.error.notFound");
    expect(errorKey(410, "ended")).toBe("jam.guest.ended");
    expect(errorKey(401, null)).toBe("jam.guest.removed");
    expect(errorKey(409, "jam_full")).toBe("jam.guest.error.full");
    expect(errorKey(409, "guest_limit")).toBe("jam.guest.error.guestLimit");
    expect(errorKey(409, "duplicate")).toBe("jam.guest.error.duplicate");
    expect(errorKey(409, "not_playable")).toBe("jam.guest.error.notPlayable");
    expect(errorKey(403, "playback_off")).toBe("jam.guest.error.playbackOff");
    expect(errorKey(422, null)).toBe("jam.guest.error.invalid");
    expect(errorKey(500, null)).toBe("jam.guest.error.generic");
  });

  it("keeps the session in sessionStorage and ignores a broken one", () => {
    saveGuestSession(SESSION);
    expect(loadGuestSession()).toEqual(SESSION);
    saveGuestSession(null);
    expect(loadGuestSession()).toBe(null);
    sessionStorage.setItem(GUEST_SESSION_KEY, "{not json");
    expect(loadGuestSession()).toBe(null);
    sessionStorage.setItem(GUEST_SESSION_KEY, JSON.stringify({ jam_id: "j" }));
    expect(loadGuestSession()).toBe(null);
    sessionStorage.clear();
  });

  it("survives a storage that throws", () => {
    const broken = {
      getItem: () => {
        throw new Error("denied");
      },
      setItem: () => {
        throw new Error("denied");
      },
    };
    expect(loadGuestSession(broken)).toBe(null);
    expect(() => saveGuestSession(SESSION, broken)).not.toThrow();
  });

  it("puts the secret on a cover address", () => {
    expect(guestCredential(SESSION)).toBe("g1.s3cr3t");
    expect(guestCoverUrl("/api/jams/j/guest/cover/3", SESSION, "/muma")).toBe(
      "/muma/api/jams/j/guest/cover/3?g=g1.s3cr3t",
    );
    expect(guestCoverUrl("https://x.example/c?a=1", SESSION, "/muma")).toBe(
      "https://x.example/c?a=1&g=g1.s3cr3t",
    );
    expect(guestCoverUrl(null, SESSION)).toBe(null);
    expect(guestCoverUrl("/c", null)).toBe(null);
  });
});

describe("guest calls", () => {
  let fetchMock;

  beforeEach(() => {
    mumaApiUrl.set("/muma");
    fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("joins without a guest header", async () => {
    fetchMock.mockResolvedValue(answer(200, { jam_id: "j", guest_id: "g", secret: "s" }));
    expect(await guestApi.join({ pin: "482913", nickname: "Sanne" })).toEqual({
      jam_id: "j",
      guest_id: "g",
      secret: "s",
    });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/muma/api/jams/join");
    expect(init.method).toBe("POST");
    expect(init.headers["X-Jam-Guest"]).toBeUndefined();
    expect(JSON.parse(init.body)).toEqual({ pin: "482913", nickname: "Sanne" });
  });

  it("reads the state with since and the guest header, and a 204 as null", async () => {
    fetchMock.mockResolvedValue(answer(204));
    expect(await guestApi.state(SESSION, 41)).toBe(null);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/muma/api/jams/j%201/guest/state?since=41");
    expect(init.headers["X-Jam-Guest"]).toBe("g1.s3cr3t");
    fetchMock.mockResolvedValue(answer(200, { revision: 1 }));
    await guestApi.state(SESSION, null);
    expect(fetchMock.mock.calls[1][0]).toBe("/muma/api/jams/j%201/guest/state");
  });

  it("searches with filters and returns the page", async () => {
    fetchMock.mockResolvedValue(answer(200, { results: [{ track_uid: "u" }], next_offset: 25 }));
    expect(await guestApi.search(SESSION, "a b", { genreId: 4 })).toEqual({
      results: [{ track_uid: "u" }],
      nextOffset: 25,
    });
    expect(fetchMock.mock.calls[0][0]).toBe("/muma/api/jams/j%201/guest/search?q=a+b&genre_id=4");
  });

  it("reads the facets", async () => {
    fetchMock.mockResolvedValue(answer(200, { genres: [{ id: 1, name: "G", count: 2 }] }));
    expect(await guestApi.facets(SESSION)).toEqual({
      genres: [{ id: 1, name: "G", count: 2 }],
      labels: [],
    });
    expect(fetchMock.mock.calls[0][0]).toBe("/muma/api/jams/j%201/guest/facets");
  });

  it("sends a command with an idempotency key", async () => {
    fetchMock.mockResolvedValue(answer(202, { seq: 3 }));
    expect(await guestApi.command(SESSION, { kind: "add", track_uid: "u" })).toEqual({ seq: 3 });
    const body = JSON.parse(fetchMock.mock.calls[0][1].body);
    expect(body.kind).toBe("add");
    expect(body.track_uid).toBe("u");
    expect(typeof body.idempotency_key).toBe("string");
  });

  it("throws the status and detail of a refusal", async () => {
    fetchMock.mockResolvedValue(answer(409, { detail: "guest_limit" }));
    await expect(guestApi.command(SESSION, { kind: "add", track_uid: "u" })).rejects.toMatchObject({
      status: 409,
      detail: "guest_limit",
    });
    fetchMock.mockResolvedValue(answer(500));
    await expect(guestApi.leave(SESSION)).rejects.toMatchObject({ status: 500, detail: null });
  });
});

describe("guest search helpers", () => {
  it("leaves empty values out of the search path", () => {
    expect(searchPath("j1", "  ")).toBe("/j1/guest/search");
    expect(searchPath("j1", " fist ", { genreId: 3, labelId: 9, offset: 25 })).toBe(
      "/j1/guest/search?q=fist&genre_id=3&label_id=9&offset=25",
    );
  });

  it("answers an empty search and one of two characters, not one character", () => {
    expect(isSearchable("")).toBe(true);
    expect(isSearchable(" a ")).toBe(false);
    expect(isSearchable("ab")).toBe(true);
  });

  it("filters facets by name, ignoring case", () => {
    const entries = [{ name: "Hardstyle" }, { name: "Techno" }];
    expect(filterFacets(entries, "HARD")).toEqual([{ name: "Hardstyle" }]);
    expect(filterFacets(entries, "")).toBe(entries);
  });
});
