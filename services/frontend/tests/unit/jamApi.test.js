import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { JamApiError, detailOf, jamApi, newIdempotencyKey } from "../../src/lib/jam/jamApi.js";
import { mumaApiKey, mumaApiUrl } from "../../src/lib/store.js";
import { resetMumaGate } from "../../src/lib/mumaGate.js";

/** The owner and host-device calls (docs/designs/jam/technical.md, "API Contract"). */

/** A fetch answer. */
function answer(status, body) {
  return { status, ok: status < 400, headers: new Headers(), json: async () => body };
}

describe("jam owner API", () => {
  let fetchMock;

  beforeEach(() => {
    resetMumaGate();
    mumaApiUrl.set("/muma");
    mumaApiKey.set("key-1");
    fetchMock = vi.fn().mockResolvedValue(answer(200, { ok: true }));
    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    mumaApiKey.set(null);
  });

  /** The url, method and body of the last request. */
  function last() {
    const [url, init] = fetchMock.mock.calls.at(-1);
    return {
      url,
      method: init.method,
      body: init.body ? JSON.parse(init.body) : undefined,
      headers: init.headers,
    };
  }

  it("sends every call to its path with the API key", async () => {
    await jamApi.start({ device_id: "d", device_name: "n", queue: [], current_index: 0 });
    expect(last()).toMatchObject({ url: "/muma/api/jams", method: "POST" });
    expect(last().headers["X-API-Key"]).toBe("key-1");
    await jamApi.active("web 1");
    expect(last()).toMatchObject({ url: "/muma/api/jams/active?device_id=web%201", method: "GET" });
    await jamApi.state("j", 4);
    expect(last().url).toBe("/muma/api/jams/j/state?since=4");
    await jamApi.state("j");
    expect(last().url).toBe("/muma/api/jams/j/state");
    await jamApi.setGuestPlayback("j", false);
    expect(last()).toMatchObject({
      url: "/muma/api/jams/j",
      method: "PATCH",
      body: { guest_playback: false },
    });
    await jamApi.newInvite("j");
    expect(last()).toMatchObject({ url: "/muma/api/jams/j/invite", method: "POST" });
    await jamApi.removeGuest("j", "g");
    expect(last()).toMatchObject({ url: "/muma/api/jams/j/guests/g", method: "DELETE" });
    await jamApi.end("j");
    expect(last()).toMatchObject({ url: "/muma/api/jams/j/end", method: "POST" });
    await jamApi.command("j", { idempotency_key: "k", kind: "next" });
    expect(last()).toMatchObject({ url: "/muma/api/jams/j/commands", body: { kind: "next" } });
    await jamApi.hostCommands("j", "d", 7);
    expect(last().url).toBe("/muma/api/jams/j/host/commands?device_id=d&after=7");
    await jamApi.hostReport("j", { device_id: "d" });
    expect(last()).toMatchObject({ url: "/muma/api/jams/j/host/report", body: { device_id: "d" } });
  });

  it("answers a 204 with null", async () => {
    fetchMock.mockResolvedValue(answer(204));
    expect(await jamApi.active("d")).toBe(null);
  });

  it("throws a JamApiError with the detail", async () => {
    fetchMock.mockResolvedValue(answer(409, { detail: "already_active", jam_id: "j" }));
    const error = await jamApi.start({}).catch((e) => e);
    expect(error).toBeInstanceOf(JamApiError);
    expect(error.status).toBe(409);
    expect(error.detail).toBe("already_active");
    expect(error.body.jam_id).toBe("j");
  });

  it("reads a plain and a nested detail", () => {
    expect(detailOf({ detail: "x" })).toBe("x");
    expect(detailOf({ detail: { detail: "y" } })).toBe("y");
    expect(detailOf({ detail: [{ msg: "z" }] })).toBe(null);
    expect(detailOf(null)).toBe(null);
  });

  it("makes a new idempotency key each time", () => {
    expect(newIdempotencyKey()).not.toBe(newIdempotencyKey());
  });
});
