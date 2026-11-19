<script>
  import { t } from './i18n/index.js';
  import { authParams } from './store.js';
  import { loadDailyMixCards } from './dailyMixes.js';
  import { MIX_LIMIT, feedsVersion } from './feeds.js';
  import DailyMixCard from './DailyMixCard.svelte';
  import DailyMixEditor from './DailyMixEditor.svelte';
  import Skeleton from './loading/Skeleton.svelte';

  /**
   * The listener's daily mixes as a grid of tiles they can manage
   * (docs/designs/custom-daily-mixes/): each tile opens its mix, a pencil on it opens its
   * settings, and an empty "+" tile adds a mix while the listener has fewer than the limit. At
   * the limit the "+" tile is gone and the heading says "10 van 10". Used on the "Dagelijkse
   * mixen" page. Home draws the same cards without these controls (`DailyMixesShelf`).
   *
   * @typedef {Object} Props
   * @property {function(string): void} onnavigate - Opens a view, here a mix's feed page.
   * @property {'h1'|'h2'} [headingTag] - The heading level of the section title.
   * @property {string} [headingClass] - Tailwind classes of the section title.
   * @property {import('svelte').Snippet} [actions] - Drawn at the end of the heading row.
   */

  /** @type {Props} */
  const { onnavigate, headingTag = 'h2', headingClass = 'text-xl font-bold m-0', actions } = $props();

  let cards = $state([]);
  let limit = $state(MIX_LIMIT);
  let loaded = $state(false);
  /** The editor: closed (null), a new mix ('new'), or the card being edited. */
  let editing = $state(null);

  const atLimit = $derived(cards.length >= limit);
  const entries = $derived(cards.map((card) => card.entry).filter(Boolean));

  $effect(() => {
    const auth = $authParams;
    void $feedsVersion;
    let active = true;
    loadDailyMixCards(auth).then((built) => {
      if (!active) return;
      cards = built.cards;
      limit = built.limit ?? MIX_LIMIT;
      loaded = true;
      void built.refine((updated) => {
        if (active) cards = cards.map((card) => (card.slug === updated.slug ? updated : card));
      });
    });
    return () => {
      active = false;
    };
  });
</script>

<section class="flex flex-col gap-3" aria-label={$t('nav.dailyMixes')}>
  <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
    <svelte:element this={headingTag} class={headingClass}>{$t('nav.dailyMixes')}</svelte:element>
    <div class="flex items-center gap-3">
      {#if loaded && atLimit}
        <span class="text-sm text-muma-spotify-text" data-testid="mix-count">
          {$t('mixEditor.count', { count: cards.length, limit })}
        </span>
      {/if}
      {@render actions?.()}
    </div>
  </div>
  {#if !loaded}
    <!-- Card-shaped placeholders in the same grid, so nothing moves when the cards land. -->
    <div class="grid grid-cols-2 md:grid-cols-4 gap-3" role="status" aria-label={$t('common.loading')} data-testid="mix-card-skeletons">
      {#each [0, 1, 2, 3, 4, 5] as i (i)}
        <Skeleton class="h-[150px] rounded-lg" />
      {/each}
    </div>
  {:else}
    <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
      {#each cards as card (card.slug)}
        <div class="relative">
          <DailyMixCard
            slug={card.slug}
            title={card.title}
            subtitle={card.subtitle}
            color={card.color}
            cover={card.cover}
            onopen={onnavigate}
          />
          {#if card.entry?.editable}
            <button
              type="button"
              class="absolute top-2 right-2 z-20 w-8 h-8 pointer-coarse:w-11 pointer-coarse:h-11 rounded-full bg-black/60 hover:bg-black/80 text-white border-none flex items-center justify-center cursor-pointer"
              aria-label={$t('mixEditor.edit', { name: card.entry.name ?? card.title })}
              data-testid="mix-edit"
              onclick={() => (editing = card)}
            >
              <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor" aria-hidden="true">
                <path d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04a1 1 0 0 0 0-1.41l-2.34-2.34a1 1 0 0 0-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"></path>
              </svg>
            </button>
          {/if}
        </div>
      {/each}
      {#if !atLimit}
        <button
          type="button"
          class="h-[150px] rounded-lg border-2 border-dashed border-muma-spotify-subtle hover:border-white bg-transparent text-muma-spotify-text hover:text-white flex items-center justify-center cursor-pointer transition-colors"
          aria-label={$t('mixEditor.add')}
          data-testid="mix-add"
          onclick={() => (editing = 'new')}
        >
          <svg viewBox="0 0 24 24" width="36" height="36" fill="currentColor" aria-hidden="true">
            <path d="M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6v2z"></path>
          </svg>
        </button>
      {/if}
    </div>
  {/if}
</section>

{#if editing}
  <DailyMixEditor
    entry={editing === 'new' ? null : editing.entry}
    mixes={entries}
    onclose={() => (editing = null)}
  />
{/if}
