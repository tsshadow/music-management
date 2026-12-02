<script>
  import { t } from '../i18n/index.js';
  import { helpAnchorId, blocksOf, sectionsFor, pagesFor, HELP_SECTIONS, HELP_INDEX, MANUAL_PREFIX } from '../help.js';

  /**
   * One help target, rendered: a page article (title, intro, a chip per section,
   * the sections), a section of the manual, or the index of both. Used by the help
   * panel. Section anchors are `helppanel-<section>`, so they never collide with
   * the manual's own `help-<id>` anchors on the settings page.
   *
   * `onopen(id, anchor)` moves the panel to another target (the index rows, a chip);
   * `onnavigate(view)` leaves for a page (the manual's "go there" button).
   */
  const {
    id,
    reader = {},
    titleId = 'help-panel-title',
    onopen = () => {},
    onnavigate = () => {},
  } = $props();

  const isIndex = $derived(id === HELP_INDEX);
  const manualSection = $derived(
    typeof id === 'string' && id.startsWith(MANUAL_PREFIX)
      ? HELP_SECTIONS.find((s) => s.id === id.slice(MANUAL_PREFIX.length)) ?? null
      : null,
  );
  const page = $derived(pagesFor(reader).find((p) => p.id === id) ?? null);
  /** Text of the open page article, by key under `help.pages.<id>`. */
  const pageKey = (key) => $t(`help.pages.${id}.${key}`);
  const sectionText = (sectionId) => ({
    title: pageKey(`sections.${sectionId}.title`),
    body: pageKey(`sections.${sectionId}.body`),
  });

</script>

{#snippet body(value)}
  {#each blocksOf(value) as block, i (i)}
    {#if block.kind === 'list'}
      <ul class="m-0 pl-5 flex flex-col gap-1 list-disc">
        {#each block.items as item, j (j)}<li>{item}</li>{/each}
      </ul>
    {:else}
      <p class="m-0">{block.text}</p>
    {/if}
  {/each}
{/snippet}

<article class="flex flex-col gap-5" data-testid="help-article" data-help-id={id}>
  {#if page}
    <header class="flex flex-col gap-2">
      <h2 id={titleId} tabindex="-1" class="text-2xl font-bold m-0 outline-none">{pageKey('title')}</h2>
      <div class="flex flex-col gap-3 text-sm text-[#e5e5e5] leading-relaxed">{@render body(pageKey('intro'))}</div>
    </header>
    <nav aria-label={$t('help.contents')} class="flex flex-wrap gap-2">
      {#each page.sections as sectionId (sectionId)}
        <button
          type="button"
          class="text-xs font-bold px-3 py-1.5 rounded-full bg-muma-spotify-light text-muma-spotify-text hover:text-white border-none cursor-pointer"
          onclick={() => onopen(page.id, sectionId)}
        >{sectionText(sectionId).title}</button>
      {/each}
    </nav>
    {#each page.sections as sectionId (sectionId)}
      <section id={helpAnchorId(sectionId)} class="flex flex-col gap-3 scroll-mt-4">
        <h3 class="text-lg font-bold m-0 border-b border-white/10 pb-2">{sectionText(sectionId).title}</h3>
        <div class="flex flex-col gap-3 text-sm text-[#e5e5e5] leading-relaxed">{@render body(sectionText(sectionId).body)}</div>
      </section>
    {/each}
  {:else if manualSection}
    <h2 id={titleId} tabindex="-1" class="text-2xl font-bold m-0 outline-none">{$t(`help.${manualSection.id}.title`)}</h2>
    <div class="flex flex-col gap-3 text-sm text-[#e5e5e5] leading-relaxed">{@render body($t(`help.${manualSection.id}.body`))}</div>
    {#if manualSection.view}
      <div>
        <button
          type="button"
          class="bg-white/10 hover:bg-white/20 text-white font-bold text-sm px-4 py-2 rounded-full border-none cursor-pointer transition-colors"
          onclick={() => onnavigate(manualSection.view)}
        >{$t('help.goThere', { place: $t(`help.${manualSection.id}.title`) })}</button>
      </div>
    {/if}
  {:else}
    <h2 id={titleId} tabindex="-1" class="text-2xl font-bold m-0 outline-none">{$t('help.title')}</h2>
    {#if !isIndex}<p class="text-sm text-muma-spotify-text m-0">{$t('help.panel.notFound')}</p>{/if}
    {#if pagesFor(reader).length > 0}
      <section class="flex flex-col gap-2">
        <h3 class="text-lg font-bold m-0">{$t('help.panel.perPage')}</h3>
        {#each pagesFor(reader) as entry (entry.id)}
          <button
            type="button"
            class="text-left text-sm text-white bg-muma-spotify-light hover:bg-muma-spotify-hover rounded-md px-4 py-3 border-none cursor-pointer"
            onclick={() => onopen(entry.id, null)}
          >{$t(`help.pages.${entry.id}.title`)}</button>
        {/each}
      </section>
    {/if}
    <section class="flex flex-col gap-2">
      <h3 class="text-lg font-bold m-0">{$t('help.panel.manual')}</h3>
      {#each sectionsFor(reader) as section (section.id)}
        <button
          type="button"
          class="text-left text-sm text-white bg-muma-spotify-light hover:bg-muma-spotify-hover rounded-md px-4 py-3 border-none cursor-pointer"
          onclick={() => onopen(`${MANUAL_PREFIX}${section.id}`, null)}
        >{$t(`help.${section.id}.title`)}</button>
      {/each}
    </section>
  {/if}
</article>
