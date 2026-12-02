<script>
  /**
   * A trading card: a list of label and value pairs without rank numbers, such as the stats of
   * the top artist. A card with a playable track gets the play button, an artist card its link.
   */
  import { Play } from '@lucide/svelte';
  import { t } from '../i18n/index.js';
  import CardFrame from './CardFrame.svelte';

  const { face, tint = null, onshare = null, onlink = null, onplay = null } = $props();
</script>

<CardFrame {face} {tint} {onshare}>
  <dl class="m-0 grid grid-cols-[auto_1fr] gap-x-4 gap-y-2">
    {#each face.items ?? [] as item, index (index)}
      <dt class="text-sm text-white/70">{item.label}</dt>
      <dd class="m-0 min-w-0 truncate text-right font-bold">{item.value}</dd>
    {/each}
  </dl>
  <div class="flex flex-wrap gap-3">
    {#if face.playable && onplay}
      <button
        type="button"
        class="flex items-center gap-2 rounded-full bg-brand text-black font-bold px-5 py-2 border-none cursor-pointer hover:scale-105 transition"
        onclick={() => onplay(face)}
      >
        <Play size={16} fill="currentColor" />
        {$t('wrapped.play')}
      </button>
    {/if}
    {#if face.link && onlink}
      <button
        type="button"
        class="bg-transparent border border-white/40 rounded-full px-4 py-1.5 text-sm font-bold text-white cursor-pointer hover:border-white"
        onclick={() => onlink(face.link)}
      >{face.link.name}</button>
    {/if}
  </div>
</CardFrame>
