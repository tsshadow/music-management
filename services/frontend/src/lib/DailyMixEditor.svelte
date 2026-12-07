<script>
  import { t } from './i18n/index.js';
  import { isWideLayout } from './store.js';
  import { createMix, deleteMix, mixErrorKey, reorderMixes, updateMix } from './feeds.js';
  import { entityCache, feedKey } from './entityLoaders.js';
  import {
    KIND_LABEL_KEYS,
    MIX_KINDS,
    NAME_MAX,
    POOLS,
    SEED_CHOICES,
    formError,
    formFrom,
    SPLIT_KEYS,
    advancedOwnCount,
    hardnessHasDefault,
    hasFilters,
    hasHardness,
    hasPools,
    hasSplit,
    paramsFromForm,
    plainNumberFieldsFor,
    splitIsStandard,
  } from './mixParams.js';
  import { loadClusterOptions, searchArtistNames } from './clusterOptions.js';
  import BottomSheet from './BottomSheet.svelte';
  import Modal from './Modal.svelte';
  import MultiPicker from './MultiPicker.svelte';
  import RangeSlider from './RangeSlider.svelte';
  import SplitSlider from './SplitSlider.svelte';

  /**
   * The settings of one daily mix, or a new one (docs/designs/custom-daily-mixes/): a bottom
   * sheet on the phone, a dialog from the `md` width up. A new mix starts with the choice of kind;
   * the six starting mixes are quick choices there (Zachter, Middenin and Harder as their own
   * buttons, the other three are their kind's button). Every setting but the name has a "Standaard"
   * chip: pressed, the setting is left out of what is saved and the server's value applies,
   * shown in the field. A hardness mix also takes a filter on genres, artists and labels. The
   * settings a simple mix does not need -- songs from, the recent/older split, the per-artist
   * limit and the longest song -- sit behind "Geavanceerd", closed on every opening
   * (docs/designs/smart-lists/). An existing mix can also move one place and be deleted, after a
   * "Mix verwijderen?" question.
   *
   * Mounting is opening, like `BottomSheet` and `Modal`; `onclose` asks the caller to unmount it.
   * `onchanged` fires after every write the server accepted.
   *
   * @typedef {Object} Props
   * @property {Object|null} [entry] - The listing entry to edit, or null for a new mix.
   * @property {Object[]} [mixes] - The listener's mixes in order, for the move buttons and for
   *   the "Standaard" values of a new mix.
   * @property {function(): void} onclose
   * @property {function(): void} [onchanged]
   */

  /** @type {Props} */
  const { entry = null, mixes = [], onclose, onchanged } = $props();

  const editing = $derived(entry !== null);
  // The form is the editor's own copy: later changes to `entry` do not reset what was typed.
  const initialForm = () => formFrom(entry ?? {});
  let form = $state(initialForm());
  let choosingKind = $state(initialForm().kind === null);
  let busy = $state(false);
  let errorKey = $state(null);
  let confirmingDelete = $state(false);
  let advancedOpen = $state(false);
  let genreOptions = $state([]);
  let labelOptions = $state([]);
  let optionsLoaded = false;

  /** The "Standaard" values: the entry's own, else those of a mix of the same kind. */
  const defaults = $derived(
    entry?.defaults ?? mixes.find((mix) => mix.kind === form.kind)?.defaults ?? {},
  );
  const problem = $derived(formError(form));
  const position = $derived(entry ? mixes.findIndex((mix) => mix.slug === entry.slug) : -1);
  const hasOldHits = $derived(mixes.some((mix) => mix.kind === 'old-hits'));
  const title = $derived($t(editing ? 'mixEditor.titleEdit' : 'mixEditor.titleNew'));
  const advancedCount = $derived(advancedOwnCount(form));

  // The genre and label pickers need the library's names; ask once, when a hardness mix shows.
  $effect(() => {
    if (choosingKind || !hasFilters(form.kind) || optionsLoaded) return;
    optionsLoaded = true;
    loadClusterOptions().then((options) => {
      genreOptions = options.genres;
      labelOptions = options.labels;
    });
  });

  /**
   * Starts a new mix of one kind. Artist, label and Oude hitjes take their starting name, so
   * they are the quick choices for those three as well; a hardness mix starts without a name.
   */
  function pickKind(kind) {
    const seed = kind === 'band' ? null : SEED_CHOICES.find((choice) => choice.kind === kind);
    form = formFrom(seed ?? { kind, name: '', params: {} });
    choosingKind = false;
  }

  /** Starts a new mix from one of the six starting mixes. */
  function pickSeed(seed) {
    form = formFrom(seed);
    choosingKind = false;
  }

  /** Switches the hardness between "Standaard" (the band) and the handles. */
  function toggleHardness() {
    if (form.hardness) {
      if (hardnessHasDefault(form)) form.hardness = null;
      return;
    }
    form.hardness = [defaults.hardness_min ?? 0, defaults.hardness_max ?? 100];
  }

  /** Switches "songs from" between "Standaard" and the listener's own choice. */
  function togglePools() {
    form.pools = form.pools === null ? [...(defaults.pools ?? ['any'])] : null;
  }

  /** Adds or removes one pool from the listener's own choice. */
  function togglePool(pool) {
    if (form.pools === null) return;
    form.pools = form.pools.includes(pool)
      ? form.pools.filter((item) => item !== pool)
      : [...form.pools, pool];
  }

  /** Switches one number setting between "Standaard" and a value of its own. */
  function toggleNumber(field) {
    form.numbers[field.key] =
      form.numbers[field.key] === null ? (defaults[field.key] ?? field.min) : null;
  }

  /** Switches the whole split between "Standaard" and the listener's own, from the defaults. */
  function toggleSplit() {
    const toStandard = !splitIsStandard(form);
    const fallback = { recent_percent: 50, recent_window_days: 365, older_min_rating: 3 };
    for (const key of SPLIT_KEYS) {
      form.numbers[key] = toStandard ? null : (defaults[key] ?? fallback[key]);
    }
  }

  /** The split as the slider shows it: each key the listener's own, else the default. */
  function splitValue(key) {
    return form.numbers[key] ?? defaults[key];
  }

  /** Sets one key of the split as the listener's own. */
  function setSplit(key, value) {
    form.numbers[key] = value;
  }

  /** Replaces one filter list. */
  function setFilter(key, names) {
    form.filters = { ...form.filters, [key]: names };
  }

  /** Reads a number field; an empty field is NaN, which `formError` refuses. */
  function setNumber(field, event) {
    form.numbers[field.key] = event.currentTarget.valueAsNumber;
  }

  /** Runs one write, shows its refusal, and reports a success to the caller. */
  async function write(action) {
    if (busy) return false;
    busy = true;
    errorKey = null;
    try {
      await action();
      if (entry) entityCache.invalidate(feedKey(entry.slug));
      onchanged?.();
      return true;
    } catch (err) {
      errorKey = mixErrorKey(err);
      return false;
    } finally {
      busy = false;
    }
  }

  /** Saves the mix, new or changed, and closes the editor. */
  async function save() {
    if (problem) return;
    const name = form.name.trim();
    const params = paramsFromForm(form);
    const ok = await write(() =>
      editing
        ? updateMix(entry.slug, { name, params })
        : createMix({ kind: form.kind, name, params }),
    );
    if (ok) onclose();
  }

  /** Deletes the mix after the listener said yes, and closes the editor. */
  async function remove() {
    const ok = await write(() => deleteMix(entry.slug));
    if (ok) onclose();
  }

  /** Moves the mix one place earlier (-1) or later (+1) in the listener's order. */
  async function move(delta) {
    const target = position + delta;
    if (position < 0 || target < 0 || target >= mixes.length) return;
    const order = mixes.map((mix) => mix.slug);
    [order[position], order[target]] = [order[target], order[position]];
    await write(() => reorderMixes(order));
  }

  /** The text of a "Standaard" value, for the field that shows it. */
  function shown(value) {
    if (Array.isArray(value)) return value.map((pool) => $t(`mixEditor.poolNames.${pool}`)).join(', ');
    return value === undefined || value === null ? '' : String(value);
  }
