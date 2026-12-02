/*
 * JamController.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.service.jam

import io.reactivex.rxjava3.subjects.BehaviorSubject
import java.util.concurrent.CopyOnWriteArrayList
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import nl.teunschriks.mumamobile.api.muma.JamApplied
import nl.teunschriks.mumamobile.api.muma.JamCommand
import nl.teunschriks.mumamobile.api.muma.JamGuest
import nl.teunschriks.mumamobile.api.muma.JamReport
import nl.teunschriks.mumamobile.api.muma.JamStartRequest
import nl.teunschriks.mumamobile.api.muma.JamState
import timber.log.Timber

/** The jam as the app shows it: the car's browse row and button, and the web UI's jam sheet. */
data class JamSnapshot(
    val active: Boolean = false,
    val jamId: String? = null,
    val pin: String? = null,
    /** The last QR address the server gave; it gives one only on start and on New code. */
    val qrUrl: String? = null,
    val guestPlayback: Boolean = true,
    val guests: List<JamGuest>? = null,
    /** `host/jam`, the address a guest types. */
    val address: String? = null
) {
    companion object {
        /** No jam. */
        val NONE = JamSnapshot()
    }
}

/** What a start, an end or a change answers the caller. */
sealed interface JamOutcome {
    /** Done; [snapshot] is the new state. */
    data class Done(val snapshot: JamSnapshot) : JamOutcome

    /** Not done, for [reason]: `already_active`, `no_queue`, `not_active`, `ended` or a network error. */
    data class Refused(val reason: String, val jamId: String? = null) : JamOutcome
}

/**
 * The host device's side of a jam (docs/designs/jam/technical.md, "Host Device").
 *
 * Owned by `PlaybackService`, so a jam started in the car runs with no Activity. While a jam is
 * active it asks for commands every second and applies them to the player, and it reports the
 * queue window and the playback on every player change (debounced) and every ten seconds. It
 * stops when the server says the jam ended (410) or that another device hosts it. A network error
 * never ends it: the loops back off and try again.
 *
 * Every [JamQueue] call and every change of state runs on [scope], whose dispatcher must be the
 * player's application thread (the main thread). The requests run on [io].
 *
 * @param queueProvider the player as a [JamQueue], or null while there is none.
 * @param serverUrl the server address the app uses, to complete a relative QR address.
 */
