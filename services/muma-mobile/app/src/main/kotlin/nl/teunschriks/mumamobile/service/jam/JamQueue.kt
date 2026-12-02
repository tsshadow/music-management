/*
 * JamQueue.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.service.jam

import java.util.IdentityHashMap
import nl.teunschriks.mumamobile.api.muma.JamApplied
import nl.teunschriks.mumamobile.api.muma.JamCommand
import nl.teunschriks.mumamobile.api.muma.JamCommandSong
import nl.teunschriks.mumamobile.api.muma.JamQueueItem

/**
 * One entry of the host queue as the jam sees it.
 *
 * [key] tells two entries apart that play the same song: on the player it is the `MediaItem`
 * instance, compared with `===`.
 */
data class JamEntry(
    val key: Any,
    val occurrence: Long?,
    val isGuest: Boolean,
    val item: JamQueueItem
)

/**
 * The host device's queue, as the jam reads and changes it. [PlayerJamQueue] is the real one on
 * the Media3 player; the tests use a list. Every call is made on the player's application thread.
 */
interface JamQueue {
    /** The number of entries. */
    val size: Int

    /** The index of the playing entry, or -1 for an empty queue. */
    val currentIndex: Int

    /** True while the player plays. */
    val isPlaying: Boolean

    /** True when nothing is loaded or the queue ran out. */
    val isStopped: Boolean

    /** The position in the playing entry, in milliseconds. */
    val positionMs: Long

    /** The entry at [index]. */
    fun entryAt(index: Int): JamEntry

    /** Inserts a guest's song at [index], marked as a guest entry with its occurrence. */
    fun insertGuestSong(index: Int, song: JamCommandSong)

    /** Removes the entry at [index]. */
    fun removeAt(index: Int)

    /** Plays the next entry. */
    fun skipToNext()

    /** Plays the entry before the current one. */
    fun skipToPrevious()

    /** Starts or resumes playback. */
    fun play()

    /** Pauses playback. */
    fun pause()

    /** Stores [occurrence] on the entry at [index]. */
    fun setOccurrence(index: Int, occurrence: Long)
}

/** The result words of the contract. */
object JamResult {
    const val OK = "ok"
    const val STALE = "stale"
    const val FAILED = "failed"
}

/**
 * Applies the commands guests and the owner send to the host queue
 * (docs/designs/jam/technical.md, "Queue Order" and the guest commands).
 */
object JamCommandRules {

    /**
     * Where a guest's song goes: after the playing entry and after the guest songs that directly
     * follow it, before the rest of the host queue (Spotify's order). An empty queue takes it at 0.
     */
    fun guestInsertIndex(queue: JamQueue): Int {
        val current = queue.currentIndex
        if (current < 0) return 0
        var index = current + 1
        while (index < queue.size && queue.entryAt(index).isGuest) index++
        return index
    }

    /** The index of the entry with [occurrence], or -1. */
    fun indexOf(queue: JamQueue, occurrence: Long): Int {
        for (index in 0 until queue.size) {
            if (queue.entryAt(index).occurrence == occurrence) return index
        }
        return -1
    }

    /** Whether [occurrence] is the playing entry. */
    private fun isCurrent(queue: JamQueue, occurrence: Long?): Boolean {
        val current = queue.currentIndex
        return occurrence != null && current >= 0 && queue.entryAt(current).occurrence == occurrence
    }

    /** Applies [command] and answers its result: [JamResult.OK], [JamResult.STALE] or [JamResult.FAILED]. */
    fun apply(queue: JamQueue, command: JamCommand): JamApplied = JamApplied(command.seq, resultOf(queue, command))

