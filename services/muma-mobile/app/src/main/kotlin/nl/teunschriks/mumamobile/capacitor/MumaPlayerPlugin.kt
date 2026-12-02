/*
 * MumaPlayerPlugin.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.capacitor

import android.os.Handler
import android.os.Looper
import androidx.media3.common.Player
import com.getcapacitor.JSObject
import com.getcapacitor.Plugin
import com.getcapacitor.PluginCall
import com.getcapacitor.PluginMethod
import com.getcapacitor.annotation.CapacitorPlugin
import io.reactivex.rxjava3.disposables.CompositeDisposable
import kotlin.math.abs
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import nl.teunschriks.mumamobile.audiofx.EqualizerController
import nl.teunschriks.mumamobile.data.ActiveServerProvider
import nl.teunschriks.mumamobile.service.CachedMusicService
import nl.teunschriks.mumamobile.service.KnownRating
import nl.teunschriks.mumamobile.service.MediaPlayerManager
import nl.teunschriks.mumamobile.service.MusicServiceFactory
import nl.teunschriks.mumamobile.service.PlaybackService
import nl.teunschriks.mumamobile.service.QueueRatings
import nl.teunschriks.mumamobile.service.RxBus
import nl.teunschriks.mumamobile.service.androidauto.StationOrder
import nl.teunschriks.mumamobile.service.jam.JamController
import nl.teunschriks.mumamobile.service.jam.JamOutcome
import nl.teunschriks.mumamobile.service.jam.JamSnapshot
import nl.teunschriks.mumamobile.service.plusAssign
import nl.teunschriks.mumamobile.service.writeRatingToRoom
import nl.teunschriks.mumamobile.util.MAX_STARS
import nl.teunschriks.mumamobile.util.MediaItemConverter
import nl.teunschriks.mumamobile.util.Settings
import nl.teunschriks.mumamobile.util.toTrack
import org.koin.core.component.KoinComponent
import org.koin.core.component.inject
import timber.log.Timber

/** "At least four times a second while playing", says the contract. This is exactly four. */
private const val TICK_INTERVAL_MS = 250L

/** A position that moved further than playing could explain is a seek somebody else performed. */
private const val SEEK_DETECTION_TOLERANCE_MS = 3_000L

private const val MILLIS_PER_SECOND = 1000.0

