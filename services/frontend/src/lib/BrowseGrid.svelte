<script>
  import { platform as defaultPlatform } from './platform/index.js';
  import { viewMode } from './store.js';
  import { browseSections } from './navigation.js';
  import { t } from './i18n/index.js';
  import { TILE_COLORS } from './browseColors.js';

  /**
   * The "browse everything" grid: one coloured tile per library page. The
   * phone shows it on the Bladeren tab before a query is typed, the desktop on
   * its Bibliotheek page, which is the sidebar's way into all of these. The
   * list itself is `browseSections` in `navigation.js`, so the two screens
   * cannot drift apart; it already leaves
   * out what this shell (Downloads) or this mode (Labels, Lineups, Podcasts,
   * Festivals) cannot answer. Tapping a tile navigates to that page's own
   * route.
   */
  // `label` names the grid for assistive tech; the desktop page passes its own, so the
  // phone's grid and the desktop's are two different landmarks on the browse view.
  const { onnavigate, platform = defaultPlatform, label = null } = $props();

  const tiles = $derived(browseSections($viewMode, platform));

  function navigate(id) {
    if (onnavigate) onnavigate(id);
  }
</script>

<div class="grid grid-cols-2 md:grid-cols-[repeat(auto-fill,minmax(180px,1fr))] gap-3" aria-label={label ?? $t('mobile.browseAll')}>
  {#each tiles as tile (tile.id)}
    <button
      type="button"
      class="relative overflow-hidden rounded-lg h-[68px] px-3 py-2 border-none cursor-pointer text-left"
      style="background-color: {TILE_COLORS[tile.id]}"
      onclick={() => navigate(tile.id)}
    >
      <span class="relative z-10 text-white font-bold text-sm">{$t(tile.labelKey)}</span>
      <svg
        viewBox="0 0 24 24"
        width="36"
        height="36"
        fill="white"
        class="absolute -right-2 -bottom-2 rotate-12 opacity-40"
      >
        <path d={tile.icon}></path>
      </svg>
    </button>
  {/each}
</div>
