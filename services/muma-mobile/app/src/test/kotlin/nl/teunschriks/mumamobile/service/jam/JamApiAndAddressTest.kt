/*
 * JamApiAndAddressTest.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.service.jam

import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import org.amshove.kluent.shouldBeEqualTo
import org.junit.Test
import retrofit2.Response

/** How an answer is sorted, and the addresses the car and the QR code show. */
class JamApiAndAddressTest {

    private val json = "application/json".toMediaType()

    @Test
    fun `a 409 gives the detail and the jam id`() {
        RetrofitJamApi.refusal(409, """{"detail":"already_active","jam_id":"j1"}""") shouldBeEqualTo
            JamAnswer.Refused(409, "already_active", "j1")
    }

    @Test
    fun `a detail object nested by FastAPI is read too`() {
        RetrofitJamApi.refusal(409, """{"detail":{"detail":"already_active","jam_id":"j1"}}""") shouldBeEqualTo
            JamAnswer.Refused(409, "already_active", "j1")
    }

    @Test
    fun `an unreadable body still refuses`() {
        RetrofitJamApi.refusal(404, "not json") shouldBeEqualTo JamAnswer.Refused(404, null, null)
        RetrofitJamApi.refusal(404, null) shouldBeEqualTo JamAnswer.Refused(404, null, null)
    }

    @Test
    fun `status codes sort into what the controller does`() {
        RetrofitJamApi.answerOf(Response.success("x")) shouldBeEqualTo JamAnswer.Ok("x")
        RetrofitJamApi.answerOf(Response.success(204, null as String?)) shouldBeEqualTo JamAnswer.Empty
        RetrofitJamApi.answerOf(Response.error<String>(410, "{}".toResponseBody(json))) shouldBeEqualTo JamAnswer.Gone
        RetrofitJamApi.answerOf(Response.error<String>(409, """{"detail":"not_host_device"}""".toResponseBody(json))) shouldBeEqualTo
            JamAnswer.Refused(409, "not_host_device", null)
        RetrofitJamApi.answerOf(Response.error<String>(502, "".toResponseBody(json))) shouldBeEqualTo JamAnswer.Failed("HTTP 502")
    }

    @Test
    fun `the car shows the host and the jam path`() {
        JamAddress.displayOf("https://music.example.com/") shouldBeEqualTo "music.example.com/jam"
        JamAddress.displayOf("https://music.example.com:8443/muma") shouldBeEqualTo "music.example.com:8443/jam"
        JamAddress.displayOf(null) shouldBeEqualTo null
    }

    @Test
    fun `a relative QR address is completed with the server address`() {
        JamAddress.completeQrUrl("/jam#t=abc", "https://music.example.com/x") shouldBeEqualTo "https://music.example.com/jam#t=abc"
        JamAddress.completeQrUrl("https://other.example.com/jam#t=abc", "https://music.example.com") shouldBeEqualTo
            "https://other.example.com/jam#t=abc"
        JamAddress.completeQrUrl(null, "https://music.example.com") shouldBeEqualTo null
    }

    @Test
    fun `the PIN is shown in two groups of three`() {
        JamAddress.spacedPin("482913") shouldBeEqualTo "482 913"
        JamAddress.spacedPin("12") shouldBeEqualTo "12"
    }
}
