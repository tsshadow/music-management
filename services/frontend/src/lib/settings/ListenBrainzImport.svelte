<script>
  /**
   * Imports this account's own listens from ListenBrainz into its MuMa history, and lists the
   * account's last imports. MuMa refuses an import into someone else's history for a listener
   * (`_may_write_history_for`); Beheer keeps the form that names another user.
   */
  import { onDestroy, onMount } from 'svelte';
  import { t, format } from '../i18n/index.js';
  import { credentials, mumaUser } from '../store.js';
  import { apiBase, fetchMumaJson, getHeaders } from '../mumaApi.js';

  const username = $derived($mumaUser?.username || $credentials?.username || '');

  let lbUsername = $state('');
  let imports = $state([]);
  let isImporting = $state(false);
  let message = $state('');
  let isError = $state(false);
  let pollInterval = null;

  /** MuMa compares user names without case (`same_username`), so this list does too. */
  function same(a, b) {
    return String(a ?? '').toLowerCase() === String(b ?? '').toLowerCase();
  }

  /** Stops the progress poll, if one is running. */
  function stopPolling() {
    if (pollInterval) clearInterval(pollInterval);
    pollInterval = null;
  }

  onDestroy(stopPolling);
  onMount(fetchImports);

  /** The last imports of this account. An admin gets everyone's from the API; this list is personal. */
  async function fetchImports() {
    try {
      const rows = await fetchMumaJson(`${apiBase()}/api/scrobble/import/latest`, { headers: getHeaders() });
      imports = (Array.isArray(rows) ? rows : []).filter((row) => same(row.username, username));
    } catch (e) {
      console.error('Failed to fetch listen history imports', e);
    }
  }

  /** Starts the import and polls its progress until it stops running. */
  async function startImport(event) {
    event.preventDefault();
    if (!username) return;
    isImporting = true;
    message = '';
    isError = false;
    try {
      const body = { username };
      if (lbUsername.trim()) body.lb_username = lbUsername.trim();
      const res = await fetch(`${apiBase()}/api/scrobble/import/listenbrainz`, {
        method: 'POST',
        headers: getHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify(body)
      });
      if (!res.ok) {
        isError = true;
        message = $t('settings.account.import.failed');
        isImporting = false;
        return;
      }
      const data = await res.json();
      message = $t('settings.account.import.started', { name: data.lb_username || username });
      await fetchImports();
      stopPolling();
      pollInterval = setInterval(async () => {
        await fetchImports();
        if (!imports.some((row) => row.status === 'running' || row.status === 'pending')) {
          stopPolling();
          isImporting = false;
        }
      }, 3000);
    } catch {
      isError = true;
      message = $t('settings.saveNetworkError');
      isImporting = false;
    }
  }
</script>

<section class="bg-muma-spotify-panel rounded-lg p-6 shadow-lg border border-white/5" data-testid="listenbrainz-import">
  <h2 class="text-xl font-bold mb-2 border-b border-white/10 pb-2">{$t('settings.account.import.title')}</h2>
  <p class="text-sm text-muma-spotify-text mb-6">{$t('settings.account.import.help')}</p>

  <form onsubmit={startImport} class="flex flex-col md:flex-row gap-4 md:items-end">
    <div class="flex flex-col gap-2 flex-1 min-w-0">
      <label for="lb-own-user" class="text-xs font-bold text-muma-spotify-text uppercase">{$t('settings.account.import.lbUsername')}</label>
      <input
        id="lb-own-user"
        type="text"
        bind:value={lbUsername}
        placeholder={username}
        class="bg-muma-spotify-light text-white px-4 py-2 rounded border border-white/10 outline-none focus:border-brand"
      />
    </div>
    <button
      type="submit"
      disabled={isImporting || !username}
      class="bg-muma-spotify-hover hover:bg-[#444] text-white font-bold py-2 px-8 rounded-full transition-colors whitespace-nowrap shrink-0 disabled:opacity-50"
    >
      {isImporting ? $t('settings.account.import.running') : $t('settings.account.import.start')}
    </button>
  </form>

  {#if message}
    <p class="mt-3 text-sm {isError ? 'text-red-500' : 'text-brand'}">{message}</p>
  {/if}

  {#if imports.length > 0}
    <ul class="mt-6 flex flex-col gap-2 list-none p-0 m-0">
      {#each imports as row (row.id ?? row.started_at)}
        <li class="flex items-center justify-between gap-4 text-sm bg-muma-spotify-light rounded-md px-4 py-3">
          <span class="min-w-0 truncate">{row.lb_username} · {$format.dateTime(row.started_at)}</span>
          <span class="text-muma-spotify-text whitespace-nowrap">
            {$t(`settings.account.import.status.${row.status}`)} · {row.processed ?? 0} / {row.total_found ?? 0}
          </span>
        </li>
      {/each}
    </ul>
  {/if}
</section>

<style>
  .text-brand {
    color: #1ed760;
  }
</style>
