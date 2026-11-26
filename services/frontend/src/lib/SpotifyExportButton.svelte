<script>
  /**
   * The "Spotify" button that opens the export dialog for one MuMa list, visible by itself next to
   * the list's play button or in its filter bar, never inside a menu. Hidden while the server has
   * no Spotify app configured. When the browser comes back from the Spotify sign-in for this list,
   * the dialog opens again on its own.
   */
  import { onMount } from 'svelte';
  import { ListMusic } from '@lucide/svelte';
  import { t } from './i18n/index.js';
  import SpotifyExportDialog from './SpotifyExportDialog.svelte';
  import { loadSpotifyAccount, spotifyAccount, spotifyReturn, takePendingExport } from './spotifyExport.js';

  /**
   * @typedef {Object} Props
   * @property {'lms'|'dynamic'|'list'} source - What kind of MuMa list this is.
   * @property {string} ref - The playlist id, or for a `list` its canonical definition string.
   * @property {string} [name] - The default Spotify playlist name.
   * @property {Record<string, unknown>} [definition] - For a `list`: its canonical query.
   * @property {(onProgress: (count: number) => void) => Promise<string[]>} [collectTracks] - For a
   *   `list`: returns the LMS track ids in the list's order.
   */

  /** @type {Props} */
  let { source, ref, name = '', definition = undefined, collectTracks = undefined } = $props();

  let open = $state(false);

  onMount(() => {
    loadSpotifyAccount();
  });

  // Back from the Spotify sign-in that started from this list: continue where the user was.
  $effect(() => {
    if ($spotifyReturn === 'connected' && takePendingExport(source, ref)) open = true;
  });
</script>

{#if $spotifyAccount?.configured}
  <button
    class="shrink-0 flex items-center gap-1.5 bg-transparent border border-muma-spotify-muted hover:border-white text-white text-xs font-bold px-3 min-h-8 rounded-full cursor-pointer transition-colors whitespace-nowrap"
    title={$t('spotifyExport.buttonTitle')}
    data-testid="spotify-export-button"
    onclick={() => (open = true)}
  >
    <ListMusic size={14} aria-hidden="true" />
    <span>{$t('spotifyExport.button')}</span>
  </button>
{/if}

{#if open}
  <SpotifyExportDialog {source} {ref} {name} {definition} {collectTracks} onclose={() => (open = false)} />
{/if}
