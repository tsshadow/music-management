/*
 * MediaLibraryBase.kt
 * Copyright (C) 2009-2025 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.service.androidauto

import android.net.Uri
import androidx.media3.common.MediaItem
import androidx.media3.common.MediaMetadata.MEDIA_TYPE_FOLDER_MIXED
import androidx.media3.common.Player
import androidx.media3.common.util.UnstableApi
import androidx.media3.session.LibraryResult
import com.google.common.collect.ImmutableList
import com.google.common.util.concurrent.Futures
import com.google.common.util.concurrent.ListenableFuture
import nl.teunschriks.mumamobile.R
import nl.teunschriks.mumamobile.app.UApp
import nl.teunschriks.mumamobile.data.ActiveServerProvider
import nl.teunschriks.mumamobile.service.FeedRepository
import nl.teunschriks.mumamobile.util.buildMediaItem
import org.koin.java.KoinJavaComponent.inject
import timber.log.Timber

/**
 * @class MediaLibraryBase
 * @brief Provides a base class for media library components.
 *
 * This abstract class defines shared constants and utility methods used across
 * different media library handlers. It acts as a foundation for managing
 * media browsing, playback, and data retrieval in the Android Auto media session.
 *
 * @details
 * - Stores predefined media constants (e.g., media categories, genres, and commands).
 * - Provides a utility method for executing functions with error handling.
 * - Defines standardized display limits for long media lists.
 *
 * @note This class should be extended by other media-related classes to ensure consistency
 * in handling media identifiers and playback operations.
 */
abstract class MediaLibraryBase protected constructor() {
    protected val activeServerProvider: ActiveServerProvider by inject(
        ActiveServerProvider::class.java
    )
    protected val musicFolderId get() = activeServerProvider.getActiveServer().musicFolderId

    @UnstableApi
    protected fun emptyResult(
        reason: String
    ): ListenableFuture<LibraryResult<ImmutableList<MediaItem>>> {
        Timber.w("loadChildren(): %s", reason)
        return Futures.immediateFuture(itemListResult(emptyList()))
    }

    /**
     * A browse level, together with the layout Android Auto should draw it in.
     *
     * Every level used to answer with `null` params, which leaves the car on its own default of a
     * text list -- including for the levels whose items carry cover art. Going through here means
     * a level cannot forget to say.
     */
    @UnstableApi
    protected fun itemListResult(
        items: List<MediaItem>
    ): LibraryResult<ImmutableList<MediaItem>> = LibraryResult.ofItemList(ImmutableList.copyOf(items), contentStyleParams(items))

