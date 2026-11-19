<script>
  /**
   * The demo-mode switch: made-up names and covers for screenshots, on this device only. Shown
   * to an admin, and to anyone while it is on so it can be switched off again. It sits on the
   * Dit apparaat tab, in the app and in a browser alike.
   */
  import { t } from '../i18n/index.js';
  import { demoMode, isAdmin } from '../store.js';
  import { setDemoMode } from '../demoMode.js';

  /** Switches demo mode; the page reloads. */
  function toggleDemoMode() {
    setDemoMode(!$demoMode);
  }
</script>

{#if $isAdmin || $demoMode}
  <section class="bg-muma-spotify-panel rounded-lg p-6 shadow-lg border border-white/5" data-testid="demo-mode-setting">
    <div class="flex items-center justify-between gap-4">
      <div class="flex flex-col gap-1">
        <h3 class="text-lg font-bold">{$t('settings.general.demoMode')}</h3>
        <p class="text-sm text-muma-spotify-text">{$t('settings.general.demoModeHelp')}</p>
      </div>
      <label class="relative inline-flex items-center cursor-pointer">
        <input type="checkbox" class="sr-only peer" checked={$demoMode} onchange={toggleDemoMode} aria-label={$t('settings.general.demoMode')}>
        <div class="w-11 h-6 bg-muma-spotify-hover peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-brand"></div>
      </label>
    </div>
  </section>
{/if}
