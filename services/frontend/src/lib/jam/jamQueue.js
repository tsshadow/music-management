/**
 * Pure helpers between the web player's queue and the jam API's shapes
 * (docs/designs/jam/technical.md, "Host Device" and "Queue Order").
 *
 * A queue entry of the web player is a Subsonic-shaped track (`id`, `title`, `artist`, `album`,
 * `duration`, `coverArt`). While this browser hosts a jam, an entry also has:
 *
 * - `jamOccurrence`: the occurrence id the server gave it, so two copies of one song differ;
 * - `jamAddedBy`: the nickname of the guest that added it, absent for a song of the host.
 *
 * Nothing here touches a store; `jamHost.js` reads and writes them.
 */

/** The songs a report holds after the current one. */
export const REPORT_NEXT_SONGS = 99;

/**
 * Where the current track sits in the queue: the same object first, else the first entry with
 * its id. A guest song can be a second copy of a song in the queue, so the object decides.
 *
 * @param {object[]} queue
 * @param {object|null} current
 * @returns {number} -1 when nothing plays or it is not in the queue.
 */
export function currentIndexOf(queue, current) {
  if (!current) return -1;
  const same = queue.indexOf(current);
  if (same >= 0) return same;
  return queue.findIndex((track) => String(track?.id) === String(current.id));
}

/**
 * One queue entry as a `QueueItem` of the contract.
 *
 * @param {object} track
 * @returns {object}
 */
export function toQueueItem(track) {
  return {
    occurrence: Number.isInteger(track?.jamOccurrence) ? track.jamOccurrence : null,
    lms_track_id: String(track?.id ?? ""),
    track_uid: track?.trackUid ?? track?.track_uid ?? track?.jamTrackUid ?? null,
    title: track?.title ?? "",
    artist: track?.artist ?? "",
    album: track?.album ?? "",
    duration: Number.isFinite(track?.duration) ? track.duration : 0,
    cover_art: track?.coverArt ?? null,
  };
}

/**
 * The window a report or a start sends: the current song and at most 99 next songs.
 *
 * With nothing playing the window starts at the top of the queue.
 *
 * @param {object[]} queue
 * @param {number} currentIndex
 * @returns {{offset: number, tracks: object[]}}
 */
export function reportWindow(queue, currentIndex) {
  const offset = Math.max(0, currentIndex);
  return { offset, tracks: queue.slice(offset, offset + 1 + REPORT_NEXT_SONGS) };
}

/**
 * Writes the occurrence ids an answer gave onto the entries that were sent, in order.
 *
 * The entries are changed in place: the queue store keeps the same objects, so the player does
 * not see a new queue for a bookkeeping field.
 *
 * @param {object[]} tracks - The entries of the window, as sent.
 * @param {unknown} occurrences - One id per entry.
 */
export function assignOccurrences(tracks, occurrences) {
  if (!Array.isArray(occurrences)) return;
  tracks.forEach((track, i) => {
    const occurrence = occurrences[i];
    if (track && Number.isInteger(occurrence)) track.jamOccurrence = occurrence;
  });
}

/**
 * The occurrence ids of a start answer, in the order of the window: the song that plays first,
 * then the queue. Pending adds are not part of the window.
 *
 * @param {object|null} state
 * @returns {number[]}
 */
export function occurrencesOfState(state) {
  const songs = [state?.now_playing, ...(state?.queue ?? [])].filter(
    (song) => song && !song.pending,
  );
  return songs.map((song) => song.occurrence);
}

/**
 * The queue entry for the song of an `add` command.
 *
 * @param {object} song - The `song` of the command.
 * @returns {object}
 */
export function trackFromSong(song) {
  return {
    id: String(song.lms_track_id),
    title: song.title ?? "",
    artist: song.artist ?? "",
    album: song.album ?? "",
    duration: song.duration ?? 0,
    coverArt: song.cover_art ?? undefined,
    jamTrackUid: song.track_uid ?? null,
    jamOccurrence: Number.isInteger(song.occurrence) ? song.occurrence : undefined,
    jamAddedBy: song.added_by ?? null,
  };
}

/**
 * Where a guest song goes: after the current song and after the guest songs that follow it,
 * before the rest of the host queue (Spotify's order).
 *
 * @param {object[]} queue
 * @param {number} currentIndex
 * @returns {number}
 */
export function guestInsertIndex(queue, currentIndex) {
  let index = currentIndex + 1;
  while (index < queue.length && queue[index]?.jamAddedBy) index++;
  return index;
}

/**
 * The queue after a guest song is inserted.
 *
 * @param {object[]} queue
 * @param {number} currentIndex
 * @param {object} track
 * @returns {object[]}
 */
export function insertGuestSong(queue, currentIndex, track) {
  const index = guestInsertIndex(queue, currentIndex);
  return [...queue.slice(0, index), track, ...queue.slice(index)];
}

/**
 * The index of the entry with an occurrence id, or -1.
 *
 * @param {object[]} queue
 * @param {number|null|undefined} occurrence
 * @returns {number}
 */
export function indexOfOccurrence(queue, occurrence) {
  if (!Number.isInteger(occurrence)) return -1;
  return queue.findIndex((track) => track?.jamOccurrence === occurrence);
}

/**
 * The playback status a report sends, from the engine's status.
 *
 * @param {string|undefined} engineStatus
 * @returns {'playing'|'paused'|'stopped'}
 */
export function reportStatus(engineStatus) {
  if (engineStatus === "playing" || engineStatus === "loading") return "playing";
  if (engineStatus === "paused") return "paused";
  return "stopped";
}

/**
 * What a report says that guests see: the window and the status. Two reports with the same
 * signature differ only in the position, so the host device can wait for the heartbeat.
 *
 * @param {number} offset
 * @param {object[]} items - `QueueItem`s.
 * @param {string} status
 * @returns {string}
 */
export function reportSignature(offset, items, status) {
  return JSON.stringify([
    offset,
    status,
    items.map((item) => [item.occurrence, item.lms_track_id]),
  ]);
}
