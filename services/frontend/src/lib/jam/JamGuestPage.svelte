<script>
  /**
   * The public guest page at `/jam` (docs/designs/jam/functional.md, "Guest"). It needs no
   * account and mounts no player: a guest joins with the QR code (`#t=<token>`) or the PIN and a
   * nickname, sees what plays and what comes next, searches and adds songs, removes their own,
   * and controls playback when the owner allows it. Everything goes through `jamGuest.js`.
   */
  import { onMount } from 'svelte';
  import { t } from '../i18n/index.js';
  import { formatTime } from '../playerProgress.js';
  import {
    GUEST_POLL_MS,
    MIN_SEARCH_LENGTH,
    SEARCH_DEBOUNCE_MS,
    JAM_PATH,
    canRemove,
    cleanNickname,
    cleanPin,
    errorKey,
    extrapolatePosition,
    guestApi,
    guestCoverUrl,
    isValidPin,
    loadGuestSession,
    saveGuestSession,
    tokenFromHash,
  } from './jamGuest.js';

  /** 'join' | 'jam' | 'ended' | 'removed' | 'left' */
  let phase = $state('join');
  let session = $state(null);
  let token = $state(null);
  let pin = $state('');
  let nickname = $state('');
  let jam = $state(null);
  let message = $state(null);
  let busy = $state(false);
  let now = $state(Date.now());
  let query = $state('');
  let results = $state([]);
  let searching = $state(false);
  /** Track uids added from this page while the state does not show them yet. */
  let justAdded = $state([]);

  let pollTimer = null;
  let searchTimer = null;
  let searchRound = 0;

  const canJoin = $derived(
    !busy && cleanNickname(nickname) !== null && (token !== null || isValidPin(pin)),
  );
  const nowPlaying = $derived(jam?.now_playing ?? null);
  const position = $derived(extrapolatePosition(jam?.playback, now, nowPlaying?.duration));
  const playing = $derived(jam?.playback?.status === 'playing');

  /**
   * Stops the session for good: the jam ended, the owner removed this guest, or they left.
   *
   * @param {'ended'|'removed'|'left'} next
   */
  function finish(next) {
    phase = next;
    session = null;
    jam = null;
    saveGuestSession(null);
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = null;
  }

  /**
   * Shows the message for a failed request, or ends the page when the answer says so.
   *
   * @param {any} error
   */
  function handleError(error) {
    const key = errorKey(error?.status ?? 0, error?.detail ?? null);
    if (key === 'jam.guest.ended') finish('ended');
    else if (key === 'jam.guest.removed') finish('removed');
    else message = key;
  }

  /** Reads the state once; a 204 keeps what is shown. */
  async function poll() {
    if (!session) return;
    try {
      const state = await guestApi.state(session, jam?.revision ?? null);
      if (!state) return;
      if (state.status === 'ended') {
        finish('ended');
        return;
      }
      jam = state;
      const queued = [state.now_playing, ...(state.queue ?? [])]
        .filter(Boolean)
        .map((song) => song.track_uid);
      justAdded = justAdded.filter((uid) => !queued.includes(uid));
    } catch (error) {
      if (error?.status === 401 || error?.status === 410) handleError(error);
    }
  }

  /** Starts reading the state every two seconds. */
  function startPolling() {
    phase = 'jam';
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(poll, GUEST_POLL_MS);
    poll();
  }

  /** Joins with the token or the PIN. */
  async function join() {
    if (!canJoin) return;
    busy = true;
    message = null;
    const name = cleanNickname(nickname);
    try {
      const body = token ? { token, nickname: name } : { pin, nickname: name };
      const joined = await guestApi.join(body);
      session = { ...joined, nickname: name };
      saveGuestSession(session);
      token = null;
      startPolling();
    } catch (error) {
      // A QR code that no longer works leaves the PIN as the way in.
      if (token && error?.status === 404) token = null;
      message = errorKey(error?.status ?? 0, error?.detail ?? null);
    } finally {
      busy = false;
    }
  }

  /**
   * Sends one command and reads the state right after.
   *
   * @param {{kind: string, target_occurrence?: number|null, track_uid?: string}} command
   * @returns {Promise<boolean>} Whether the server took it.
   */
  async function send(command) {
    if (!session) return false;
    message = null;
    try {
      await guestApi.command(session, command);
      poll();
      return true;
    } catch (error) {
      handleError(error);
      return false;
    }
  }

  /**
   * Adds a search result to the queue.
   *
   * @param {{track_uid: string}} result
   */
  async function add(result) {
    if (await send({ kind: 'add', track_uid: result.track_uid })) {
      justAdded = [...justAdded, result.track_uid];
    }
  }

  /**
   * The transport buttons: next and previous name the song the guest sees.
   *
   * @param {'play'|'pause'|'next'|'previous'} kind
   */
  function transport(kind) {
    const command = { kind };
    if (kind === 'next' || kind === 'previous') command.target_occurrence = nowPlaying?.occurrence ?? null;
    send(command);
  }

  /** Leaves the jam. */
  async function leave() {
    const current = session;
    finish('left');
    try {
      if (current) await guestApi.leave(current);
    } catch {
      // Left on this side; the owner sees the guest go when the server notices.
    }
  }

  /** Searches after the guest stops typing. */
  function onQueryInput() {
    if (searchTimer) clearTimeout(searchTimer);
    const q = query.trim();
    if (q.length < MIN_SEARCH_LENGTH) {
      results = [];
      searching = false;
      return;
    }
    searchTimer = setTimeout(async () => {
      const round = ++searchRound;
      searching = true;
      try {
        const found = await guestApi.search(session, q);
        if (round === searchRound) results = found;
      } catch (error) {
        if (round === searchRound) handleError(error);
      } finally {
        if (round === searchRound) searching = false;
      }
    }, SEARCH_DEBOUNCE_MS);
  }

  onMount(() => {
    token = tokenFromHash(window.location.hash);
    // The token must not stay in the address bar, the history or a shared screenshot.
    if (window.location.hash) window.history.replaceState(null, '', JAM_PATH);
    const stored = loadGuestSession();
    if (stored && !token) {
      session = stored;
      nickname = stored.nickname ?? '';
      startPolling();
    }
    const clock = setInterval(() => (now = Date.now()), 1000);
    return () => {
      clearInterval(clock);
      if (pollTimer) clearInterval(pollTimer);
      if (searchTimer) clearTimeout(searchTimer);
    };
  });
