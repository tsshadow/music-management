import { describe, it, expect, vi, beforeAll, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/svelte";
import { get } from "svelte/store";
import Player from "../../src/lib/Player.svelte";
import {
  credentials,
  currentTrack,
  isMobile,
  playerState,
  playlist,
  radioChannel,
  subsonicToken,
} from "../../src/lib/store.js";
import { tuneChannel } from "../../src/lib/radioCommands.js";
import { jamApi } from "../../src/lib/jam/jamApi.js";
import {
  activeJam,
  applyJamState,
  jamSheetOpen,
  resetJamForTests,
} from "../../src/lib/jam/jamStore.js";
import { dismissAll } from "../../src/lib/notifications.js";
import { LAZY_HOOK_TIMEOUT_MS, loadLazy } from "./lazyTestUtils.js";

/**
 * The jam in the player (docs/designs/jam/functional.md): the Jam button in place of the old sync
 * button, and the question before radio replaces the queue of a jam this device plays.
 */

const TRACK = { id: "song-1", title: "Raise Your Fist", artist: "Angerfist", duration: 240 };
const JAM = {
  jam_id: "j1",
  revision: 1,
  status: "active",
  guest_playback: true,
  host_online: true,
  host_device_name: "Firefox (Linux)",
  pin: "482913",
  now_playing: null,
  queue: [],
  guests: [],
};

/** Answers the radio calls; everything else is an empty Subsonic answer. */
function api() {
  return vi.fn(async (url) => {
    if (url.includes("/api/radio/channels"))
      return { ok: true, json: async () => ({ channels: [] }) };
    if (url.includes("/api/radio/time"))
      return { ok: true, json: async () => ({ server_time: Date.now() / 1000 }) };
    if (url.includes("/api/radio/") && url.includes("/state"))
      return { ok: true, json: async () => ({ current: null, next: null }) };
    return { ok: true, json: async () => ({ "subsonic-response": { status: "ok" } }) };
  });
}

beforeAll(() => loadLazy("nowPlaying"), LAZY_HOOK_TIMEOUT_MS);

describe("Player jam", () => {
  beforeEach(() => {
    resetJamForTests();
    credentials.set({ url: "", username: "demo-user", password: "pw" });
    subsonicToken.set({ username: "demo-user", token: "t" });
    playlist.set([TRACK]);
    currentTrack.set(TRACK);
    playerState.set({ playing: false, repeat: "none", shuffle: false, volume: 50 });
    radioChannel.set(null);
    isMobile.set(false);
    globalThis.fetch = api();
    window.HTMLMediaElement.prototype.play = vi.fn(async () => {});
    window.HTMLMediaElement.prototype.pause = vi.fn();
    vi.spyOn(jamApi, "active").mockResolvedValue(null);
    vi.spyOn(jamApi, "state").mockResolvedValue(null);
    vi.spyOn(jamApi, "hostCommands").mockResolvedValue({ commands: [], status: "active" });
    vi.spyOn(jamApi, "hostReport").mockResolvedValue({ revision: 1, occurrences: [] });
  });

  afterEach(() => {
    resetJamForTests();
    vi.restoreAllMocks();
    dismissAll();
  });

  it("opens the jam sheet from the Jam button, which starts a jam", async () => {
    const start = vi
      .spyOn(jamApi, "start")
      .mockResolvedValue({ ...JAM, qr_url: "https://muma.example/jam#t=abc" });
    render(Player, { onnavigate: vi.fn(), ontoggleQueue: vi.fn() });

    await fireEvent.click(screen.getByTestId("jam-button"));
    expect(get(jamSheetOpen)).toBe(true);
    await fireEvent.click(await screen.findByText("Jam starten"));

    await waitFor(() => expect(get(activeJam)?.jam_id).toBe("j1"));
    expect(start.mock.calls[0][0].queue[0].lms_track_id).toBe("song-1");
    expect((await screen.findByTestId("jam-pin")).textContent).toBe("482 913");
    expect(screen.getByRole("img", { name: /QR/ })).toBeTruthy();
  });

  it("shows Playing on <device> where another device plays the jam", async () => {
    render(Player, { onnavigate: vi.fn(), ontoggleQueue: vi.fn() });
    applyJamState({ ...JAM, is_host_device: false });
    jamSheetOpen.set(true);

    expect(await screen.findByText("Speelt op Firefox (Linux)")).toBeTruthy();
  });

  it("asks to end a jam this device plays before radio starts, and starts it after", async () => {
    const end = vi.spyOn(jamApi, "end").mockResolvedValue(undefined);
    render(Player, { onnavigate: vi.fn(), ontoggleQueue: vi.fn() });
    applyJamState({ ...JAM, is_host_device: true });

    await tuneChannel({ slug: "main", name: "MuMa Radio", filter: {} });
    expect(get(radioChannel)).toBeNull();
    await fireEvent.click(await screen.findByTestId("jam-end-first"));

    await waitFor(() => expect(get(radioChannel)).toBe("main"));
    expect(end).toHaveBeenCalledWith("j1");
    expect(get(activeJam)).toBeNull();
  });

  it("keeps the jam when the listener cancels", async () => {
    render(Player, { onnavigate: vi.fn(), ontoggleQueue: vi.fn() });
    applyJamState({ ...JAM, is_host_device: true });

    await tuneChannel({ slug: "main", name: "MuMa Radio", filter: {} });
    await fireEvent.click(await screen.findByText("Annuleren"));

    expect(get(activeJam)?.jam_id).toBe("j1");
    expect(get(radioChannel)).toBeNull();
  });
});
