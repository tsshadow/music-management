import { describe, it, expect, vi, beforeEach } from "vitest";
import { COMMAND_POLL_MS, HEARTBEAT_MS, createJamHost } from "../../src/lib/jam/jamHost.js";
import { JamApiError } from "../../src/lib/jam/jamApi.js";

/**
 * The browser's host-device loop (docs/designs/jam/technical.md, "Host Device"): it applies the
 * commands to the queue and the player, and reports what it did.
 */

/** A queue entry of the web player that the server already knows. */
function entry(id, occurrence, addedBy) {
  return {
    id: String(id),
    title: `t${id}`,
    artist: "a",
    album: "b",
    duration: 100,
    jamOccurrence: occurrence,
    jamAddedBy: addedBy,
  };
}

/** The song of an `add` command. */
function song(lmsId, occurrence, addedBy = "Sanne") {
  return {
    occurrence,
    lms_track_id: String(lmsId),
    track_uid: `uid-${lmsId}`,
    title: `s${lmsId}`,
    artist: "x",
    album: "y",
    duration: 190,
    cover_art: "c",
    added_by: addedBy,
  };
}

/** A host loop over plain objects and a fake API. */
function setup({
  queue = [entry(1, 10), entry(2, 11), entry(3, 12)],
  currentIndex = 0,
  commands = [],
  status = "playing",
} = {}) {
  let entries = queue;
  let current = entries[currentIndex] ?? null;
  let clock = 0;
  const reports = [];
  const player = {
    status: vi.fn(() => status),
    positionMs: vi.fn(() => 61000.4),
    next: vi.fn(),
    previous: vi.fn(),
    play: vi.fn(),
    pause: vi.fn(),
  };
  const api = {
    commandsQueue: [commands],
    hostCommands: vi.fn(async () => ({
      commands: api.commandsQueue.shift() ?? [],
      status: "active",
    })),
    hostReport: vi.fn(async (_jamId, report) => {
      reports.push(report);
      return {
        revision: reports.length,
        occurrences: report.queue.map((item, i) => item.occurrence ?? 900 + i),
      };
    }),
  };
  const onEnd = vi.fn();
  const host = createJamHost({
    api,
    jamId: "j1",
    deviceId: "web-1",
    queue: { get: () => entries, set: (next) => (entries = next) },
    current: { get: () => current },
    player,
    now: () => clock,
    onEnd,
  });
  return {
    host,
    api,
    player,
    reports,
    onEnd,
    entries: () => entries,
    setCurrent: (track) => (current = track),
    advance: (ms) => (clock += ms),
  };
}

