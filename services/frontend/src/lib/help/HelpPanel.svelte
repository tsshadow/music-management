<script>
  import { tick } from 'svelte';
  import { ArrowLeft, X } from '@lucide/svelte';
  import { t } from '../i18n/index.js';
  import { activeView, activeManagementTab, activeSettingsTab, activeModal, isMobile, isWideLayout } from '../store.js';
  import { helpAnchorId, HELP_INDEX } from '../help.js';
  import { helpPanel, openHelp, closeHelp, dropHelp, isHelpKey, currentReader } from './helpState.js';
  import HelpArticle from './HelpArticle.svelte';

  /**
   * The help panel (docs/designs/in-page-help/): mounted once in `App.svelte`, open
   * while `helpPanel` holds a target. A sheet at the right on the desktop, the whole
   * screen on the phone. It also owns the keys: F1 and `?` open it (or close it,
   * when it is open), Escape closes it.
   *
   * `onnavigate` is App's navigation handler, for the manual's "go there" button.
   */
  const { onnavigate = (view) => activeView.set(view) } = $props();

  const phone = $derived($isMobile && !$isWideLayout);
  const reader = $derived($helpPanel ? currentReader() : {});

  let panel = $state(null);
  let returnFocus = null;
  /** The view and tab the panel opened over; a change under it closes the panel. */
  let openedOver = null;

  const place = $derived(`${$activeView}|${$activeManagementTab}|${$activeSettingsTab}`);

  $effect(() => {
    if (!$helpPanel) {
      openedOver = null;
      return;
    }
    if (openedOver === null) openedOver = place;
    else if (openedOver !== place) dropHelp();
  });

  // Focus to the title on open and to the anchor's section when there is one;
  // back to what had it on close.
  $effect(() => {
    const target = $helpPanel;
    if (!target) {
      if (returnFocus && typeof returnFocus.focus === 'function') returnFocus.focus();
      returnFocus = null;
      return;
    }
    if (returnFocus === null) returnFocus = document.activeElement;
    tick().then(() => {
      if (!panel) return;
      const section = target.anchor ? document.getElementById(helpAnchorId(target.anchor)) : null;
      if (section && typeof section.scrollIntoView === 'function') section.scrollIntoView({ block: 'start' });
      else panel.scrollTop = 0;
      panel.querySelector('#help-panel-title')?.focus({ preventScroll: true });
    });
  });

  /** F1, `?` and Escape, from anywhere in the app. */
  function onKeydown(event) {
    if (isHelpKey(event)) {
      if ($helpPanel) {
        if (event.key === 'F1') event.preventDefault();
        closeHelp();
        return;
      }
      if (openHelp()) event.preventDefault();
      return;
    }
    if (event.key === 'Escape' && $helpPanel && !$activeModal) {
      event.preventDefault();
      closeHelp();
    }
  }

  /** Leaves for a page from inside the article: close first, so Back stays balanced. */
  async function navigate(view) {
    await closeHelp();
    onnavigate(view);
  }
</script>

<svelte:window onkeydown={onKeydown} />

{#if $helpPanel}
  {#if !phone}
    <button
      type="button"
      class="fixed inset-0 z-[44] bg-black/30 border-none p-0 m-0 cursor-default"
      aria-label={$t('help.panel.close')}
      tabindex="-1"
      onclick={() => closeHelp()}
    ></button>
  {/if}
  <div
    role="dialog"
    aria-modal="true"
    aria-labelledby="help-panel-title"
    data-testid="help-panel"
    class="fixed z-[44] flex flex-col bg-muma-spotify-dark text-white {phone
      ? 'inset-0 pt-[env(safe-area-inset-top,0px)] pb-[env(safe-area-inset-bottom,0px)]'
      : 'top-0 right-0 bottom-0 w-[28rem] max-w-full border-l border-white/10 shadow-2xl'}"
  >
    <div class="flex items-center gap-2 h-12 px-3 shrink-0 border-b border-white/10">
      {#if phone}
        <button
          type="button"
          class="flex items-center justify-center w-9 h-9 rounded-full bg-transparent border-none text-white hover:bg-muma-spotify-light cursor-pointer"
          aria-label={$t('help.panel.close')}
          onclick={() => closeHelp()}
        ><ArrowLeft size={22} /></button>
      {/if}
      <span class="text-sm font-bold text-muma-spotify-text flex-grow">{$t('help.panel.heading')}</span>
      {#if $helpPanel.id !== HELP_INDEX}
        <button
          type="button"
          class="text-xs font-bold px-3 py-1.5 rounded-full bg-muma-spotify-light text-muma-spotify-text hover:text-white border-none cursor-pointer"
          onclick={() => openHelp(HELP_INDEX)}
        >{$t('help.panel.all')}</button>
      {/if}
      {#if !phone}
        <button
          type="button"
          class="flex items-center justify-center w-9 h-9 rounded-full bg-transparent border-none text-white hover:bg-muma-spotify-light cursor-pointer"
          aria-label={$t('help.panel.close')}
          onclick={() => closeHelp()}
        ><X size={20} /></button>
      {/if}
    </div>
    <div bind:this={panel} class="flex-1 overflow-y-auto px-5 py-5">
      {#key $helpPanel.id}
        <HelpArticle
          id={$helpPanel.id}
          {reader}
          onopen={(id, anchor) => openHelp(id, anchor)}
          onnavigate={navigate}
        />
      {/key}
    </div>
  </div>
{/if}
