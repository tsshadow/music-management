/*
 * JamApi.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.service.jam

import com.google.gson.JsonParser
import java.io.IOException
import nl.teunschriks.mumamobile.api.muma.JamCommandsResponse
import nl.teunschriks.mumamobile.api.muma.JamInvite
import nl.teunschriks.mumamobile.api.muma.JamPatchRequest
import nl.teunschriks.mumamobile.api.muma.JamReport
import nl.teunschriks.mumamobile.api.muma.JamReportResponse
import nl.teunschriks.mumamobile.api.muma.JamStartRequest
import nl.teunschriks.mumamobile.api.muma.JamState
import nl.teunschriks.mumamobile.api.muma.MumaAPIDefinition
import retrofit2.Call
import retrofit2.Response

/**
 * The answer to one jam request, by what the caller does with it: use the body, stop the jam, or
 * try again later. Blocking calls; [JamController] makes them on an IO thread.
 */
sealed interface JamAnswer<out T> {
    /** 2xx with a body. */
    data class Ok<T>(val body: T) : JamAnswer<T>

    /** 204: nothing (no active jam, or an end that was already done). */
    data object Empty : JamAnswer<Nothing>

    /** 410: the jam has ended. */
    data object Gone : JamAnswer<Nothing>

    /** 409 or 404 with the server's `detail` (`already_active`, `not_host_device`, ...). */
    data class Refused(val code: Int, val detail: String?, val jamId: String?) : JamAnswer<Nothing>

    /** No answer, a 5xx or anything else: worth another try. */
    data class Failed(val reason: String) : JamAnswer<Nothing>
}

/** The jam endpoints [JamController] calls. An interface so the tests can answer by hand. */
interface JamApi {
    /** `POST /api/jams`: starts a jam with the host queue. */
    fun start(request: JamStartRequest): JamAnswer<JamState>

    /** `GET /api/jams/active`: the owner's active jam, if any. */
    fun active(deviceId: String): JamAnswer<JamState>

    /** `GET /api/jams/{id}/state`: the owner's view, with the guests. */
    fun state(jamId: String, since: Long?): JamAnswer<JamState>

    /** `PATCH /api/jams/{id}`: switches guest playback control. */
    fun patch(jamId: String, guestPlayback: Boolean): JamAnswer<JamState>

    /** `POST /api/jams/{id}/invite`: a new PIN and QR address. */
    fun invite(jamId: String): JamAnswer<JamInvite>

    /** `POST /api/jams/{id}/end`: ends the jam; an end that was already done is Ok too. */
    fun end(jamId: String): JamAnswer<Unit>

    /** `GET /api/jams/{id}/host/commands`: the commands after [after]. */
    fun commands(jamId: String, deviceId: String, after: Long): JamAnswer<JamCommandsResponse>

    /** `POST /api/jams/{id}/host/report`: the queue window, the playback and the applied commands. */
    fun report(jamId: String, report: JamReport): JamAnswer<JamReportResponse>
}

/** [JamApi] over the app's Retrofit client for music-manager, which sends the account key. */
class RetrofitJamApi(private val api: () -> MumaAPIDefinition) : JamApi {
    override fun start(request: JamStartRequest) = run { api().startJam(request) }
    override fun active(deviceId: String) = run { api().getActiveJam(deviceId) }
    override fun state(jamId: String, since: Long?) = run { api().getJamState(jamId, since) }
    override fun patch(jamId: String, guestPlayback: Boolean) = run { api().patchJam(jamId, JamPatchRequest(guestPlayback)) }
    override fun invite(jamId: String) = run { api().newJamInvite(jamId) }
    override fun end(jamId: String): JamAnswer<Unit> = when (val answer = run { api().endJam(jamId) }) {
        is JamAnswer.Ok -> JamAnswer.Ok(Unit)
        is JamAnswer.Empty -> JamAnswer.Ok(Unit)
        is JamAnswer.Gone -> JamAnswer.Ok(Unit)
        is JamAnswer.Refused -> answer
        is JamAnswer.Failed -> answer
    }
    override fun commands(jamId: String, deviceId: String, after: Long) = run { api().getJamCommands(jamId, deviceId, after) }
    override fun report(jamId: String, report: JamReport) = run { api().reportJam(jamId, report) }

    private fun <T> run(call: () -> Call<T>): JamAnswer<T> = try {
        answerOf(call().execute())
    } catch (failure: IOException) {
        JamAnswer.Failed(failure.javaClass.simpleName)
    } catch (@Suppress("TooGenericExceptionCaught") failure: RuntimeException) {
        // A malformed body or a missing key must not end the poll loop.
        JamAnswer.Failed(failure.javaClass.simpleName)
    }

    companion object {
        private const val HTTP_NO_CONTENT = 204
        private const val HTTP_NOT_FOUND = 404
        private const val HTTP_CONFLICT = 409
        private const val HTTP_GONE = 410

        /** Sorts a response into a [JamAnswer]. */
        fun <T> answerOf(response: Response<T>): JamAnswer<T> {
            val code = response.code()
            val body = response.body()
            return when {
                code == HTTP_NO_CONTENT -> JamAnswer.Empty
                response.isSuccessful && body != null -> JamAnswer.Ok(body)
                response.isSuccessful -> JamAnswer.Empty
                code == HTTP_GONE -> JamAnswer.Gone
                code == HTTP_CONFLICT || code == HTTP_NOT_FOUND -> refusal(code, response.errorBody()?.string())
                else -> JamAnswer.Failed("HTTP $code")
            }
        }

        /** Reads `detail` and `jam_id` from an error body such as `{"detail":"already_active","jam_id":"…"}`. */
        fun refusal(code: Int, body: String?): JamAnswer.Refused {
            if (body.isNullOrBlank()) return JamAnswer.Refused(code, null, null)
            return try {
                val json = JsonParser.parseString(body).asJsonObject
                val detailElement = json.get("detail")
                // FastAPI may nest the object: {"detail": {"detail": "already_active", "jam_id": …}}.
                val inner = if (detailElement != null && detailElement.isJsonObject) detailElement.asJsonObject else json
                val detail = inner.get("detail")?.takeIf { it.isJsonPrimitive }?.asString
                    ?: detailElement?.takeIf { it.isJsonPrimitive }?.asString
                val jamId = inner.get("jam_id")?.takeIf { it.isJsonPrimitive }?.asString
                JamAnswer.Refused(code, detail, jamId)
            } catch (@Suppress("TooGenericExceptionCaught") _: RuntimeException) {
                JamAnswer.Refused(code, null, null)
            }
        }
    }
}