</script>

<main class="min-h-dvh bg-black text-white px-4 py-6 flex justify-center" data-testid="jam-guest-page">
  <div class="w-full max-w-lg flex flex-col gap-5">
    <h1 class="text-2xl font-bold m-0">{$t('jam.title')}</h1>

    {#if phase === 'join'}
      <form
        class="flex flex-col gap-4"
        onsubmit={(e) => {
          e.preventDefault();
          join();
        }}
      >
        <p class="m-0 text-muma-spotify-text">{token ? $t('jam.guest.joinWithLink') : $t('jam.guest.joinIntro')}</p>
        {#if !token}
          <label class="flex flex-col gap-1">
            <span class="text-sm text-muma-spotify-text">{$t('jam.guest.pin')}</span>
            <input
              class="bg-white/10 rounded-lg px-4 py-3 text-2xl tracking-widest tabular-nums border-none text-white"
              inputmode="numeric"
              autocomplete="one-time-code"
              maxlength="7"
              value={pin}
              oninput={(e) => (pin = cleanPin(e.currentTarget.value))}
              data-testid="jam-pin-input"
            />
          </label>
        {/if}
        <label class="flex flex-col gap-1">
          <span class="text-sm text-muma-spotify-text">{$t('jam.guest.nickname')}</span>
          <input
            class="bg-white/10 rounded-lg px-4 py-3 border-none text-white"
            maxlength="32"
            autocomplete="nickname"
            bind:value={nickname}
            data-testid="jam-nickname-input"
          />
        </label>
        {#if message}
          <p class="m-0 text-sm text-red-300" role="alert">{$t(message)}</p>
        {/if}
        <button
          type="submit"
          class="self-start rounded-full bg-brand text-black font-bold px-6 py-2 border-none cursor-pointer disabled:opacity-50"
          disabled={!canJoin}
        >
          {$t('jam.guest.join')}
        </button>
      </form>
    {:else if phase === 'ended'}
      <p class="m-0" data-testid="jam-guest-ended">{$t('jam.guest.ended')}</p>
    {:else if phase === 'removed'}
      <p class="m-0" data-testid="jam-guest-removed">{$t('jam.guest.removed')}</p>
    {:else if phase === 'left'}
      <p class="m-0">{$t('jam.guest.left')}</p>
    {:else}
      {#if jam && !jam.host_online}
        <p class="m-0 rounded-lg bg-white/10 px-4 py-2 text-sm" data-testid="jam-guest-waiting">{$t('jam.guest.waitingForHost')}</p>
      {/if}
      {#if jam?.host_device_name}
        <p class="m-0 text-sm text-muma-spotify-text">{$t('jam.playingOn', { device: jam.host_device_name })}</p>
      {/if}

      <section class="flex gap-4 items-center">
        {#if nowPlaying}
          {#if nowPlaying.cover_url}
            <img class="w-20 h-20 rounded-md object-cover bg-white/10" src={guestCoverUrl(nowPlaying.cover_url, session)} alt="" />
          {/if}
          <div class="min-w-0 flex-1">
            <p class="m-0 font-bold truncate">{nowPlaying.title}</p>
            <p class="m-0 text-sm text-muma-spotify-text truncate">{nowPlaying.artist}</p>
            <p class="m-0 text-xs text-muma-spotify-text tabular-nums">
              {formatTime(position / 1000)} / {formatTime(nowPlaying.duration ?? 0)}
            </p>
          </div>
        {:else}
          <p class="m-0 text-muma-spotify-text">{$t('jam.guest.nothingPlaying')}</p>
        {/if}
      </section>

      {#if jam?.guest_playback}
        <div class="flex gap-2" data-testid="jam-guest-transport">
          <button class="jam-ctl" onclick={() => transport('previous')}>{$t('player.previous')}</button>
          {#if playing}
            <button class="jam-ctl" onclick={() => transport('pause')}>{$t('player.pause')}</button>
          {:else}
            <button class="jam-ctl" onclick={() => transport('play')}>{$t('jam.play')}</button>
          {/if}
          <button class="jam-ctl" onclick={() => transport('next')}>{$t('player.next')}</button>
        </div>
      {/if}

      {#if message}
        <p class="m-0 text-sm text-red-300" role="alert">{$t(message)}</p>
      {/if}

      <section class="flex flex-col gap-2">
        <label class="flex flex-col gap-1">
          <span class="text-sm text-muma-spotify-text">{$t('jam.guest.search')}</span>
          <input
            class="bg-white/10 rounded-lg px-4 py-2 border-none text-white"
            type="search"
            bind:value={query}
            oninput={onQueryInput}
            data-testid="jam-search-input"
          />
        </label>
        {#if searching}
          <p class="m-0 text-sm text-muma-spotify-text">{$t('jam.guest.searching')}</p>
        {/if}
        <ul class="list-none m-0 p-0 flex flex-col gap-1">
          {#each results as result (result.track_uid)}
            {@const queued = result.in_queue || justAdded.includes(result.track_uid)}
            <li class="flex items-center gap-3">
              <div class="min-w-0 flex-1">
                <p class="m-0 truncate">{result.title}</p>
                <p class="m-0 text-sm text-muma-spotify-text truncate">{result.artist}</p>
              </div>
              <button
                class="jam-ctl shrink-0 disabled:opacity-50"
                disabled={queued}
                onclick={() => add(result)}
              >
                {queued ? $t('jam.guest.inQueue') : $t('jam.guest.add')}
              </button>
            </li>
          {/each}
        </ul>
      </section>

      <section>
        <h2 class="text-base font-bold m-0 mb-2">{$t('jam.guest.upNext')}</h2>
        {#if (jam?.queue ?? []).length === 0}
          <p class="m-0 text-sm text-muma-spotify-text">{$t('jam.guest.queueEmpty')}</p>
        {:else}
          <ul class="list-none m-0 p-0 flex flex-col gap-2" data-testid="jam-guest-queue">
            {#each jam.queue as song (song.occurrence)}
              <li class="flex items-center gap-3">
                <div class="min-w-0 flex-1">
                  <p class="m-0 truncate">{song.title}</p>
                  <p class="m-0 text-sm text-muma-spotify-text truncate">
                    {song.artist}
                    {#if song.added_by}· {$t('jam.guest.addedBy', { name: song.added_by })}{/if}
                    {#if song.pending}· {$t('jam.guest.pending')}{/if}
                  </p>
                </div>
                {#if canRemove(song, jam.me)}
                  <button
                    class="bg-transparent border-none text-sm text-muma-spotify-text hover:text-white cursor-pointer shrink-0"
                    onclick={() => send({ kind: 'remove', target_occurrence: song.occurrence })}
                  >
                    {$t('jam.remove')}
                  </button>
                {/if}
              </li>
            {/each}
          </ul>
        {/if}
      </section>

      <button
        class="self-start bg-transparent border border-white/20 rounded-full px-4 py-1 text-sm cursor-pointer"
        onclick={leave}
      >
        {$t('jam.guest.leave')}
      </button>
    {/if}
  </div>
</main>

<style>
  .jam-ctl {
    background: transparent;
    border: 1px solid rgb(255 255 255 / 0.2);
    border-radius: 9999px;
    padding: 0.25rem 1rem;
    cursor: pointer;
  }
  .jam-ctl:hover {
    border-color: rgb(255 255 255 / 0.5);
  }
</style>
