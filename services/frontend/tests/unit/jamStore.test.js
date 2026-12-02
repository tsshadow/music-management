import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { get } from "svelte/store";
import { jamApi, JamApiError } from "../../src/lib/jam/jamApi.js";
import {
  QR_KEY_PREFIX,
  absoluteJamUrl,
  activeJam,
  applyJamState,
  endJam,
  hostsActiveJam,
  initJam,
  jamQrUrl,
  newJamCode,
  normalizeNativeJam,
  refreshJam,
  registerJamPlayer,
  removeJamGuest,
  resetJamForTests,
  sendJamCommand,
  setGuestPlayback,
  startJam,
} from "../../src/lib/jam/jamStore.js";
import { currentTrack, playlist } from "../../src/lib/store.js";
import { platform } from "../../src/lib/platform/index.js";

/** The signed-in side of a jam: the stores, the sheet's calls and the host loop's start. */

const STATE = {
  jam_id: "j1",
  revision: 3,
  status: "active",
  guest_playback: true,
  host_online: true,
  host_device_name: "Firefox (Linux)",
  pin: "482913",
  qr_url: null,
  now_playing: { occurrence: 10 },
  queue: [{ occurrence: 11 }],
  guests: [{ guest_id: "g1", nickname: "Sanne" }],
};

