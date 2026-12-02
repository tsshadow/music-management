<script>
  /**
   * The song browser of the guest page (docs/designs/jam-guest-browser/). It lists the newest
   * songs before the guest types, narrows them with one genre and one label, and searches every
   * typed word in the title or the artist. A row has the cover, title, artist, duration and Add.
   * The page owns the queue: it passes the queued track uids and `onadd`.
   */
  import { onMount } from 'svelte';
  import { t } from '../i18n/index.js';
  import { formatTime } from '../playerProgress.js';
  import BottomSheet from '../BottomSheet.svelte';
  import { SEARCH_DEBOUNCE_MS, filterFacets, guestApi, guestCoverUrl, isSearchable } from './jamGuest.js';

  /**
   * @typedef {Object} Props
   * @property {object} session - The guest session (jam id and credential).
   * @property {string[]} queued - Track uids that are in the queue or were just added.
   * @property {function(object): Promise<boolean>} onadd - Adds a result; true when the server took it.
   * @property {function(any): void} onerror - Shows a failed request.
   */

  /** @type {Props} */
  let { session, queued = [], onadd, onerror } = $props();

  let query = $state('');
  let genre = $state(null);
  let label = $state(null);
  let results = $state([]);
  let nextOffset = $state(null);
  let loading = $state(false);
  let loadingMore = $state(false);
  let facets = $state({ genres: [], labels: [] });
  /** 'genre' | 'label' | null */
  let openSheet = $state(null);
  let sheetFilter = $state('');
  /** Track uids with an add on its way. */
  let adding = $state([]);

  let searchTimer = null;
  let round = 0;

  const sheetEntries = $derived(
    filterFacets(openSheet === 'genre' ? facets.genres : openSheet === 'label' ? facets.labels : [], sheetFilter),
  );
  const filtered = $derived(genre !== null || label !== null);

  /** The filters of the next request. */
  function filters(offset = 0) {
    return { genreId: genre?.id ?? null, labelId: label?.id ?? null, offset };
  }

  /** Asks for the first page; an older answer that comes back later is dropped. */
  async function load() {
    if (searchTimer) clearTimeout(searchTimer);
    searchTimer = null;
    if (!session || !isSearchable(query)) return;
    const mine = ++round;
    loading = true;
    try {
      const page = await guestApi.search(session, query, filters());
      if (mine !== round) return;
      results = page.results;
      nextOffset = page.nextOffset;
    } catch (error) {
      if (mine === round) onerror?.(error);
    } finally {
      if (mine === round) loading = false;
    }
  }

  /** Asks for the next page and adds it below. */
  async function loadMore() {
    if (nextOffset === null || loadingMore) return;
    const mine = round;
    loadingMore = true;
    try {
      const page = await guestApi.search(session, query, filters(nextOffset));
      if (mine !== round) return;
      const known = new Set(results.map((r) => r.track_uid));
      results = [...results, ...page.results.filter((r) => !known.has(r.track_uid))];
      nextOffset = page.nextOffset;
    } catch (error) {
      onerror?.(error);
    } finally {
      loadingMore = false;
    }
  }

  /** Searches after the guest stops typing. */
  function onQueryInput() {
    if (searchTimer) clearTimeout(searchTimer);
    if (!isSearchable(query)) return;
    searchTimer = setTimeout(load, SEARCH_DEBOUNCE_MS);
  }

  /** Empties the search field and lists the newest songs again. */
  function clearQuery() {
    query = '';
    load();
  }

  /**
   * Opens the sheet of one filter.
   *
   * @param {'genre'|'label'} which
   */
  function openFilter(which) {
    sheetFilter = '';
    openSheet = which;
  }

  /**
   * Sets the value of the open filter and loads the list again.
   *
   * @param {{id: number, name: string}} entry
   */
  function pick(entry) {
    if (openSheet === 'genre') genre = entry;
    else if (openSheet === 'label') label = entry;
    openSheet = null;
    load();
  }

  /**
   * Clears one filter.
   *
   * @param {'genre'|'label'} which
   */
  function clearFilter(which) {
    if (which === 'genre') genre = null;
    else label = null;
    load();
  }

  /** Clears both filters. */
  function clearFilters() {
    genre = null;
    label = null;
    load();
  }

  /**
   * Adds one result; the button stays blocked while the add is on its way.
   *
   * @param {{track_uid: string}} result
   */
  async function add(result) {
    if (adding.includes(result.track_uid)) return;
    adding = [...adding, result.track_uid];
    try {
      await onadd(result);
    } finally {
      adding = adding.filter((uid) => uid !== result.track_uid);
    }
  }

  onMount(() => {
    load();
    guestApi
      .facets(session)
      .then((found) => (facets = found))
      .catch(() => {
        // Without facets the chips open an empty sheet; search still works.
      });
    return () => {
      if (searchTimer) clearTimeout(searchTimer);
    };
  });
</script>

