<script>
  /**
   * A card that asks first: "older or younger than last year?". The headline and the sentence
   * show after a tap, with whether the guess was right. The guess is kept nowhere, so a reload
   * asks again. Sharing always draws the answer. Without a question (`face.guess` is null) it shows the answer at once.
   */
  import { t } from '../i18n/index.js';
  import CardFrame from './CardFrame.svelte';

  const { face, tint = null, onshare = null } = $props();

  /** null until a tap, then 'older' or 'younger'. */
  let picked = $state(null);

  const asking = $derived(Boolean(face.guess) && picked === null);
  const shown = $derived(asking ? { ...face, headline: '', sentence: face.guess.question, notes: [] } : face);
  const verdict = $derived(
    picked === null || !face.guess
      ? ''
      : face.guess.answer === 'same'
        ? $t('wrapped.guess.same')
        : picked === face.guess.answer
          ? $t('wrapped.guess.right')
          : $t('wrapped.guess.wrong'),
  );
</script>

<CardFrame face={shown} {tint} onshare={onshare ? () => onshare(face) : null}>
  {#if asking}
    <div class="flex gap-3" data-testid="wrapped-guess">
      {#each ['older', 'younger'] as choice (choice)}
        <button
          type="button"
          class="rounded-full bg-white text-black font-bold px-5 py-2 border-none cursor-pointer hover:scale-105 transition"
          onclick={() => (picked = choice)}
        >{$t(`wrapped.guess.${choice}`)}</button>
      {/each}
    </div>
  {:else if verdict}
    <p class="m-0 font-bold text-brand" data-testid="wrapped-verdict">{verdict}</p>
  {/if}
</CardFrame>