describe("jam store", () => {
  beforeEach(() => {
    resetJamForTests();
    sessionStorage.clear();
    // No host loop in these tests unless one asks for it.
    vi.spyOn(jamApi, "hostCommands").mockResolvedValue({ commands: [], status: "active" });
    vi.spyOn(jamApi, "hostReport").mockResolvedValue({ revision: 1, occurrences: [] });
  });

  afterEach(() => {
    resetJamForTests();
    vi.restoreAllMocks();
  });

  it("completes a relative QR address with the origin", () => {
    expect(absoluteJamUrl("/jam#t=x", "https://muma.example/")).toBe(
      "https://muma.example/jam#t=x",
    );
    expect(absoluteJamUrl("jam#t=x", "https://muma.example")).toBe("https://muma.example/jam#t=x");
    expect(absoluteJamUrl("https://a.example/jam#t=x", "https://b.example")).toBe(
      "https://a.example/jam#t=x",
    );
    expect(absoluteJamUrl(null, "https://b.example")).toBe(null);
  });

  it("reads a native jam in every shape the plugin may send", () => {
    expect(normalizeNativeJam(null)).toBe(null);
    expect(normalizeNativeJam({ jam: null })).toBe(null);
    expect(normalizeNativeJam({ active: false, jam_id: "j1" })).toBe(null);
    expect(normalizeNativeJam({ ...STATE, status: "ended" })).toBe(null);
    expect(normalizeNativeJam({ jam: STATE, qr_url: "/jam#t=q" })).toMatchObject({
      jam_id: "j1",
      is_host_device: true,
      qr_url: "/jam#t=q",
    });
    expect(normalizeNativeJam({ state: { ...STATE, is_host_device: false } }).is_host_device).toBe(
      false,
    );
    expect(normalizeNativeJam(STATE).jam_id).toBe("j1");
  });

  it("keeps the QR address of a jam for the tab and clears everything on end", () => {
    applyJamState({ ...STATE, qr_url: "/jam#t=abc", is_host_device: false });
    expect(get(jamQrUrl)).toBe(`${window.location.origin}/jam#t=abc`);
    expect(sessionStorage.getItem(`${QR_KEY_PREFIX}j1`)).toBe(
      `${window.location.origin}/jam#t=abc`,
    );

    applyJamState(null);
    expect(get(activeJam)).toBe(null);
    expect(get(jamQrUrl)).toBe(null);

    // A reload reads the state without qr_url: the tab still has the address.
    applyJamState({ ...STATE, is_host_device: false });
    expect(get(jamQrUrl)).toBe(`${window.location.origin}/jam#t=abc`);
  });

  it("keeps whether this device hosts across states that do not say it", () => {
    applyJamState({ ...STATE, is_host_device: true });
    applyJamState({ ...STATE, revision: 4 });
    expect(get(activeJam).is_host_device).toBe(true);
    expect(hostsActiveJam()).toBe(true);
    expect(jamApi.hostCommands).toHaveBeenCalled();
  });

  it("starts a jam with the window from the current song and stores the occurrences", async () => {
    const tracks = [{ id: "1" }, { id: "2" }, { id: "3" }];
    playlist.set(tracks);
    currentTrack.set(tracks[1]);
    const start = vi.spyOn(jamApi, "start").mockResolvedValue({
      ...STATE,
      qr_url: "https://muma.example/jam#t=q",
      now_playing: { occurrence: 20 },
      queue: [{ occurrence: 21 }],
    });
    await startJam();
    const body = start.mock.calls[0][0];
    expect(body.current_index).toBe(0);
    expect(body.queue.map((q) => q.lms_track_id)).toEqual(["2", "3"]);
    expect(body.device_id).toMatch(/^web-/);
    expect(tracks[1].jamOccurrence).toBe(20);
    expect(tracks[2].jamOccurrence).toBe(21);
    expect(get(activeJam).is_host_device).toBe(true);
    expect(get(jamQrUrl)).toBe("https://muma.example/jam#t=q");
    playlist.set([]);
    currentTrack.set(null);
  });

  it("shows the running jam when the account already has one", async () => {
    vi.spyOn(jamApi, "start").mockRejectedValue(
      new JamApiError(409, "already_active", { jam_id: "j1" }),
    );
    vi.spyOn(jamApi, "active").mockResolvedValue({ ...STATE, is_host_device: false });
    await startJam();
    expect(get(activeJam).jam_id).toBe("j1");
  });

  it("passes on any other refusal", async () => {
    vi.spyOn(jamApi, "start").mockRejectedValue(new JamApiError(500, null, null));
    await expect(startJam()).rejects.toMatchObject({ status: 500 });
  });

  it("ends the jam at once and asks the server behind it", async () => {
    applyJamState({ ...STATE, is_host_device: false });
    const end = vi.spyOn(jamApi, "end").mockResolvedValue(undefined);
    const ending = endJam();
    expect(get(activeJam)).toBe(null);
    await ending;
    expect(end).toHaveBeenCalledWith("j1");
    await endJam();
    expect(end).toHaveBeenCalledTimes(1);
  });

  it("makes a new code", async () => {
    applyJamState({ ...STATE, is_host_device: false });
    vi.spyOn(jamApi, "newInvite").mockResolvedValue({
      pin: "111222",
      qr_url: "https://m.example/jam#t=n",
    });
    await newJamCode();
    expect(get(activeJam).pin).toBe("111222");
    expect(get(jamQrUrl)).toBe("https://m.example/jam#t=n");
  });

  it("switches guest playback and removes a guest", async () => {
    applyJamState({ ...STATE, is_host_device: false });
    vi.spyOn(jamApi, "setGuestPlayback").mockResolvedValue({ ...STATE, guest_playback: false });
    await setGuestPlayback(false);
    expect(get(activeJam).guest_playback).toBe(false);
    vi.spyOn(jamApi, "removeGuest").mockResolvedValue(undefined);
    await removeJamGuest("g1");
    expect(get(activeJam).guests).toEqual([]);
  });

  it("sends next with the song that plays as its target", async () => {
    applyJamState({ ...STATE, is_host_device: false });
    const command = vi.spyOn(jamApi, "command").mockResolvedValue({ seq: 1 });
    await sendJamCommand("next");
    expect(command.mock.calls[0][1]).toMatchObject({ kind: "next", target_occurrence: 10 });
    await sendJamCommand("pause");
    expect(command.mock.calls[1][1].target_occurrence).toBeUndefined();
  });

  it("refreshes the state and drops a jam the server no longer has", async () => {
    applyJamState({ ...STATE, is_host_device: false });
    vi.spyOn(jamApi, "state").mockResolvedValueOnce({ ...STATE, revision: 9 });
    await refreshJam();
    expect(get(activeJam).revision).toBe(9);
    vi.spyOn(jamApi, "state").mockRejectedValueOnce(new JamApiError(410, "ended", null));
    await refreshJam();
    expect(get(activeJam)).toBe(null);
  });

  it("asks for the active jam on start in a browser", async () => {
    const active = vi.spyOn(jamApi, "active").mockResolvedValue(null);
    const stop = initJam();
    await vi.waitFor(() => expect(active).toHaveBeenCalled());
    expect(initJam()).toBeTypeOf("function");
    stop();
  });

  it("drives the registered player from the host loop", async () => {
    const controls = {
      next: vi.fn(),
      previous: vi.fn(),
      play: vi.fn(),
      pause: vi.fn(),
      status: () => "playing",
      positionMs: () => 1000,
    };
    const unregister = registerJamPlayer(controls);
    jamApi.hostCommands.mockResolvedValueOnce({
      commands: [{ seq: 1, kind: "pause" }],
      status: "active",
    });
    applyJamState({ ...STATE, is_host_device: true });
    await vi.waitFor(() => expect(controls.pause).toHaveBeenCalled());
    unregister();
  });

  it("does not run the browser loop where the app hosts the jam", () => {
    const original = platform.player.hostsJam;
    platform.player.hostsJam = true;
    try {
      applyJamState({ ...STATE, is_host_device: true });
      expect(jamApi.hostCommands).not.toHaveBeenCalled();
    } finally {
      platform.player.hostsJam = original;
    }
  });
});
