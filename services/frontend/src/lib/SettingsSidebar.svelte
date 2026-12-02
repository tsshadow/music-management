<script>
  import { t } from './i18n/index.js';
  import { activeSettingsTab, demoMode, isAdmin } from './store.js';
  import { platform } from './platform/index.js';
  import SidebarHeader from './SidebarHeader.svelte';
  import { settingsTabs, visibleSettingsTabs } from './lazyViews.js';

  // `onselect` lets the mobile drawer close itself once a tab was picked; on
  // the desktop sidebar it is simply not passed.
  const { onselect, onnavigate } = $props();

  // Settings are what affects only you or only this device. Everything that changes the
  // server for every listener lives in Beheer (docs/designs/admin-vs-personal-navigation/).
  // The order lives in SETTINGS_TABS; this is only the presentation, keyed by tab id.
  const TAB_META = {
    account: { labelKey: 'settings.tabs.account', icon: 'M12 1 3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4zm0 10.99h7c-.53 4.12-3.28 7.79-7 8.94V12H5V6.3l7-3.11v8.8z' },
    general: { labelKey: 'settings.tabs.general', icon: 'M12 3a9 9 0 0 0 0 18c.83 0 1.5-.67 1.5-1.5 0-.39-.15-.74-.39-1.01-.23-.26-.38-.61-.38-.99 0-.83.67-1.5 1.5-1.5H16c2.76 0 5-2.24 5-5 0-4.42-4.03-8-9-8zm-5.5 9a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3zm3-4a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3zm5 0a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3zm3 4a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3z' },
    device: { labelKey: 'settings.tabs.device', icon: 'M17 1H7c-1.1 0-2 .9-2 2v18c0 1.1.9 2 2 2h10c1.1 0 2-.9 2-2V3c0-1.1-.9-2-2-2zm0 18H7V5h10v14z' },
    about: { labelKey: 'settings.tabs.about', icon: 'M11 7h2v2h-2zm0 4h2v6h-2zm1-9C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z', group: 'aboutHelp' },
    help: { labelKey: 'settings.tabs.help', icon: 'M11 18h2v-2h-2v2zm1-16C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm0-14c-2.21 0-4 1.79-4 4h2c0-1.1.9-2 2-2s2 .9 2 2c0 2-3 1.75-3 5h2c0-2.25 3-2.5 3-5 0-2.21-1.79-4-4-4z', group: 'aboutHelp' }
  };

  // `device` shows inside the shell, and in a browser for an admin or while demo mode is on
  // (visibleSettingsTabs). Reading both stores here makes the list follow them.
  const tabs = $derived(
    visibleSettingsTabs(platform.system.isNative, $isAdmin === true || $demoMode === true)
      .map((id) => ({ id, ...TAB_META[id] }))
  );

  /**
   * Starts fetching a tab's chunk the moment a finger or button goes down on it (issue #119),
   * so the tab is usually in by the time the click lands.
   *
   * @param {string} id - The tab identifier.
   */
  function preloadTab(id) {
    settingsTabs.load(id).catch(() => {});
  }

  /**
   * Switches the active settings tab.
   *
   * @param {string} id - The tab identifier.
   */
  function setTab(id) {
    activeSettingsTab.set(id);
    if (onselect) onselect(id);
  }
</script>

<nav class="flex flex-col gap-6 h-full bg-black">
  <SidebarHeader {onnavigate} />

  <div class="flex flex-col gap-1 px-3">
    {#each tabs as tab, index (tab.id)}
      {#if tab.group && tabs[index - 1]?.group !== tab.group}
        <h3 class="px-3 pt-4 pb-1 text-[12px] text-muma-spotify-text tracking-[1.5px] uppercase">{$t(`settings.groups.${tab.group}`)}</h3>
      {/if}
      <button
        class="flex items-center gap-4 w-full px-3 py-3 bg-transparent border-none font-bold text-sm cursor-pointer transition-all rounded-md text-left { $activeSettingsTab === tab.id ? 'bg-muma-spotify-light text-white' : 'text-muma-spotify-text hover:text-white hover:bg-[#1a1a1a]' }"
        onpointerdown={() => preloadTab(tab.id)}
        onclick={() => setTab(tab.id)}
      >
        <svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor">
          <path d={tab.icon}></path>
        </svg>
        {$t(tab.labelKey)}
      </button>
    {/each}
  </div>
</nav>
