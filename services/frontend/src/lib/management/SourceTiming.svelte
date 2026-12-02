<!--
  The timing settings of one source (Beheer > Bronnen > <source>, the gear button): how often
  the worker sweeps, how long an account rests, how it backs off after a rate limit. The knobs
  and their limits come from GET /api/downloaders/settings; a save sends only the changed ones.
-->
<script>
  import { t } from '../i18n/index.js';
  import { RotateCcw, AlertTriangle } from '@lucide/svelte';
  import { formatDuration, changedValues } from './downloaderTiming';

  let { API_BASE, getHeaders, source, label = source, onMessage = () => {}, onError = () => {} } = $props();

  let fields = $state([]);
  let edited = $state({});
  let loading = $state(false);
  let loadError = $state('');
  let saveError = $state('');
  let saving = $state(false);

  /** The API's own explanation when it gave one, so an outage is more than a status code. */
  async function reasonFor(res) {
    const detail = await res.json().catch(() => ({}));
    return detail.detail || `HTTP ${res.status}`;
  }

  /** Read the knobs of this source; an outage is shown in the panel, not only in a toast. */
  async function load() {
    loading = true;
    try {
      const res = await fetch(`${API_BASE}/api/downloaders/settings`, { headers: getHeaders() });
      if (!res.ok) throw new Error(await reasonFor(res));
      const data = await res.json();
      const entry = (data.sources || []).find((item) => item.source === source);
      fields = entry ? entry.fields : [];
      edited = Object.fromEntries(fields.map((field) => [field.key, field.value]));
      loadError = '';
    } catch (err) {
      loadError = err.message;
      fields = [];
      onError(`${$t('management.downloaders.timingLoadFailed')} ${err.message}`);
    } finally {
      loading = false;
    }
  }

  /** Send the knobs that differ from what is stored, then read them back. */
  async function save() {
    const updates = changedValues(fields, edited);
    if (!Object.keys(updates).length) {
      onMessage($t('management.downloaders.nothingChanged'));
      return;
    }
    saving = true;
    try {
      const res = await fetch(`${API_BASE}/api/downloaders/settings`, {
        method: 'POST',
        headers: getHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ source, updates }),
      });
      if (!res.ok) throw new Error(await reasonFor(res));
      onMessage($t('management.downloaders.timingSaved', { source: label }));
      saveError = '';
      await load();
    } catch (err) {
      // A toast is gone by the time you look back at the form, and the field it
      // failed on still shows the value you typed, as if it had been accepted.
      saveError = err.message;
      onError($t('management.downloaders.saveFailedDetail', { message: err.message }));
    } finally {
      saving = false;
    }
  }

  $effect(() => {
    void source;
    load();
  });
</script>

<div class="bg-muma-spotify-panel/40 rounded-xl border border-white/5 overflow-hidden">
  <div class="flex flex-wrap items-center justify-between gap-4 p-6 bg-black/20">
    <p class="text-sm text-muma-spotify-text max-w-3xl">{$t('management.downloaders.timingHelp')}</p>
    <button
      onclick={save}
      disabled={saving || !fields.length}
      class="bg-brand text-black font-extrabold px-6 py-2 rounded-full hover:scale-105 transition-transform disabled:opacity-50 disabled:hover:scale-100"
    >
      {saving ? $t('management.downloaders.savingUpper') : $t('management.downloaders.saveUpper')}
    </button>
  </div>

  {#if loading && !fields.length}
    <p class="p-6 text-muma-spotify-text">{$t('management.downloaders.loadingSettings')}</p>
  {/if}

  {#if loadError}
    <div class="m-6 bg-red-500/10 border border-red-500/30 rounded-xl p-6 space-y-3">
      <h3 class="text-lg font-bold flex items-center gap-2 text-red-400">
        <AlertTriangle size={20} /> {$t('management.downloaders.timingUnavailable')}
      </h3>
      <p class="text-sm text-muma-spotify-text">{$t('management.downloaders.timingUnavailableHelp')}</p>
      <p class="text-xs font-mono text-red-300 break-all">{loadError}</p>
      <button
        onclick={load}
        class="flex items-center gap-2 text-sm font-bold text-white border border-white/20 rounded-full px-4 py-2 hover:bg-white/5"
      >
        <RotateCcw size={14} /> {$t('management.downloaders.retry')}
      </button>
    </div>
  {/if}

  {#if saveError}
    <p class="px-6 pt-4 text-sm text-red-400 flex items-start gap-2">
      <AlertTriangle size={16} class="shrink-0 mt-0.5" />
      <span>
        {$t('management.downloaders.saveFailed')}
        <span class="font-mono text-xs text-red-300 break-all">{saveError}</span>
      </span>
    </p>
  {/if}

  {#if fields.length}
    <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6 p-6">
      {#each fields as field (field.key)}
        <div>
          <label for="{source}-{field.key}" class="block text-xs font-bold text-muma-spotify-text uppercase mb-2">
            {field.key.replace(/_/g, ' ')}
          </label>
          <div class="flex items-center gap-2">
            <input
              id="{source}-{field.key}"
              type="number"
              min={field.minimum}
              max={field.maximum}
              bind:value={edited[field.key]}
              class="w-full bg-muma-spotify-dark border border-muma-spotify-panel rounded-md p-2 text-white focus:outline-none focus:border-brand"
            />
            <span class="text-xs text-muma-spotify-text whitespace-nowrap">{field.unit}</span>
          </div>
          <p class="text-xs text-muma-spotify-text mt-1">{field.description}</p>
          <p class="text-xs text-muma-spotify-text opacity-60 mt-1">
            {$t('management.downloaders.fieldDefault', { value: field.default })}
            {#if field.unit === 'seconds'} ({formatDuration(field.default)}){/if}
            · {$t('management.downloaders.fieldAllowed', { min: field.minimum, max: field.maximum })}
          </p>
        </div>
      {/each}
    </div>
  {/if}
</div>
