<!--
  Beheer > Bronnen: one card per download source (GET /api/sources), with its backoff, how many
  accounts it follows and how complete they are. A card opens the page of that source; the open
  proposals count opens the Links page.
-->
<script>
  import { t, locale, formatNumber } from '../../i18n/index.js';
  import { activeManagementTab } from '../../store.js';
  import { AlertTriangle, RotateCcw } from '@lucide/svelte';
  import { describeBackoff } from '../downloaderTiming';
  import { sourceTab } from '../sources.js';

  let { API_BASE, getHeaders, onError = () => {} } = $props();

  let sources = $state([]);
  let loading = $state(false);
  let error = $state('');

  /** Read every source card. */
  async function load() {
    loading = true;
    try {
      const res = await fetch(`${API_BASE}/api/sources`, { headers: getHeaders() });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({}));
        throw new Error(detail.detail || `HTTP ${res.status}`);
      }
      sources = (await res.json()).sources || [];
      error = '';
    } catch (err) {
      error = err.message;
      onError(err.message);
    } finally {
      loading = false;
    }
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

  $effect(() => {
    load();
  });
</script>

<section class="space-y-6 animate-in fade-in duration-300">
  <div>
    <h1 class="text-5xl font-extrabold tracking-tighter">{$t('management.groups.sources')}</h1>
    <p class="text-muma-spotify-text text-sm mt-2 max-w-3xl">{$t('management.sources.overviewHelp')}</p>
  </div>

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
  {:else if loading && !sources.length}
    <p class="text-muma-spotify-text">{$t('management.sources.loading')}</p>
  {:else}
    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
      {#each sources as card (card.key)}
        {@const backoff = describeBackoff(card.rate_state)}
        {@const totals = card.totals}
        <div class="bg-muma-spotify-panel/40 rounded-xl border border-white/5 p-5 space-y-3" data-testid="source-card">
          <button
            onclick={() => activeManagementTab.set(sourceTab(card.key))}
            class="text-left w-full space-y-1 group"
          >
            <h2 class="text-2xl font-extrabold group-hover:text-brand">{card.label}</h2>
            <p class="text-sm font-bold {toneClass(backoff.tone)}">{backoff.label}</p>
          </button>
          {#if card.error}
            <p class="text-xs text-red-400 break-all">{card.error}</p>
          {:else if totals}
            <p class="text-sm">
              {$t('management.sources.cardAccounts', { count: n(totals.accounts) })}
              {#if totals.paused} · {$t('management.sources.tilePaused', { count: n(totals.paused) })}{/if}
            </p>
            {#if card.coverage}
              <p class="text-sm text-muma-spotify-text">
                {$t('management.sources.cardCoverage', { complete: n(totals.complete), backlog: n(totals.with_backlog), remaining: n(totals.remaining) })}
              </p>
              <p class="text-sm text-muma-spotify-text">
                {$t('management.downloaders.coverage.tileRecentMonth', { count: n(totals.downloads_30d) })}
              </p>
            {/if}
          {/if}
          {#if card.links && card.open_proposals}
            <button
              onclick={() => activeManagementTab.set('sources-links')}
              class="text-xs font-bold px-3 py-1 rounded-full border border-brand/40 text-brand hover:bg-brand/10"
            >
              {$t('management.sources.cardProposals', { count: n(card.open_proposals) })}
            </button>
          {/if}
        </div>
      {/each}
    </div>
  {/if}
</section>
