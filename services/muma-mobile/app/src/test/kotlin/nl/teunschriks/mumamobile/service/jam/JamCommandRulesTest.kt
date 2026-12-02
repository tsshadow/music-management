/*
 * JamCommandRulesTest.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.service.jam

import nl.teunschriks.mumamobile.api.muma.JamCommand
import nl.teunschriks.mumamobile.api.muma.JamCommandSong
import org.amshove.kluent.shouldBeEqualTo
import org.amshove.kluent.shouldBeTrue
import org.junit.Test

/** How a guest's or the owner's command changes the host queue (docs/designs/jam/technical.md). */
class JamCommandRulesTest {

    private fun add(seq: Long, id: String, occurrence: Long) = JamCommand(seq = seq, kind = "add", song = JamCommandSong(occurrence = occurrence, lmsTrackId = id))

    private fun queueWithIds(vararg ids: String, current: Int = 0) = FakeJamQueue(ids.toList(), current).apply {
        slots.forEachIndexed { i, slot -> slot.occurrence = (i + 1).toLong() }
    }

    @Test
    fun `a guest song goes right after the playing song`() {
        val queue = queueWithIds("a", "b", "c", current = 0)

        JamCommandRules.apply(queue, add(1, "g1", 10)).result shouldBeEqualTo JamResult.OK

        queue.ids() shouldBeEqualTo listOf("a", "g1", "b", "c")
        queue.slots[1].isGuest.shouldBeTrue()
        queue.slots[1].occurrence shouldBeEqualTo 10L
    }

    @Test
    fun `a second guest song goes after the guest songs already waiting, before the host queue`() {
        val queue = queueWithIds("a", "b", "c", current = 0)

        JamCommandRules.apply(queue, add(1, "g1", 10))
        JamCommandRules.apply(queue, add(2, "g2", 11))

        queue.ids() shouldBeEqualTo listOf("a", "g1", "g2", "b", "c")
    }

    @Test
    fun `an add to an empty queue goes first`() {
        val queue = FakeJamQueue(emptyList())

        JamCommandRules.guestInsertIndex(queue) shouldBeEqualTo 0
        JamCommandRules.apply(queue, add(1, "g1", 10)).result shouldBeEqualTo JamResult.OK
        queue.ids() shouldBeEqualTo listOf("g1")
    }

    @Test
    fun `an add seen twice adds the song once`() {
        val queue = queueWithIds("a", "b")

        JamCommandRules.apply(queue, add(1, "g1", 10))
        JamCommandRules.apply(queue, add(1, "g1", 10)).result shouldBeEqualTo JamResult.OK

        queue.ids() shouldBeEqualTo listOf("a", "g1", "b")
    }

    @Test
    fun `an add without a track id fails`() {
        val queue = queueWithIds("a")

        JamCommandRules.apply(queue, JamCommand(seq = 1, kind = "add", song = JamCommandSong(occurrence = 5))).result shouldBeEqualTo JamResult.FAILED
        queue.ids() shouldBeEqualTo listOf("a")
    }

    @Test
    fun `next for the playing song skips`() {
        val queue = queueWithIds("a", "b", current = 0)

        JamCommandRules.apply(queue, JamCommand(seq = 1, kind = "next", targetOccurrence = 1)).result shouldBeEqualTo JamResult.OK

        queue.current shouldBeEqualTo 1
    }

    @Test
    fun `next for a song that no longer plays is stale and skips nothing`() {
        val queue = queueWithIds("a", "b", "c", current = 1)

        JamCommandRules.apply(queue, JamCommand(seq = 1, kind = "next", targetOccurrence = 1)).result shouldBeEqualTo JamResult.STALE
        JamCommandRules.apply(queue, JamCommand(seq = 2, kind = "previous", targetOccurrence = 1)).result shouldBeEqualTo JamResult.STALE
        JamCommandRules.apply(queue, JamCommand(seq = 3, kind = "next")).result shouldBeEqualTo JamResult.STALE

        queue.current shouldBeEqualTo 1
        queue.calls shouldBeEqualTo emptyList()
    }

    @Test
    fun `previous for the playing song goes back`() {
        val queue = queueWithIds("a", "b", current = 1)

        JamCommandRules.apply(queue, JamCommand(seq = 1, kind = "previous", targetOccurrence = 2)).result shouldBeEqualTo JamResult.OK

        queue.current shouldBeEqualTo 0
    }

    @Test
    fun `remove takes the entry with that occurrence, not another copy of the song`() {
        val queue = queueWithIds("a", "b", "b", current = 0)

        JamCommandRules.apply(queue, JamCommand(seq = 1, kind = "remove", targetOccurrence = 3)).result shouldBeEqualTo JamResult.OK

        queue.ids() shouldBeEqualTo listOf("a", "b")
        queue.slots[1].occurrence shouldBeEqualTo 2L
    }

    @Test
    fun `remove of a song that is gone or playing is stale`() {
        val queue = queueWithIds("a", "b", current = 0)

        JamCommandRules.apply(queue, JamCommand(seq = 1, kind = "remove", targetOccurrence = 99)).result shouldBeEqualTo JamResult.STALE
        JamCommandRules.apply(queue, JamCommand(seq = 2, kind = "remove", targetOccurrence = 1)).result shouldBeEqualTo JamResult.STALE
        JamCommandRules.apply(queue, JamCommand(seq = 3, kind = "remove")).result shouldBeEqualTo JamResult.FAILED

        queue.ids() shouldBeEqualTo listOf("a", "b")
    }

    @Test
    fun `play and pause reach the player`() {
        val queue = queueWithIds("a")

        JamCommandRules.apply(queue, JamCommand(seq = 1, kind = "play")).result shouldBeEqualTo JamResult.OK
        queue.playing shouldBeEqualTo true
        JamCommandRules.apply(queue, JamCommand(seq = 2, kind = "pause")).result shouldBeEqualTo JamResult.OK
        queue.playing shouldBeEqualTo false
    }

    @Test
    fun `play on an empty queue and an unknown kind fail`() {
        val queue = FakeJamQueue(emptyList())

        JamCommandRules.apply(queue, JamCommand(seq = 1, kind = "play")).result shouldBeEqualTo JamResult.FAILED
        JamCommandRules.apply(queue, JamCommand(seq = 2, kind = "shuffle")).result shouldBeEqualTo JamResult.FAILED
    }

    @Test
    fun `the applied entry names the command's seq`() {
        val queue = queueWithIds("a")

        JamCommandRules.apply(queue, JamCommand(seq = 42, kind = "pause")).seq shouldBeEqualTo 42L
    }
}
