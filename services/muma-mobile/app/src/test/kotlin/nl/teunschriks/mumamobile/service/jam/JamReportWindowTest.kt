/*
 * JamReportWindowTest.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.service.jam

import org.amshove.kluent.shouldBeEqualTo
import org.amshove.kluent.shouldBeNull
import org.junit.Test

/** The queue window a report sends, and the occurrence ids its answer gives back. */
class JamReportWindowTest {

    @Test
    fun `the window starts at the playing song and holds at most 100`() {
        val queue = FakeJamQueue((0 until 250).map { "t$it" }, current = 20)

        val window = JamReportWindow.of(queue)

        window.items.size shouldBeEqualTo JamReportWindow.MAX_ITEMS
        window.items.first().lmsTrackId shouldBeEqualTo "t20"
        window.items.last().lmsTrackId shouldBeEqualTo "t119"
    }

    @Test
    fun `the window near the end holds what is left`() {
        val queue = FakeJamQueue(listOf("a", "b", "c"), current = 1)

        JamReportWindow.of(queue).items.map { it.lmsTrackId } shouldBeEqualTo listOf("b", "c")
    }

    @Test
    fun `an empty queue sends an empty window`() {
        JamReportWindow.of(FakeJamQueue(emptyList())).items shouldBeEqualTo emptyList()
    }

    @Test
    fun `known ids go out with their entries, unknown ones as null`() {
        val queue = FakeJamQueue(listOf("a", "b"))
        queue.slots[0].occurrence = 7

        val items = JamReportWindow.of(queue).items

        items[0].occurrence shouldBeEqualTo 7L
        items[1].occurrence.shouldBeNull()
    }

    @Test
    fun `an id twice in one window goes out once, the later entry asks for a new one`() {
        val queue = FakeJamQueue(listOf("a", "a"))
        queue.slots[0].occurrence = 7
        queue.slots[1].occurrence = 7

        val items = JamReportWindow.of(queue).items

        items[0].occurrence shouldBeEqualTo 7L
        items[1].occurrence.shouldBeNull()
    }

    @Test
    fun `the answer's ids are stored on the entries that were sent`() {
        val queue = FakeJamQueue(listOf("a", "b", "c"))
        val window = JamReportWindow.of(queue)

        JamReportWindow.storeOccurrences(queue, window, listOf(1, 2, 3))

        queue.slots.map { it.occurrence } shouldBeEqualTo listOf(1L, 2L, 3L)
    }

    @Test
    fun `an id the entry already has is not written again`() {
        val queue = FakeJamQueue(listOf("a", "b"))
        queue.slots[0].occurrence = 1
        val window = JamReportWindow.of(queue)

        JamReportWindow.storeOccurrences(queue, window, listOf(1, 2))

        queue.calls shouldBeEqualTo listOf("occurrence 1=2")
    }

    @Test
    fun `an answer that does not match the window is ignored`() {
        val queue = FakeJamQueue(listOf("a", "b"))
        val window = JamReportWindow.of(queue)

        JamReportWindow.storeOccurrences(queue, window, listOf(1))

        queue.calls shouldBeEqualTo emptyList()
    }

    @Test
    fun `an entry that moved while the report was under way keeps its own id`() {
        val queue = FakeJamQueue(listOf("a", "b", "c"))
        val window = JamReportWindow.of(queue)
        // The guest song arrives and the player moves on before the answer.
        queue.slots.add(1, FakeJamQueue.Slot("g", isGuest = true))
        queue.current = 1

        JamReportWindow.storeOccurrences(queue, window, listOf(1, 2, 3))

        queue.slots.map { it.id to it.occurrence } shouldBeEqualTo listOf(
            "a" to 1L,
            "g" to null,
            "b" to 2L,
            "c" to 3L
        )
    }

    @Test
    fun `an entry removed while the report was under way gives its id to nobody`() {
        val queue = FakeJamQueue(listOf("a", "b", "c"))
        val window = JamReportWindow.of(queue)
        queue.slots.removeAt(1)

        JamReportWindow.storeOccurrences(queue, window, listOf(1, 2, 3))

        queue.slots.map { it.id to it.occurrence } shouldBeEqualTo listOf("a" to 1L, "c" to 3L)
    }

    @Test
    fun `the same item instance twice is matched in turn`() {
        val shared = Any()
        val queue = FakeJamQueue(emptyList())
        queue.slots += FakeJamQueue.Slot("a", key = shared)
        queue.slots += FakeJamQueue.Slot("b")
        queue.slots += FakeJamQueue.Slot("a", key = shared)
        queue.current = 0
        val window = JamReportWindow.of(queue)

        JamReportWindow.storeOccurrences(queue, window, listOf(1, 2, 3))

        queue.slots.map { it.occurrence } shouldBeEqualTo listOf(1L, 2L, 3L)
    }

    @Test
    fun `the signature changes when the server gives new ids`() {
        val queue = FakeJamQueue(listOf("a", "b"))
        val window = JamReportWindow.of(queue)
        val answered = window.signature(listOf(1, 2))

        JamReportWindow.storeOccurrences(queue, window, listOf(1, 2))

        JamReportWindow.of(queue).signature() shouldBeEqualTo answered
    }
}
