package nl.teunschriks.mumamobile.api.muma

import com.google.gson.Gson
import org.amshove.kluent.shouldBeEqualTo
import org.amshove.kluent.shouldBeNull
import org.junit.Test

/**
 * `GET /api/feeds` as the car reads it (docs/designs/custom-daily-mixes/technical.md). The
 * per-listener fields are pinned here by their wire names, and a listing from a server older
 * than per-listener mixes must still parse, with those fields null.
 */
class FeedModelsTest {

    private val gson = Gson()

    @Test
    fun `a listing without the per-listener fields still parses`() {
        val listing = gson.fromJson(
            """{"feeds": [{"slug": "daily-mix-soft", "size": 100, "window_days": null,
                           "title": "Zachter", "subtitle": "Rustig"}]}""",
            MumaFeedList::class.java
        )

        val feed = listing.feeds.single()
        feed.slug shouldBeEqualTo "daily-mix-soft"
        feed.title shouldBeEqualTo "Zachter"
        feed.editable.shouldBeNull()
        feed.position.shouldBeNull()
        feed.kind.shouldBeNull()
        feed.params.shouldBeNull()
        listing.limit.shouldBeNull()
    }

    @Test
    fun `a listener's mix reads its kind, name, position, params and defaults`() {
        val listing = gson.fromJson(
            """{"feeds": [{"slug": "mix-17", "size": 100, "window_days": null,
                           "title": "Zachter", "subtitle": "0–40 hardheid", "kind": "band",
                           "name": "Zachter", "position": 0, "editable": true,
                           "params": {"hardness_min": 0, "hardness_max": 40},
                           "defaults": {"hardness_min": 0, "hardness_max": 50,
                                        "pools": ["loved", "unheard"]}}],
               "limit": 10}""",
            MumaFeedList::class.java
        )

        val feed = listing.feeds.single()
        feed.slug shouldBeEqualTo "mix-17"
        feed.kind shouldBeEqualTo "band"
        feed.name shouldBeEqualTo "Zachter"
        feed.position shouldBeEqualTo 0
        feed.editable shouldBeEqualTo true
        feed.params!!.get("hardness_max").asInt shouldBeEqualTo 40
        feed.defaults!!.getAsJsonArray("pools").size() shouldBeEqualTo 2
        listing.limit shouldBeEqualTo 10
    }

    @Test
    fun `a built-in entry says it is not editable and has no position`() {
        val feed = gson.fromJson(
            """{"slug": "daily-mix", "kind": null, "name": null, "position": null, "editable": false}""",
            MumaFeedInfo::class.java
        )

        feed.editable shouldBeEqualTo false
        feed.position.shouldBeNull()
    }
}