    companion object {
        fun <T> callWithErrorHandling(function: () -> T): T? {
            // TODO Implement better error handling
            return try {
                function()
            } catch (all: Exception) {
                Timber.i(all)
                null
            }
        }

        internal const val MAX_PAGE_SIZE = 500
        internal const val DEFAULT_PAGE_SIZE = 50

        internal const val INDEX_ID = 1
        internal const val INDEX_NAME = 2
        internal const val INDEX_SONG_ID = 3
        internal const val INDEX_ALBUM_ID = 1
        internal const val INDEX_ALBUM_NAME = 2
        internal const val INDEX_PLAYLIST_ID = 1
        internal const val INDEX_PLAYLIST_NAME = 2
        internal const val INDEX_LENGTH = 1
        internal const val INDEX_SORT = 2

        fun Player.setNextRepeatMode() {
            repeatMode =
                when (repeatMode) {
                    Player.REPEAT_MODE_OFF -> Player.REPEAT_MODE_ALL
                    Player.REPEAT_MODE_ALL -> Player.REPEAT_MODE_ONE
                    else -> Player.REPEAT_MODE_OFF
                }
        }

        internal const val MEDIA_ROOT_ID = "MEDIA_ROOT_ID"
        internal const val MEDIA_HOME_ID = "MEDIA_HOME_ID"
        internal const val MEDIA_ALBUM_ID = "MEDIA_ALBUM_ID"
        internal const val MEDIA_ALBUM_PAGE_ID = "MEDIA_ALBUM_PAGE_ID"
        internal const val MEDIA_ALBUM_NEWEST_ID = "MEDIA_ALBUM_NEWEST_ID"
        internal const val MEDIA_ALBUM_RECENT_ID = "MEDIA_ALBUM_RECENT_ID"
        internal const val MEDIA_ALBUM_FREQUENT_ID = "MEDIA_ALBUM_FREQUENT_ID"
        internal const val MEDIA_ALBUM_RANDOM_ID = "MEDIA_ALBUM_RANDOM_ID"
        internal const val MEDIA_ALBUM_STARRED_ID = "MEDIA_ALBUM_STARRED_ID"
        internal const val MEDIA_SONG_RANDOM_ID = "MEDIA_SONG_RANDOM_ID"
        internal const val MEDIA_SONG_RECENT = "MEDIA_SONG_RECENT"
        internal const val MEDIA_SONG_STARRED_ID = "MEDIA_SONG_STARRED_ID"
        internal const val MEDIA_ARTIST_ID = "MEDIA_ARTIST_ID"
        internal const val MEDIA_LIBRARY_ID = "MEDIA_LIBRARY_ID"

        // The four root tabs. Android Auto draws at most four; everything past the fourth used
        // to end up behind a "More" tab, which is where the daily mixes, the radar, radio, news
        // and Favorites all sat while the root had nine entries. Start holds what the car opens
        // the app for; Songs and Sets are the phone's Browse grid per mode; Library is the part
        // that does not depend on the mode.
        internal const val MEDIA_START_ID = "MEDIA_START_ID"

        // The running jam, above the four tabs while one runs (docs/designs/jam/): its code and
        // the address a guest types. Browsable, as Android Auto draws root children as tabs only
        // when all of them are browsable; it holds one row with the guest count.
        internal const val MEDIA_JAM_ID = "MEDIA_JAM_ID"
        internal const val MEDIA_JAM_INFO_ID = "MEDIA_JAM_INFO_ID"
        internal const val MEDIA_SONGS_ID = "MEDIA_SONGS_ID"
        internal const val MEDIA_SETS_ID = "MEDIA_SETS_ID"
        internal const val MEDIA_FAVORITE_GENRES_SETS_ID = "MEDIA_FAVORITE_GENRES_SETS_ID"
        internal const val MEDIA_FAVORITE_PLAYLISTS_SETS_ID = "MEDIA_FAVORITE_PLAYLISTS_SETS_ID"

        internal const val MEDIA_FAVORITES_ID = "MEDIA_FAVORITES_ID"
        internal const val MEDIA_FAVORITE_GENRES_ID = "MEDIA_FAVORITE_GENRES_ID"
        internal const val MEDIA_FAVORITE_PLAYLISTS_ID = "MEDIA_FAVORITE_PLAYLISTS_ID"
        internal const val MEDIA_ALBUM_BY_YEAR_ID = "MEDIA_ALBUM_BY_YEAR_ID"
        internal const val MEDIA_PLAYLIST_ID = "MEDIA_PLAYLIST_ID"
        internal const val MEDIA_SHARE_ID = "MEDIA_SHARE_ID"
        internal const val MEDIA_BOOKMARK_ID = "MEDIA_BOOKMARK_ID"
        internal const val MEDIA_ALBUM_ITEM = "MEDIA_ALBUM_ITEM"
        internal const val MEDIA_PLAYLIST_SONG_ITEM = "MEDIA_PLAYLIST_SONG_ITEM"
        internal const val MEDIA_PLAYLIST_ITEM = "MEDIA_PLAYLIST_ITEM"
        internal const val MEDIA_ARTIST_ITEM = "MEDIA_ARTIST_ITEM"
        internal const val MEDIA_ARTIST_SECTION = "MEDIA_ARTIST_SECTION"
        internal const val MEDIA_ALBUM_SONG_ITEM = "MEDIA_ALBUM_SONG_ITEM"
        internal const val MEDIA_SONG_STARRED_ITEM = "MEDIA_SONG_STARRED_ITEM"
        internal const val MEDIA_SONG_RANDOM_ITEM = "MEDIA_SONG_RANDOM_ITEM"
        internal const val MEDIA_SHARE_ITEM = "MEDIA_SHARE_ITEM"
        internal const val MEDIA_SHARE_SONG_ITEM = "MEDIA_SHARE_SONG_ITEM"
        internal const val MEDIA_BOOKMARK_ITEM = "MEDIA_BOOKMARK_ITEM"
        internal const val MEDIA_SEARCH_SONG_ITEM = "MEDIA_SEARCH_SONG_ITEM"

        // Radio (beta): a browsable list of channels, each of which is playable.
        // A playable id is "MEDIA_RADIO_ITEM|<channel slug>".
        internal const val MEDIA_RADIO_ID = "MEDIA_RADIO_ID"
        internal const val MEDIA_RADIO_ITEM = "MEDIA_RADIO_ITEM"

        // Live stations from outside MuMa, each of which is playable.
        // A playable id is "MEDIA_STATION_ITEM|<station slug>".
        internal const val MEDIA_STATION_ID = "MEDIA_STATION_ID"
        internal const val MEDIA_STATION_ITEM = "MEDIA_STATION_ITEM"

        // A playable id is "MEDIA_NEWS_ITEM|<bulletin id>".
        internal const val MEDIA_NEWS_ID = "MEDIA_NEWS_ID"
        internal const val MEDIA_NEWS_ITEM = "MEDIA_NEWS_ITEM"

        // Personalized feeds. Browsable as "MEDIA_FEED_ID|<slug>", one playable track as
        // "MEDIA_FEED_ITEM|<slug>|<song id>". The slug travels in the id because that is the
        // only thing that comes back on a tap: Android Auto drops a command's own extras.
        internal const val MEDIA_FEED_ID = "MEDIA_FEED_ID"
        internal const val MEDIA_FEED_ITEM = "MEDIA_FEED_ITEM"

        // The "Daily mixes" folder: the listener's own mixes plus the classic one last,
        // browsable as "MEDIA_DAILY_MIXES_ID". Each child is still a plain "MEDIA_FEED_ID|<slug>"
        // leaf, so nothing about playback changes -- only where the car finds them.
        internal const val MEDIA_DAILY_MIXES_ID = "MEDIA_DAILY_MIXES_ID"

        // The feeds MuMa serves. Aliased from the repository rather than spelled again: the
        // phone's home screen names the same slugs, and a second copy of an API path drifts.
        internal const val FEED_RELEASE_RADAR = FeedRepository.RELEASE_RADAR

        // Browse by BPM (issue #140, docs/designs/android-auto-bpm/). "MEDIA_BPM_LIST" is the folder
        // of tempo rows under the Songs tab, "MEDIA_BPM_TRACKS|<key>" one row's list (and its
        // "Alles afspelen"), "MEDIA_BPM_ITEM|<key>|<song id>" one track in it. The key is a
        // [nl.teunschriks.mumamobile.service.BpmBucket.key]: "150", "210+".
        internal const val MEDIA_BPM_LIST = "MEDIA_BPM_LIST"
        internal const val MEDIA_BPM_TRACKS = "MEDIA_BPM_TRACKS"
        internal const val MEDIA_BPM_ITEM = "MEDIA_BPM_ITEM"

        // Tag browsing, one shape for every kind of tag. See [TagQuery] for the id grammar:
        // "<action>|<length>|<type>|<value>|<year>|<sort>".
        //   MEDIA_TAG_LIST|<length>|<type>          the tags of one type (genres, labels, ...)
        //   MEDIA_TAG_TRACKS|...                     one tag's folder: play rows, years, tracks
        //   MEDIA_TAG_YEARS|<length>|<type>|<value>  the years under one tag
        //   MEDIA_TAG_PLAY|...                       playable: the whole list, fetched on tap
        //   MEDIA_LINEUP_LIST|<length>               the festival lineups; rows are tag folders
        //                                            of type LINEUP
        internal const val MEDIA_TAG_LIST = "MEDIA_TAG_LIST"
        internal const val MEDIA_TAG_TRACKS = "MEDIA_TAG_TRACKS"
        internal const val MEDIA_TAG_YEARS = "MEDIA_TAG_YEARS"
        internal const val MEDIA_TAG_PLAY = "MEDIA_TAG_PLAY"
        internal const val MEDIA_LINEUP_LIST = "MEDIA_LINEUP_LIST"

        // A preset (MuMa dynamic playlist) by its server id: "MEDIA_PRESET|<id>" is the folder,
        // "MEDIA_PRESET_PLAY|<id>|<sort>" plays it whole, in its own order or a given one.
        internal const val MEDIA_PRESET = "MEDIA_PRESET"
        internal const val MEDIA_PRESET_PLAY = "MEDIA_PRESET_PLAY"

        // Currently the display limit for long lists is 100 items
        internal const val DISPLAY_LIMIT = 100
        internal const val SEARCH_LIMIT = 10

        // List of available custom SessionCommands
        const val PLAY_COMMAND = "play "
    }
}