/**
 * `platform.player` — one playback engine, and on this shell it is never the WebView's.
 *
 * Implements the `PlatformPlayer` typedef of `services/frontend/src/lib/platform/index.js` on top
 * of [MediaPlayerManager], which is the app's own front door to the Media3 `MediaController` that
 * `PlaybackService` publishes. Wrapping the manager rather than the service is deliberate: the
 * service owns the session, the notification, Android Auto and the Bluetooth transport, and none
 * of that may learn that a WebView exists.
 *
 * ### The contract, call by call
 *
 * | JS | Kotlin |
 * |---|---|
 * | `load({url, trackId, position, autoplay})` | `seekTo(index, ms)` when the id is already queued, otherwise `addToPlaylist(listOf(track), CLEAR)`; `play(index)` when `autoplay`. **`url` is ignored** — a native shell never streams through the WebView; the service resolves a downloaded file or a stream URL itself. |
 * | `setQueue({tracks, index, autoplay})` | `replaceQueueAroundCurrent(before, after)` when the track at `index` is the track already loaded — playback is not touched at all; otherwise `addToPlaylist(tracks, InsertionMode.CLEAR)` and start at `index` |
 * | `queueState()` | `{index, length, trackIds}` |
 * | `play()` | `resumeOrPlay()` when something is loaded, `play()` otherwise |
 * | `pause()` | `pause()` |
 * | `stop()` | `stop()` |
 * | `next()`/`previous()` | [next]/[previous]; capacitor-only, see their doc comments |
 * | `seek({seconds})` | `seekTo(ms)` |
 * | `setVolume({value})` | `volume = value` |
 * | `setRate({value})` | `playbackSpeed = value` |
 * | `setNowPlaying(...)` | no-op; the `MediaSession` already carries the metadata of the queue it was given, and a second source of truth for the notification is exactly the bug this design avoids |
 * | `setEqualizer({enabled, gains, preamp})` | `EqualizerController`, resampled by [nativeBandGains] |
 * | `setMode({shuffle, repeat})` | `mediaPlayerManager.isShufflePlayEnabled`/`repeatMode`, resolved with a fresh [snapshot] |
 * | `startRadio({slug})` | `mediaPlayerManager.startRadioChannel(slug)` -- a media id [nl.teunschriks.mumamobile.service.androidauto.MediaLibrarySessionCallback.onAddMediaItems] already resolves onto the server's timeline |
 * | `setFavoriteStations({slugs})` | stores the slugs that the car lists first |
 * | `setRating({id, rating})` | records a rating the web made on every queued copy and the car's button; never writes to the server |
 * | `startStation({slug})` | `mediaPlayerManager.startStation(slug)` -- a media id `onAddMediaItems` resolves to a live station |
 * | `stopRadio()` | `mediaPlayerManager.stopRadio()` -- the `CUSTOM_COMMAND_STOP_RADIO` session command, for MuMa Radio and a live station |
 * | `toggleNews()` | `mediaPlayerManager.toggleNews()` -- the `CUSTOM_COMMAND_PLAY_NEWS` session command, which already toggles both ways |
 * | `state()` | `{status, position, duration, trackId, volume, queueIndex, queueLength, shuffle, repeat, radioChannel, newsPlaying}` |
 *
 * ### Events
 *
 * `timeupdate`, `durationchange`, `play`, `pause`, `ended`, `error` and `volumechange` carry the
 * same snapshot `state()` returns, which is also where a mode change made outside the WebView --
 * Android Auto's own button, the notification -- reaches the web: see the `tick()` note on
 * `modeChanged`. `command` carries `{name, seconds?}` and reports a transport change the native
 * service performed, so the UI can mirror it. It does **not** distinguish who asked: a `next` from
 * the car head unit and a `next` the web UI itself requested look the same, because the queue
 * lives in the service either way and the UI's job in both cases is to redraw.
 *
 * Everything that touches Media3 is posted to the main thread; Capacitor calls plugin methods off
 * it, and `MediaPlayerManager` is a main-thread, synchronous API.
 */