    private fun resultOf(queue: JamQueue, command: JamCommand): String = when (command.kind) {
        "play" -> if (queue.size == 0) {
            JamResult.FAILED
        } else {
            queue.play()
            JamResult.OK
        }
        "pause" -> {
            queue.pause()
            JamResult.OK
        }
        // A late or repeated tap names the song the guest saw; once that one no longer plays, the
        // tap is stale and skips nothing.
        "next" -> if (isCurrent(queue, command.targetOccurrence)) {
            queue.skipToNext()
            JamResult.OK
        } else {
            JamResult.STALE
        }
        "previous" -> if (isCurrent(queue, command.targetOccurrence)) {
            queue.skipToPrevious()
            JamResult.OK
        } else {
            JamResult.STALE
        }
        "add" -> add(queue, command.song)
        "remove" -> remove(queue, command.targetOccurrence)
        else -> JamResult.FAILED
    }

    private fun add(queue: JamQueue, song: JamCommandSong?): String {
        if (song == null || song.lmsTrackId.isBlank()) return JamResult.FAILED
        // A command seen twice (a report that did not arrive) adds the song once.
        if (song.occurrence != 0L && indexOf(queue, song.occurrence) >= 0) return JamResult.OK
        queue.insertGuestSong(guestInsertIndex(queue), song)
        return JamResult.OK
    }

    private fun remove(queue: JamQueue, occurrence: Long?): String {
        if (occurrence == null) return JamResult.FAILED
        val index = indexOf(queue, occurrence)
        // Gone already, or playing by now: a guest removes only a song that has not played.
        if (index < 0 || index == queue.currentIndex) return JamResult.STALE
        queue.removeAt(index)
        return JamResult.OK
    }
}

/** The part of the queue a report carries, and the entries it was built from. */
data class JamReportWindow(val entries: List<JamEntry>) {
    /** The `queue` of the report. */
    val items: List<JamQueueItem> get() = entries.map { it.item.copy(occurrence = it.occurrence) }

    /** What the server knows once it answered with [occurrences]; equal windows need no report. */
    fun signature(occurrences: List<Long>? = null): List<Pair<String, Long?>> = entries.mapIndexed { i, entry ->
        entry.item.lmsTrackId to (occurrences?.getOrNull(i) ?: entry.occurrence)
    }

    companion object {
        /** The current song and at most 99 next ones, in queue order. */
        const val MAX_ITEMS = 100

        /** How far before the playing entry an answer looks for the entries it reported. */
        private const val LOOK_BACK = 2

        /** The window of [queue] from its playing entry; empty for an empty queue. */
        fun of(queue: JamQueue): JamReportWindow {
            val current = queue.currentIndex
            if (current < 0 || queue.size == 0) return JamReportWindow(emptyList())
            val end = minOf(queue.size, current + MAX_ITEMS)
            val seen = HashSet<Long>()
            // An id twice in one window would make two entries one; the later one asks for a new id.
            return JamReportWindow(
                (current until end).map { index ->
                    val entry = queue.entryAt(index)
                    val occurrence = entry.occurrence
                    if (occurrence != null && !seen.add(occurrence)) entry.copy(occurrence = null) else entry
                }
            )
        }

        /**
         * Stores the ids the server gave each reported entry. An entry is found again by its key,
         * so a song that moved, or one removed while the report was under way, is never given
         * another entry's id. An id it already has is not written again.
         */
        fun storeOccurrences(queue: JamQueue, window: JamReportWindow, occurrences: List<Long>) {
            if (occurrences.size != window.entries.size) return
            // Every index per key, in queue order, from just before the playing entry: the report
            // started there, and the player may have moved on by one or two songs since. The same
            // instance twice (a cached item) is matched in turn, first sent entry to first index.
            val indexesOfKey = IdentityHashMap<Any, ArrayDeque<Int>>()
            val from = (queue.currentIndex - LOOK_BACK).coerceAtLeast(0)
            for (index in from until queue.size) {
                indexesOfKey.getOrPut(queue.entryAt(index).key) { ArrayDeque() }.addLast(index)
            }
            window.entries.forEachIndexed { i, sent ->
                val index = indexesOfKey[sent.key]?.removeFirstOrNull() ?: return@forEachIndexed
                val occurrence = occurrences[i]
                if (queue.entryAt(index).occurrence != occurrence) queue.setOccurrence(index, occurrence)
            }
        }
    }
}