// Media item extensions
fun MutableList<MediaItem>.addPlayAllItem(mediaId: String) {
    this.add(
        R.string.select_album_play_all,
        mediaId,
        null,
        false
    )
}

fun MutableList<MediaItem>.add(
    resId: Int,
    mediaId: String,
    groupNameId: Int? = null,
    isBrowsable: Boolean = true,
    mediaType: Int = MEDIA_TYPE_FOLDER_MIXED,
    imageUri: Uri? = null
) {
    val context = UApp.applicationContext()
    add(
        title = context.getString(resId),
        mediaId = mediaId,
        groupNameId = groupNameId,
        isBrowsable = isBrowsable,
        mediaType = mediaType,
        imageUri = imageUri
    )
}

/**
 * Adds one browse row titled [title]. [subtitle] is the second line the car shows under it;
 * null leaves it empty.
 */
fun MutableList<MediaItem>.add(
    title: String,
    mediaId: String,
    groupNameId: Int? = null,
    isBrowsable: Boolean = true,
    mediaType: Int = MEDIA_TYPE_FOLDER_MIXED,
    imageUri: Uri? = null,
    subtitle: String? = null
) {
    val applicationContext = UApp.applicationContext()

    val mediaItem = buildMediaItem(
        title,
        mediaId,
        isPlayable = !isBrowsable,
        isBrowsable = isBrowsable,
        imageUri = imageUri,
        group = if (groupNameId != null) {
            applicationContext.getString(groupNameId)
        } else {
            null
        },
        mediaType = mediaType,
        subtitle = subtitle
    )

    this.add(mediaItem)
}
