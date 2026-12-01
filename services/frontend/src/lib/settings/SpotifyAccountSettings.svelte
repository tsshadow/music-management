<script>
  /**
   * The Spotify section of the account settings: which Spotify account the playlist export writes
   * to, and "Spotify ontkoppelen". Hidden while the server has no Spotify app configured
   * (docs/designs/spotify-playlist-export/).
   */
  import { onMount } from 'svelte';
  import { t } from '../i18n/index.js';
  import { notify } from '../notifications.js';
  import { disconnectSpotify, loadSpotifyAccount, spotifyAccount } from '../spotifyExport.js';

  let disconnecting = $state(false);

  onMount(() => {
    loadSpotifyAccount();
  });

  /** Deletes MuMa's access to the Spotify account and reads the state again. */
  async function disconnect() {
    disconnecting = true;
    try {
      await disconnectSpotify();
      await loadSpotifyAccount({ force: true });
      notify.success($t('spotifyExport.account.disconnected'));
    } catch (error) {
      console.error('Could not disconnect Spotify', error);
      notify.error($t('spotifyExport.account.disconnectFailed'));
    } finally {
      disconnecting = false;
    }
  }
</script>

{#if $spotifyAccount?.configured}
  <section class="bg-muma-spotify-panel rounded-lg p-6 shadow-lg border border-white/5" data-testid="spotify-account">
    <h2 class="text-xl font-bold mb-2 border-b border-white/10 pb-2">{$t('spotifyExport.account.title')}</h2>
    <p class="text-sm text-muma-spotify-text mb-4">{$t('spotifyExport.account.help')}</p>
    {#if $spotifyAccount.connected}
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <span class="font-bold">
          {$t('spotifyExport.connectedAs', { name: $spotifyAccount.display_name || $spotifyAccount.spotify_user_id || '' })}
        </span>
        <button
          onclick={disconnect}
          disabled={disconnecting}
          class="bg-muma-spotify-hover hover:bg-[#444] text-white font-bold py-2 px-8 rounded-full transition-colors whitespace-nowrap shrink-0 disabled:opacity-50"
        >
          {disconnecting ? $t('spotifyExport.account.disconnecting') : $t('spotifyExport.account.disconnect')}
        </button>
      </div>
      <p class="text-xs text-muma-spotify-text mt-4 mb-0">{$t('spotifyExport.account.revokeHelp')}</p>
    {:else}
      <p class="text-sm m-0">{$t('spotifyExport.account.notConnected')}</p>
    {/if}
  </section>
{/if}
