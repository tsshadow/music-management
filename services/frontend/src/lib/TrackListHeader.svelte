<script>
  /**
   * The header row of the song table (`TrackList.svelte`): a heading per column, a sort button in
   * each sortable heading, a resize handle on the right edge of each resizable one, and the gear
   * that opens the column dialog (docs/designs/track-table-columns/).
   *
   * Only a mouse layout gets the controls (`interactive`): a touch screen has no hover to find a
   * handle with, and the phone shows no headings at all. The queue never sorts (`isQueue`): its
   * order is the play order.
   */
  import { t } from './i18n/index.js';
  import { isMobile } from './store.js';
  import { dragWidth, KEYBOARD_STEP } from './trackTableColumns.js';

  const {
    isQueue = false,
    playlistId = null,
    hidden = [],
    sort = null,
    widths = {},
    onsort = () => {},
    onresize = () => {},
    onresizeend = () => {},
    onresetwidth = () => {},
    oncolumns = () => {},
  } = $props();

  const interactive = $derived(!$isMobile && !isQueue);
  const shows = (key) => !hidden.includes(key);

  const thClass = 'text-left p-2 px-4 font-normal uppercase text-[11px] tracking-[0.1em]';

  /** The title heading, measured when a drag starts: the room a column may grow into. */
  let titleTh = $state(null);
  let drag = null;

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

  /**
   * The inline width of a resizable heading, or nothing so its class width applies.
   *
   * @param {string} key
   * @returns {string|undefined}
   */
  function widthStyle(key) {
    return widths[key] ? `width: ${widths[key]}px` : undefined;
  }

  /**
   * Starts a drag on the resize handle of `key`: the start width and the title's width are
   * measured once, so the limit does not move under the pointer.
   *
   * @param {PointerEvent} e
   * @param {string} key
   */
  function startDrag(e, key) {
    e.preventDefault();
    e.stopPropagation();
    const th = e.currentTarget.closest('th');
    drag = {
      key,
      x: e.clientX,
      start: th.getBoundingClientRect().width,
      title: titleTh ? titleTh.getBoundingClientRect().width : 0,
    };
    e.currentTarget.setPointerCapture?.(e.pointerId);
  }

  /** @param {PointerEvent} e */
  function moveDrag(e) {
    if (!drag) return;
    onresize(drag.key, dragWidth(drag.start, e.clientX - drag.x, drag.title));
  }

  /** Ends a drag; the widths are stored once here, not on every move. */
  function endDrag() {
    if (!drag) return;
    drag = null;
    onresizeend();
  }

  /**
   * Arrow keys on a focused handle: one step narrower or wider.
   *
   * @param {KeyboardEvent} e
   * @param {string} key
   */
  function keyResize(e, key) {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    e.preventDefault();
    const th = e.currentTarget.closest('th');
    const start = widths[key] || th.getBoundingClientRect().width;
    const title = titleTh ? titleTh.getBoundingClientRect().width : 0;
    onresize(key, dragWidth(start, e.key === 'ArrowLeft' ? -KEYBOARD_STEP : KEYBOARD_STEP, title));
    onresizeend();
  }
</script>

