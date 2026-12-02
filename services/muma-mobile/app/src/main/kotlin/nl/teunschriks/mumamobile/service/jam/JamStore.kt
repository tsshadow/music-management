/*
 * JamStore.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.service.jam

import java.net.URI
import java.net.URISyntaxException
import java.util.UUID
import nl.teunschriks.mumamobile.util.Settings

/**
 * What [JamController] keeps across a restart of the service: the device id, and for the jam this
 * device hosts its id, the last command it applied and the last QR address the server gave.
 */
interface JamStore {
    /** A random id for this install, made on first use. */
    val deviceId: String

    /** The jam this device hosts, or "" for none. */
    var jamId: String

    /** The `seq` of the last command applied in [jamId]. */
    var lastSeq: Long

    /** The last `qr_url` of [jamId]; the server keeps only its hash. */
    var qrUrl: String
}

/** [JamStore] in the app's preferences. */
object SettingsJamStore : JamStore {
    override val deviceId: String
        get() {
            val stored = Settings.jamDeviceId
            if (stored.isNotBlank()) return stored
            val created = UUID.randomUUID().toString()
            Settings.jamDeviceId = created
            return created
        }

    override var jamId: String
        get() = Settings.jamId
        set(value) {
            Settings.jamId = value
        }

    override var lastSeq: Long
        get() = Settings.jamLastSeq.toLongOrNull() ?: 0L
        set(value) {
            Settings.jamLastSeq = value.toString()
        }

    override var qrUrl: String
        get() = Settings.jamQrUrl
        set(value) {
            Settings.jamQrUrl = value
        }
}

/** The addresses a guest types or scans, made from the server address the app uses. */
object JamAddress {

    /** `https://host[:port]` of [serverUrl], or null. The guest page lives at the root: `/jam`. */
    fun originOf(serverUrl: String?): String? {
        if (serverUrl.isNullOrBlank()) return null
        return try {
            val uri = URI(serverUrl.trim())
            val host = uri.host ?: return null
            val port = if (uri.port >= 0) ":${uri.port}" else ""
            "${uri.scheme ?: "https"}://$host$port"
        } catch (_: URISyntaxException) {
            null
        }
    }

    /** What the car shows under the code: `host/jam`. */
    fun displayOf(serverUrl: String?): String? = originOf(serverUrl)?.substringAfter("://")?.let { "$it/jam" }

    /**
     * A full QR address. The server answers a relative `/jam#t=…` when it does not know its own
     * address; the app completes it with the server address it uses.
     */
    fun completeQrUrl(qrUrl: String?, serverUrl: String?): String? {
        if (qrUrl.isNullOrBlank()) return null
        if (!qrUrl.startsWith("/")) return qrUrl
        val origin = originOf(serverUrl) ?: return qrUrl
        return origin + qrUrl
    }

    /** "482913" as "482 913", the way the car and the sheet show it. */
    fun spacedPin(pin: String): String = if (pin.length == PIN_LENGTH) pin.substring(0, HALF) + " " + pin.substring(HALF) else pin

    private const val PIN_LENGTH = 6
    private const val HALF = 3
}
