<script>
  /**
   * A two-handle range slider: one track with a lower and an upper handle, the part between them
   * in the brand colour. Two native `<input type="range">` lie on top of each other, so a
   * keyboard, a screen reader and a touchscreen each work as with one slider. The handles never
   * cross: the lower one stops `minGap` under the upper one and the other way round.
   *
   * Styled per docs/styleguide.md "Range slider". Used by the daily-mix editor for hardness
   * (docs/designs/custom-daily-mixes/).
   *
   * @typedef {Object} Props
   * @property {number} low - The lower value (bindable).
   * @property {number} high - The upper value (bindable).
   * @property {number} [min]
   * @property {number} [max]
   * @property {number} [step]
   * @property {number} [minGap] - The smallest distance between the two handles.
   * @property {string} lowLabel - Accessible name of the lower handle.
   * @property {string} highLabel - Accessible name of the upper handle.
   * @property {boolean} [disabled]
   */

  /** @type {Props} */
  let {
    low = $bindable(),
    high = $bindable(),
    min = 0,
    max = 100,
    step = 1,
    minGap = 1,
    lowLabel,
    highLabel,
    disabled = false,
  } = $props();

  const span = $derived(max - min || 1);
  const lowPercent = $derived(((low - min) / span) * 100);
  const highPercent = $derived(((high - min) / span) * 100);

  /** Moves the lower handle, never past the upper one. */
  function setLow(event) {
    const value = Number(event.currentTarget.value);
    low = Math.min(value, high - minGap);
    event.currentTarget.value = String(low);
  }

  /** Moves the upper handle, never past the lower one. */
  function setHigh(event) {
    const value = Number(event.currentTarget.value);
    high = Math.max(value, low + minGap);
    event.currentTarget.value = String(high);
  }
</script>

<div class="range-slider relative h-8 {disabled ? 'opacity-50' : ''}" data-testid="range-slider">
  <div class="absolute left-0 right-0 top-1/2 -translate-y-1/2 h-1 rounded-full bg-muma-spotify-hover"></div>
  <div
    class="absolute top-1/2 -translate-y-1/2 h-1 rounded-full bg-brand"
    style="left: {lowPercent}%; right: {100 - highPercent}%"
  ></div>
  <input
    type="range"
    {min}
    {max}
    {step}
    value={low}
    {disabled}
    aria-label={lowLabel}
    oninput={setLow}
  />
  <input
    type="range"
    {min}
    {max}
    {step}
    value={high}
    {disabled}
    aria-label={highLabel}
    oninput={setHigh}
  />
</div>

<style>
  /* The inputs only catch the pointer on their handles, so both handles stay reachable. */
  .range-slider input {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    margin: 0;
    background: transparent;
    pointer-events: none;
    appearance: none;
    -webkit-appearance: none;
  }
  .range-slider input::-webkit-slider-thumb {
    pointer-events: auto;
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
  .range-slider input::-moz-range-thumb {
    pointer-events: auto;
    width: 20px;
    height: 20px;
    border-radius: 9999px;
    background: #ffffff;
    border: none;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.5);
    cursor: pointer;
  }
  .range-slider input::-webkit-slider-runnable-track {
    background: transparent;
  }
  .range-slider input::-moz-range-track {
    background: transparent;
  }
  .range-slider input:focus-visible::-webkit-slider-thumb {
    outline: 2px solid var(--brand-color);
    outline-offset: 2px;
  }
  .range-slider input:focus-visible::-moz-range-thumb {
    outline: 2px solid var(--brand-color);
    outline-offset: 2px;
  }
</style>
