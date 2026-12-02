<script>
  /**
   * The grid/list switch at the top right of the Albums and Artiesten pages
   * (docs/designs/collection-list-view/): two round icon buttons, the active one in the brand
   * colour. `value` is `grid` or `list`; `onchange` gets the new one.
   */
  import { t } from './i18n/index.js';

  const { value = 'grid', onchange = () => {} } = $props();

  const buttonClass = 'bg-transparent border-none p-1.5 m-0 cursor-pointer rounded-full inline-flex items-center justify-center hover:bg-muma-spotify-hover';
</script>

<div class="flex items-center gap-1" role="group" aria-label={$t('collectionList.layout')} data-testid="layout-toggle">
  <button
    type="button"
    class="{buttonClass} {value === 'grid' ? 'text-brand' : 'text-muma-spotify-text hover:text-white'}"
    aria-pressed={value === 'grid'}
    aria-label={$t('collectionList.grid')}
    title={$t('collectionList.grid')}
    data-testid="layout-grid"
    onclick={() => value !== 'grid' && onchange('grid')}
  >
    <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true">
      <path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z"></path>
    </svg>
  </button>
  <button
    type="button"
    class="{buttonClass} {value === 'list' ? 'text-brand' : 'text-muma-spotify-text hover:text-white'}"
    aria-pressed={value === 'list'}
    aria-label={$t('collectionList.list')}
    title={$t('collectionList.list')}
    data-testid="layout-list"
    onclick={() => value !== 'list' && onchange('list')}
  >
    <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true">
      <path d="M4 5h3v3H4zM9 5h11v3H9zM4 10.5h3v3H4zM9 10.5h11v3H9zM4 16h3v3H4zM9 16h11v3H9z"></path>
    </svg>
  </button>
</div>