@Suppress("TooManyFunctions", "LongParameterList")
class JamController(
    private val scope: CoroutineScope,
    private val api: JamApi,
    private val store: JamStore,
    private val deviceName: String,
    private val queueProvider: () -> JamQueue?,
    private val serverUrl: () -> String?,
    private val io: CoroutineDispatcher = Dispatchers.IO,
    private val timing: Timing = Timing()
) {
    /** The intervals, short in the tests. */
    data class Timing(
        val pollMs: Long = 1_000,
        val heartbeatMs: Long = 10_000,
        val debounceMs: Long = 400,
        val maxBackoffMs: Long = 30_000,
        val resumeAttempts: Int = 6
    )

    /** The jam as this controller last published it. */
    @Volatile
    var snapshot: JamSnapshot = JamSnapshot.NONE
        private set

    private val listeners = CopyOnWriteArrayList<(JamSnapshot) -> Unit>()

    private var loopJobs: List<Job> = emptyList()
    private val reportRequests = Channel<Unit>(Channel.CONFLATED)
    private val reportLock = Mutex()

    /** Commands applied and not yet confirmed by a report. */
    private val pendingApplied = mutableListOf<JamApplied>()

    /** What the server knows of the queue after the last report, to leave out reports that change nothing. */
    private var lastSignature: Any? = null

    /** The revision of the last owner state read, for `state?since=`. */
    private var lastRevision: Long? = null

    /** Calls [listener] on every change, on [scope]'s thread. */
    fun addListener(listener: (JamSnapshot) -> Unit) {
        listeners += listener
    }

    /**
     * Picks up the jam this device hosts, after the service started again: `GET /active` with the
     * device id. Retries a few times, as the network is often not up yet when the service starts.
     */
    fun resume(): Job = scope.launch {
        var backoff = timing.pollMs
        repeat(timing.resumeAttempts) {
            when (val answer = withContext(io) { api.active(store.deviceId) }) {
                is JamAnswer.Ok -> {
                    if (answer.body.isHostDevice == true && answer.body.status == "active") {
                        val qr = store.qrUrl.takeIf { store.jamId == answer.body.jamId && it.isNotBlank() }
                        activate(answer.body, qr)
                    } else {
                        forgetStoredJam()
                    }
                    return@launch
                }
                is JamAnswer.Failed -> {
                    delay(backoff)
                    backoff = (backoff * 2).coerceAtMost(timing.maxBackoffMs)
                }
                else -> {
                    forgetStoredJam()
                    return@launch
                }
            }
        }
    }

    /** Starts a jam with the player's queue, or takes over the one this device already hosts. */
    suspend fun start(guestPlayback: Boolean? = null): JamOutcome = withContext(scope.coroutineContext) {
        if (snapshot.active) return@withContext JamOutcome.Done(snapshot)
        val queue = queueProvider() ?: return@withContext JamOutcome.Refused("no_queue")
        val window = JamReportWindow.of(queue)
        val request = JamStartRequest(
            deviceId = store.deviceId,
            deviceName = deviceName,
            queue = window.items,
            currentIndex = 0,
            guestPlayback = guestPlayback
        )
        when (val answer = withContext(io) { api.start(request) }) {
            is JamAnswer.Ok -> {
                activate(answer.body, answer.body.qrUrl)
                JamOutcome.Done(snapshot)
            }
            is JamAnswer.Refused -> adoptOrRefuse(answer)
            is JamAnswer.Gone, is JamAnswer.Empty -> JamOutcome.Refused("failed")
            is JamAnswer.Failed -> JamOutcome.Refused(answer.reason)
        }
    }

    /** A 409 `already_active`: this device's own jam is taken over, another device's is refused. */
    private suspend fun adoptOrRefuse(refusal: JamAnswer.Refused): JamOutcome {
        val active = withContext(io) { api.active(store.deviceId) }
        if (active is JamAnswer.Ok && active.body.isHostDevice == true) {
            val qr = store.qrUrl.takeIf { store.jamId == active.body.jamId && it.isNotBlank() }
            activate(active.body, qr)
            return JamOutcome.Done(snapshot)
        }
        return JamOutcome.Refused(refusal.detail ?: "already_active", refusal.jamId)
    }

    /** Ends the jam. The music plays on. Without a network the jam ends here, and on the server after the host timeout. */
    suspend fun end(): JamOutcome = withContext(scope.coroutineContext) {
        val jamId = snapshot.jamId ?: return@withContext JamOutcome.Refused("not_active")
        val answer = withContext(io) { api.end(jamId) }
        if (answer is JamAnswer.Failed) Timber.w("Jam %s: end not confirmed (%s), ended here", jamId, answer.reason)
        clear("ended by the owner")
        JamOutcome.Done(snapshot)
    }

    /** Starts a jam when none runs, else ends it: the car's button. */
    fun toggle(): Job = scope.launch {
        val outcome = if (snapshot.active) end() else start()
        if (outcome is JamOutcome.Refused) Timber.w("Jam toggle refused: %s", outcome.reason)
    }

    /** Switches playback control for guests. */
    suspend fun setGuestPlayback(enabled: Boolean): JamOutcome = withContext(scope.coroutineContext) {
        val jamId = snapshot.jamId ?: return@withContext JamOutcome.Refused("not_active")
        when (val answer = withContext(io) { api.patch(jamId, enabled) }) {
            is JamAnswer.Ok -> {
                applyState(answer.body)
                JamOutcome.Done(snapshot)
            }
            else -> refusalOf(answer)
        }
    }

    /** A new PIN and QR address; the old ones stop working. */
    suspend fun newCode(): JamOutcome = withContext(scope.coroutineContext) {
        val jamId = snapshot.jamId ?: return@withContext JamOutcome.Refused("not_active")
        when (val answer = withContext(io) { api.invite(jamId) }) {
            is JamAnswer.Ok -> {
                val qr = JamAddress.completeQrUrl(answer.body.qrUrl, serverUrl())
                store.qrUrl = qr.orEmpty()
                publish(snapshot.copy(pin = answer.body.pin, qrUrl = qr))
                JamOutcome.Done(snapshot)
            }
            else -> refusalOf(answer)
        }
    }

    private fun refusalOf(answer: JamAnswer<*>): JamOutcome.Refused = when (answer) {
        is JamAnswer.Gone -> {
            clear("ended on the server")
            JamOutcome.Refused("ended")
        }
        is JamAnswer.Refused -> JamOutcome.Refused(answer.detail ?: "refused")
        is JamAnswer.Failed -> JamOutcome.Refused(answer.reason)
        else -> JamOutcome.Refused("failed")
    }

    /** The player changed; a report follows shortly, folded together with any other change. */
    fun onPlayerChanged() {
        if (snapshot.active) reportRequests.trySend(Unit)
    }

    /** Stops the loops; the jam itself goes on until the server's host timeout. The service is going away. */
    fun release() {
        loopJobs.forEach { it.cancel() }
        loopJobs = emptyList()
    }

    // ------------------------------------------------------------------ lifecycle

    private fun activate(state: JamState, qrUrl: String?) {
        if (store.jamId != state.jamId) {
            store.jamId = state.jamId
            store.lastSeq = 0
        }
        val qr = JamAddress.completeQrUrl(qrUrl, serverUrl())
        store.qrUrl = qr.orEmpty()
        lastSignature = null
        lastRevision = state.revision
        synchronized(pendingApplied) { pendingApplied.clear() }
        publish(snapshotOf(state, qr))
        release()
        loopJobs = listOf(
            scope.launch { pollLoop(state.jamId) },
            scope.launch { reportLoop(state.jamId) },
            scope.launch { heartbeatLoop(state.jamId) }
        )
        reportRequests.trySend(Unit)
        Timber.i("Jam %s active on this device", state.jamId)
    }

    private fun clear(why: String) {
        if (!snapshot.active && store.jamId.isBlank()) return
        Timber.i("Jam %s stopped: %s", snapshot.jamId, why)
        release()
        forgetStoredJam()
        PlayerJamQueue.clearPlayingIds()
        synchronized(pendingApplied) { pendingApplied.clear() }
        lastSignature = null
        publish(JamSnapshot.NONE)
    }

    private fun forgetStoredJam() {
        store.jamId = ""
        store.lastSeq = 0
        store.qrUrl = ""
    }

    private fun snapshotOf(state: JamState, qrUrl: String?) = JamSnapshot(
        active = true,
        jamId = state.jamId,
        pin = state.pin,
        qrUrl = qrUrl,
        guestPlayback = state.guestPlayback,
        guests = state.guests,
        address = JamAddress.displayOf(serverUrl())
    )

    /** Takes what the owner state says: pin, guest playback, guests. The QR address is kept. */
    private fun applyState(state: JamState) {
        lastRevision = state.revision
        if (state.status == "ended") {
            clear("ended on the server (${state.endedReason})")
            return
        }
        publish(snapshotOf(state, snapshot.qrUrl).copy(pin = state.pin ?: snapshot.pin))
    }

    private fun publish(next: JamSnapshot) {
        if (next == snapshot) return
        snapshot = next
        current.onNext(next)
        listeners.forEach { it(next) }
    }

    // ------------------------------------------------------------------ loops

    private suspend fun pollLoop(jamId: String) {
        var backoff = timing.pollMs
        while (scope.isActive && snapshot.jamId == jamId) {
            val after = store.lastSeq
            when (val answer = withContext(io) { api.commands(jamId, store.deviceId, after) }) {
                is JamAnswer.Ok -> {
                    backoff = timing.pollMs
                    if (answer.body.status == "ended") {
                        clear("ended on the server")
                        return
                    }
                    applyCommands(answer.body.commands.filter { it.seq > after })
                    delay(timing.pollMs)
                }
                is JamAnswer.Gone -> {
                    clear("ended on the server")
                    return
                }
                is JamAnswer.Refused -> {
                    clear("refused: ${answer.detail}")
                    return
                }
                else -> {
                    delay(backoff)
                    backoff = (backoff * 2).coerceAtMost(timing.maxBackoffMs)
                }
            }
        }
    }

    private fun applyCommands(commands: List<JamCommand>) {
        if (commands.isEmpty()) return
        val queue = queueProvider()
        for (command in commands.sortedBy { it.seq }) {
            val applied = if (queue == null) {
                JamApplied(command.seq, JamResult.FAILED)
            } else {
                try {
                    JamCommandRules.apply(queue, command)
                } catch (@Suppress("TooGenericExceptionCaught") failure: RuntimeException) {
                    Timber.w(failure, "Jam command %d (%s) failed", command.seq, command.kind)
                    JamApplied(command.seq, JamResult.FAILED)
                }
            }
            synchronized(pendingApplied) { pendingApplied += applied }
            store.lastSeq = command.seq
        }
        reportRequests.trySend(Unit)
    }

    private suspend fun reportLoop(jamId: String) {
        while (scope.isActive) {
            reportRequests.receive()
            if (snapshot.jamId != jamId) return
            delay(timing.debounceMs)
            report(jamId, force = false)
        }
    }

    private suspend fun heartbeatLoop(jamId: String) {
        while (scope.isActive && snapshot.jamId == jamId) {
            delay(timing.heartbeatMs)
            report(jamId, force = true)
            refreshOwnerState(jamId)
        }
    }

    /** Sends the window, the playback and the applied commands; stores the ids the answer gives. */
    private suspend fun report(jamId: String, force: Boolean) = reportLock.withLock {
        if (snapshot.jamId != jamId) return@withLock
        val queue = queueProvider() ?: return@withLock
        val window = JamReportWindow.of(queue)
        val status = when {
            queue.isPlaying -> "playing"
            queue.isStopped -> "stopped"
            else -> "paused"
        }
        val applied = synchronized(pendingApplied) { pendingApplied.toList() }
        val signature = window.signature() to status
        if (!force && applied.isEmpty() && signature == lastSignature) return@withLock
        val report = JamReport(
            deviceId = store.deviceId,
            applied = applied,
            queue = window.items,
            status = status,
            positionMs = queue.positionMs
        )
        when (val answer = withContext(io) { api.report(jamId, report) }) {
            is JamAnswer.Ok -> {
                synchronized(pendingApplied) { pendingApplied.removeAll(applied.toSet()) }
                lastSignature = window.signature(answer.body.occurrences) to status
                val now = queueProvider() ?: return@withLock
                JamReportWindow.storeOccurrences(now, window, answer.body.occurrences)
                (now as? PlayerJamQueue)?.prune()
            }
            is JamAnswer.Gone -> clear("ended on the server")
            is JamAnswer.Refused -> if (answer.detail == "not_host_device") clear("another device hosts it")
            else -> Timber.d("Jam report not sent; the heartbeat tries again")
        }
    }

    /** Reads the guests and the settings the owner may have changed on another device. */
    private suspend fun refreshOwnerState(jamId: String) {
        when (val answer = withContext(io) { api.state(jamId, lastRevision) }) {
            is JamAnswer.Ok -> if (snapshot.jamId == jamId) applyState(answer.body)
            is JamAnswer.Gone -> clear("ended on the server")
            else -> Unit
        }
    }

    companion object {
        /**
         * The jam of the running service, for the readers that live outside it: the Capacitor
         * plugin and the car's browse tree. [JamSnapshot.NONE] while no jam runs.
         */
        val current: BehaviorSubject<JamSnapshot> = BehaviorSubject.createDefault(JamSnapshot.NONE)
    }
}
