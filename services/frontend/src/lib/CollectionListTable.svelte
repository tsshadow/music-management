<script>
  /**
   * The list view of the Albums and Artiesten pages (docs/designs/collection-list-view/): one row
   * per loaded item, with headings that sort the loaded rows in place, as the song table does.
   *
   * The page draws the cells of a row through the `row` snippet; this component owns the
   * headings, the sort and the row click. The sort is not stored: a new list (another filter)
   * clears it, and a next page joins it.
   */
  import { t, locale } from './i18n/index.js';
  import { nextListSort } from './collectionListView.js';
  import { isNewList, sortByValue } from './trackTableColumns.js';

  const {
    items = [],
    columns = [],
    valueOf = () => null,
    keyOf = (item) => item.id,
    hasMore = false,
    onopen = () => {},
    onpress = () => {},
    row,
    testid = 'collection-list',
  } = $props();

  let sort = $state(null);
  let previous = [];

  // A new list (a filter changed) starts in the server's order; a next page keeps the sort.
  $effect.pre(() => {
    if (isNewList(previous, items)) sort = null;
    previous = items;
  });

  const rows = $derived(
    sort ? sortByValue(items, (item) => valueOf(item, sort.key), sort.dir, $locale) : items.map((item, index) => ({ item, index })),
  );

  /**
   * The `aria-sort` value of a heading.
   *
   * @param {string} key
   * @returns {'ascending'|'descending'|undefined}
   */
  function ariaSort(key) {
    if (!sort || sort.key !== key) return undefined;
    return sort.dir === 'asc' ? 'ascending' : 'descending';
  }
</script>

{#if sort && hasMore}
  <!-- A paged list sorts what is loaded; the next page joins the sort as it arrives. -->
  <p class="text-xs text-muma-spotify-text m-0 pb-2" data-testid="list-sort-loaded-only">{$t('collectionList.sortLoadedOnly', { count: items.length })}</p>
{/if}
<div class="@container">
  <table class="w-full table-fixed border-collapse text-muma-spotify-text text-sm" data-testid={testid}>
    <thead class="border-b border-white/10">
      <tr>
        {#each columns as column (column.key)}
          <th class="text-left p-2 px-3 font-normal uppercase text-[11px] tracking-[0.1em] {column.className}" aria-sort={ariaSort(column.key)}>
            {#if column.sortable}
              <button
                type="button"
                class="inline-flex items-center gap-1 bg-transparent border-none p-0 m-0 text-inherit uppercase tracking-[0.1em] text-[11px] cursor-pointer hover:text-white max-w-full"
                data-testid="list-sort-{column.key}"
                onclick={() => (sort = nextListSort(sort, column.key, columns))}
              >
                <span class="truncate">{$t(column.label)}</span>
                {#if sort && sort.key === column.key}
                  <svg viewBox="0 0 24 24" width="12" height="12" fill="currentColor" class="shrink-0 text-brand" data-testid="list-sort-arrow" aria-hidden="true">
                    <path d={sort.dir === 'asc' ? 'M7 14l5-5 5 5z' : 'M7 10l5 5 5-5z'}></path>
                  </svg>
                {/if}
              </button>
            {:else if column.label}
              {$t(column.label)}
            {:else}
              <span class="sr-only">{$t('collectionList.picture')}</span>
            {/if}
          </th>
        {/each}
      </tr>
    </thead>
    <tbody>
      {#each rows as entry (keyOf(entry.item))}
        <tr
          role="button"
          tabindex="0"
          class="h-14 cursor-pointer select-none transition-colors hover:bg-white/10 hover:text-white"
          data-testid="{testid}-row"
          onpointerdown={() => onpress(entry.item)}
          onclick={() => onopen(entry.item)}
          onkeydown={(e) => e.target === e.currentTarget && e.key === 'Enter' && onopen(entry.item)}
        >
          {@render row(entry.item)}
        </tr>
      {/each}
    </tbody>
  </table>
</div>
