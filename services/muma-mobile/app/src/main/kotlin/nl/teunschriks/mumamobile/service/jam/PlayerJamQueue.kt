/*
 * PlayerJamQueue.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.service.jam

import android.os.Bundle
import androidx.media3.common.MediaItem
import androidx.media3.common.Player
import java.util.IdentityHashMap
import nl.teunschriks.mumamobile.api.muma.JamCommandSong
import nl.teunschriks.mumamobile.api.muma.JamQueueItem
import nl.teunschriks.mumamobile.data.ActiveServerProvider
import nl.teunschriks.mumamobile.domain.Track
import nl.teunschriks.mumamobile.util.toMediaItem
import nl.teunschriks.mumamobile.util.toTrack

/**
 * [JamQueue] on the service's Media3 player. Main thread only, as every [Player] call.
 *
 * ### Where an occurrence id lives
 *
 * In the item's metadata extras ([EXTRA_OCCURRENCE], with [EXTRA_GUEST] for a guest's song), so it
 * travels with the item when the queue is reordered. An item that is not playing gets the id
 * through `replaceMediaItem` with a copy that has its own extras bundle. The playing item is never
 * replaced: Media3 keeps playing through a replace only when the media source can update in place,
 * and a hiccup in the music is worse than a side table. Its id goes into [playingIds], keyed by the
 * item instance, and stays there while that instance is in the queue (a Previous makes it an
 * upcoming item again with the same id). [JamReportWindow.of] drops a repeated id.
 *
 * A copy also matters for a second reason: `Track.toMediaItem` hands out one cached instance per
 * track, so two copies of a song can be the same object, and an id written into its shared bundle
 * would land on both.
 */
class PlayerJamQueue(private val player: Player) : JamQueue {

    override val size: Int get() = player.mediaItemCount

    override val currentIndex: Int get() = if (player.mediaItemCount == 0) -1 else player.currentMediaItemIndex

    override val isPlaying: Boolean get() = player.isPlaying

    override val isStopped: Boolean
        get() = player.mediaItemCount == 0 ||
            player.playbackState == Player.STATE_IDLE ||
            player.playbackState == Player.STATE_ENDED

    override val positionMs: Long get() = player.currentPosition.coerceAtLeast(0)

    override fun entryAt(index: Int): JamEntry {
        val item = player.getMediaItemAt(index)
        val extras = item.mediaMetadata.extras
        val stored = extras?.takeIf { it.containsKey(EXTRA_OCCURRENCE) }?.getLong(EXTRA_OCCURRENCE)
        val occurrence = stored ?: playingIds[item]
        return JamEntry(
            key = item,
            occurrence = occurrence,
            isGuest = extras?.getBoolean(EXTRA_GUEST, false) == true,
            item = queueItemOf(item)
        )
    }

    override fun insertGuestSong(index: Int, song: JamCommandSong) {
        player.addMediaItem(index.coerceIn(0, player.mediaItemCount), guestItem(song))
        // A guest who adds to a queue that had ended expects to hear it.
        if (player.mediaItemCount == 1) player.prepare()
    }

    override fun removeAt(index: Int) = player.removeMediaItem(index)

    override fun skipToNext() = player.seekToNextMediaItem()

    override fun skipToPrevious() = player.seekToPreviousMediaItem()

    override fun play() {
        if (player.playbackState == Player.STATE_IDLE) player.prepare()
        player.play()
    }

    override fun pause() = player.pause()

    override fun setOccurrence(index: Int, occurrence: Long) {
        val item = player.getMediaItemAt(index)
        if (index == currentIndex) {
            playingIds[item] = occurrence
            return
        }
        player.replaceMediaItem(index, withExtras(item) { putLong(EXTRA_OCCURRENCE, occurrence) })
    }

    /** Forgets ids of instances that left the queue. */
    fun prune() {
        if (playingIds.isEmpty()) return
        val present = IdentityHashMap<MediaItem, Boolean>()
        for (index in 0 until player.mediaItemCount) present[player.getMediaItemAt(index)] = true
        playingIds.keys.retainAll { present.containsKey(it) }
    }

    companion object {
        /** The occurrence id of a queue item, in its metadata extras. */
        const val EXTRA_OCCURRENCE = "jam_occurrence"

        /** True for an item a guest added. */
        const val EXTRA_GUEST = "jam_guest"

        /** The nickname of the guest who added the item. */
        const val EXTRA_ADDED_BY = "jam_added_by"

        // Shared by every PlayerJamQueue, because the service creates a new one per poll and the
        // player outlives it; IdentityHashMap so two equal items stay two entries.
        private val playingIds = IdentityHashMap<MediaItem, Long>()

        /** Forgets every id kept beside the player; when a jam ends. */
        fun clearPlayingIds() = playingIds.clear()

        /** The `QueueItem` the server gets for [item]. */
        fun queueItemOf(item: MediaItem): JamQueueItem {
            val track = item.toTrack()
            return JamQueueItem(
                lmsTrackId = track.id,
                title = item.mediaMetadata.title?.toString() ?: track.title,
                artist = item.mediaMetadata.artist?.toString() ?: track.artist,
                album = item.mediaMetadata.albumTitle?.toString() ?: track.album,
                duration = track.duration,
                coverArt = track.coverArt
            )
        }

        /** A new item for a guest's song, with a bundle of its own. */
        fun guestItem(song: JamCommandSong): MediaItem {
            val track = Track(
                id = song.lmsTrackId,
                serverId = ActiveServerProvider.getActiveServerId(),
                title = song.title,
                album = song.album,
                artist = song.artist,
                coverArt = song.coverArt,
                duration = song.duration
            )
            return withExtras(track.toMediaItem()) {
                putLong(EXTRA_OCCURRENCE, song.occurrence)
                putBoolean(EXTRA_GUEST, true)
                song.addedBy?.let { putString(EXTRA_ADDED_BY, it) }
            }
        }

        private fun withExtras(item: MediaItem, change: Bundle.() -> Unit): MediaItem {
            val extras = Bundle(item.mediaMetadata.extras ?: Bundle()).apply(change)
            return item.buildUpon()
                .setMediaMetadata(item.mediaMetadata.buildUpon().setExtras(extras).build())
                .build()
        }
    }
}
