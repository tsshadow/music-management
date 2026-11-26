<script>
  import { t } from './i18n/index.js';
  import { platform as defaultPlatform } from './platform/index.js';
  import BrowseGrid from './BrowseGrid.svelte';
  import RecentPlacesRow from './RecentPlacesRow.svelte';

  /**
   * The desktop's Bibliotheek page, the `browse` view on a wide screen. The
   * sidebar keeps three items, so this page is where every other page starts:
   * the places opened lately, then one tile per library page -- the same grid
   * the phone's Bladeren tab shows (docs/designs/compact-sidebar/).
   */
  const { onnavigate, platform = defaultPlatform } = $props();
</script>

<div class="flex flex-col gap-6">
  <h1 class="text-3xl font-black m-0">{$t('sidebar.library')}</h1>
  <RecentPlacesRow {onnavigate} />
  <BrowseGrid {onnavigate} {platform} label={$t('sidebar.library')} />
</div>
