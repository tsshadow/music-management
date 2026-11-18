/*
 * FeedRepositoryTest.kt
 * Copyright (C) 2009-2026 Ultrasonic developers
 *
 * Distributed under terms of the GNU GPLv3 license.
 */

package nl.teunschriks.mumamobile.service

import io.mockk.every
import io.mockk.mockk
import io.mockk.verify
import nl.teunschriks.mumamobile.api.muma.MumaAPIDefinition
import nl.teunschriks.mumamobile.api.muma.MumaFeed
import nl.teunschriks.mumamobile.api.muma.MumaFeedInfo
import nl.teunschriks.mumamobile.api.muma.MumaFeedList
import nl.teunschriks.mumamobile.api.muma.MumaFeedTrack
import nl.teunschriks.mumamobile.domain.MusicDirectory
import nl.teunschriks.mumamobile.domain.Track
import org.amshove.kluent.`should be empty`
import org.amshove.kluent.`should be equal to`
import org.junit.Test
import retrofit2.Call
import retrofit2.Response

/**
 * Turning one feed into playable tracks.
 *
 * Two round trips have to happen in the right order and nothing may re-sort what comes back:
 * MuMa's order *is* the feed -- a genre quota, an artist cap and release date descending -- and
 * a client that sorted it again would quietly hand back a different product.
 *
 * The rest of these tests are about the failure shapes. A feed that cannot be fetched must not
 * be remembered as empty, because "nothing was released this week" and "the network was down"
 * look identical in the car and only one of them should still be true a minute later.
 */
class FeedRepositoryTest {

    private val api: MumaAPIDefinition = mockk()
    private val musicService: MusicService = mockk()
    private var day = "2026-09-10"
    private var server = 1
    private var now = 0L

    private val repository = FeedRepository({ api }, { musicService }, { day }, { server }, { now })

    private fun feedOf(vararg paths: String, state: String = "ok") = MumaFeed(
        slug = "release-radar",
        state = state,
        tracks = paths.map { MumaFeedTrack(title = it, artist = "Someone", libraryPath = it) }
    )

    private fun answering(feed: MumaFeed?) {
        val call: Call<MumaFeed> = mockk()
        every { call.execute() } returns Response.success(feed)
        every { api.getFeed(any(), any(), any()) } returns call
    }

    private fun resolving(vararg tracks: Track) {
        val directory = MusicDirectory()
        directory.addAll(tracks.toList())
        every { musicService.getSongsByPath(any()) } returns directory
    }

    @Test
    fun `the feed is resolved to songs by its library paths`() {
        answering(feedOf("EPs/Label/01.mp3", "EPs/Label/02.mp3"))
        resolving(Track(id = "7"), Track(id = "8"))

        repository.tracksFor("release-radar").map { it.id } `should be equal to` listOf("7", "8")

        verify { musicService.getSongsByPath(listOf("EPs/Label/01.mp3", "EPs/Label/02.mp3")) }
    }

    @Test
    fun `a feed longer than one getSongsByPath call is resolved in chunks, in order`() {
        // The server accepts at most 100 paths per call; the feed length is a server setting
        // that goes up to 200 (docs/designs/feed-length/technical.md).
        val paths = (0 until 150).map { "t$it.mp3" }
        answering(feedOf(*paths.toTypedArray()))
        val first = MusicDirectory().apply { addAll(paths.take(100).map { Track(id = it) }) }
        val second = MusicDirectory().apply { addAll(paths.drop(100).map { Track(id = it) }) }
        every { musicService.getSongsByPath(paths.take(100)) } returns first
        every { musicService.getSongsByPath(paths.drop(100)) } returns second

        repository.tracksFor("daily-mix").map { it.id } `should be equal to` paths

        verify(exactly = 1) { musicService.getSongsByPath(paths.take(100)) }
        verify(exactly = 1) { musicService.getSongsByPath(paths.drop(100)) }
    }

    @Test
    fun `the server's order is kept, never re-sorted`() {
        // The server answers in the order it was asked, so whatever comes back is already the
        // ranking. Sorting here by anything at all would replace the feed with a different one.
        answering(feedOf("a.mp3", "b.mp3", "c.mp3"))
        resolving(Track(id = "3"), Track(id = "1"), Track(id = "2"))

        repository.tracksFor("release-radar").map { it.id } `should be equal to` listOf("3", "1", "2")
    }

    @Test
    fun `a track the server does not have simply drops out`() {
        // Three paths in, two songs back. The two libraries are allowed to differ and a shorter
        // feed is a better answer than a hole in the queue.
        answering(feedOf("a.mp3", "b.mp3", "c.mp3"))
        resolving(Track(id = "1"), Track(id = "2"))

        repository.tracksFor("release-radar").size `should be equal to` 2
    }

