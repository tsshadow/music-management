/**
 * The host-device loop of a jam in the web player (docs/designs/jam/technical.md, "Host Device").
 *
 * While this browser plays a jam, the loop asks music-manager for new commands every second,
 * applies each one to the queue and the player, and reports the result: on every change, and
 * every 10 seconds as a heartbeat. The report holds the current song and at most 99 next songs;
 * its answer gives each of them an occurrence id, kept on the queue entry (`jamQueue.js`).
 *
 * In the Android app this loop does not run: the native `PlaybackService` is the host there.
 *
 * Everything the loop touches is injected, so a test drives it with plain objects and a fake API.
 */
import {
  assignOccurrences,
  currentIndexOf,
  indexOfOccurrence,
  insertGuestSong,
  reportSignature,
  reportStatus,
  reportWindow,
  toQueueItem,
  trackFromSong,
} from "./jamQueue.js";

/** How often the loop asks for commands, in ms. */
export const COMMAND_POLL_MS = 1000;
/** The longest time between two reports, in ms. */
export const HEARTBEAT_MS = 10000;

/**
 * @typedef {object} JamHostDeps
 * @property {object} api - `hostCommands(jamId, deviceId, after)` and `hostReport(jamId, report)`,
 *   as in `jamApi.js`.
 * @property {string} jamId
 * @property {string} deviceId
 * @property {{get: function(): object[], set: function(object[]): void}} queue - The queue store.
 * @property {{get: function(): (object|null)}} current - The track that plays.
 * @property {{status: function(): string, positionMs: function(): number, next: function(): void,
 *   previous: function(): void, play: function(): void, pause: function(): void}} player
 * @property {function(): number} [now]
 * @property {function(string): void} [onEnd] - Called once when the server says the jam ended
 *   (`ended`) or another device hosts it (`not_host_device`). The loop has stopped by then.
 */

/**
 * Builds the loop for one jam.
 *
 * @param {JamHostDeps} deps
 * @returns {{tick: function(): Promise<void>, start: function(number=): void, stop: function(): void,
 *   lastSeq: function(): number, running: function(): boolean}}
 */
export function createJamHost(deps) {
  const { api, jamId, deviceId, queue, current, player } = deps;
  const now = deps.now ?? Date.now;
  const onEnd = deps.onEnd ?? (() => {});

  let afterSeq = 0;
  /** Results the server has not received yet: a failed report sends them again. */
  let pendingApplied = [];
  let lastSignature = null;
  let lastReportAt = -Infinity;
  let busy = false;
  let timer = null;
  let stopped = false;

  /**
   * Applies one command to this browser and says how it went.
   *
   * @param {object} command
   * @returns {'ok'|'stale'|'failed'}
   */
  function apply(command) {
    const entries = queue.get() ?? [];
    const currentIndex = currentIndexOf(entries, current.get());
    switch (command?.kind) {
      case "add": {
        const song = command.song;
        if (!song || song.lms_track_id === undefined || song.lms_track_id === null) return "failed";
        // A command that arrives twice (a report that got lost) adds the song once.
        if (indexOfOccurrence(entries, song.occurrence) >= 0) return "ok";
        queue.set(insertGuestSong(entries, currentIndex, trackFromSong(song)));
        return "ok";
      }
      case "remove": {
        const index = indexOfOccurrence(entries, command.target_occurrence);
        if (index < 0 || index === currentIndex) return "stale";
        queue.set(entries.filter((_, i) => i !== index));
        return "ok";
      }
      case "next":
      case "previous": {
        // Only while the song the guest saw still plays: a late or repeated tap skips one song.
        const target = command.target_occurrence;
        const playing = entries[currentIndex];
        if (Number.isInteger(target) && playing?.jamOccurrence !== target) return "stale";
        if (command.kind === "next") player.next();
        else player.previous();
        return "ok";
      }
      case "play":
        player.play();
        return "ok";
      case "pause":
        player.pause();
        return "ok";
      default:
        return "failed";
    }
  }

  /**
   * Handles an answer that ends the loop.
   *
   * @param {unknown} error
   * @returns {boolean} True when the loop stopped.
   */
  function endedBy(error) {
    const status = /** @type {any} */ (error)?.status;
    const detail = /** @type {any} */ (error)?.detail;
    if (status === 410 || detail === "ended") {
      stop();
      onEnd("ended");
      return true;
    }
    if (status === 409 && detail === "not_host_device") {
      stop();
      onEnd("not_host_device");
      return true;
    }
    if (status === 403 || status === 404) {
      stop();
      onEnd("ended");
      return true;
    }
    return false;
  }

  /**
   * Sends a report when something changed, results wait, or the heartbeat is due.
   */
  async function reportIfNeeded() {
    const entries = queue.get() ?? [];
    const { offset, tracks } = reportWindow(entries, currentIndexOf(entries, current.get()));
    const items = tracks.map(toQueueItem);
    const status = reportStatus(player.status());
    const signature = reportSignature(offset, items, status);
    const due = now() - lastReportAt >= HEARTBEAT_MS;
    if (pendingApplied.length === 0 && signature === lastSignature && !due) return;

    const applied = pendingApplied;
    const answer = await api.hostReport(jamId, {
      device_id: deviceId,
      applied,
      queue_offset: offset,
      queue: items,
      status,
      position_ms: Math.max(0, Math.round(player.positionMs() || 0)),
    });
    pendingApplied = pendingApplied.slice(applied.length);
    assignOccurrences(tracks, answer?.occurrences);
    // The ids are part of what guests see: the next signature holds them.
    lastSignature = reportSignature(offset, tracks.map(toQueueItem), status);
    lastReportAt = now();
  }

  /**
   * One round: fetch the new commands, apply them, report. Rounds never overlap.
   */
  async function tick() {
    if (busy || stopped) return;
    busy = true;
    try {
      let answer;
      try {
        answer = await api.hostCommands(jamId, deviceId, afterSeq);
      } catch (error) {
        if (endedBy(error)) return;
        console.warn("Could not fetch the jam commands", error);
        answer = null;
      }
      if (answer?.status === "ended") {
        stop();
        onEnd("ended");
        return;
      }
      const commands = [...(answer?.commands ?? [])].sort((a, b) => a.seq - b.seq);
      for (const command of commands) {
        if (!(command.seq > afterSeq)) continue;
        let result;
        try {
          result = apply(command);
        } catch (error) {
          console.warn("Could not apply a jam command", command, error);
          result = "failed";
        }
        pendingApplied.push({ seq: command.seq, result });
        afterSeq = command.seq;
      }
      if (stopped) return;
      try {
        await reportIfNeeded();
      } catch (error) {
        if (endedBy(error)) return;
        console.warn("Could not report to the jam", error);
      }
    } finally {
      busy = false;
    }
  }

  /**
   * Starts polling.
   *
   * @param {number} [intervalMs]
   */
  function start(intervalMs = COMMAND_POLL_MS) {
    if (timer || stopped) return;
    timer = setInterval(() => {
      tick();
    }, intervalMs);
    tick();
  }

  /** Stops polling for good. */
  function stop() {
    stopped = true;
    if (timer) clearInterval(timer);
    timer = null;
  }

  return {
    tick,
    start,
    stop,
    lastSeq: () => afterSeq,
    running: () => !stopped,
  };
}