{#snippet sortLabel(key, label)}
  {#if interactive}
    <button
      type="button"
      class="inline-flex items-center gap-1 bg-transparent border-none p-0 m-0 text-inherit uppercase tracking-[0.1em] text-[11px] cursor-pointer hover:text-white max-w-full"
      data-testid="sort-{key}"
      onclick={() => onsort(key)}
    >
      <span class="truncate">{label}</span>
      {#if sort && sort.key === key}
        <svg viewBox="0 0 24 24" width="12" height="12" fill="currentColor" class="shrink-0 text-brand" data-testid="sort-arrow" aria-hidden="true">
          <path d={sort.dir === 'asc' ? 'M7 14l5-5 5 5z' : 'M7 10l5 5 5-5z'}></path>
        </svg>
      {/if}
    </button>
  {:else}
    {label}
  {/if}
{/snippet}

{#snippet resizeHandle(key, label)}
  {#if interactive}
    <!-- A button, so the keyboard reaches it: the arrow keys step the width. -->
    <button
      type="button"
      aria-label={$t('trackTable.resize', { column: label })}
      title={$t('trackTable.resize', { column: label })}
      class="absolute top-0 right-0 h-full w-1 p-0 m-0 border-none bg-transparent cursor-col-resize touch-none after:content-[''] after:absolute after:top-2 after:bottom-2 after:right-0 after:w-px after:bg-transparent hover:after:bg-white/20 focus-visible:after:bg-white/40 focus:outline-none"
      data-testid="resize-{key}"
      onpointerdown={(e) => startDrag(e, key)}
      onpointermove={moveDrag}
      onpointerup={endDrag}
      onpointercancel={endDrag}
      ondblclick={(e) => { e.stopPropagation(); onresetwidth(key); }}
      onkeydown={(e) => keyResize(e, key)}
    ></button>
  {/if}
{/snippet}

<tr>
  {#if shows('index')}
    <th class="{thClass} w-[50px] text-right hidden @2xl:table-cell">
      {#if interactive}
        <button
          type="button"
          class="bg-transparent border-none p-0 m-0 text-inherit text-[11px] cursor-pointer hover:text-white"
          data-testid="sort-index"
          title={$t('trackTable.listOrder')}
          onclick={() => onsort('index')}
        >#</button>
      {:else}#{/if}
    </th>
  {/if}
  <th class={thClass} bind:this={titleTh} aria-sort={ariaSort('title')}>
    {#if !$isMobile}{@render sortLabel('title', $t('track.title'))}{/if}
  </th>
  {#if !isQueue}
    {#if shows('album')}
      <th class="{thClass} w-[26%] hidden @xl:table-cell relative" style={widthStyle('album')} aria-sort={ariaSort('album')}>
        {@render sortLabel('album', $t('common.album'))}{@render resizeHandle('album', $t('common.album'))}
      </th>
    {/if}
    {#if shows('genres')}
      <th class="{thClass} w-[18%] hidden @3xl:table-cell relative" style={widthStyle('genres')} aria-sort={ariaSort('genres')}>
        {@render sortLabel('genres', $t('nav.genres'))}{@render resizeHandle('genres', $t('nav.genres'))}
      </th>
    {/if}
    {#if shows('date')}
      <th class="{thClass} w-28 hidden @2xl:table-cell relative" style={widthStyle('date')} aria-sort={ariaSort('date')}>
        {@render sortLabel('date', $t('track.date'))}{@render resizeHandle('date', $t('track.date'))}
      </th>
    {/if}
    {#if shows('plays')}
      <th class="{thClass} w-16 hidden @5xl:table-cell text-center relative" style={widthStyle('plays')} aria-sort={ariaSort('plays')}>
        {@render sortLabel('plays', $t('track.plays'))}{@render resizeHandle('plays', $t('track.plays'))}
      </th>
    {/if}
    {#if !$isMobile && shows('rating')}
      <th class="{thClass} w-32 hidden @4xl:table-cell text-center relative" style={widthStyle('rating')} aria-sort={ariaSort('rating')}>
        {@render sortLabel('rating', $t('filter.rating'))}{@render resizeHandle('rating', $t('filter.rating'))}
      </th>
    {/if}
  {/if}
  <th class="{thClass} w-[56px] @2xl:w-[88px] text-right" aria-sort={ariaSort('duration')}>
    {#if interactive}
      <button
        type="button"
        class="inline-flex items-center gap-1 bg-transparent border-none p-0 m-0 text-inherit cursor-pointer hover:text-white"
        data-testid="sort-duration"
        aria-label={$t('trackTable.sortDuration')}
        onclick={() => onsort('duration')}
      >
        {#if sort && sort.key === 'duration'}
          <svg viewBox="0 0 24 24" width="12" height="12" fill="currentColor" class="shrink-0 text-brand" data-testid="sort-arrow" aria-hidden="true">
            <path d={sort.dir === 'asc' ? 'M7 14l5-5 5 5z' : 'M7 10l5 5 5-5z'}></path>
          </svg>
        {/if}
        <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" class="inline" aria-hidden="true">
          <path d="M8 1.5a6.5 6.5 0 100 13 6.5 6.5 0 000-13zM0 8a8 8 0 1116 0A8 8 0 010 8z"></path>
          <path d="M8 4a.5.5 0 01.5.5v3h3a.5.5 0 010 1H8a.5.5 0 01-.5-.5v-4A.5.5 0 018 4z"></path>
        </svg>
      </button>
    {:else}
      <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" class="inline">
        <path d="M8 1.5a6.5 6.5 0 100 13 6.5 6.5 0 000-13zM0 8a8 8 0 1116 0A8 8 0 010 8z"></path>
        <path d="M8 4a.5.5 0 01.5.5v3h3a.5.5 0 010 1H8a.5.5 0 01-.5-.5v-4A.5.5 0 018 4z"></path>
      </svg>
    {/if}
  </th>
  <!-- Phone rows reserve one touch target for the details sheet; desktop keeps hover actions. The
       gear sits at the right end of this otherwise empty heading. -->
  <th class="{thClass} text-center {$isMobile ? (isQueue || playlistId ? 'w-[84px]' : 'w-[48px]') : isQueue || playlistId ? 'w-[84px] md:w-[100px]' : 'w-[48px] md:w-[100px]'}">
    {#if interactive}
      <button
        type="button"
        class="bg-transparent border-none p-1 m-0 text-muma-spotify-text cursor-pointer rounded hover:text-white hover:bg-muma-spotify-hover inline-flex items-center justify-center"
        aria-label={$t('trackTable.columns')}
        title={$t('trackTable.columns')}
        data-testid="columns-button"
        onclick={oncolumns}
      >
        <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor" aria-hidden="true">
          <path d="M19.14 12.94a7.07 7.07 0 000-1.88l2.03-1.58a.5.5 0 00.12-.64l-1.92-3.32a.5.5 0 00-.6-.22l-2.39.96a7.03 7.03 0 00-1.63-.94l-.36-2.54a.5.5 0 00-.5-.42h-3.84a.5.5 0 00-.5.42l-.36 2.54c-.59.24-1.13.56-1.63.94l-2.39-.96a.5.5 0 00-.6.22L2.71 8.84a.5.5 0 00.12.64l2.03 1.58a7.07 7.07 0 000 1.88l-2.03 1.58a.5.5 0 00-.12.64l1.92 3.32c.13.22.39.3.6.22l2.39-.96c.5.38 1.04.7 1.63.94l.36 2.54c.05.24.25.42.5.42h3.84c.25 0 .45-.18.5-.42l.36-2.54c.59-.24 1.13-.56 1.63-.94l2.39.96c.22.08.47 0 .6-.22l1.92-3.32a.5.5 0 00-.12-.64l-2.03-1.58zM12 15.5a3.5 3.5 0 110-7 3.5 3.5 0 010 7z"></path>
        </svg>
      </button>
    {/if}
  </th>
</tr>