    @Test
    fun `a short answer is handed over but not remembered`() {
        // The server is usually mid-scan and will have the rest in a minute. Cached, the folder
        // would stay short until tomorrow for a reason that lasted seconds.
        answering(feedOf("a.mp3", "b.mp3"))
        resolving(Track(id = "1"))
        repository.tracksFor("release-radar").size `should be equal to` 1

        resolving(Track(id = "1"), Track(id = "2"))
        repository.tracksFor("release-radar").size `should be equal to` 2
    }

    @Test
    fun `a complete feed for another server is fetched again`() {
        // Switching accounts or servers while the playback service stays alive would otherwise
        // show the previous listener's recommendations, carrying the previous server's ids --
        // which resolve to different music, or to nothing.
        answering(feedOf("a.mp3"))
        resolving(Track(id = "1"))
        repository.tracksFor("release-radar")

        server = 2
        repository.tracksFor("release-radar")

        verify(exactly = 2) { api.getFeed(any(), any(), any()) }
    }

    @Test
    fun `an empty feed never asks the server to resolve nothing`() {
        answering(feedOf(state = "not_enough_data"))

        repository.tracksFor("release-radar").`should be empty`()

        verify(exactly = 0) { musicService.getSongsByPath(any()) }
    }

    @Test
    fun `the same day is answered from the cache`() {
        answering(feedOf("a.mp3"))
        resolving(Track(id = "1"))

        repository.tracksFor("release-radar")
        repository.tracksFor("release-radar")

        verify(exactly = 1) { api.getFeed(any(), any(), any()) }
    }

    @Test
    fun `a new day rebuilds the feed`() {
        // A feed is a day's ranking. Holding yesterday's would make the radar quietly wrong for
        // as long as the car stays on.
        answering(feedOf("a.mp3"))
        resolving(Track(id = "1"))
        repository.tracksFor("release-radar")

        day = "2026-09-11"
        repository.tracksFor("release-radar")

        verify(exactly = 2) { api.getFeed(any(), any(), any()) }
    }

    @Test
    fun `a failed fetch is not remembered as an empty feed`() {
        every { api.getFeed(any(), any(), any()) } throws RuntimeException("no network")

        repository.tracksFor("release-radar").`should be empty`()

        answering(feedOf("a.mp3"))
        resolving(Track(id = "1"))
        repository.tracksFor("release-radar").map { it.id } `should be equal to` listOf("1")
    }

    @Test
    fun `a failure while resolving is not remembered either`() {
        answering(feedOf("a.mp3"))
        every { musicService.getSongsByPath(any()) } throws RuntimeException("server down")

        repository.tracksFor("release-radar").`should be empty`()

        resolving(Track(id = "1"))
        repository.tracksFor("release-radar").map { it.id } `should be equal to` listOf("1")
    }

    @Test
    fun `two feeds are cached apart`() {
        answering(feedOf("a.mp3"))
        resolving(Track(id = "1"))

        repository.tracksFor("release-radar")
        repository.tracksFor("daily-mix")

        verify(exactly = 2) { api.getFeed(any(), any(), any()) }
    }

    @Test
    fun `the first page says where the next one starts`() {
        answering(feedOf("a.mp3", "b.mp3").copy(nextOffset = 2))
        resolving(Track(id = "1"), Track(id = "2"))

        val page = repository.firstPage("daily-mix")

        page.tracks.map { it.id } `should be equal to` listOf("1", "2")
        page.nextOffset `should be equal to` 2
        // The first page is what the car always asked for: no offset, no limit.
        verify { api.getFeed("daily-mix", null, null) }
    }

    @Test
    fun `a later page is asked for by offset and never cached`() {
        // The server stores every continuation, so the same page twice is the same tracks -- and
        // a Release Radar rebuilt within the hour must answer its new list, not this client's
        // memory of the old one.
        answering(feedOf("c.mp3").copy(nextOffset = null))
        resolving(Track(id = "3"))

        val page = repository.pageAfter("release-radar", 100)!!
        repository.pageAfter("release-radar", 100)

        page.tracks.map { it.id } `should be equal to` listOf("3")
        page.nextOffset `should be equal to` null
        verify(exactly = 2) { api.getFeed("release-radar", null, 100) }
    }

