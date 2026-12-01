<script>
  /**
   * The "Exporteren naar Spotify" dialog (docs/designs/spotify-playlist-export/functional.md).
   *
   * One MuMa list -- a playlist (`lms`), a dynamic playlist (`dynamic`) or a song list with its
   * filters (`list`) -- goes through these states: connect Spotify, pick the name and Privé or
   * Openbaar, collect the list (only `list`), search on Spotify with a progress bar, the summary
   * with the doubtful matches and the tracks that stay out, write the playlist, and the link to it.
   *
   * The search runs as a job on music-manager. The dialog polls it every second while it runs; on
   * opening it asks for the user's current job, so a closed dialog finds its search again.
   */
  import { onDestroy, onMount } from 'svelte';
  import { ExternalLink } from '@lucide/svelte';
  import Modal from './Modal.svelte';
  import { t, format } from './i18n/index.js';
  import { notify } from './notifications.js';
  import { platform } from './platform/index.js';
  import {
    NAME_MAX_LENGTH,
    LIST_EXPORT_LIMIT,
    RUNNING_PHASES,
    SpotifyExportError,
    connectSpotify,
    fetchCurrentJob,
    fetchJob,
    fetchLastExport,
    formatLength,
    groupReport,
    jobBelongsTo,
    loadSpotifyAccount,
    notFoundText,
    parseSpotifyTrackLink,
    rememberPendingExport,
    replaceReportRow,
    spotifyAccount,
    spotifyTrackUrl,
    startExport,
    summaryCounts,
    updateMatch,
    writePlaylist,
  } from './spotifyExport.js';

  /**
   * @typedef {Object} Props
   * @property {'lms'|'dynamic'|'list'} source - What kind of MuMa list this is.
   * @property {string} ref - The playlist id, or for a `list` its canonical definition string.
   * @property {string} [name] - The default playlist name: the MuMa list's title.
   * @property {Record<string, unknown>} [definition] - For a `list`: its canonical query.
   * @property {(onProgress: (count: number) => void) => Promise<string[]>} [collectTracks] - For a
   *   `list`: pages through the query and returns the LMS track ids in order.
   * @property {function(): void} onclose - Closes the dialog.
   */

  /** @type {Props} */
  let { source, ref, name = '', definition = undefined, collectTracks = undefined, onclose } = $props();

  // `name` is the default; the field is the user's from then on.
  // svelte-ignore state_referenced_locally
  let playlistName = $state(name);
  let isPublic = $state(false);
  let lastExport = $state(null);
  let job = $state(null);
  let report = $state(null);
  let starting = $state(false);
  let collected = $state(null);
  let limitReached = $state(false);
  let connecting = $state(false);
  let connectHint = $state(false);
  let writing = $state(false);
  let errorMessage = $state('');
  let busyRow = $state(null);
  let links = $state({});
  let pollTimer = null;
  let destroyed = false;

  const account = $derived($spotifyAccount);
  const phase = $derived(collected !== null ? 'collecting' : job?.phase ?? null);
  const running = $derived(phase !== null && RUNNING_PHASES.has(phase));
  const groups = $derived(groupReport(report?.tracks));
  const counts = $derived(summaryCounts(report));
  const trimmedName = $derived(playlistName.trim());
  const nameValid = $derived(trimmedName.length > 0 && trimmedName.length <= NAME_MAX_LENGTH);
  const progressPercent = $derived(
    job?.total ? Math.min(100, Math.round(((job.progress ?? 0) / job.total) * 100)) : 0,
  );

  /** Stops the job poll, if one runs. */
  function stopPolling() {
    if (pollTimer) clearTimeout(pollTimer);
    pollTimer = null;
  }

  /** Takes a job state into the dialog and keeps polling while it runs. */
  function applyJob(next) {
    job = next;
    if (next?.report) report = next.report;
    stopPolling();
    if (next && RUNNING_PHASES.has(next.phase) && !destroyed) {
      pollTimer = setTimeout(() => poll(next.job_id), 1000);
    }
  }

  /** One poll of the job. A failed poll tries again a second later. */
  async function poll(jobId) {
    try {
      applyJob(await fetchJob(jobId));
    } catch (error) {
      console.warn('Could not read the Spotify export job', error);
      if (!destroyed) pollTimer = setTimeout(() => poll(jobId), 1000);
    }
  }

  /** The last export of this list and the user's current job, once connected. */
  async function loadExportState() {
    try {
      lastExport = await fetchLastExport(source, ref);
    } catch (error) {
      console.warn('Could not read the last Spotify export', error);
    }
    try {
      const current = await fetchCurrentJob();
      if (jobBelongsTo(current, source, ref)) {
        if (current.name && !RUNNING_PHASES.has(current.phase)) playlistName = current.name;
        applyJob(current);
      }
    } catch (error) {
      console.warn('Could not read the current Spotify export job', error);
    }
  }

  /** Reads the account again when the page comes back into view: the sign-in ran in another app. */
  async function onVisibility() {
    if (document.visibilityState !== 'visible') return;
    const wasConnected = account?.connected === true;
    const next = await loadSpotifyAccount({ force: true });
    if (!wasConnected && next.connected) {
      connectHint = false;
      loadExportState();
    }
  }

  onMount(async () => {
    document.addEventListener('visibilitychange', onVisibility);
    const current = await loadSpotifyAccount();
    if (current.connected && !destroyed) loadExportState();
  });

  onDestroy(() => {
    destroyed = true;
    stopPolling();
    document.removeEventListener('visibilitychange', onVisibility);
  });

  /** Sends the user to Spotify's consent page: the system browser in the app, else this tab. */
  async function connect() {
    connecting = true;
    errorMessage = '';
    try {
      const returnTo = `${window.location.pathname}${window.location.search}`;
      const url = await connectSpotify(returnTo);
      rememberPendingExport({ source, ref });
      if (platform.system.isNative) {
        connectHint = true;
        await platform.system.openUrl(url);
      } else {
        window.location.assign(url);
      }
    } catch (error) {
      console.error('Could not start the Spotify sign-in', error);
      errorMessage = $t('spotifyExport.connectFailed');
    } finally {
      connecting = false;
    }
  }

  /** A 409 `spotify_not_connected`: the dialog shows "Koppel Spotify" again. */
  async function handleNotConnected(error) {
    if (error instanceof SpotifyExportError && error.code === 'spotify_not_connected') {
      await loadSpotifyAccount({ force: true });
      return true;
    }
    return false;
  }

  /** "Zoeken op Spotify": collects a song list first, then starts the job. */
  async function search() {
    starting = true;
    errorMessage = '';
    report = null;
    try {
      let request = { source, ref };
      if (source === 'list') {
        collected = 0;
        const ids = await collectTracks((count) => (collected = count));
        limitReached = ids.length >= LIST_EXPORT_LIMIT;
        collected = null;
        request = { source, definition, name: trimmedName || name, lms_track_ids: ids };
      }
      const jobId = await startExport(request);
      applyJob(await fetchJob(jobId));
    } catch (error) {
      collected = null;
      if (!(await handleNotConnected(error))) {
        console.error('Could not start the Spotify export', error);
        errorMessage = $t('spotifyExport.startFailed');
      }
    } finally {
      starting = false;
    }
  }

  /** "Playlist maken op Spotify": writes the found tracks and polls until the link is there. */
  async function write() {
    if (!job || !nameValid) return;
    writing = true;
    errorMessage = '';
    try {
      await writePlaylist(job.job_id, { name: trimmedName, public: isPublic });
      applyJob({ ...job, phase: 'writing' });
    } catch (error) {
      if (!(await handleNotConnected(error))) {
        console.error('Could not write the Spotify playlist', error);
        errorMessage = $t('spotifyExport.writeFailed');
      }
    } finally {
      writing = false;
    }
  }

  /** A decision on one row: Klopt, another guess, Niet op Spotify, or a pasted link. */
  async function decide(track, decision) {
    busyRow = track.track_uid;
    try {
      const row = await updateMatch(track.track_uid, decision);
      report = replaceReportRow(report, row);
      if (decision.action === 'link') links = { ...links, [track.track_uid]: '' };
    } catch (error) {
      if (!(await handleNotConnected(error))) {
        console.error('Could not save the Spotify match', error);
        notify.error($t('spotifyExport.decisionFailed'));
      }
    } finally {
      busyRow = null;
    }
  }

  /** Uses the link pasted on a row, when it is one. */
  function useLink(track) {
    const url = (links[track.track_uid] ?? '').trim();
    if (!parseSpotifyTrackLink(url)) {
      notify.warning($t('spotifyExport.linkInvalid'));
      return;
    }
    decide(track, { action: 'link', url });
  }

  /** "Kopieer lijst": the not-found tracks as text on the clipboard. */
  async function copyList() {
    try {
      await navigator.clipboard.writeText(notFoundText(report?.tracks));
      notify.success($t('spotifyExport.copied'));
    } catch (error) {
      console.error('Could not copy the not-found list', error);
      notify.error($t('spotifyExport.copyFailed'));
    }
  }

  /** "artist - title (3:45)" for a MuMa row. */
  function mumaLine(track) {
    const length = formatLength(track.duration_secs);
    return `${[track.artist, track.title].filter(Boolean).join(' - ')}${length ? ` (${length})` : ''}`;
  }

  /** The same for a Spotify guess. */
  function guessLine(guess) {
    const length = formatLength(guess.duration_ms, { ms: true });
    return `${[guess.artists, guess.title].filter(Boolean).join(' - ')}${length ? ` (${length})` : ''}`;
  }

  /** The best guess of a review row, then up to two others. */
  function guessesOf(track) {
    const best = track.spotify_track_id
      ? [{
          id: track.spotify_track_id,
          title: track.spotify_title,
          artists: track.spotify_artists,
          duration_ms: track.spotify_duration_ms,
          best: true,
        }]
      : [];
    const others = (track.candidates ?? []).filter((guess) => guess.id !== track.spotify_track_id);
    return [...best, ...others].slice(0, 3);
  }
