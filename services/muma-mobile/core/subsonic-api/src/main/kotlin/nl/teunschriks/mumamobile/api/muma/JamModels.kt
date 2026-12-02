package nl.teunschriks.mumamobile.api.muma

import com.google.gson.annotations.SerializedName

/*
 * The jam API as the host device sees it (docs/designs/jam/technical.md, "API Contract").
 * Field names follow the server's JSON; Gson leaves a null field out of a request body.
 */

/** One song of the host queue, as the host device knows it (`QueueItem`). */
data class JamQueueItem(
    /** Null for a song the server has not seen yet; the report answer gives it one. */
    val occurrence: Long? = null,
    @SerializedName("lms_track_id") val lmsTrackId: String = "",
    @SerializedName("track_uid") val trackUid: String? = null,
    val title: String? = null,
    val artist: String? = null,
    val album: String? = null,
    /** Seconds. */
    val duration: Int? = null,
    @SerializedName("cover_art") val coverArt: String? = null
)

/** `POST /api/jams`. */
data class JamStartRequest(
    @SerializedName("device_id") val deviceId: String,
    @SerializedName("device_name") val deviceName: String,
    val queue: List<JamQueueItem>,
    @SerializedName("current_index") val currentIndex: Int,
    @SerializedName("guest_playback") val guestPlayback: Boolean? = null
)

/** `PATCH /api/jams/{id}`. */
data class JamPatchRequest(
    @SerializedName("guest_playback") val guestPlayback: Boolean
)

/** A guest, as the owner sees it. */
data class JamGuest(
    @SerializedName("guest_id") val guestId: String = "",
    val nickname: String = "",
    @SerializedName("joined_at") val joinedAt: String? = null
)

/**
 * The jam's state as the owner gets it. Only the fields the app uses are read; the queue and the
 * playback are the host's own, so the app takes them from its player instead.
 */
data class JamState(
    @SerializedName("jam_id") val jamId: String = "",
    val revision: Long = 0,
    /** `active` or `ended`. */
    val status: String = "active",
    @SerializedName("ended_reason") val endedReason: String? = null,
    @SerializedName("guest_playback") val guestPlayback: Boolean = true,
    @SerializedName("host_online") val hostOnline: Boolean = true,
    @SerializedName("host_device_name") val hostDeviceName: String? = null,
    val guests: List<JamGuest>? = null,
    val pin: String? = null,
    /** Only in the answers of `POST /api/jams` and `POST …/invite`; null in every other state. */
    @SerializedName("qr_url") val qrUrl: String? = null,
    /** Only in the answer of `GET /api/jams/active`. */
    @SerializedName("is_host_device") val isHostDevice: Boolean? = null
)

/** `POST /api/jams/{id}/invite`. */
data class JamInvite(
    val pin: String = "",
    @SerializedName("qr_url") val qrUrl: String? = null
)

/** The song an `add` command carries. */
data class JamCommandSong(
    val occurrence: Long = 0,
    @SerializedName("lms_track_id") val lmsTrackId: String = "",
    @SerializedName("track_uid") val trackUid: String? = null,
    val title: String? = null,
    val artist: String? = null,
    val album: String? = null,
    val duration: Int? = null,
    @SerializedName("cover_art") val coverArt: String? = null,
    @SerializedName("added_by") val addedBy: String? = null
)

/** One command, as the host device gets it. */
data class JamCommand(
    val seq: Long = 0,
    /** play, pause, next, previous, add or remove. */
    val kind: String = "",
    @SerializedName("target_occurrence") val targetOccurrence: Long? = null,
    val song: JamCommandSong? = null
)

/** `GET /api/jams/{id}/host/commands`. */
data class JamCommandsResponse(
    val commands: List<JamCommand> = emptyList(),
    val status: String = "active"
)

/** The result of one applied command. */
data class JamApplied(
    val seq: Long,
    /** ok, stale or failed. */
    val result: String
)

/** `POST /api/jams/{id}/host/report`. */
data class JamReport(
    @SerializedName("device_id") val deviceId: String,
    val applied: List<JamApplied>,
    @SerializedName("queue_offset") val queueOffset: Int = 0,
    /** The current song first, then at most 99 next songs. */
    val queue: List<JamQueueItem>,
    /** playing, paused or stopped. */
    val status: String,
    @SerializedName("position_ms") val positionMs: Long
)

/** The answer to a report: one occurrence id per reported queue item, in the same order. */
data class JamReportResponse(
    val revision: Long = 0,
    val occurrences: List<Long> = emptyList()
)
