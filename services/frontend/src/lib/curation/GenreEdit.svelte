<script>
  /**
   * Editing one genre: where it sits in the hierarchy. 'Industrial Hardcore' rolls up
   * into 'Hardcore', so a search for Hardcore finds it.
   *
   * Only an accepted genre has anything to edit here. A genre that is rejected or not
   * reviewed yet gets the curation decision in place of the form: what the tagger does
   * with it now, and the buttons to approve (or, while undecided, reject) it. Approving
   * opens the form on the same page.
   */
  import { onMount } from 'svelte';

  import { t } from '../i18n/index.js';
  import ChipEditor from './ChipEditor.svelte';
  import CurationShell from './CurationShell.svelte';
  import { describeOutcome } from '../management/genreCuration.js';
  import {
    addParent,
    canEditGenre,
    genreDecisions,
    isHardness,
    parentIsAllowed,
    parseHardness,
    removeParent,
  } from './curation.js';
  import { decideGenre, loadGenre, setGenreHardness, setGenreParents } from './curationApi.js';

  let { name, onback } = $props();

  let genre = $state(null);
  let error = $state(null);
  let message = $state(null);
  let busy = $state(false);
  let hardnessInput = $state('');
  let hardnessError = $state(null);

  const editable = $derived(canEditGenre(genre));
  const decisions = $derived(genreDecisions(genre));

  async function refresh() {
    genre = await loadGenre(name);
    hardnessInput = genre.hardness ?? '';
  }

  async function saveParents(parents) {
    error = null;
    message = null;
    busy = true;
    try {
      await setGenreParents(name, parents);
      await refresh();
      message = $t('curation.hierarchySaved');
    } catch (e) {
      error = e.message;
    } finally {
      busy = false;
    }
  }

  async function saveHardness() {
    if (!isHardness(hardnessInput)) {
      hardnessError = $t('curation.hardnessInvalid');
      return;
    }
    hardnessError = null;
    error = null;
    message = null;
    busy = true;
    try {
      await setGenreHardness(name, parseHardness(hardnessInput));
      await refresh();
      message = $t('curation.hardnessSaved');
    } catch (e) {
      error = e.message;
    } finally {
      busy = false;
    }
  }

  async function decide(decision) {
    error = null;
    message = null;
    busy = true;
    try {
      await decideGenre(genre.genre_id, decision.state, decision.canonicalIds);
      await refresh();
      message = $t(decision.state === 'white' ? 'curation.genreApproved' : 'curation.genreRejected');
    } catch (e) {
      error = e.message;
    } finally {
      busy = false;
    }
  }

  onMount(async () => {
    try {
      await refresh();
    } catch (e) {
      error = e.message;
    }
  });
</script>

{#if genre}
  <CurationShell
    title={genre.name}
    subtitle={editable
      ? $t('curation.genreSeen', { count: genre.occurrences ?? 0 })
      : $t('curation.genreNotApproved')}
    {error}
    {message}
    {onback}
  >
    {#if editable}
      <ChipEditor
        title={$t('curation.parentsTitle')}
        hint={$t('curation.parentsHint')}
        placeholder={$t('curation.parentsPlaceholder')}
        items={genre.parents}
        {busy}
        validate={(candidate) =>
          parentIsAllowed(genre.name, candidate, genre.parents, genre.descendants ?? [])
            ? null
            : $t('curation.parentNotAllowed')}
        onadd={(parent) => saveParents(addParent(genre.parents, parent))}
        onremove={(parent) => saveParents(removeParent(genre.parents, parent))}
      />

      <section>
        <h2 class="text-xs font-bold uppercase tracking-wider text-muma-spotify-text m-0">{$t('management.genres.hardness')}</h2>
        <p class="text-xs text-muma-spotify-text mt-1 mb-0">
          {$t('curation.hardnessHelp')}
        </p>
        <div class="flex items-center gap-2 mt-3">
          <input
            type="number"
            min="0"
            max="100"
            step="1"
            aria-label={$t('management.genres.hardness')}
            class="w-24 rounded bg-muma-spotify-light px-3 py-1 text-sm"
            bind:value={hardnessInput}
            disabled={busy}
          />
          <button
            type="button"
            class="text-sm rounded bg-muma-spotify-light px-3 py-1 hover:bg-muma-spotify-light/80 disabled:opacity-50"
            disabled={busy}
            onclick={saveHardness}
          >
            {$t('common.save')}
          </button>
        </div>
        {#if hardnessError}
          <p class="text-xs text-red-400 mt-2 mb-0">{hardnessError}</p>
        {/if}
      </section>

      <section>
        <h2 class="text-xs font-bold uppercase tracking-wider text-muma-spotify-text m-0">{$t('curation.subgenres')}</h2>
        <p class="text-xs text-muma-spotify-text mt-1 mb-0">
          {$t('curation.subgenresHelp')}
        </p>
        <div class="flex flex-wrap gap-2 mt-3">
          {#each genre.children as child (child)}
            <span class="bg-muma-spotify-light rounded-full px-3 py-1 text-sm">{child}</span>
          {:else}
            <span class="text-sm text-muma-spotify-text">{$t('curation.noSubgenres')}</span>
          {/each}
        </div>
      </section>
    {:else}
      <section class="text-sm text-muma-spotify-text">
        <h2 class="text-xs font-bold uppercase tracking-wider m-0">{$t('curation.decisionTitle')}</h2>
        <p class="mt-1 mb-0">{$t('management.genres.outcomeIs', { outcome: describeOutcome(genre) })}</p>
        <p class="mt-3 mb-0">{$t('curation.decisionHelp')}</p>
        <div class="flex flex-wrap items-center gap-2 mt-3">
          {#each decisions as decision (decision.state)}
            <button
              type="button"
              class="text-sm rounded bg-muma-spotify-light px-3 py-1 text-white hover:bg-muma-spotify-light/80 disabled:opacity-50"
              disabled={busy}
              onclick={() => decide(decision)}
            >
              {$t(decision.state === 'white' ? 'management.genres.approve' : 'management.genres.reject')}
            </button>
          {/each}
        </div>
        {#each decisions as decision (decision.state)}
          {#if decision.clearsCorrection.length}
            <p class="text-xs mt-2 mb-0">
              {$t('curation.approveClearsCorrection', {
                targets: decision.clearsCorrection.join(' + '),
                name: genre.name,
              })}
            </p>
          {/if}
        {/each}
      </section>
    {/if}
  </CurationShell>
{:else}
  <div class="p-10 text-muma-spotify-text">
    {#if error}{error}{:else}{$t('common.loading')}{/if}
  </div>
{/if}