    @Test
    fun `a later page that cannot be fetched is null, not an empty end`() {
        // Null tells the queue to try again at the next track; an empty page with no next offset
        // would end the feed for good because the network blinked.
        every { api.getFeed(any(), any(), any()) } throws RuntimeException("no network")

        repository.pageAfter("release-radar", 100) `should be equal to` null
    }

    @Test
    fun `a later page of which only some tracks resolved is still handed over`() {
        answering(feedOf("c.mp3", "d.mp3").copy(nextOffset = 102))
        resolving(Track(id = "3"))

        repository.pageAfter("release-radar", 100)!!.tracks.size `should be equal to` 1
    }

    private fun answeringFeedList(feeds: List<MumaFeedInfo>?) {
        val call: Call<MumaFeedList> = mockk()
        every { call.execute() } returns Response.success(feeds?.let { MumaFeedList(it) })
        every { api.getFeeds() } returns call
    }

    @Test
    fun `every feed's title comes back from the list call`() {
        answeringFeedList(
            listOf(
                MumaFeedInfo(slug = "daily-mix-soft", title = "Zachter"),
                MumaFeedInfo(slug = "daily-mix-artist", title = "Angerfist")
            )
        )

        repository.listFeeds().map { it.slug } `should be equal to` listOf("daily-mix-soft", "daily-mix-artist")
    }

    @Test
    fun `an unreachable server lists no feeds rather than crashing`() {
        every { api.getFeeds() } throws RuntimeException("no network")

        repository.listFeeds().`should be empty`()
    }

    @Test
    fun `the list is asked for once per day and server, like a single feed`() {
        answeringFeedList(listOf(MumaFeedInfo(slug = "daily-mix")))

        repository.listFeeds()
        repository.listFeeds()

        verify(exactly = 1) { api.getFeeds() }
    }

    @Test
    fun `a failed list is not remembered as empty`() {
        every { api.getFeeds() } throws RuntimeException("no network")
        repository.listFeeds().`should be empty`()

        answeringFeedList(listOf(MumaFeedInfo(slug = "daily-mix")))
        repository.listFeeds().map { it.slug } `should be equal to` listOf("daily-mix")
    }

    @Test
    fun `a new day re-lists the feeds`() {
        answeringFeedList(listOf(MumaFeedInfo(slug = "daily-mix")))
        repository.listFeeds()

        day = "2026-09-11"
        repository.listFeeds()

        verify(exactly = 2) { api.getFeeds() }
    }

    @Test
    fun `a listing older than its time-to-live is asked for again the same day`() {
        answeringFeedList(listOf(MumaFeedInfo(slug = "daily-mix")))
        repository.listFeeds()

        now += FeedRepository.LISTING_TTL_MILLIS
        repository.listFeeds()

        verify(exactly = 2) { api.getFeeds() }
    }

    @Test
    fun `a refresh that fails keeps the day's older listing`() {
        answeringFeedList(listOf(MumaFeedInfo(slug = "mix-3", editable = true)))
        repository.listFeeds()

        now += FeedRepository.LISTING_TTL_MILLIS
        every { api.getFeeds() } throws RuntimeException("no network")

        repository.listFeeds().map { it.slug } `should be equal to` listOf("mix-3")
    }

    @Test
    fun `the daily mixes are the editable entries by position, then the classic mix`() {
        answeringFeedList(
            listOf(
                MumaFeedInfo(slug = "release-radar", editable = false),
                MumaFeedInfo(slug = "daily-mix", editable = false),
                MumaFeedInfo(slug = "mix-9", position = 2, editable = true),
                MumaFeedInfo(slug = "daily-mix-hard", position = 0, editable = true),
                MumaFeedInfo(slug = "old-hits", position = 1, editable = true)
            )
        )

        val slugs = repository.dailyMixes().map { it.slug }

        slugs `should be equal to` listOf("daily-mix-hard", "old-hits", "mix-9", "daily-mix")
    }

    @Test
    fun `the daily mixes fall back to the seeded slugs when the listing fails`() {
        every { api.getFeeds() } throws RuntimeException("no network")

        repository.dailyMixes().map { it.slug } `should be equal to` FeedRepository.OFFLINE_DAILY_MIXES
    }

    @Test
    fun `a server without per-listener mixes keeps the seeded slugs, titled from its listing`() {
        answeringFeedList(
            listOf(
                MumaFeedInfo(slug = "release-radar", title = "Release Radar"),
                MumaFeedInfo(slug = "daily-mix-soft", title = "Zachter")
            )
        )

        val mixes = repository.dailyMixes()

        mixes.map { it.slug } `should be equal to` FeedRepository.OFFLINE_DAILY_MIXES
        mixes.first().title `should be equal to` "Zachter"
    }
}