<section class="flex flex-col gap-3" data-testid="jam-guest-picker">
  <div class="relative">
    <input
      class="w-full bg-white/10 rounded-lg pl-4 pr-10 py-2 border-none text-white"
      type="search"
      placeholder={$t('jam.guest.searchPlaceholder')}
      aria-label={$t('jam.guest.search')}
      bind:value={query}
      oninput={onQueryInput}
      data-testid="jam-search-input"
    />
    {#if query}
      <button
        class="absolute right-2 top-1/2 -translate-y-1/2 bg-transparent border-none text-muma-spotify-text hover:text-white cursor-pointer px-2"
        aria-label={$t('jam.guest.clearSearch')}
        onclick={clearQuery}
      >
        ×
      </button>
    {/if}
  </div>

  <div class="flex gap-2 overflow-x-auto" data-testid="jam-filter-chips">
    {#each [['genre', genre], ['label', label]] as [which, value] (which)}
      {#if value}
        <span class="jam-chip jam-chip-on">
          <button class="jam-chip-text" onclick={() => openFilter(which)}>{value.name}</button>
          <button
            class="jam-chip-text px-1"
            aria-label={$t('jam.guest.clearFilter', { name: value.name })}
            onclick={() => clearFilter(which)}
            data-testid={`jam-clear-${which}`}
          >
            ×
          </button>
        </span>
      {:else}
        <button class="jam-chip" onclick={() => openFilter(which)} data-testid={`jam-chip-${which}`}>
          {$t(which === 'genre' ? 'jam.guest.genre' : 'jam.guest.label')} ▾
        </button>
      {/if}
    {/each}
  </div>

  {#if loading && results.length === 0}
    <p class="m-0 text-sm text-muma-spotify-text">{$t('jam.guest.searching')}</p>
  {:else if results.length === 0}
    <div class="flex flex-col gap-2 items-start" data-testid="jam-search-empty">
      <p class="m-0 text-sm text-muma-spotify-text">{$t('jam.guest.noResults')}</p>
      {#if filtered}
        <button class="jam-chip" onclick={clearFilters}>{$t('jam.guest.clearFilters')}</button>
      {/if}
    </div>
  {:else}
    {#if !query.trim()}
      <p class="m-0 text-xs uppercase tracking-wide text-muma-spotify-text">{$t('jam.guest.newest')}</p>
    {/if}
    <ul class="list-none m-0 p-0 flex flex-col gap-2" class:opacity-60={loading} data-testid="jam-search-results">
      {#each results as result (result.track_uid)}
        {@const inQueue = queued.includes(result.track_uid)}
        {@const busy = adding.includes(result.track_uid)}
        {@const cover = guestCoverUrl(result.cover_url, session)}
        <li class="flex items-center gap-3">
          {#if cover}
            <img
              class="w-12 h-12 rounded object-cover shrink-0 bg-white/10"
              src={cover}
              alt=""
              loading="lazy"
              onerror={(e) => (e.currentTarget.style.visibility = 'hidden')}
            />
          {:else}
            <div class="w-12 h-12 rounded shrink-0 bg-white/10"></div>
          {/if}
          <div class="min-w-0 flex-1">
            <p class="m-0 truncate">{result.title}</p>
            <p class="m-0 text-sm text-muma-spotify-text truncate">
              {result.artist}{#if result.duration}&nbsp;· {formatTime(result.duration)}{/if}
            </p>
          </div>
          <button
            class="jam-ctl shrink-0 disabled:opacity-50"
            disabled={inQueue || busy}
            onclick={() => add(result)}
          >
            {inQueue ? $t('jam.guest.inQueue') : busy ? $t('jam.guest.adding') : $t('jam.guest.add')}
          </button>
        </li>
      {/each}
    </ul>
    {#if nextOffset !== null}
      <button class="jam-chip self-center" disabled={loadingMore} onclick={loadMore} data-testid="jam-load-more">
        {loadingMore ? $t('jam.guest.searching') : $t('jam.guest.more')}
      </button>
    {/if}
  {/if}
</section>

{#if openSheet}
  <BottomSheet
    title={$t(openSheet === 'genre' ? 'jam.guest.genre' : 'jam.guest.label')}
    onclose={() => (openSheet = null)}
  >
    <div class="flex flex-col gap-2 px-4 pb-4">
      <input
        class="w-full bg-white/10 rounded-lg px-4 py-2 border-none text-white"
        type="search"
        placeholder={$t('jam.guest.filterList')}
        bind:value={sheetFilter}
        data-testid="jam-sheet-filter"
      />
      <ul class="list-none m-0 p-0 flex flex-col max-h-[60dvh] overflow-y-auto" data-testid="jam-sheet-list">
        {#each sheetEntries as entry (entry.id)}
          <li>
            <button
              class="w-full flex justify-between gap-3 bg-transparent border-none text-white text-left py-2 cursor-pointer hover:bg-white/5"
              onclick={() => pick(entry)}
            >
              <span class="truncate">{entry.name}</span>
              <span class="text-sm text-muma-spotify-text shrink-0">{entry.count}</span>
            </button>
          </li>
        {:else}
          <li class="text-sm text-muma-spotify-text py-2">{$t('jam.guest.noResults')}</li>
        {/each}
      </ul>
    </div>
  </BottomSheet>
{/if}

<style>
  .jam-ctl,
  .jam-chip {
    background: transparent;
    color: inherit;
    border: 1px solid rgb(255 255 255 / 0.2);
    border-radius: 9999px;
    padding: 0.25rem 1rem;
    cursor: pointer;
    white-space: nowrap;
  }
  .jam-ctl:hover,
  .jam-chip:hover {
    border-color: rgb(255 255 255 / 0.5);
  }
  .jam-chip-on {
    display: inline-flex;
    align-items: center;
    gap: 0.25rem;
    background: rgb(255 255 255 / 0.15);
    padding-right: 0.5rem;
  }
  .jam-chip-text {
    background: transparent;
    border: none;
    color: inherit;
    cursor: pointer;
    padding: 0;
  }
</style>
