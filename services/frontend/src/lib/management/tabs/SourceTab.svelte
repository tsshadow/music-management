<!--
  Beheer > Bronnen > <source>: the page of one download source (YouTube, SoundCloud, Telegram).

  One generic page for every source; what differs comes from the source's descriptor in
  GET /api/sources/<source> (`coverage`, `links`, `modes`, the add example). It lists every
  followed account with its completeness, adds accounts from pasted links, pauses, removes, and
  asks the worker to check one account now (docs/designs/sources/functional.md).
-->
<script>
  import { onDestroy } from 'svelte';
  import { t, locale, formatNumber, formatDateTime } from '../../i18n/index.js';
  import { activeManagementTab } from '../../store.js';
  import {
    AlertTriangle,
    ChevronDown,
    ChevronRight,
    ExternalLink,
    Pause,
    Play,
    Plus,
    RefreshCw,
    RotateCcw,
    Settings,
    Trash2,
    X,
  } from '@lucide/svelte';
  import { describeBackoff, formatDuration } from '../downloaderTiming';
  import { formatPercent, formatAge, barSegments, reasonLabel, stateLabel } from '../downloaderCoverage';
  import { linksOf, kindLabel, offersHandLink } from '../channelLinks.js';
  import {
    FILTERS,
    SORTS,
    filterRows,
    sortRows,
    isCounted,
    checkIsOpen,
    describeCheck,
    checkRefusal,
    addSummary,
    secondsToMinutes,
    linkChannelRequest,
  } from '../sources.js';
  import SourceTiming from '../SourceTiming.svelte';

  let { API_BASE, getHeaders, source, onMessage = () => {}, onError = () => {} } = $props();

  // 1.100 rows is fine for the browser and not for a person: show the top, ask for the rest.
  const PAGE = 100;
  // How often the page reads itself again while a "Nu checken" waits for the worker, which
  // looks for requests every 15 seconds between its rounds.
  const CHECK_POLL_MS = 5000;

  let body = $state(null);
  let loading = $state(false);
  let error = $state('');
  let showAdd = $state(false);
  let showTiming = $state(false);
  let addText = $state('');
  let addModes = $state(['audio']);
  let adding = $state(false);
  let filter = $state('all');
  let sort = $state('name');
  let query = $state('');
  let limit = $state(PAGE);
  let expanded = $state(/** @type {string|null} */ (null));
  let durations = $state(/** @type {Record<string, number|string>} */ ({}));
  let pollTimer = null;

  const descriptor = $derived(body?.source ?? null);
  const label = $derived(descriptor?.label ?? source);
  const backoff = $derived(describeBackoff(body?.rate_state));
  const visible = $derived(sortRows(filterRows(body?.accounts, filter, query), sort));
  const shown = $derived(visible.slice(0, limit));
  const hasModes = $derived((descriptor?.modes?.length ?? 0) > 0);
  const anyCheckOpen = $derived((body?.accounts ?? []).some((row) => checkIsOpen(row.check)));
  const columns = $derived(4 + (hasModes ? 1 : 0) + (descriptor?.coverage ? 1 : 0) + (descriptor?.links ? 1 : 0));

  /** The API's own explanation when it gave one, so an outage is more than a status code. */
  async function reasonFor(res) {
    const detail = await res.json().catch(() => ({}));
    return typeof detail.detail === 'string' ? detail.detail : `HTTP ${res.status}`;
  }

  /** Read the whole page of this source. */
  async function load() {
    loading = true;
    try {
      const res = await fetch(`${API_BASE}/api/sources/${source}`, { headers: getHeaders() });
      if (!res.ok) throw new Error(await reasonFor(res));
      body = await res.json();
      error = '';
    } catch (err) {
      error = err.message;
    } finally {
      loading = false;
    }
  }

  /** Send one account change, then read the page again. */
  async function send(method, path, payload) {
    const res = await fetch(`${API_BASE}/api/sources/${source}${path}`, {
      method,
      headers: getHeaders(payload ? { 'Content-Type': 'application/json' } : {}),
      body: payload ? JSON.stringify(payload) : undefined,
    });
    if (!res.ok) throw new Error(await reasonFor(res));
    return res.json();
  }

  /** Follow the accounts pasted in the add box; one link, handle or name per line. */
  async function add() {
    if (!addText.trim()) return;
    adding = true;
    try {
      const payload = { input: addText };
      if (hasModes) payload.modes = addModes;
      const result = await send('POST', '/accounts', payload);
      onMessage(addSummary(result));
      // Keep what was not understood in the box, so it can be fixed and sent again.
      addText = (result.invalid || []).join('\n');
      await load();
    } catch (err) {
      onError($t('management.sources.add.failed', { message: err.message }));
    } finally {
      adding = false;
    }
  }

  /** Pause or resume an account; a paused account is skipped by the rounds. */
  async function toggleActive(row) {
    try {
      await send('PATCH', '/accounts', { name: row.name, active: !row.active });
      onMessage($t(row.active ? 'management.sources.paused' : 'management.sources.resumed', { name: row.name }));
      await load();
    } catch (err) {
      onError(err.message);
    }
  }

  /** Follow a YouTube channel for one more form, or one less; the last form stays. */
  async function toggleMode(row, mode) {
    const modes = row.modes.includes(mode) ? row.modes.filter((m) => m !== mode) : [...row.modes, mode];
    if (!modes.length) return;
    try {
      await send('PATCH', '/accounts', { name: row.name, modes });
      await load();
    } catch (err) {
      onError(err.message);
    }
  }

  /** Save the minimum durations of a channel's forms, typed in minutes. */
  async function saveDurations(row) {
    const minDuration = {};
    for (const mode of row.modes) {
      const minutes = Number(durations[mode]);
      if (!Number.isNaN(minutes) && durations[mode] !== '') minDuration[mode] = Math.round(minutes * 60);
    }
    try {
      await send('PATCH', '/accounts', { name: row.name, min_duration: minDuration });
      onMessage($t('management.sources.durationsSaved', { name: row.name }));
      await load();
    } catch (err) {
      onError(err.message);
    }
  }

  /** Stop following an account; what was downloaded stays. */
  async function remove(row) {
    if (!confirm($t('management.sources.confirmDelete', { name: row.name }))) return;
    try {
      await send('DELETE', `/accounts?name=${encodeURIComponent(row.name)}`);
      onMessage($t('management.sources.deleted', { name: row.name }));
      if (expanded === row.name) expanded = null;
      await load();
    } catch (err) {
      onError(err.message);
    }
  }

  /** Ask the worker to check this account now, outside its schedule. */
  async function checkNow(row) {
    try {
      const res = await fetch(`${API_BASE}/api/sources/${source}/check`, {
        method: 'POST',
        headers: getHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ name: row.name }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(checkRefusal(res.status, data));
      body = {
        ...body,
        accounts: body.accounts.map((item) => (item.name === row.name ? { ...item, check: data } : item)),
      };
      onMessage($t('management.sources.check.requested', { name: row.name }));
    } catch (err) {
      onError(err.message);
    }
  }

  /** Reset the backoff of this source, after a confirmation: it is the guard against a ban. */
  async function resetBackoff() {
    if (!confirm($t('management.downloaders.confirmResetBackoff', { source: label }))) return;
    try {
      const res = await fetch(`${API_BASE}/api/downloaders/rate-state/${source}/reset`, {
        method: 'POST',
        headers: getHeaders(),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      onMessage($t('management.downloaders.backoffReset'));
      await load();
    } catch {
      onError($t('management.downloaders.backoffResetFailed'));
    }
  }

  /** Remove a confirmed link; the proposal behind it counts as rejected from then on. */
  async function unlink(channel, kind) {
    try {
      const res = await fetch(`${API_BASE}/api/channel-links/channels/${channel.id}/${kind}`, {
        method: 'DELETE',
        headers: getHeaders(),
      });
      if (!res.ok) throw new Error(await reasonFor(res));
      onMessage($t('management.downloaders.coverage.unlinked', { channel: channel.name }));
      await load();
    } catch (err) {
      onError(err.message);
    }
  }

  /** Open the Links page; with a channel, its hand-link panel starts from that channel. */
  function openLinks(channel = null) {
    linkChannelRequest.set(channel);
    activeManagementTab.set('sources-links');
  }

  /** Open or close the detail row of an account, with its durations ready to edit. */
  function toggleExpanded(row) {
    if (expanded === row.name) {
      expanded = null;
      return;
    }
    expanded = row.name;
    durations = Object.fromEntries(
      Object.entries(row.min_duration || {}).map(([mode, seconds]) => [mode, secondsToMinutes(seconds)])
    );
  }

  function toggleAddMode(mode) {
    addModes = addModes.includes(mode) ? addModes.filter((m) => m !== mode) : [...addModes, mode];
  }

  function toneClass(tone) {
    if (tone === 'parked') return 'text-red-400';
    if (tone === 'slowed') return 'text-yellow-400';
    if (tone === 'ok') return 'text-brand';
    return 'text-muma-spotify-text';
  }

  function n(value) {
    if (value === null || value === undefined) return '—';
    return formatNumber(value, $locale);
  }

  function when(iso) {
    return iso ? formatDateTime(iso, $locale) : '';
  }

  // A new source (the sidebar moved from YouTube to SoundCloud) starts from a clean page.
  $effect(() => {
    void source;
    body = null;
    expanded = null;
    showAdd = false;
    showTiming = false;
    limit = PAGE;
    load();
  });

  // Poll only while a check waits for the worker; stop as soon as none is open.
  $effect(() => {
    if (anyCheckOpen && !pollTimer) {
      pollTimer = setInterval(load, CHECK_POLL_MS);
    } else if (!anyCheckOpen && pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  });

  onDestroy(() => {
    if (pollTimer) clearInterval(pollTimer);
  });
</script>

<section class="space-y-6 animate-in fade-in duration-300">
  <div class="flex flex-wrap items-end justify-between gap-4">
    <div>
      <h1 class="text-5xl font-extrabold tracking-tighter">{label}</h1>
      <p class="text-sm font-bold mt-2 {toneClass(backoff.tone)}">{backoff.label}</p>
      {#if backoff.advice}
        <p class="text-sm mt-1 max-w-xl {toneClass(backoff.tone)}">{backoff.advice}</p>
      {/if}
      {#if body?.rate_state}
        {@const state = body.rate_state}
        <p class="text-xs text-muma-spotify-text mt-1">
          {$t('management.downloaders.cadence', { sweep: formatDuration(state.effective_sweep_interval), cooldown: formatDuration(state.effective_account_cooldown) })}
          {#if state.last_429_at} · {$t('management.downloaders.last429', { date: when(state.last_429_at) })}{/if}
        </p>
      {/if}
    </div>
    <div class="flex flex-wrap gap-3">
      {#if backoff.tone === 'parked' || backoff.tone === 'slowed'}
        <button
          onclick={resetBackoff}
          class="flex items-center gap-2 text-sm font-bold text-muma-spotify-text hover:text-white border border-white/10 rounded-full px-4 py-2"
        >
          <RotateCcw size={14} /> {$t('management.downloaders.resetBackoff')}
        </button>
      {/if}
      <button
        onclick={() => (showTiming = !showTiming)}
        aria-pressed={showTiming}
        class="flex items-center gap-2 text-sm font-bold border rounded-full px-4 py-2 {showTiming ? 'border-brand text-brand' : 'border-white/10 text-muma-spotify-text hover:text-white'}"
      >
        <Settings size={14} /> {$t('management.sources.timing')}
      </button>
      <button
        onclick={load}
        aria-label={$t('management.sources.refresh')}
        title={$t('management.sources.refresh')}
        class="flex items-center gap-2 text-sm font-bold text-muma-spotify-text hover:text-white border border-white/10 rounded-full px-4 py-2"
      >
        <RefreshCw size={14} />
      </button>
      <button
        onclick={() => (showAdd = !showAdd)}
        aria-expanded={showAdd}
        class="flex items-center gap-2 bg-brand text-black font-extrabold px-5 py-2 rounded-full hover:scale-105 transition-transform"
      >
        <Plus size={16} /> {$t('management.sources.add.button')}
      </button>
    </div>
  </div>

  {#if showTiming}
    <SourceTiming {API_BASE} {getHeaders} {source} {label} {onMessage} {onError} />
  {/if}

  {#if showAdd}
    <form
      onsubmit={(event) => { event.preventDefault(); add(); }}
      class="bg-muma-spotify-panel p-6 rounded-xl border border-white/5 space-y-4"
    >
      <label for="source-add" class="block text-xs font-bold text-muma-spotify-text uppercase">
        {$t('management.sources.add.label')}
      </label>
      <textarea
        id="source-add"
        rows="4"
        bind:value={addText}
        placeholder={descriptor?.add_example ?? ''}
        class="w-full bg-muma-spotify-dark border border-muma-spotify-panel rounded-md p-3 text-white font-mono text-sm focus:outline-none focus:border-brand"
      ></textarea>
      <p class="text-xs text-muma-spotify-text">{$t('management.sources.add.help')}</p>
      {#if hasModes}
        <fieldset class="flex flex-wrap gap-4">
          <legend class="text-xs font-bold text-muma-spotify-text uppercase mb-2">{$t('management.sources.modes')}</legend>
          {#each descriptor.modes as mode (mode)}
            <label class="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={addModes.includes(mode)} onchange={() => toggleAddMode(mode)} />
              {$t(`management.sources.mode.${mode}`)}
            </label>
          {/each}
        </fieldset>
      {/if}
      <button
        type="submit"
        disabled={adding || !addText.trim() || (hasModes && !addModes.length)}
        class="bg-brand text-black font-extrabold px-6 py-2 rounded-full hover:scale-105 transition-transform disabled:opacity-50 disabled:hover:scale-100"
      >
        {$t('management.sources.add.submit')}
      </button>
    </form>
  {/if}

  {#if error}
    <div class="bg-red-500/10 border border-red-500/30 rounded-xl p-6 space-y-3">
      <h3 class="text-lg font-bold flex items-center gap-2 text-red-400">
        <AlertTriangle size={20} /> {$t('management.sources.unavailable')}
      </h3>
      <p class="text-xs font-mono text-red-300 break-all">{error}</p>
      <button
        onclick={load}
        class="flex items-center gap-2 text-sm font-bold text-white border border-white/20 rounded-full px-4 py-2 hover:bg-white/5"
      >
        <RotateCcw size={14} /> {$t('management.downloaders.retry')}
      </button>
    </div>
  {:else if loading && !body}
    <p class="text-muma-spotify-text">{$t('management.sources.loading')}</p>
  {:else if body}
    {@const totals = body.totals}
    <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
      <div class="bg-muma-spotify-panel/40 rounded-xl border border-white/5 p-4">
        <p class="text-xs uppercase font-bold text-muma-spotify-text">{$t('management.sources.tileAccounts')}</p>
        <p class="text-2xl font-extrabold mt-1">{n(totals.accounts)}</p>
        {#if totals.paused}
          <p class="text-xs text-muma-spotify-text mt-1">{$t('management.sources.tilePaused', { count: n(totals.paused) })}</p>
        {/if}
      </div>
      {#if descriptor.coverage}
        <div class="bg-muma-spotify-panel/40 rounded-xl border border-white/5 p-4">
          <p class="text-xs uppercase font-bold text-muma-spotify-text">{$t('management.downloaders.coverage.tileComplete')}</p>
          <p class="text-2xl font-extrabold mt-1 text-brand">{n(totals.complete)}</p>
          <p class="text-xs text-muma-spotify-text mt-1">
            {$t('management.downloaders.coverage.tileBacklog', { count: n(totals.with_backlog) })}
            {#if totals.never_counted} · {$t('management.downloaders.coverage.tileUncounted', { count: n(totals.never_counted) })}{/if}
          </p>
        </div>
        <div class="bg-muma-spotify-panel/40 rounded-xl border border-white/5 p-4">
          <p class="text-xs uppercase font-bold text-muma-spotify-text">{$t('management.downloaders.coverage.tileRemaining')}</p>
          <p class="text-2xl font-extrabold mt-1">{n(totals.remaining)}</p>
          <p class="text-xs text-muma-spotify-text mt-1">{$t('management.downloaders.coverage.tileOf', { held: n(totals.held), listed: n(totals.listed) })}</p>
        </div>
        <div class="bg-muma-spotify-panel/40 rounded-xl border border-white/5 p-4">
          <p class="text-xs uppercase font-bold text-muma-spotify-text">{$t('management.downloaders.coverage.tileRecent')}</p>
          <p class="text-2xl font-extrabold mt-1">{n(totals.downloads_7d)}</p>
          <p class="text-xs text-muma-spotify-text mt-1">{$t('management.downloaders.coverage.tileRecentMonth', { count: n(totals.downloads_30d) })}</p>
        </div>
      {/if}
    </div>

    {#if descriptor.coverage && totals.write_offs?.some((item) => item.count)}
      <p class="text-xs text-muma-spotify-text" title={$t('management.downloaders.coverage.writeOffsHelp')}>
        {$t('management.downloaders.coverage.writeOffs')}:
        {#each totals.write_offs.filter((item) => item.count) as item, index (item.reason)}
          {index ? ' · ' : ''}<span class="font-bold text-white">{n(item.count)}</span> {reasonLabel(item.reason)}
        {/each}
      </p>
    {/if}

    {#if !body.accounts.length}
      <div class="bg-muma-spotify-panel/40 rounded-xl border border-white/5 p-6 text-sm text-muma-spotify-text space-y-2">
        <p>{$t('management.sources.empty', { source: label })}</p>
        {#if source === 'telegram'}
          <p>{$t('management.sources.telegramFallback')}</p>
        {/if}
      </div>
    {:else}
      <div class="flex flex-wrap items-center gap-3">
        <input
          type="search"
          bind:value={query}
          oninput={() => (limit = PAGE)}
          placeholder={$t('management.sources.search')}
          aria-label={$t('management.sources.search')}
          class="bg-muma-spotify-dark border border-muma-spotify-panel rounded-md p-2 text-white text-sm focus:outline-none focus:border-brand"
        />
        <select bind:value={filter} aria-label={$t('management.sources.filter')} class="bg-muma-spotify-dark border border-muma-spotify-panel rounded-md p-2 text-white text-sm focus:outline-none focus:border-brand">
          {#each FILTERS.filter((key) => descriptor.coverage || key === 'all' || key === 'paused') as key (key)}
            <option value={key}>{$t(`management.sources.filters.${key}`)}</option>
          {/each}
        </select>
        <select bind:value={sort} aria-label={$t('management.sources.sort')} class="bg-muma-spotify-dark border border-muma-spotify-panel rounded-md p-2 text-white text-sm focus:outline-none focus:border-brand">
          {#each SORTS.filter((key) => descriptor.coverage || key === 'name' || key === 'lastChecked') as key (key)}
            <option value={key}>{$t(`management.sources.sorts.${key}`)}</option>
          {/each}
        </select>
        <span class="text-xs text-muma-spotify-text ml-auto">{$t('management.downloaders.coverage.rowCount', { shown: n(shown.length), total: n(visible.length) })}</span>
      </div>

      <div class="bg-muma-spotify-panel/40 rounded-xl border border-white/5 overflow-x-auto">
        <table class="w-full text-left">
          <thead class="bg-black/20 text-xs uppercase text-muma-spotify-text">
            <tr>
              <th class="p-4">{$t('management.sources.colAccount')}</th>
              {#if hasModes}<th class="p-4">{$t('management.sources.modes')}</th>{/if}
              {#if descriptor.coverage}<th class="p-4 w-1/4">{$t('management.downloaders.coverage.colProgress')}</th>{/if}
              <th class="p-4">{$t('management.sources.colActivity')}</th>
              {#if descriptor.links}<th class="p-4">{$t('management.downloaders.coverage.colLinked')}</th>{/if}
              <th class="p-4">{$t('management.sources.colCheck')}</th>
              <th class="p-4 text-right">{$t('management.sources.colActions')}</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-muma-spotify-panel/30">
            {#each shown as row (row.name)}
              {@const bar = barSegments(row)}
              <tr class="hover:bg-white/5 transition-colors {row.active ? '' : 'opacity-50'}" data-testid="source-row">
                <td class="p-4 font-bold">
                  <div class="flex items-center gap-2">
                    <button
                      onclick={() => toggleExpanded(row)}
                      aria-expanded={expanded === row.name}
                      aria-label={$t('management.sources.details', { name: row.name })}
                      class="text-muma-spotify-text hover:text-white"
                    >
                      {#if expanded === row.name}<ChevronDown size={16} />{:else}<ChevronRight size={16} />{/if}
                    </button>
                    <a href={row.url} target="_blank" rel="noreferrer" class="flex items-center gap-2 hover:text-brand break-all">
                      {row.name} <ExternalLink size={14} class="shrink-0" />
                    </a>
                  </div>
                  {#if !row.active}
                    <span class="text-xs font-bold uppercase text-yellow-400">{$t('management.sources.pausedBadge')}</span>
                  {/if}
                </td>
                {#if hasModes}
                  <td class="p-4">
                    <div class="flex gap-2">
                      {#each descriptor.modes as mode (mode)}
                        {@const on = row.modes.includes(mode)}
                        <button
                          onclick={() => toggleMode(row, mode)}
                          disabled={on && row.modes.length === 1}
                          aria-pressed={on}
                          title={$t(on ? 'management.sources.modeOff' : 'management.sources.modeOn', { mode: $t(`management.sources.mode.${mode}`) })}
                          class="text-xs font-bold uppercase px-2 py-0.5 rounded-full border disabled:cursor-not-allowed {on ? 'bg-brand/20 text-brand border-brand/40' : 'text-muma-spotify-text border-white/10 hover:text-white'}"
                        >
                          {$t(`management.sources.mode.${mode}`)}
                        </button>
                      {/each}
                    </div>
                  </td>
                {/if}
                {#if descriptor.coverage}
                  <td class="p-4">
                    {#if isCounted(row)}
                      <div class="flex h-2 rounded-full overflow-hidden bg-white/10" title="{n(row.held)} {$t('management.downloaders.coverage.held')} · {n(row.excluded)} {$t('management.downloaders.coverage.excluded')} · {n(row.remaining)} {$t('management.downloaders.coverage.remaining')}">
                        <div class="bg-brand" style="width: {bar.held}%"></div>
                        <div class="bg-white/30" style="width: {bar.excluded}%"></div>
                      </div>
                      <p class="text-xs text-muma-spotify-text mt-1">
                        <span class="text-white font-bold">{n(row.held)}</span> / {n(row.listed)} · {formatPercent(row.coverage)}
                        {#if row.remaining} · {$t('management.sources.toGo', { count: n(row.remaining) })}{/if}
                      </p>
                    {:else}
                      <p class="text-xs text-muma-spotify-text italic">{$t('management.downloaders.coverage.uncounted')}</p>
                    {/if}
                  </td>
                {/if}
                <td class="p-4 text-xs text-muma-spotify-text">
                  {#if descriptor.coverage}
                    <span title={when(row.last_download_at)}>
                      {$t('management.sources.lastDownload', { age: formatAge(row.last_download_at) ?? $t('management.downloaders.coverage.unknown') })}
                    </span><br />
                  {/if}
                  <span title={when(row.last_checked_at)}>
                    {#if row.last_checked_at}
                      {$t('management.downloaders.coverage.checked', { age: formatAge(row.last_checked_at) })}
                    {:else}
                      {$t('management.sources.neverChecked')}
                    {/if}
                  </span>
                </td>
                {#if descriptor.links}
                  <td class="p-4 text-sm">
                    <div class="flex flex-wrap items-center gap-2">
                      {#each linksOf(row.channel) as link (link.kind)}
                        <span class="inline-flex items-center gap-1 text-xs font-bold px-2 py-0.5 rounded-full {link.kind === 'label' ? 'bg-white/10 text-white' : 'bg-brand/20 text-brand'}" title={kindLabel(link.kind)}>
                          {link.name}
                          <button
                            onclick={() => unlink(row.channel, link.kind)}
                            aria-label={$t('management.downloaders.coverage.unlink', { name: link.name })}
                            title={$t('management.downloaders.coverage.unlink', { name: link.name })}
                            class="opacity-60 hover:opacity-100"
                          >
                            <X size={12} />
                          </button>
                        </span>
                      {/each}
                      {#if row.channel?.open_proposals}
                        <button
                          onclick={() => openLinks()}
                          class="text-xs font-bold px-2 py-0.5 rounded-full border border-brand/40 text-brand hover:bg-brand/10"
                        >
                          {$t('management.downloaders.coverage.linkProposal')}
                        </button>
                      {:else if offersHandLink(row.channel)}
                        <button
                          onclick={() => openLinks(row.channel)}
                          title={$t('management.downloaders.coverage.linkByHandTitle', { channel: row.channel.name })}
                          class="text-xs font-bold px-2 py-0.5 rounded-full border border-white/20 text-muma-spotify-text hover:text-white hover:border-white"
                        >
                          {$t('management.downloaders.coverage.linkByHand')}
                        </button>
                      {/if}
                    </div>
                  </td>
                {/if}
                <td class="p-4 text-xs">
                  <button
                    onclick={() => checkNow(row)}
                    disabled={checkIsOpen(row.check) || !row.active}
                    title={row.active ? $t('management.sources.check.title') : $t('management.sources.check.pausedTitle')}
                    class="font-bold px-3 py-1 rounded-full border border-white/20 text-white hover:border-brand hover:text-brand disabled:opacity-50 disabled:hover:border-white/20 disabled:hover:text-white whitespace-nowrap"
                  >
                    {$t('management.sources.check.button')}
                  </button>
                  {#if row.check}
                    <p class="mt-1 {row.check.state === 'failed' || row.check.state === 'skipped' ? 'text-red-400' : 'text-muma-spotify-text'}" title={when(row.check.finished_at || row.check.requested_at)}>
                      {describeCheck(row.check)}
                    </p>
                  {/if}
                </td>
                <td class="p-4">
                  <div class="flex justify-end gap-3">
                    <button
                      onclick={() => toggleActive(row)}
                      aria-label={$t(row.active ? 'management.sources.pause' : 'management.sources.resume', { name: row.name })}
                      title={$t(row.active ? 'management.sources.pause' : 'management.sources.resume', { name: row.name })}
                      class="text-muma-spotify-text hover:text-white"
                    >
                      {#if row.active}<Pause size={16} />{:else}<Play size={16} />{/if}
                    </button>
                    <button
                      onclick={() => remove(row)}
                      aria-label={$t('management.sources.delete', { name: row.name })}
                      title={$t('management.sources.delete', { name: row.name })}
                      class="text-muma-spotify-text hover:text-red-500"
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>
                </td>
              </tr>
              {#if expanded === row.name}
                <tr class="bg-black/20">
                  <td colspan={columns} class="p-4 space-y-4 text-sm">
                    {#if descriptor.coverage}
                      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {#each row.forms as form (form.key)}
                          <div class="bg-muma-spotify-panel/40 rounded-lg p-3 space-y-1">
                            {#if form.mode}
                              <p class="text-xs font-bold uppercase text-muma-spotify-text">{$t(`management.sources.mode.${form.mode}`)}</p>
                            {/if}
                            <p>
                              {#if isCounted(form)}
                                <span class="font-bold">{n(form.held)}</span> / {n(form.listed)} · {formatPercent(form.coverage)}
                                · {n(form.excluded)} {$t('management.downloaders.coverage.excluded')}
                                · {n(form.remaining)} {$t('management.downloaders.coverage.remaining')}
                              {:else}
                                <span class="italic text-muma-spotify-text">{$t('management.downloaders.coverage.uncounted')}</span>
                              {/if}
                            </p>
                            <p class="text-xs text-muma-spotify-text">
                              {$t('management.sources.deepPass')}:
                              {#if form.snapshot_at}{formatAge(form.snapshot_at)} · {stateLabel(form.state)}{:else}{stateLabel(null)}{/if}
                            </p>
                          </div>
                        {/each}
                      </div>
                    {/if}
                    {#if hasModes}
                      <form
                        onsubmit={(event) => { event.preventDefault(); saveDurations(row); }}
                        class="flex flex-wrap items-end gap-4"
                      >
                        {#each row.modes as mode (mode)}
                          <div>
                            <label for="min-{mode}" class="block text-xs font-bold text-muma-spotify-text uppercase mb-1">
                              {$t('management.sources.minDuration', { mode: $t(`management.sources.mode.${mode}`) })}
                            </label>
                            <input
                              id="min-{mode}"
                              type="number"
                              min="0"
                              max="1440"
                              bind:value={durations[mode]}
                              class="w-28 bg-muma-spotify-dark border border-muma-spotify-panel rounded-md p-2 text-white focus:outline-none focus:border-brand"
                            />
                          </div>
                        {/each}
                        <button type="submit" class="text-sm font-bold border border-white/20 rounded-full px-4 py-2 hover:border-brand hover:text-brand">
                          {$t('management.sources.saveDurations')}
                        </button>
                      </form>
                    {/if}
                    {#if row.soundcloud_id}
                      <p class="text-xs text-muma-spotify-text">SoundCloud ID: {row.soundcloud_id}</p>
                    {/if}
                  </td>
                </tr>
              {/if}
            {:else}
              <tr><td colspan={columns} class="p-6 text-center text-muma-spotify-text">{$t('management.sources.noMatch')}</td></tr>
            {/each}
          </tbody>
        </table>
        {#if visible.length > shown.length}
          <div class="p-4 text-center border-t border-white/5">
            <button onclick={() => (limit += PAGE)} class="text-sm font-bold text-muma-spotify-text hover:text-white border border-white/10 rounded-full px-4 py-2">
              {$t('management.downloaders.coverage.showMore', { count: n(Math.min(PAGE, visible.length - shown.length)) })}
            </button>
          </div>
        {/if}
      </div>
    {/if}
  {/if}
</section>
