<script>
  import { viewMode, authParams, favoriteGenres } from './store.js';
  import { MODE_SECTIONS, LIBRARY_PAGE_SECTION } from './navigation.js';
  import { modeForView, phoneTabForView } from './router.js';
  import { listOf, subsonicJson } from './subsonic.js';
  import { t } from './i18n/index.js';
  import SidebarHeader from './SidebarHeader.svelte';

  /**
   * The desktop sidebar: the mode switch, three destinations and the genre list.
   *
   * Home, the mode's own list (Nummers or Sets) and Bibliotheek. Every other page
   * -- playlists, favourites, history, the browse pages, the daily mixes, memories,
   * statistics, Wrapped -- is a tile on the Bibliotheek page, the same grid the
   * phone's Bladeren tab shows (docs/designs/compact-sidebar/).
   */
  const { activeView = 'home', onnavigate } = $props();
  let allGenres = $state([]);

  async function loadGenres() {
    if (!$authParams) return;
    try {
        allGenres = listOf(await subsonicJson('getGenres'), 'genres.genre')
            .filter(g => Number(g.songCount) >= 5)
            .sort((a, b) => b.songCount - a.songCount);
    } catch (e) {
        console.error("Failed to fetch genres for sidebar:", e);
    }
  }

  const displayedGenres = $derived(
    $favoriteGenres.length > 0
      ? allGenres.filter(g => $favoriteGenres.includes(g.value)).sort((a, b) => a.value.localeCompare(b.value))
      : allGenres.slice(0, 15).sort((a, b) => a.value.localeCompare(b.value))
  );

  $effect(() => {
    if ($authParams) {
        loadGenres();
    }
  });

  /** A shared section with its label resolved for this locale. */
  const labelled = (section) => ({ ...section, label: $t(section.labelKey) });

  const items = $derived([
    { id: 'home', label: $t('nav.home'), icon: 'M12.5 3.5a.5.5 0 0 1 .5 0l9 5.25a.5.5 0 0 1 .25.433V20.5a.5.5 0 0 1-.5.5h-5a.5.5 0 0 1-.5-.5v-5a.5.5 0 0 0-.5-.5h-2a.5.5 0 0 0-.5.5v5a.5.5 0 0 1-.5.5h-5a.5.5 0 0 1-.5-.5V9.183a.5.5 0 0 1 .25-.433z' },
    labelled(MODE_SECTIONS[$viewMode] ?? MODE_SECTIONS.songs),
    labelled(LIBRARY_PAGE_SECTION),
  ]);

  /**
   * Whether an item is lit for the current view. Bibliotheek stays lit on every
   * page reached from its grid (an album, a label, the statistics), the same
   * pages the phone keeps its Bladeren tab lit for; the songs and sets lists
   * light their own item instead.
   *
   * @param {string} id - The item's view identifier.
   * @returns {boolean}
   */
  function isActive(id) {
    if (id === LIBRARY_PAGE_SECTION.id) {
      return phoneTabForView(activeView) === 'browse' && modeForView(activeView) === null;
    }
    return activeView === id;
  }

  /**
   * Triggers navigation to a specific view.
   *
   * @param {string} id - The view identifier.
   */
  function navigate(id) {
    if (onnavigate) onnavigate(id);
  }
</script>

<nav class="flex flex-col gap-6 h-full">
  <SidebarHeader {onnavigate} />

  <div class="px-3 py-4">
    <div class="flex items-center gap-3">
      <button class="bg-transparent border-none p-0 text-[13px] font-bold {$viewMode === 'songs' ? 'text-white' : 'text-muma-spotify-text'} transition-colors cursor-pointer" onclick={() => viewMode.set('songs')}>{$t('nav.songs')}</button>
      <button
        class="relative flex-shrink-0 w-10 h-5 rounded-full bg-muma-spotify-light transition-colors duration-200 hover:bg-muma-spotify-highlight"
        onclick={() => viewMode.update(m => m === 'songs' ? 'sets' : 'songs')}
        aria-label={$t('sidebar.toggleMode')}
      >
        <div
          class="absolute top-0.5 left-0.5 w-4 h-4 rounded-full transition-transform duration-200 {$viewMode === 'sets' ? 'translate-x-5 bg-brand-blue' : 'bg-brand-green'}"
        ></div>
      </button>
      <button class="bg-transparent border-none p-0 text-[13px] font-bold {$viewMode === 'sets' ? 'text-white' : 'text-muma-spotify-text'} transition-colors cursor-pointer" onclick={() => viewMode.set('sets')}>{$t('nav.sets')}</button>
    </div>
  </div>

  <ul class="list-none p-0 m-0">
    {#each items as item (item.id)}
      <li class="mb-1 {isActive(item.id) ? 'text-white' : 'text-muma-spotify-text'}">
        <button
          class="flex items-center gap-4 w-full px-3 py-2 bg-transparent border-none font-bold text-sm cursor-pointer transition-colors hover:text-white text-left"
          aria-current={isActive(item.id) ? 'page' : undefined}
          onclick={() => navigate(item.id)}
        >
          <svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor">
            <path d={item.icon}></path>
          </svg>
          {item.label}
        </button>
      </li>
    {/each}
  </ul>


  <div class="genres overflow-y-auto scrollbar-hide">
    <h3 class="px-3 text-[12px] text-muma-spotify-text tracking-[1.5px] mb-3">
        {$favoriteGenres.length > 0 ? $t('sidebar.favoriteGenres') : $t('sidebar.popularGenres')}
    </h3>
    <ul class="list-none p-0 m-0">
      {#each displayedGenres as genre (genre.value)}
        <li>
          <button class="w-full px-3 py-2 bg-transparent border-none {activeView === `genre:${genre.value}` ? 'text-white' : 'text-muma-spotify-text'} text-sm font-medium cursor-pointer transition-colors hover:text-white text-left" onclick={() => navigate(`genre:${genre.value}`)}>{genre.value}</button>
        </li>
      {/each}
    </ul>
  </div>
</nav>

<style>
</style>
