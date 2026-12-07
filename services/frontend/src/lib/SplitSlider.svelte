<script>
  import { t } from './i18n/index.js';
  import { SPLIT_PERIODS, SPLIT_STEP } from './mixParams.js';

  /**
   * How much of a list is recent: one handle on one bar, the brand part left of it the songs
   * released in the chosen period, the grey part right of it the older songs
   * (docs/designs/smart-lists/). Under the bar, chips pick the period and the lowest rating an
   * older song may have. "Recent" is the release date, never the date a song was added.
   *
   * Styled per docs/styleguide.md "Split slider". Each change goes to its own callback, so the
   * caller decides what becomes the listener's own setting; while `disabled` (on "Standaard")
   * the control shows the server's split and takes no input.
   *
   * @typedef {Object} Props
   * @property {number} percent - The recent share, 0-100.
   * @property {number} windowDays - How far back "recent" reaches, in days.
   * @property {number} olderMinRating - The lowest rating an older song may have, 1-5.
   * @property {boolean} [disabled]
   * @property {function(number): void} [onpercent]
   * @property {function(number): void} [onwindow]
   * @property {function(number): void} [onrating]
   */

  /** @type {Props} */
  const {
    percent,
    windowDays,
    olderMinRating,
    disabled = false,
    onpercent,
    onwindow,
    onrating,
  } = $props();

  const recent = $derived(Math.max(0, Math.min(100, Math.round(percent ?? 0))));
  const periodLabel = $derived(
    SPLIT_PERIODS.includes(windowDays)
      ? $t(`mixEditor.split.periods.${windowDays}`)
      : $t('mixEditor.split.days', { count: windowDays }),
  );

  /** Reads the handle, in steps of `SPLIT_STEP`. */
  function setPercent(event) {
    onpercent?.(Number(event.currentTarget.value));
  }
</script>

{#snippet chip(pressed, label, onclick)}
  <button
    type="button"
    class="shrink-0 text-xs font-bold px-3 min-h-8 rounded-full border cursor-pointer {pressed
      ? 'bg-brand text-black border-transparent'
      : 'bg-transparent text-white border-muma-spotify-muted hover:border-white'} disabled:cursor-default"
    aria-pressed={pressed}
    {disabled}
    {onclick}
  >
    {label}
  </button>
{/snippet}

<div class="flex flex-col gap-3 {disabled ? 'opacity-50' : ''}" data-testid="split-slider">
  <div class="flex items-baseline justify-between gap-3 text-sm text-muma-spotify-text">
    <span>{$t('mixEditor.split.recent', { period: periodLabel })} <span class="font-bold text-white">{recent} %</span></span>
    <span>{$t('mixEditor.split.older')} <span class="font-bold text-white">{100 - recent} %</span></span>
  </div>
  <div class="split-slider relative h-8">
    <div class="absolute left-0 right-0 top-1/2 -translate-y-1/2 h-1 rounded-full bg-muma-spotify-hover"></div>
    <div class="absolute left-0 top-1/2 -translate-y-1/2 h-1 rounded-full bg-brand" style="width: {recent}%"></div>
    <input
      type="range"
      min="0"
      max="100"
      step={SPLIT_STEP}
      value={recent}
      {disabled}
      aria-label={$t('mixEditor.split.handle')}
      aria-valuetext={$t('mixEditor.split.valueText', { recent, older: 100 - recent })}
      oninput={setPercent}
    />
  </div>
  <div class="flex flex-col gap-1">
    <span class="text-xs text-muma-spotify-text">{$t('mixEditor.split.period')}</span>
    <div class="flex flex-wrap gap-2" role="group" aria-label={$t('mixEditor.split.period')}>
      {#each SPLIT_PERIODS as days (days)}
        {@render chip(windowDays === days, $t(`mixEditor.split.periods.${days}`), () => onwindow?.(days))}
      {/each}
    </div>
  </div>
  <div class="flex flex-col gap-1">
    <span class="text-xs text-muma-spotify-text">{$t('mixEditor.split.olderRating')}</span>
    <div class="flex flex-wrap gap-2" role="group" aria-label={$t('mixEditor.split.olderRating')}>
      {#each [1, 2, 3, 4, 5] as stars (stars)}
        {@render chip(olderMinRating === stars, `${stars} ★`, () => onrating?.(stars))}
      {/each}
    </div>
  </div>
  <p class="text-xs text-muma-spotify-text m-0">{$t('mixEditor.split.noDateNote')}</p>
</div>

<style>
  .split-slider input {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    margin: 0;
    background: transparent;
    appearance: none;
    -webkit-appearance: none;
  }
  .split-slider input::-webkit-slider-thumb {
    -webkit-appearance: none;
    appearance: none;
    width: 20px;
    height: 20px;
    border-radius: 9999px;
    background: #ffffff;
    border: none;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.5);
    cursor: pointer;
  }
  .split-slider input::-moz-range-thumb {
    width: 20px;
    height: 20px;
    border-radius: 9999px;
    background: #ffffff;
    border: none;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.5);
    cursor: pointer;
  }
  .split-slider input::-webkit-slider-runnable-track {
    background: transparent;
  }
  .split-slider input::-moz-range-track {
    background: transparent;
  }
  .split-slider input:focus-visible::-webkit-slider-thumb {
    outline: 2px solid var(--brand-color);
    outline-offset: 2px;
  }
  .split-slider input:focus-visible::-moz-range-thumb {
    outline: 2px solid var(--brand-color);
    outline-offset: 2px;
  }
</style>