@CapacitorPlugin(name = "MumaPlayer")
@Suppress("TooManyFunctions")
class MumaPlayerPlugin :
    Plugin(),
    KoinComponent {

    private val mediaPlayerManager: MediaPlayerManager by inject()
    private val activeServerProvider: ActiveServerProvider by inject()

    private val lookup by lazy { TrackLookup(mediaPlayerManager, activeServerProvider) }
    private val main = Handler(Looper.getMainLooper())
    private val calls = PluginCallScope("MumaPlayer")
    private val subscriptions = CompositeDisposable()

    private var failed = false
    private val transportTracker = TransportTracker()
    private var lastIsPlaying = false
    private var lastBuffering = false
    private var lastPositionMs = 0L
    private var lastTickAt = 0L

    /** What the last tick saw, so a mode changed from outside the WebView -- Android Auto's own
     *  repeat button, the notification -- is noticed even while nothing else is moving. */
    private var lastShuffle = false
    private var lastRepeatMode = Player.REPEAT_MODE_OFF

    /** Suppresses the seek detector for the one tick after the UI asked for a seek itself. */
    private var selfSeekAt = 0L

    private val ticker = object : Runnable {
        override fun run() {
            tick()
            main.postDelayed(this, TICK_INTERVAL_MS)
        }
    }

    override fun load() {
        subscriptions += RxBus.playerStateObservable.subscribe(
            { state -> onPlayerState(state) },
            { Timber.w(it, "player state stream failed") }
        )
        subscriptions += RxBus.playerErrorObservable.subscribe(
            { error ->
                failed = true
                // A failed load never reaches the index it was expecting; leaving the expectation
                // set would suppress every state after it, forever.
                transportTracker.clearExpectation()
                notifyState(EVENT_ERROR, JSObject().put("code", error.code).put("message", error.message))
            },
            { Timber.w(it, "player error stream failed") }
        )
        // Skips the first value: the web module asks jamState() when it starts.
        subscriptions += JamController.current.skip(1).subscribe(
            { jam -> onMain { notifyListeners(EVENT_JAM_CHANGED, jamWire(jam)) } },
            { Timber.w(it, "jam stream failed") }
        )
        main.postDelayed(ticker, TICK_INTERVAL_MS)
    }

    override fun handleOnDestroy() {
        subscriptions.clear()
        main.removeCallbacks(ticker)
        calls.cancel()
    }

    // ---------------------------------------------------------------- commands

    @PluginMethod
    fun load(call: PluginCall) {
        val trackId = call.getString("trackId")
        if (trackId.isNullOrBlank()) {
            call.reject("load needs a trackId; a native shell never plays a url")
            return
        }
        val positionMs = (call.getDouble("position") ?: 0.0).times(MILLIS_PER_SECOND).toInt()
        val autoplay = call.getBoolean("autoplay", false) == true

        onMain {
            val queued = lookup.indexInQueue(trackId)
            if (queued >= 0) {
                startAt(queued, positionMs, autoplay)
                call.resolve()
            } else {
                resolveThenPlay(trackId, positionMs, autoplay, call)
            }
        }
    }

    /** The id was not in the queue, so the cache is asked -- off the main thread, it is Room. */
    private fun resolveThenPlay(trackId: String, positionMs: Int, autoplay: Boolean, call: PluginCall) {
        calls.runCall(call) { answer ->
            val track = lookup.fromCache(trackId)
            if (track == null) {
                answer.reject("track $trackId is not in the queue and not in this device's cache; use setQueue")
                return@runCall
            }
            withContext(Dispatchers.Main) {
                failed = false
                // Before the clear: `addToPlaylist(CLEAR)` reports a transient `track=null` state
                // of its own, and that has to be suppressed too, not just the seek that follows.
                transportTracker.expect(0)
                mediaPlayerManager.addToPlaylist(
                    songs = listOf(track),
                    autoPlay = false,
                    shuffle = false,
                    insertionMode = MediaPlayerManager.InsertionMode.CLEAR
                )
                startAt(0, positionMs, autoplay)
                answer.resolve()
            }
        }
    }

    /**
     * Starts at an index *and a position*, which is not the same as `play(index)`.
     *
     * `MediaPlayerManager.play(index)` seeks to the start of the item before playing, so calling
     * it after a `seekTo(index, position)` throws the position away -- the resume the UI asked for
     * silently became "from the top". Prepare-then-resume keeps it.
     */
    private fun startAt(index: Int, positionMs: Int, autoplay: Boolean) {
        failed = false
        transportTracker.expect(index)
        mediaPlayerManager.seekTo(index, positionMs)
        mediaPlayerManager.prepare()
        if (autoplay) mediaPlayerManager.resumeOrPlay()
    }

    /**
     * Hands the whole queue to the native service.
     *
     * The web module still *owns* the queue — shuffle, radio and the news decide what goes in it —
     * but it cannot hold it: the WebView is reclaimed whenever Android feels like it, and playback
     * and "next" have to survive that. So the whole list arrives on every change and the order of
     * `tracks` is the order of the queue.
     *
     * What it must *not* do is take that literally. Every queue change -- adding one track,
     * removing one, reordering the tail -- arrives as a complete `setQueue`, and replacing the
     * playlist restarts whatever is playing: on the emulator a set at 176 s went back to 5 s
     * because the user pressed "add to queue". So [queuePlanFor] compares the item at `index` with
     * the item loaded, and when they are the same track the player is not addressed at all;
     * `autoplay` is ignored in that case, because a queue edit is not a transport command.
     */
    @PluginMethod
    fun setQueue(call: PluginCall) {
        val tracks = queueTracksOf(call.getArray("tracks"))
        if (tracks.isEmpty()) {
            onMain {
                mediaPlayerManager.clear()
                call.resolve(queueSnapshot())
            }
            return
        }
        val index = clampQueueIndex(call.getInt("index") ?: 0, tracks.size)
        val autoplay = call.getBoolean("autoplay", false) == true
        val serverId = ActiveServerProvider.getActiveServerId()

        onMain {
            failed = false
            applyQueue(ManagerQueueSink(serverId), tracks, index, autoplay)
            call.resolve(queueSnapshot())
        }
    }

    /**
     * [QueueSink] over [MediaPlayerManager]. The decision it serves lives in `QueuePlan.kt`, so
     * that it can be tested without a Media3 session; this class is the half that cannot.
     */
    private inner class ManagerQueueSink(private val serverId: Int) : QueueSink {

        override val currentTrackId: String?
            get() = mediaPlayerManager.currentMediaItem?.toTrack()?.id

        override val currentIndex: Int
            get() = mediaPlayerManager.currentMediaItemIndex

        override val positionMs: Int
            get() = mediaPlayerManager.playerPosition

        override val isPlaying: Boolean
            get() = mediaPlayerManager.isPlaying

        override fun rebuildAround(before: List<QueueTrack>, after: List<QueueTrack>): Boolean = mediaPlayerManager.replaceQueueAroundCurrent(
            before = before.toTracks(serverId),
            after = after.toTracks(serverId)
        )

        override fun replace(tracks: List<QueueTrack>, index: Int, positionMs: Int, autoplay: Boolean) {
            if (positionMs > 0) {
                Timber.w("The player refused a queue rebuild; replacing it and restoring %d ms", positionMs)
            }
            // Before the clear: `addToPlaylist(CLEAR)` reports its own transient `track=null`
            // state, and the first item of the new list loads before the seek below reaches
            // `index` -- both have to be suppressed, not just the seek itself.
            transportTracker.expect(index)
            mediaPlayerManager.addToPlaylist(
                songs = tracks.toTracks(serverId),
                autoPlay = false,
                shuffle = false,
                insertionMode = MediaPlayerManager.InsertionMode.CLEAR
            )
            startAt(index, positionMs, autoplay)
        }
    }

    @PluginMethod
    fun queueState(call: PluginCall) = onMain { call.resolve(queueSnapshot()) }

    @PluginMethod
    fun play(call: PluginCall) = onMain {
        failed = false
        mediaPlayerManager.resumeOrPlay()
        call.resolve()
    }

    @PluginMethod
    fun pause(call: PluginCall) = onMain {
        mediaPlayerManager.pause()
        call.resolve()
    }

    @PluginMethod
    fun stop(call: PluginCall) = onMain {
        mediaPlayerManager.stop()
        call.resolve()
    }

    /**
     * Moves the service's queue forward one track, the same call the legacy car-mode screen makes
     * directly on [MediaPlayerManager] and the notification's "next" button reaches through Media3.
     *
     * Deliberately not a `platform.player` contract method: the browser owns its queue in
     * `Player.svelte` and has no service to ask, so this exists only on the capacitor side, for the
     * screens -- today just car mode -- that need to drive the native queue without duplicating it
     * in JS. Nothing here emits [EVENT_COMMAND] itself; [tick] already reports every queue-index
     * change as `command: next`/`previous` regardless of who caused it, and doing it twice would be
     * the "next from a head unit and a next the UI asked for look the same" promise turning into a
     * double move.
     */
    @PluginMethod
    fun next(call: PluginCall) = onMain {
        mediaPlayerManager.seekToNext()
        call.resolve()
    }

    /** See [next]; the same call in the other direction. */
    @PluginMethod
    fun previous(call: PluginCall) = onMain {
        mediaPlayerManager.seekToPrevious()
        call.resolve()
    }

    @PluginMethod
    fun seek(call: PluginCall) = onMain {
        val ms = (call.getDouble("seconds") ?: 0.0).times(MILLIS_PER_SECOND).toInt()
        selfSeekAt = System.currentTimeMillis()
        mediaPlayerManager.seekTo(ms)
        call.resolve()
    }

    @PluginMethod
    fun setVolume(call: PluginCall) = onMain {
        mediaPlayerManager.volume = (call.getDouble("value") ?: 1.0).toFloat()
        call.resolve()
        notifyState(EVENT_VOLUME_CHANGE)
    }

    @PluginMethod
    fun setRate(call: PluginCall) = onMain {
        mediaPlayerManager.playbackSpeed = (call.getDouble("value") ?: 1.0).toFloat()
        call.resolve()
    }

    /**
     * Puts shuffle and repeat where they belong: on the service, not in the WebView.
     *
     * `Player.svelte` used to decide the next track itself -- walking its own shuffle trail,
     * looping on repeat -- because the queue used to live there too. Now the queue lives here, and
     * a JS-side decision would disagree with what [MediaPlayerManager] actually plays next: Media3
     * already applies `shuffleModeEnabled` and `repeatMode` when the current item ends or a head
     * unit asks for "next", with no help needed from this plugin at all.
     *
     * @param call `{shuffle: boolean, repeat: "none"|"all"|"one"}`. Either field missing reads as
     *   its off value, the same as everywhere else on this bridge.
     */
    @PluginMethod
    fun setMode(call: PluginCall) = onMain {
        mediaPlayerManager.isShufflePlayEnabled = call.getBoolean("shuffle", false) == true
        mediaPlayerManager.repeatMode = repeatModeOf(call.getString("repeat"))
        lastShuffle = mediaPlayerManager.isShufflePlayEnabled
        lastRepeatMode = mediaPlayerManager.repeatMode
        call.resolve(snapshot())
    }

    /**
     * Deliberately does nothing.
     *
     * The `MediaSession` derives the notification, the lock screen and the head unit from the
     * queue it was handed by [setQueue], so there is already exactly one source of truth for what
     * is playing. Accepting a second one would let the two drift, which is the failure this whole
     * design is arranged to avoid. The method exists because the contract has it and a missing
     * method is an exception in the WebView.
     */
    @PluginMethod
    fun setNowPlaying(call: PluginCall) = call.resolve()

    /**
     * Tunes into a radio channel. See [MediaPlayerManager.startRadioChannel] -- the server's
     * timeline sync happens entirely on the far side, in
     * [nl.teunschriks.mumamobile.service.androidauto.RadioPlaybackController], which is what
     * Android Auto's browse tree and Assistant already use for the same channel.
     */
    @PluginMethod
    fun startRadio(call: PluginCall) {
        val slug = call.getString("slug")
        if (slug.isNullOrBlank()) {
            call.reject("startRadio needs a slug")
            return
        }
        onMain {
            mediaPlayerManager.startRadioChannel(slug)
            call.resolve()
        }
    }

    /**
     * A rating the web player made (`rating` 0 to 5, 0 clears): onto every queued copy of the
     * track and the car's rating button, through `RxBus.ratingKnown` to the playback service, and
     * then into the app's caches and Room in the background.
     *
     * The web sends the rating to the server itself, or hands it to the phone's rating queue
     * (`MumaStorage.queueRating`). This call writes nothing to the server, so a rating is never
     * sent twice (issue #256, docs/designs/car-rating-state/).
     */
    @PluginMethod
    fun setRating(call: PluginCall) {
        val id = call.getString("id")
        val rating = call.getInt("rating")
        if (id.isNullOrBlank() || rating == null || rating !in 0..MAX_STARS) {
            call.reject("setRating needs an id and a rating from 0 to $MAX_STARS")
            return
        }
        QueueRatings.markLocalChange()
        RxBus.ratingKnown.onNext(KnownRating(id, rating))
        calls.launch { ratingWriteThrough(id, rating) }
        call.resolve()
    }

    /** Where [setRating] stores a rating off the main thread; replaced by the tests. */
    internal var ratingWriteThrough: (String, Int) -> Unit = { id, rating ->
        val service = MusicServiceFactory.getMusicService()
        if (service is CachedMusicService) {
            service.applyKnownRating(id, rating)
        } else {
            MediaItemConverter.applyRating(id, rating)
            writeRatingToRoom(activeServerProvider, id, rating)
        }
    }

    /** Stores the favorite stations, for the list in the car. */
    @PluginMethod
    fun setFavoriteStations(call: PluginCall) {
        val slugs = call.getArray("slugs")?.toList<String>().orEmpty()
        Settings.favoriteStations = StationOrder.encode(slugs)
        call.resolve()
    }

    /** Tunes into a live station. [stopRadio] leaves it again. */
    @PluginMethod
    fun startStation(call: PluginCall) {
        val slug = call.getString("slug")
        if (slug.isNullOrBlank()) {
            call.reject("startStation needs a slug")
            return
        }
        onMain {
            mediaPlayerManager.startStation(slug)
            call.resolve()
        }
    }

    /** Leaves radio mode without starting anything else. */
    @PluginMethod
    fun stopRadio(call: PluginCall) = onMain {
        mediaPlayerManager.stopRadio()
        call.resolve()
    }

    /**
     * Plays the latest bulletin, or hands the music back if one is already running -- one call
     * either way, the same toggle the notification's own news button performs.
     */
    @PluginMethod
    fun toggleNews(call: PluginCall) = onMain {
        mediaPlayerManager.toggleNews()
        call.resolve()
    }

    @PluginMethod
    fun setEqualizer(call: PluginCall) = onMain {
        val enabled = call.getBoolean("enabled", false) == true
        val preamp = (call.getDouble("preamp") ?: 0.0).toFloat()
        val gainsArray = call.getArray("gains")
        val gains = buildList {
            if (gainsArray != null) {
                for (i in 0 until gainsArray.length()) add(gainsArray.optDouble(i, 0.0).toFloat())
            }
        }

        // A controller released by a backend switch can still be what the LiveData holds until
        // the new one is posted; its effect is gone, so it counts as "no equalizer".
        val controller = EqualizerController.get().value?.takeUnless { it.isReleased }
        val equalizer = controller?.equalizer
        val inEffect = if (equalizer == null) {
            false
        } else {
            try {
                val range = equalizer.bandLevelRange
                val levels = nativeBandGains(gains, preamp, equalizer.numberOfBands.toInt(), range[0], range[1])
                levels.forEachIndexed { band, level -> equalizer.setBandLevel(band.toShort(), level) }
                equalizer.enabled = enabled
                controller.saveSettings()
                enabled
            } catch (@Suppress("TooGenericExceptionCaught") all: Throwable) {
                Timber.w(all, "Failed to apply the equalizer curve")
                false
            }
        }
        call.resolve(JSObject().put("value", inEffect))
    }

    @PluginMethod
    fun state(call: PluginCall) = onMain { call.resolve(snapshot()) }

    // ------------------------------------------------------------------- jam

    /** The jam the playback service runs, as the `jamChanged` event sends it. */
    @PluginMethod
    fun jamState(call: PluginCall) {
        call.resolve(jamWire(JamController.current.value ?: JamSnapshot.NONE))
    }

    /** Starts a jam with the native queue. Optional `guest_playback` (default on). */
    @PluginMethod
    fun startJam(call: PluginCall) {
        val guestPlayback = if (call.data.has("guest_playback")) call.getBoolean("guest_playback") else null
        runJam(call) { it.start(guestPlayback) }
    }

    /** Ends the jam; the music plays on. */
    @PluginMethod
    fun endJam(call: PluginCall) = runJam(call) { it.end() }

    /** Switches playback control for guests: `{enabled}`. */
    @PluginMethod
    fun setJamGuestPlayback(call: PluginCall) {
        val enabled = call.getBoolean("enabled")
        if (enabled == null) {
            call.reject("setJamGuestPlayback needs enabled")
            return
        }
        runJam(call) { it.setGuestPlayback(enabled) }
    }

    /** A new PIN and QR address; the old ones stop working. */
    @PluginMethod
    fun newJamCode(call: PluginCall) = runJam(call) { it.newCode() }

    /**
     * Runs [action] on the service's jam controller and answers with the jam, or rejects with the
     * reason as message and code (`already_active`, `no_queue`, `not_active`, `ended`, ...).
     */
    private fun runJam(call: PluginCall, action: suspend (JamController) -> JamOutcome) {
        val controller = PlaybackService.instance?.jamController
        if (controller == null) {
            call.reject("the playback service is not running", "no_service")
            return
        }
        calls.runCall(call) { answer ->
            when (val outcome = action(controller)) {
                is JamOutcome.Done -> answer.resolve(jamWire(outcome.snapshot))
                is JamOutcome.Refused -> answer.reject(outcome.reason, outcome.reason)
            }
        }
    }

    // ----------------------------------------------------------------- events

    private fun onPlayerState(state: RxBus.StateWithTrack) {
        // Ahead of the suppression below: whichever item the service is loading, the play button
        // shows that it waits.
        val buffering = isBufferingOf(state.state, mediaPlayerManager.playWhenReady)
        if (buffering != lastBuffering) {
            lastBuffering = buffering
            notifyState(EVENT_BUFFERING)
        }

        val event = transportTracker.accept(state.track?.id, state.index)
        // A self-inflicted queue replacement clears the timeline and loads the new list's first
        // item before it reaches the index that was actually asked for; none of that is a move
        // anybody but this plugin decided on, so [TransportTracker] swallows all of it -- no
        // `durationchange`, no `command`, no `ended` -- until it reaches the requested item or
        // repeats a stable non-null state. The latter releases an expectation that cannot land.
        if (event.suppressed) return

        if (event.trackChanged) {
            notifyState(EVENT_DURATION_CHANGE)
            event.command?.let { notifyCommand(it) }
        }

        if (state.isPlaying != lastIsPlaying) {
            lastIsPlaying = state.isPlaying
            failed = false
            notifyState(if (state.isPlaying) EVENT_PLAY else EVENT_PAUSE)
            notifyCommand(if (state.isPlaying) COMMAND_PLAY else COMMAND_PAUSE)
        }

        if (playerStatusOf(state.state, state.isPlaying, failed) == PlayerStatus.ENDED) {
            notifyState(EVENT_ENDED)
        }
    }

    /**
     * The position clock, and the only place a seek performed elsewhere can be noticed: Media3
     * publishes no "somebody seeked" event a `MediaController` can read, so a jump larger than
     * the time that has passed is taken for one.
     *
     * It is also where a shuffle or repeat change made outside the WebView -- Android Auto's own
     * button, the notification -- is noticed: nothing else here reacts to
     * `onShuffleModeEnabledChanged`, and this runs four times a second regardless of playback
     * state, so a mode flipped while paused still reaches the web within one tick instead of
     * waiting for the next `play`/`pause`.
     */
    private fun tick() {
        val now = System.currentTimeMillis()
        val position = mediaPlayerManager.playerPosition.toLong()
        val elapsed = if (lastTickAt == 0L) 0L else now - lastTickAt
        val expected = if (mediaPlayerManager.isPlaying) lastPositionMs + elapsed else lastPositionMs
        val jumped = lastTickAt != 0L && abs(position - expected) > SEEK_DETECTION_TOLERANCE_MS

        if (jumped && now - selfSeekAt > SEEK_DETECTION_TOLERANCE_MS && transportTracker.lastTrackId != null) {
            notifyCommand(COMMAND_SEEK_TO, position / MILLIS_PER_SECOND)
        }

        lastTickAt = now
        lastPositionMs = position

        val shuffle = mediaPlayerManager.isShufflePlayEnabled
        val repeatMode = mediaPlayerManager.repeatMode
        val modeChanged = shuffle != lastShuffle || repeatMode != lastRepeatMode
        lastShuffle = shuffle
        lastRepeatMode = repeatMode

        if (mediaPlayerManager.isPlaying || modeChanged) notifyState(EVENT_TIME_UPDATE)
    }

    private fun notifyCommand(name: String, seconds: Double? = null) {
        val payload = JSObject().put("name", name)
        if (seconds != null) payload.put("seconds", seconds)
        notifyListeners(EVENT_COMMAND, payload)
    }

    private fun notifyState(event: String, extra: JSObject? = null) {
        val payload = snapshot()
        extra?.keys()?.forEach { payload.put(it, extra.get(it)) }
        notifyListeners(event, payload)
    }

    // ----------------------------------------------------------------- state

    /**
     * The contract's `PlayerState`, plus the fields a native queue -- and now a native mode, and
     * radio/news -- add.
     *
     * `radioChannel`/`newsPlaying` are read from [MediaPlayerManager], not tracked here: both are
     * driven by [nl.teunschriks.mumamobile.service.androidauto.MediaLibrarySessionCallback], which
     * can change either from something this plugin never called -- Android Auto's browse tree, a
     * head unit's own button, Assistant. Reading them fresh on every snapshot is what lets the web
     * module notice a change it did not ask for, the same way it already notices a mode change
     * from outside the WebView (see `tick()`'s `modeChanged`).
     */
    private fun snapshot(): JSObject {
        val durationMs = mediaPlayerManager.playerDuration
        return JSObject()
            .put("status", playerStatusOf(mediaPlayerManager.playbackState, mediaPlayerManager.isPlaying, failed).wire)
            .put("position", mediaPlayerManager.playerPosition / MILLIS_PER_SECOND)
            .put("duration", durationMs / MILLIS_PER_SECOND)
            .put("trackId", mediaPlayerManager.currentMediaItem?.toTrack()?.id)
            .put("volume", mediaPlayerManager.volume.toDouble())
            .put("queueIndex", mediaPlayerManager.currentMediaItemIndex)
            .put("queueLength", mediaPlayerManager.mediaItemCount)
            .put("shuffle", mediaPlayerManager.isShufflePlayEnabled)
            .put("repeat", repeatModeWire(mediaPlayerManager.repeatMode))
            .put("radioChannel", mediaPlayerManager.currentRadioSlug)
            .put("stationSlug", mediaPlayerManager.currentStationSlug)
            .put("stationTitle", mediaPlayerManager.currentStationTitle)
            .put("newsPlaying", mediaPlayerManager.isNewsPlaying)
            .put("buffering", isBufferingOf(mediaPlayerManager.playbackState, mediaPlayerManager.playWhenReady))
    }

    /** `{active, jam_id, pin, qr_url, guest_playback, guests?}`, the names the web module reads. */
    private fun jamWire(jam: JamSnapshot): JSObject {
        val wire = JSObject()
            .put("active", jam.active)
            .put("jam_id", jam.jamId)
            .put("pin", jam.pin)
            .put("qr_url", jam.qrUrl)
            .put("guest_playback", jam.guestPlayback)
        jam.guests?.let { guests ->
            val list = org.json.JSONArray()
            guests.forEach { guest ->
                list.put(
                    JSObject()
                        .put("guest_id", guest.guestId)
                        .put("nickname", guest.nickname)
                        .put("joined_at", guest.joinedAt)
                )
            }
            wire.put("guests", list)
        }
        return wire
    }

    private fun queueSnapshot(): JSObject = JSObject()
        .put("index", mediaPlayerManager.currentMediaItemIndex)
        .put("length", mediaPlayerManager.mediaItemCount)
        .put("trackIds", org.json.JSONArray(mediaPlayerManager.playlist.map { it.toTrack().id }))

    // ------------------------------------------------------------------ plumbing

    private fun onMain(block: () -> Unit) {
        if (Looper.myLooper() == Looper.getMainLooper()) block() else main.post(block)
    }

    companion object {
        const val EVENT_TIME_UPDATE = "timeupdate"
        const val EVENT_DURATION_CHANGE = "durationchange"
        const val EVENT_PLAY = "play"
        const val EVENT_PAUSE = "pause"
        const val EVENT_ENDED = "ended"
        const val EVENT_ERROR = "error"
        const val EVENT_VOLUME_CHANGE = "volumechange"
        const val EVENT_BUFFERING = "buffering"
        const val EVENT_COMMAND = "command"
        const val EVENT_JAM_CHANGED = "jamChanged"

        const val COMMAND_NEXT = "next"
        const val COMMAND_PREVIOUS = "previous"
        const val COMMAND_PLAY = "play"
        const val COMMAND_PAUSE = "pause"
        const val COMMAND_SEEK_TO = "seekTo"
    }
}
