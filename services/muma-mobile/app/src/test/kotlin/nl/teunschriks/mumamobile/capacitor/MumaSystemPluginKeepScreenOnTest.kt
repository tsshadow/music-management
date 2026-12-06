/*
 * MumaSystemPluginKeepScreenOnTest.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.capacitor

import com.getcapacitor.PluginCall
import io.mockk.every
import io.mockk.mockk
import io.mockk.verify
import nl.teunschriks.mumamobile.app.UApp
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

/**
 * [MumaSystemPlugin.setKeepScreenOn] without a running activity.
 *
 * Built directly rather than through a `BridgeActivity`, so [MumaSystemPlugin.getActivity] has
 * nothing to answer with -- the same shortcut `switchToLegacyUi` and `openLegacySettings` already
 * rely on for their own "no activity" branch. Whether the flags actually reach the window is out of
 * reach of a JVM test.
 */
@RunWith(RobolectricTestRunner::class)
@Config(application = UApp::class, manifest = Config.NONE)
class MumaSystemPluginKeepScreenOnTest {

    @Test
    fun `setKeepScreenOn rejects without a running activity`() {
        val plugin = MumaSystemPlugin()
        val call = mockk<PluginCall>(relaxed = true)
        every { call.getBoolean("showWhenLocked") } returns true
        every { call.getBoolean("turnScreenOn") } returns true

        plugin.setKeepScreenOn(call)

        verify { call.reject("no activity") }
    }
}
