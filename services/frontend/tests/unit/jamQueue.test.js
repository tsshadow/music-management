import { describe, it, expect } from "vitest";
import {
  REPORT_NEXT_SONGS,
  assignOccurrences,
  currentIndexOf,
  guestInsertIndex,
  indexOfOccurrence,
  occurrencesOfState,
  reportSignature,
  reportStatus,
  reportWindow,
  toQueueItem,
  trackFromSong,
} from "../../src/lib/jam/jamQueue.js";

describe("jam queue helpers", () => {
  it("finds the current entry by object first, so a second copy is told apart", () => {
    const a = { id: "1" };
    const copy = { id: "1" };
    expect(currentIndexOf([a, copy], copy)).toBe(1);
    expect(currentIndexOf([a, copy], { id: "1" })).toBe(0);
    expect(currentIndexOf([a], null)).toBe(-1);
  });

  it("turns an entry into a QueueItem", () => {
    expect(
      toQueueItem({
        id: 7,
        title: "T",
        artist: "A",
        album: "B",
        duration: 99,
        coverArt: "c",
        jamOccurrence: 4,
      }),
    ).toEqual({
      occurrence: 4,
      lms_track_id: "7",
      track_uid: null,
      title: "T",
      artist: "A",
      album: "B",
      duration: 99,
      cover_art: "c",
    });
    expect(toQueueItem({ id: "8", jamTrackUid: "u" })).toMatchObject({
      occurrence: null,
      track_uid: "u",
      duration: 0,
      cover_art: null,
    });
  });

  it("windows the queue from the current song, or from the top when nothing plays", () => {
    const queue = Array.from({ length: 120 }, (_, i) => i);
    expect(reportWindow(queue, 5)).toEqual({
      offset: 5,
      tracks: queue.slice(5, 5 + 1 + REPORT_NEXT_SONGS),
    });
    expect(reportWindow(queue, -1).offset).toBe(0);
  });

  it("assigns occurrences in order and ignores a malformed answer", () => {
    const tracks = [{}, {}, {}];
    assignOccurrences(tracks, [1, "x", 3]);
    expect(tracks.map((t) => t.jamOccurrence)).toEqual([1, undefined, 3]);
    assignOccurrences(tracks, null);
    expect(tracks[0].jamOccurrence).toBe(1);
  });

  it("reads the occurrences of a start answer, without pending adds", () => {
    expect(
      occurrencesOfState({
        now_playing: { occurrence: 1 },
        queue: [{ occurrence: 2 }, { occurrence: 3, pending: true }],
      }),
    ).toEqual([1, 2]);
    expect(occurrencesOfState(null)).toEqual([]);
  });

  it("builds a queue entry from an add command", () => {
    expect(
      trackFromSong({ lms_track_id: 5, occurrence: 9, added_by: "Sanne", cover_art: "c" }),
    ).toMatchObject({
      id: "5",
      coverArt: "c",
      jamOccurrence: 9,
      jamAddedBy: "Sanne",
    });
  });

  it("inserts after the guest songs that follow the current one", () => {
    const queue = [{}, { jamAddedBy: "A" }, { jamAddedBy: "B" }, {}];
    expect(guestInsertIndex(queue, 0)).toBe(3);
    expect(guestInsertIndex(queue, 3)).toBe(4);
    expect(guestInsertIndex([], -1)).toBe(0);
  });

  it("finds an entry by occurrence", () => {
    expect(indexOfOccurrence([{ jamOccurrence: 3 }], 3)).toBe(0);
    expect(indexOfOccurrence([{ jamOccurrence: 3 }], null)).toBe(-1);
  });

  it("maps the engine status", () => {
    expect(reportStatus("loading")).toBe("playing");
    expect(reportStatus("paused")).toBe("paused");
    expect(reportStatus("idle")).toBe("stopped");
  });

  it("gives a signature that ignores everything but the order, ids and status", () => {
    const a = reportSignature(0, [{ occurrence: 1, lms_track_id: "1", title: "x" }], "playing");
    const b = reportSignature(0, [{ occurrence: 1, lms_track_id: "1", title: "y" }], "playing");
    expect(a).toBe(b);
    expect(reportSignature(0, [], "paused")).not.toBe(reportSignature(0, [], "playing"));
  });
});
