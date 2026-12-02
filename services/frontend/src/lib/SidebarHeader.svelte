<script>
  import { activeView } from './store.js';
  import { t } from './i18n/index.js';
  import MumaMark from './MumaMark.svelte';

  /**
   * The top of every desktop sidebar: the MuMa logo, which always leads home.
   *
   * It is the way out of Beheer and Instellingen as well, so those pages need no
   * separate back button. `onnavigate` is App's navigation handler, so the visit is
   * logged like any other; without it the view is set directly.
   */
  const { onnavigate = null } = $props();

  /** Goes to the home screen. */
  function goHome() {
    if (onnavigate) onnavigate('home');
    else activeView.set('home');
  }
</script>

<div class="px-4 pt-5 pb-2 flex flex-col gap-5">
  <button
    type="button"
    class="flex items-center gap-2 text-xl font-bold text-white px-2 bg-transparent border-none cursor-pointer text-left"
    aria-label={$t('nav.home')}
    onclick={goHome}
  >
    <span class="w-8 h-8 bg-brand rounded-full flex items-center justify-center text-black">
      <MumaMark size={18} />
    </span>
    <span>MuMa</span>
  </button>
</div>