</script>

{#snippet standardChip(pressed, onclick, value, disabled = false)}
  <button
    type="button"
    class="shrink-0 text-xs font-bold px-3 min-h-8 rounded-full border cursor-pointer {pressed
      ? 'bg-brand text-black border-transparent'
      : 'bg-transparent text-white border-muma-spotify-muted hover:border-white'} disabled:opacity-50 disabled:cursor-default"
    aria-pressed={pressed}
    {disabled}
    {onclick}
  >
    {pressed && value !== '' ? $t('mixEditor.standardValue', { value }) : $t('mixEditor.standard')}
  </button>
{/snippet}

{#snippet body()}
  <div class="flex flex-col gap-5 px-4 pb-4 md:px-0 md:pb-0" data-testid="mix-editor">
    {#if choosingKind}
      <div class="flex flex-col gap-2">
        <p class="text-xs uppercase font-bold text-muma-spotify-text m-0">{$t('mixEditor.chooseKind')}</p>
        {#each MIX_KINDS as kind (kind)}
          <button
            type="button"
            class="text-left bg-muma-spotify-light hover:bg-muma-spotify-hover text-white font-bold text-sm px-4 py-3 rounded-md border-none cursor-pointer disabled:opacity-50 disabled:cursor-default"
            disabled={kind === 'old-hits' && hasOldHits}
            onclick={() => pickKind(kind)}
          >
            {$t(KIND_LABEL_KEYS[kind])}
          </button>
        {/each}
      </div>
      <div class="flex flex-col gap-2">
        <p class="text-xs uppercase font-bold text-muma-spotify-text m-0">{$t('mixEditor.startingMixes')}</p>
        <div class="flex flex-wrap gap-2">
          {#each SEED_CHOICES.filter((choice) => choice.kind === 'band') as seed (seed.name)}
            <button
              type="button"
              class="bg-muma-spotify-light hover:bg-muma-spotify-hover text-white text-sm font-bold px-4 min-h-9 rounded-full border-none cursor-pointer disabled:opacity-50 disabled:cursor-default"
              onclick={() => pickSeed(seed)}
            >
              {seed.name}
            </button>
          {/each}
        </div>
      </div>
    {:else if confirmingDelete}
      <div class="flex flex-col gap-3">
        <p class="text-base font-bold text-white m-0">{$t('mixEditor.deleteQuestion')}</p>
        <p class="text-sm text-muma-spotify-text m-0">{$t('mixEditor.deleteBody')}</p>
        <div class="flex justify-end gap-3">
          <button
            type="button"
            class="bg-transparent border border-muma-spotify-muted hover:border-white text-white px-6 py-2 rounded-[24px] font-bold cursor-pointer"
            onclick={() => (confirmingDelete = false)}
          >
            {$t('common.cancel')}
          </button>
          <button
            type="button"
            class="bg-brand text-black px-6 py-2 rounded-[24px] font-bold border-none cursor-pointer disabled:opacity-50"
            disabled={busy}
            onclick={remove}
          >
            {$t('mixEditor.deleteConfirm')}
          </button>
        </div>
      </div>
    {:else}
      <label class="flex flex-col gap-1">
        <span class="text-xs uppercase font-bold text-muma-spotify-text">{$t('mixEditor.name')}</span>
        <input
          type="text"
          class="bg-muma-spotify-light text-white rounded-md px-3 py-2 border border-white/10 focus:border-brand outline-none"
          maxlength={NAME_MAX}
          bind:value={form.name}
        />
        {#if form.name.trim().length === 0}
          <span class="text-xs text-red-400">{$t('mixEditor.nameRequired')}</span>
        {/if}
      </label>

      <p class="text-sm text-muma-spotify-text m-0">
        {$t('mixEditor.kind')}: <span class="text-white font-bold">{$t(KIND_LABEL_KEYS[form.kind])}</span>
      </p>

      {#if hasHardness(form.kind)}
        <div class="flex flex-col gap-2">
          <div class="flex items-center justify-between gap-3">
            <span class="text-xs uppercase font-bold text-muma-spotify-text">{$t('mixEditor.hardness')}</span>
            {#if hardnessHasDefault(form)}
              {@render standardChip(form.hardness === null, toggleHardness, '')}
            {/if}
          </div>
          {#if form.hardness}
            <RangeSlider
              bind:low={form.hardness[0]}
              bind:high={form.hardness[1]}
              lowLabel={$t('mixEditor.hardnessMin')}
              highLabel={$t('mixEditor.hardnessMax')}
            />
            <span class="text-sm text-white">{form.hardness[0]}–{form.hardness[1]}</span>
          {:else}
            <RangeSlider
              low={defaults.hardness_min ?? 0}
              high={defaults.hardness_max ?? 100}
              lowLabel={$t('mixEditor.hardnessMin')}
              highLabel={$t('mixEditor.hardnessMax')}
              disabled
            />
            {#if defaults.hardness_min !== undefined && defaults.hardness_max !== undefined}
              <span class="text-sm text-muma-spotify-text">{defaults.hardness_min}–{defaults.hardness_max}</span>
            {/if}
          {/if}
        </div>
      {/if}

      {#if hasFilters(form.kind)}
        <div class="flex flex-col gap-3" data-testid="mix-filters">
          <MultiPicker
            id="mix-genres"
            label={$t('mixEditor.filters.genres')}
            selected={form.filters.genres}
            options={genreOptions}
            placeholder={$t('mixEditor.filters.placeholder')}
            onchange={(names) => setFilter('genres', names)}
          />
          <MultiPicker
            id="mix-artists"
            label={$t('mixEditor.filters.artists')}
            selected={form.filters.artists}
            onsearch={searchArtistNames}
            placeholder={$t('mixEditor.filters.placeholder')}
            onchange={(names) => setFilter('artists', names)}
          />
          <MultiPicker
            id="mix-labels"
            label={$t('mixEditor.filters.labels')}
            selected={form.filters.labels}
            options={labelOptions}
            placeholder={$t('mixEditor.filters.placeholder')}
            onchange={(names) => setFilter('labels', names)}
          />
        </div>
      {/if}

      {#if form.kind !== 'old-hits'}
        <button
          type="button"
          class="flex items-center gap-2 w-full min-h-11 bg-transparent border-none p-0 cursor-pointer text-left"
          aria-expanded={advancedOpen}
          onclick={() => (advancedOpen = !advancedOpen)}
        >
          <span class="text-xs uppercase font-bold text-muma-spotify-text flex-1">{$t('mixEditor.advanced')}</span>
          {#if advancedCount > 0}
            <span class="text-xs text-muma-spotify-text">{$t('mixEditor.advancedOwn', { count: advancedCount })}</span>
          {/if}
          <svg
            class="w-4 h-4 text-muma-spotify-text transition-transform {advancedOpen ? 'rotate-180' : ''}"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            aria-hidden="true"
          >
            <path d="M6 9l6 6 6-6" />
          </svg>
        </button>
      {/if}

      {#if advancedOpen}
        {#if hasPools(form.kind)}
          <div class="flex flex-col gap-2" role="group" aria-label={$t('mixEditor.pools')}>
            <div class="flex items-center justify-between gap-3">
              <span class="text-xs uppercase font-bold text-muma-spotify-text">{$t('mixEditor.pools')}</span>
              {@render standardChip(form.pools === null, togglePools, shown(defaults.pools))}
            </div>
            <div class="flex flex-wrap gap-2">
              {#each POOLS as pool (pool)}
                {@const checked = (form.pools ?? defaults.pools ?? []).includes(pool)}
                <label class="flex items-center gap-2 text-sm text-white {form.pools === null ? 'opacity-50' : ''}">
                  <input
                    type="checkbox"
                    class="accent-brand"
                    {checked}
                    disabled={form.pools === null}
                    onchange={() => togglePool(pool)}
                  />
                  {$t(`mixEditor.poolNames.${pool}`)}
                </label>
              {/each}
            </div>
          </div>
        {/if}

        {#if hasSplit(form.kind)}
          <div class="flex flex-col gap-2">
            <div class="flex items-center justify-between gap-3">
              <span class="text-xs uppercase font-bold text-muma-spotify-text">{$t('mixEditor.split.title')}</span>
              {@render standardChip(splitIsStandard(form), toggleSplit, '')}
            </div>
            <SplitSlider
              percent={splitValue('recent_percent') ?? 50}
              windowDays={splitValue('recent_window_days') ?? 365}
              olderMinRating={splitValue('older_min_rating') ?? 3}
              disabled={splitIsStandard(form)}
              onpercent={(value) => setSplit('recent_percent', value)}
              onwindow={(value) => setSplit('recent_window_days', value)}
              onrating={(value) => setSplit('older_min_rating', value)}
            />
          </div>
        {/if}

        {#each plainNumberFieldsFor(form.kind) as field (field.key)}
          {@const own = form.numbers[field.key] !== null}
          <div class="flex items-center justify-between gap-3">
            <label class="flex flex-col gap-1 flex-1 min-w-0">
              <span class="text-xs uppercase font-bold text-muma-spotify-text">{$t(`mixEditor.fields.${field.key}`)}</span>
              <input
                type="number"
                class="w-28 bg-muma-spotify-light text-white rounded-md px-3 py-2 border border-white/10 focus:border-brand outline-none disabled:text-muma-spotify-muted"
                min={field.min}
                max={field.max}
                step="1"
                value={own ? form.numbers[field.key] : (defaults[field.key] ?? '')}
                disabled={!own}
                oninput={(event) => setNumber(field, event)}
              />
            </label>
            {@render standardChip(!own, () => toggleNumber(field), shown(defaults[field.key]))}
          </div>
        {/each}
      {/if}

      {#if form.kind === 'old-hits'}
        <p class="text-sm text-muma-spotify-text m-0">{$t('mixEditor.oldHitsNote')}</p>
      {/if}

      {#if problem && problem !== 'mixEditor.nameRequired'}
        <p class="text-xs text-red-400 m-0">{$t(problem)}</p>
      {/if}

      {#if editing && position >= 0}
        <div class="flex items-center gap-2">
          <span class="text-sm text-muma-spotify-text flex-1">
            {$t('mixEditor.position', { index: position + 1, count: mixes.length })}
          </span>
          <button
            type="button"
            class="bg-muma-spotify-light hover:bg-muma-spotify-hover text-white text-xs font-bold px-3 min-h-8 rounded-full border-none cursor-pointer disabled:opacity-50 disabled:cursor-default"
            disabled={busy || position === 0}
            onclick={() => move(-1)}
          >
            {$t('mixEditor.moveUp')}
          </button>
          <button
            type="button"
            class="bg-muma-spotify-light hover:bg-muma-spotify-hover text-white text-xs font-bold px-3 min-h-8 rounded-full border-none cursor-pointer disabled:opacity-50 disabled:cursor-default"
            disabled={busy || position === mixes.length - 1}
            onclick={() => move(1)}
          >
            {$t('mixEditor.moveDown')}
          </button>
        </div>
      {/if}

      <div class="flex items-center gap-3">
        {#if editing}
          <button
            type="button"
            class="bg-transparent border-none text-red-400 hover:text-red-300 text-sm font-bold cursor-pointer p-0"
            onclick={() => (confirmingDelete = true)}
          >
            {$t('mixEditor.delete')}
          </button>
        {/if}
        <span class="flex-1"></span>
        <button
          type="button"
          class="bg-brand text-black px-6 py-2 rounded-[24px] font-bold border-none cursor-pointer disabled:opacity-50 disabled:cursor-default"
          disabled={busy || problem !== null}
          onclick={save}
        >
          {$t('mixEditor.save')}
        </button>
      </div>
    {/if}

    {#if errorKey}
      <p class="text-xs text-red-400 m-0" role="alert">{$t(errorKey)}</p>
    {/if}
  </div>
{/snippet}

{#if $isWideLayout}
  <Modal {title} {onclose} widthClass="max-w-lg">
    {@render body()}
  </Modal>
{:else}
  <BottomSheet {title} {onclose}>
    {@render body()}
  </BottomSheet>
{/if}