</script>

{#snippet linkInput(track)}
  <div class="flex gap-2 mt-2">
    <input
      type="url"
      bind:value={links[track.track_uid]}
      placeholder={$t('spotifyExport.linkPlaceholder')}
      aria-label={$t('spotifyExport.linkPlaceholder')}
      class="flex-1 min-w-0 bg-muma-spotify-light text-white text-sm px-3 py-1.5 rounded border border-white/10 outline-none focus:border-brand"
    />
    <button
      class="text-xs font-bold bg-white/5 hover:bg-white/10 border border-white/10 rounded-full px-3 min-h-8 disabled:opacity-50"
      disabled={busyRow === track.track_uid || !(links[track.track_uid] ?? '').trim()}
      onclick={() => useLink(track)}
    >
      {$t('spotifyExport.useLink')}
    </button>
  </div>
{/snippet}

{#snippet trackList(rows, withSource, withLink)}
  <ul class="list-none p-0 m-0 flex flex-col gap-2">
    {#each rows as track (track.position)}
      <li class="bg-muma-spotify-light rounded-md px-3 py-2 text-sm">
        <div class="flex items-center justify-between gap-3">
          <span class="min-w-0 truncate">{mumaLine(track)}</span>
          {#if withSource}
            <span class="text-muma-spotify-text text-xs whitespace-nowrap">
              {track.status === 'rejected' ? $t('spotifyExport.rejected') : $t(`spotifyExport.source.${track.source || 'other'}`)}
            </span>
          {/if}
        </div>
        {#if withLink}
          {@render linkInput(track)}
        {/if}
      </li>
    {/each}
  </ul>
{/snippet}

<Modal title={$t('spotifyExport.title')} {onclose} widthClass="max-w-2xl">
  <div class="flex flex-col gap-6" data-testid="spotify-export-dialog">
    {#if account === null}
      <p class="text-muma-spotify-text">{$t('spotifyExport.loading')}</p>
    {:else if !account.configured}
      <p class="text-muma-spotify-text">{$t('spotifyExport.notConfigured')}</p>
    {:else if !account.connected}
      <div class="flex flex-col gap-4 items-start">
        <p class="text-muma-spotify-text m-0">{$t('spotifyExport.connectHelp')}</p>
        <button
          class="bg-brand text-black font-bold px-6 min-h-11 rounded-full hover:scale-105 transition-transform disabled:opacity-50"
          disabled={connecting}
          onclick={connect}
        >
          {$t('spotifyExport.connect')}
        </button>
        {#if connectHint}
          <p class="text-sm text-muma-spotify-text m-0">{$t('spotifyExport.nativeReturnHelp')}</p>
        {/if}
      </div>
    {:else}
      <p class="text-sm text-muma-spotify-text m-0">
        {$t('spotifyExport.connectedAs', { name: account.display_name || account.spotify_user_id || '' })}
      </p>

      {#if phase !== 'done'}
        <div class="flex flex-col gap-4">
          <div class="flex flex-col gap-2">
            <label for="spotify-export-name" class="text-xs font-bold text-muma-spotify-text uppercase">{$t('spotifyExport.name')}</label>
            <input
              id="spotify-export-name"
              type="text"
              bind:value={playlistName}
              maxlength={NAME_MAX_LENGTH + 20}
              class="bg-muma-spotify-light text-white px-4 py-2 rounded border border-white/10 outline-none focus:border-brand"
            />
            {#if trimmedName.length > NAME_MAX_LENGTH}
              <p class="text-sm text-red-400 m-0">{$t('spotifyExport.nameTooLong', { max: NAME_MAX_LENGTH })}</p>
            {/if}
          </div>
          <fieldset class="border-0 p-0 m-0 flex flex-col gap-2">
            <legend class="text-xs font-bold text-muma-spotify-text uppercase mb-2">{$t('spotifyExport.visibility')}</legend>
            <div class="flex gap-2">
              <button
                type="button"
                aria-pressed={!isPublic}
                class="text-xs font-bold px-3 min-h-8 rounded-full {!isPublic ? 'bg-brand text-black' : 'bg-muma-spotify-light text-white hover:bg-muma-spotify-hover'}"
                onclick={() => (isPublic = false)}
              >
                {$t('spotifyExport.private')}
              </button>
              <button
                type="button"
                aria-pressed={isPublic}
                class="text-xs font-bold px-3 min-h-8 rounded-full {isPublic ? 'bg-brand text-black' : 'bg-muma-spotify-light text-white hover:bg-muma-spotify-hover'}"
                onclick={() => (isPublic = true)}
              >
                {$t('spotifyExport.public')}
              </button>
            </div>
          </fieldset>
          {#if lastExport}
            <p class="text-sm text-muma-spotify-text m-0 flex flex-wrap items-center gap-2">
              <span>{$t('spotifyExport.lastExport', { date: $format.date(lastExport.exported_at) })}</span>
              <a href={lastExport.spotify_playlist_url} target="_blank" rel="noopener noreferrer" class="text-brand hover:underline inline-flex items-center gap-1">
                {$t('spotifyExport.openInSpotify')} <ExternalLink size={14} />
              </a>
            </p>
          {/if}
        </div>
      {/if}

      {#if phase === null || phase === 'failed'}
        {#if phase === 'failed'}
          <p class="text-sm text-red-400 m-0" role="alert">
            {$t('spotifyExport.failed', { message: job?.message || $t('spotifyExport.unreachable') })}
          </p>
        {/if}
        <div>
          <button
            class="bg-brand text-black font-bold px-6 min-h-11 rounded-full hover:scale-105 transition-transform disabled:opacity-50"
            disabled={starting || !nameValid}
            onclick={search}
          >
            {phase === 'failed' ? $t('spotifyExport.retry') : $t('spotifyExport.search')}
          </button>
        </div>
      {:else if running}
        <div class="flex flex-col gap-2" aria-live="polite">
          {#if phase === 'collecting'}
            <p class="m-0 text-sm">{$t('spotifyExport.collecting', { count: collected ?? job?.progress ?? 0 })}</p>
          {:else if phase === 'writing'}
            <p class="m-0 text-sm">{$t('spotifyExport.writing')}</p>
          {:else if phase === 'waiting'}
            <p class="m-0 text-sm">{$t('spotifyExport.waiting')}</p>
          {:else if job?.total}
            <p class="m-0 text-sm">{$t('spotifyExport.progress', { progress: job.progress ?? 0, total: job.total })}</p>
          {:else}
            <p class="m-0 text-sm">{$t('spotifyExport.preparing')}</p>
          {/if}
          {#if phase !== 'collecting' && phase !== 'writing'}
            <div class="h-1 w-full rounded-full bg-muma-spotify-hover overflow-hidden">
              <div class="h-full bg-brand transition-all" style="width: {progressPercent}%"></div>
            </div>
            <p class="m-0 text-xs text-muma-spotify-text">{$t('spotifyExport.closeHint')}</p>
          {/if}
        </div>
      {/if}

      {#if limitReached && phase !== null}
        <p class="text-sm text-muma-spotify-text m-0">{$t('spotifyExport.limitReached', { max: LIST_EXPORT_LIMIT })}</p>
      {/if}

      {#if report && (phase === 'ready' || phase === 'done')}
        <p class="font-bold m-0" data-testid="spotify-export-summary">
          {$t('spotifyExport.summary', counts)}
        </p>

        {#if phase === 'done' && job?.spotify_playlist_url}
          <div class="flex flex-col gap-2 items-start">
            <p class="m-0 text-sm text-muma-spotify-text">{$t('spotifyExport.done', { count: counts.found })}</p>
            <a
              href={job.spotify_playlist_url}
              target="_blank"
              rel="noopener noreferrer"
              class="bg-brand text-black font-bold px-6 min-h-11 rounded-full inline-flex items-center gap-2 hover:scale-105 transition-transform"
            >
              {$t('spotifyExport.openInSpotify')} <ExternalLink size={16} />
            </a>
          </div>
        {/if}

        {#if phase === 'ready'}
          <div>
            <button
              class="bg-brand text-black font-bold px-6 min-h-11 rounded-full hover:scale-105 transition-transform disabled:opacity-50"
              disabled={writing || !nameValid || counts.found === 0}
              onclick={write}
            >
              {$t('spotifyExport.write')}
            </button>
          </div>
        {/if}

        {#if phase === 'ready' && groups.review.length > 0}
          <section class="flex flex-col gap-3">
            <h3 class="text-lg font-bold m-0">{$t('spotifyExport.reviewTitle')}</h3>
            <p class="text-sm text-muma-spotify-text m-0">{$t('spotifyExport.reviewHelp')}</p>
            {#each groups.review as track (track.position)}
              <div class="bg-muma-spotify-light rounded-md p-3 flex flex-col gap-2 text-sm" data-testid="spotify-review-row">
                <div>
                  <span class="text-xs uppercase font-bold text-muma-spotify-text">{$t('spotifyExport.inMuma')}</span>
                  <div class="truncate">{mumaLine(track)}</div>
                </div>
                <div class="flex flex-col gap-1">
                  <span class="text-xs uppercase font-bold text-muma-spotify-text">{$t('spotifyExport.onSpotify')}</span>
                  {#each guessesOf(track) as guess (guess.id)}
                    <div class="flex items-center justify-between gap-2">
                      <a
                        href={spotifyTrackUrl(guess.id)}
                        target="_blank"
                        rel="noopener noreferrer"
                        class="min-w-0 truncate hover:underline {guess.best ? 'text-white' : 'text-muma-spotify-text'}"
                        title={$t('spotifyExport.listen')}
                      >
                        {guessLine(guess)}
                      </a>
                      {#if guess.best}
                        <button
                          class="shrink-0 text-xs font-bold px-3 min-h-8 rounded-full bg-brand text-black disabled:opacity-50"
                          disabled={busyRow === track.track_uid}
                          onclick={() => decide(track, { action: 'accept' })}
                        >
                          {$t('spotifyExport.accept')}
                        </button>
                      {:else}
                        <button
                          class="shrink-0 text-xs font-bold bg-white/5 hover:bg-white/10 border border-white/10 rounded-full px-3 min-h-8 disabled:opacity-50"
                          disabled={busyRow === track.track_uid}
                          onclick={() => decide(track, { action: 'pick', spotify_track_id: guess.id })}
                        >
                          {$t('spotifyExport.pick')}
                        </button>
                      {/if}
                    </div>
                  {/each}
                </div>
                <div>
                  <button
                    class="text-xs font-bold bg-white/5 hover:bg-white/10 border border-white/10 rounded-full px-3 min-h-8 disabled:opacity-50"
                    disabled={busyRow === track.track_uid}
                    onclick={() => decide(track, { action: 'reject' })}
                  >
                    {$t('spotifyExport.reject')}
                  </button>
                </div>
                {@render linkInput(track)}
              </div>
            {/each}
          </section>
        {/if}

        {#if groups.otherVersion.length > 0}
          <section class="flex flex-col gap-2">
            <h3 class="text-lg font-bold m-0">{$t('spotifyExport.otherVersionTitle')}</h3>
            <ul class="list-none p-0 m-0 flex flex-col gap-2">
              {#each groups.otherVersion as track (track.position)}
                <li class="bg-muma-spotify-light rounded-md px-3 py-2 text-sm flex items-center justify-between gap-3">
                  <span class="min-w-0 truncate">{mumaLine(track)}</span>
                  <span class="text-muma-spotify-text text-xs truncate">{$t('spotifyExport.otherVersion', { title: track.spotify_title ?? '' })}</span>
                </li>
              {/each}
            </ul>
          </section>
        {/if}

        {#if groups.notFound.length > 0}
          <section class="flex flex-col gap-2">
            <div class="flex items-center justify-between gap-3">
              <h3 class="text-lg font-bold m-0">{$t('spotifyExport.notFoundTitle')} ({groups.notFound.length})</h3>
              <button
                class="text-xs font-bold bg-white/5 hover:bg-white/10 border border-white/10 rounded-full px-3 min-h-8"
                onclick={copyList}
              >
                {$t('spotifyExport.copyList')}
              </button>
            </div>
            {@render trackList(groups.notFound, true, phase === 'ready')}
          </section>
        {/if}

        {#if groups.skipped.length > 0}
          <section class="flex flex-col gap-2">
            <h3 class="text-lg font-bold m-0">{$t('spotifyExport.skippedTitle')} ({groups.skipped.length})</h3>
            {@render trackList(groups.skipped, false, false)}
          </section>
        {/if}

        {#if groups.notInLibrary.length > 0}
          <section class="flex flex-col gap-2">
            <h3 class="text-lg font-bold m-0">{$t('spotifyExport.notInLibraryTitle')} ({groups.notInLibrary.length})</h3>
            {@render trackList(groups.notInLibrary, false, false)}
          </section>
        {/if}
      {/if}

      {#if errorMessage}
        <p class="text-sm text-red-400 m-0" role="alert">{errorMessage}</p>
      {/if}
    {/if}
  </div>
</Modal>
