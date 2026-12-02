/*
 * JamControllerTest.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.service.jam

import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.advanceTimeBy
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import nl.teunschriks.mumamobile.api.muma.JamApplied
import nl.teunschriks.mumamobile.api.muma.JamCommand
import nl.teunschriks.mumamobile.api.muma.JamCommandSong
import nl.teunschriks.mumamobile.api.muma.JamCommandsResponse
import nl.teunschriks.mumamobile.api.muma.JamInvite
import nl.teunschriks.mumamobile.api.muma.JamReport
import nl.teunschriks.mumamobile.api.muma.JamReportResponse
import nl.teunschriks.mumamobile.api.muma.JamStartRequest
import nl.teunschriks.mumamobile.api.muma.JamState
import org.amshove.kluent.shouldBeEqualTo
import org.amshove.kluent.shouldBeFalse
import org.amshove.kluent.shouldBeTrue
import org.junit.Before
import org.junit.Test

/** The host side of a jam against an api that answers by hand, on virtual time. */
@OptIn(ExperimentalCoroutinesApi::class)
class JamControllerTest {

    private class MemoryStore : JamStore {
        override val deviceId = "device-1"
        override var jamId = ""
        override var lastSeq = 0L
        override var qrUrl = ""
    }

    private class FakeApi : JamApi {
        val starts = mutableListOf<JamStartRequest>()
        val reports = mutableListOf<JamReport>()
        var startAnswer: JamAnswer<JamState> = JamAnswer.Ok(JamState(jamId = "j1", pin = "482913", qrUrl = "/jam#t=tok"))
        var activeAnswer: JamAnswer<JamState> = JamAnswer.Empty
        val commandAnswers = ArrayDeque<JamAnswer<JamCommandsResponse>>()
        var commandFallback: JamAnswer<JamCommandsResponse> = JamAnswer.Ok(JamCommandsResponse())
        var endAnswer: JamAnswer<Unit> = JamAnswer.Ok(Unit)
        private var nextOccurrence = 100L

        override fun start(request: JamStartRequest): JamAnswer<JamState> {
            starts += request
            return startAnswer
        }

        override fun active(deviceId: String) = activeAnswer
        override fun state(jamId: String, since: Long?): JamAnswer<JamState> = JamAnswer.Empty
        override fun patch(jamId: String, guestPlayback: Boolean): JamAnswer<JamState> = JamAnswer.Ok(JamState(jamId = jamId, pin = "482913", guestPlayback = guestPlayback))

        override fun invite(jamId: String): JamAnswer<JamInvite> = JamAnswer.Ok(JamInvite(pin = "111222", qrUrl = "/jam#t=new"))
        override fun end(jamId: String) = endAnswer
        override fun commands(jamId: String, deviceId: String, after: Long) = commandAnswers.removeFirstOrNull() ?: commandFallback

        override fun report(jamId: String, report: JamReport): JamAnswer<JamReportResponse> {
            reports += report
            return JamAnswer.Ok(JamReportResponse(revision = 1, occurrences = report.queue.map { it.occurrence ?: nextOccurrence++ }))
        }
    }

    private val api = FakeApi()
    private val store = MemoryStore()
    private val queue = FakeJamQueue(listOf("a", "b"))

    @Before
    fun noJam() {
        JamController.current.onNext(JamSnapshot.NONE)
    }

    private fun TestScope.controller(): Pair<JamController, CoroutineScope> {
        val dispatcher = StandardTestDispatcher(testScheduler)
        val scope = CoroutineScope(SupervisorJob() + dispatcher)
        val controller = JamController(
            scope = scope,
            api = api,
            store = store,
            deviceName = "Pixel",
            queueProvider = { queue },
            serverUrl = { "https://music.example.com" },
            io = dispatcher
        )
        return controller to scope
    }

    @Test
    fun `start sends the queue from the playing song and publishes the jam`() = runTest {
        val (controller, scope) = controller()

        val outcome = controller.start()

        (outcome is JamOutcome.Done).shouldBeTrue()
        api.starts.single().currentIndex shouldBeEqualTo 0
        api.starts.single().queue.map { it.lmsTrackId } shouldBeEqualTo listOf("a", "b")
        api.starts.single().deviceName shouldBeEqualTo "Pixel"
        controller.snapshot.pin shouldBeEqualTo "482913"
        controller.snapshot.qrUrl shouldBeEqualTo "https://music.example.com/jam#t=tok"
        controller.snapshot.address shouldBeEqualTo "music.example.com/jam"
        JamController.current.value?.active shouldBeEqualTo true
        store.jamId shouldBeEqualTo "j1"
        scope.cancel()
    }