describe("jam host loop", () => {
  it("polls every second and reports at least every ten seconds", () => {
    expect(COMMAND_POLL_MS).toBe(1000);
    expect(HEARTBEAT_MS).toBe(10000);
  });

  it("adds a guest song after the current song and after the guest songs before it", async () => {
    const t = setup({
      queue: [entry(1, 10), entry(2, 11, "Piet"), entry(3, 12)],
      commands: [{ seq: 1, kind: "add", song: song(50, 20) }],
    });
    await t.host.tick();
    expect(t.entries().map((e) => e.id)).toEqual(["1", "2", "50", "3"]);
    const added = t.entries()[2];
    expect(added.jamOccurrence).toBe(20);
    expect(added.jamAddedBy).toBe("Sanne");
    expect(added.jamTrackUid).toBe("uid-50");
    expect(t.reports[0].applied).toEqual([{ seq: 1, result: "ok" }]);
  });

  it("adds a song once when the same command arrives twice", async () => {
    const t = setup({ commands: [{ seq: 1, kind: "add", song: song(50, 20) }] });
    await t.host.tick();
    t.api.commandsQueue.push([{ seq: 2, kind: "add", song: song(50, 20) }]);
    await t.host.tick();
    expect(t.entries().filter((e) => e.id === "50")).toHaveLength(1);
    expect(t.reports[1].applied).toEqual([{ seq: 2, result: "ok" }]);
  });

  it("fails an add without a track id", async () => {
    const t = setup({ commands: [{ seq: 1, kind: "add", song: { occurrence: 3 } }] });
    await t.host.tick();
    expect(t.reports[0].applied).toEqual([{ seq: 1, result: "failed" }]);
  });

  it("removes a queued song, and calls a remove of the current or an unknown song stale", async () => {
    const t = setup({
      commands: [
        { seq: 1, kind: "remove", target_occurrence: 11 },
        { seq: 2, kind: "remove", target_occurrence: 10 },
        { seq: 3, kind: "remove", target_occurrence: 999 },
      ],
    });
    await t.host.tick();
    expect(t.entries().map((e) => e.id)).toEqual(["1", "3"]);
    expect(t.reports[0].applied).toEqual([
      { seq: 1, result: "ok" },
      { seq: 2, result: "stale" },
      { seq: 3, result: "stale" },
    ]);
  });

  it("skips only while the song the guest saw still plays", async () => {
    const t = setup({
      commands: [
        { seq: 1, kind: "next", target_occurrence: 10 },
        { seq: 2, kind: "next", target_occurrence: 10 },
      ],
    });
    // The first next moves the player on; the second tap was for the same song and is stale.
    t.player.next.mockImplementation(() => t.setCurrent(t.entries()[1]));
    await t.host.tick();
    expect(t.player.next).toHaveBeenCalledTimes(1);
    expect(t.reports[0].applied).toEqual([
      { seq: 1, result: "ok" },
      { seq: 2, result: "stale" },
    ]);
  });

  it("goes back for a previous on the current song, and without a target always", async () => {
    const t = setup({
      currentIndex: 1,
      commands: [
        { seq: 1, kind: "previous", target_occurrence: 11 },
        { seq: 2, kind: "previous", target_occurrence: null },
        { seq: 3, kind: "previous", target_occurrence: 12 },
      ],
    });
    await t.host.tick();
    expect(t.player.previous).toHaveBeenCalledTimes(2);
    expect(t.reports[0].applied.map((a) => a.result)).toEqual(["ok", "ok", "stale"]);
  });

  it("plays and pauses, and fails a kind it does not know", async () => {
    const t = setup({
      commands: [
        { seq: 2, kind: "pause" },
        { seq: 1, kind: "play" },
        { seq: 3, kind: "shuffle" },
      ],
    });
    await t.host.tick();
    expect(t.player.play).toHaveBeenCalledTimes(1);
    expect(t.player.pause).toHaveBeenCalledTimes(1);
    expect(t.reports[0].applied).toEqual([
      { seq: 1, result: "ok" },
      { seq: 2, result: "ok" },
      { seq: 3, result: "failed" },
    ]);
    expect(t.host.lastSeq()).toBe(3);
    expect(t.api.hostCommands).toHaveBeenLastCalledWith("j1", "web-1", 0);
  });

  it("asks for commands after the last one it applied", async () => {
    const t = setup({ commands: [{ seq: 4, kind: "play" }] });
    await t.host.tick();
    await t.host.tick();
    expect(t.api.hostCommands).toHaveBeenLastCalledWith("j1", "web-1", 4);
  });

  it("reports the current song and at most 99 next songs, with the offset", async () => {
    const queue = Array.from({ length: 150 }, (_, i) => entry(i + 1, undefined));
    const t = setup({ queue, currentIndex: 20 });
    await t.host.tick();
    const report = t.reports[0];
    expect(report.queue_offset).toBe(20);
    expect(report.queue).toHaveLength(100);
    expect(report.queue[0].lms_track_id).toBe("21");
    expect(report.status).toBe("playing");
    expect(report.position_ms).toBe(61000);
    expect(report.device_id).toBe("web-1");
    // The answer's ids are kept on the entries.
    expect(t.entries()[20].jamOccurrence).toBe(900);
    expect(t.entries()[119].jamOccurrence).toBe(999);
    expect(t.entries()[120].jamOccurrence).toBeUndefined();
  });

  it("does not report an unchanged queue until the heartbeat", async () => {
    const t = setup();
    await t.host.tick();
    await t.host.tick();
    expect(t.reports).toHaveLength(1);
    t.advance(HEARTBEAT_MS);
    await t.host.tick();
    expect(t.reports).toHaveLength(2);
  });

  it("reports at once when the player moved on", async () => {
    const t = setup();
    await t.host.tick();
    t.setCurrent(t.entries()[1]);
    await t.host.tick();
    expect(t.reports).toHaveLength(2);
    expect(t.reports[1].queue_offset).toBe(1);
  });

  it("sends the results again when a report failed", async () => {
    const t = setup({ commands: [{ seq: 1, kind: "play" }] });
    t.api.hostReport.mockRejectedValueOnce(new Error("offline"));
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    await t.host.tick();
    await t.host.tick();
    warn.mockRestore();
    expect(t.api.hostReport).toHaveBeenCalledTimes(2);
    expect(t.reports[0].applied).toEqual([{ seq: 1, result: "ok" }]);
  });

  it("stops when the jam ended", async () => {
    const t = setup();
    t.api.hostCommands.mockRejectedValueOnce(new JamApiError(410, "ended", null));
    await t.host.tick();
    expect(t.onEnd).toHaveBeenCalledWith("ended");
    expect(t.host.running()).toBe(false);
    await t.host.tick();
    expect(t.api.hostCommands).toHaveBeenCalledTimes(1);
  });

  it("stops when another device hosts the jam", async () => {
    const t = setup();
    t.api.hostReport.mockRejectedValueOnce(new JamApiError(409, "not_host_device", null));
    await t.host.tick();
    expect(t.onEnd).toHaveBeenCalledWith("not_host_device");
    expect(t.host.running()).toBe(false);
  });

  it("stops on an answer with status ended", async () => {
    const t = setup();
    t.api.hostCommands.mockResolvedValueOnce({ commands: [], status: "ended" });
    await t.host.tick();
    expect(t.onEnd).toHaveBeenCalledWith("ended");
    expect(t.api.hostReport).not.toHaveBeenCalled();
  });

  it("keeps going after a network error", async () => {
    const t = setup();
    t.api.hostCommands.mockRejectedValueOnce(new Error("offline"));
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    await t.host.tick();
    warn.mockRestore();
    expect(t.host.running()).toBe(true);
    expect(t.reports).toHaveLength(1);
  });

  describe("timer", () => {
    beforeEach(() => vi.useFakeTimers());

    it("ticks on start and every interval until stopped", async () => {
      const t = setup();
      t.host.start();
      await vi.advanceTimersByTimeAsync(COMMAND_POLL_MS * 2);
      expect(t.api.hostCommands).toHaveBeenCalledTimes(3);
      t.host.stop();
      await vi.advanceTimersByTimeAsync(COMMAND_POLL_MS * 3);
      expect(t.api.hostCommands).toHaveBeenCalledTimes(3);
      vi.useRealTimers();
    });
  });
});
