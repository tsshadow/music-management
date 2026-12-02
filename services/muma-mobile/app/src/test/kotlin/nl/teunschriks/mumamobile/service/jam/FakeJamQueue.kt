/*
 * FakeJamQueue.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.service.jam

import nl.teunschriks.mumamobile.api.muma.JamCommandSong
import nl.teunschriks.mumamobile.api.muma.JamQueueItem

/** A [JamQueue] over a list, for the tests. Each entry's key is its own object, like a MediaItem. */
class FakeJamQueue(ids: List<String>, current: Int = 0) : JamQueue {

    /** One entry: its own key object, the song id, the occurrence and the guest mark. */
    class Slot(val id: String, var occurrence: Long? = null, val isGuest: Boolean = false, val key: Any = Any())

    val slots: MutableList<Slot> = ids.map { Slot(it) }.toMutableList()
    var current: Int = if (ids.isEmpty()) -1 else current
    var playing = false
    val calls = mutableListOf<String>()

    override val size: Int get() = slots.size
    override val currentIndex: Int get() = current
    override val isPlaying: Boolean get() = playing
    override val isStopped: Boolean get() = slots.isEmpty()
    override val positionMs: Long get() = 1234

    override fun entryAt(index: Int): JamEntry {
        val slot = slots[index]
        return JamEntry(slot.key, slot.occurrence, slot.isGuest, JamQueueItem(lmsTrackId = slot.id, title = slot.id))
    }

    override fun insertGuestSong(index: Int, song: JamCommandSong) {
        slots.add(index, Slot(song.lmsTrackId, song.occurrence.takeIf { it != 0L }, isGuest = true))
        if (current < 0) {
            current = 0
        } else if (index <= current) {
            current++
        }
        calls += "insert $index"
    }

    override fun removeAt(index: Int) {
        slots.removeAt(index)
        if (index < current) current--
        calls += "remove $index"
    }

    override fun skipToNext() {
        if (current < slots.size - 1) current++
        calls += "next"
    }

    override fun skipToPrevious() {
        if (current > 0) current--
        calls += "previous"
    }

    override fun play() {
        playing = true
        calls += "play"
    }

    override fun pause() {
        playing = false
        calls += "pause"
    }

    override fun setOccurrence(index: Int, occurrence: Long) {
        slots[index].occurrence = occurrence
        calls += "occurrence $index=$occurrence"
    }

    /** The song ids in queue order. */
    fun ids(): List<String> = slots.map { it.id }
}