    @Test
    fun `a guest song is applied, reported once with its result, and the ids are stored`() = runTest {
        api.commandAnswers += JamAnswer.Ok(
            JamCommandsResponse(listOf(JamCommand(seq = 1, kind = "add", song = JamCommandSong(occurrence = 10, lmsTrackId = "g"))))
        )
        val (controller, scope) = controller()

        controller.start()
        runCurrent()
        advanceTimeBy(500)
        runCurrent()

        queue.ids() shouldBeEqualTo listOf("a", "g", "b")
        store.lastSeq shouldBeEqualTo 1L
        api.reports.size shouldBeEqualTo 1
        api.reports.single().applied shouldBeEqualTo listOf(JamApplied(1, JamResult.OK))
        api.reports.single().queue.map { it.lmsTrackId } shouldBeEqualTo listOf("a", "g", "b")
        queue.slots.map { it.occurrence } shouldBeEqualTo listOf(100L, 10L, 101L)
        scope.cancel()
    }

    @Test
    fun `a command already applied is not applied again`() = runTest {
        store.jamId = "j1"
        store.lastSeq = 5
        val stale = JamCommand(seq = 5, kind = "next", targetOccurrence = null)
        api.commandAnswers += JamAnswer.Ok(JamCommandsResponse(listOf(stale)))
        val (controller, scope) = controller()

        controller.start()
        runCurrent()
        advanceTimeBy(500)
        runCurrent()

        queue.calls.none { it == "next" }.shouldBeTrue()
        api.reports.single().applied shouldBeEqualTo emptyList()
        scope.cancel()
    }

    @Test
    fun `an unchanged queue is not reported again until the heartbeat`() = runTest {
        val (controller, scope) = controller()

        controller.start()
        advanceTimeBy(500)
        runCurrent()
        controller.onPlayerChanged()
        advanceTimeBy(500)
        runCurrent()
        api.reports.size shouldBeEqualTo 1

        advanceTimeBy(10_000)
        runCurrent()
        api.reports.size shouldBeEqualTo 2
        scope.cancel()
    }

    @Test
    fun `a 410 ends the jam here`() = runTest {
        api.commandFallback = JamAnswer.Gone
        val (controller, scope) = controller()

        controller.start()
        runCurrent()

        controller.snapshot.active.shouldBeFalse()
        JamController.current.value?.active shouldBeEqualTo false
        store.jamId shouldBeEqualTo ""
        scope.cancel()
    }

    @Test
    fun `a network error keeps the jam and tries again`() = runTest {
        api.commandFallback = JamAnswer.Failed("IOException")
        val (controller, scope) = controller()

        controller.start()
        advanceTimeBy(60_000)
        runCurrent()

        controller.snapshot.active.shouldBeTrue()
        store.jamId shouldBeEqualTo "j1"
        scope.cancel()
    }

    @Test
    fun `a jam this device already hosts is taken over`() = runTest {
        api.startAnswer = JamAnswer.Refused(409, "already_active", "j1")
        api.activeAnswer = JamAnswer.Ok(JamState(jamId = "j1", pin = "482913", isHostDevice = true))
        val (controller, scope) = controller()

        val outcome = controller.start()

        (outcome is JamOutcome.Done).shouldBeTrue()
        controller.snapshot.jamId shouldBeEqualTo "j1"
        scope.cancel()
    }

    @Test
    fun `a jam another device hosts is refused`() = runTest {
        api.startAnswer = JamAnswer.Refused(409, "already_active", "j1")
        api.activeAnswer = JamAnswer.Ok(JamState(jamId = "j1", isHostDevice = false))
        val (controller, scope) = controller()

        controller.start() shouldBeEqualTo JamOutcome.Refused("already_active", "j1")
        controller.snapshot.active.shouldBeFalse()
        scope.cancel()
    }

    @Test
    fun `end clears the jam also when the server cannot be reached`() = runTest {
        api.endAnswer = JamAnswer.Failed("IOException")
        val (controller, scope) = controller()
        controller.start()

        controller.end()

        controller.snapshot shouldBeEqualTo JamSnapshot.NONE
        store.jamId shouldBeEqualTo ""
        scope.cancel()
    }

    @Test
    fun `a new code replaces the PIN and the QR address`() = runTest {
        val (controller, scope) = controller()
        controller.start()

        controller.newCode()

        controller.snapshot.pin shouldBeEqualTo "111222"
        controller.snapshot.qrUrl shouldBeEqualTo "https://music.example.com/jam#t=new"
        store.qrUrl shouldBeEqualTo "https://music.example.com/jam#t=new"
        scope.cancel()
    }

    @Test
    fun `resume picks up the jam this device hosts with the stored QR address`() = runTest {
        store.jamId = "j1"
        store.qrUrl = "https://music.example.com/jam#t=old"
        api.activeAnswer = JamAnswer.Ok(JamState(jamId = "j1", pin = "482913", isHostDevice = true))
        val (controller, scope) = controller()

        controller.resume()
        runCurrent()

        controller.snapshot.active.shouldBeTrue()
        controller.snapshot.qrUrl shouldBeEqualTo "https://music.example.com/jam#t=old"
        scope.cancel()
    }
}
