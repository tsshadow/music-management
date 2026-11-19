<script>
  /**
   * A small "Beheren" link on a normal page, to the Beheer tab that defines what the page
   * shows. Only a person with the permission sees it, the same way the pencil on an artist
   * shows only with `rules.manage` (docs/designs/admin-vs-personal-navigation/).
   */
  import { Settings2 } from '@lucide/svelte';
  import { t } from './i18n/index.js';
  import { activeManagementTab, activeView, hasPermission, mumaUser, userPermissions } from './store.js';

  /** @type {{permission: string, tab: string, labelKey?: string}} */
  const { permission, tab, labelKey = 'common.manage' } = $props();

  // `hasPermission` reads its stores with `get`; reading them here makes the link appear when
  // the permissions arrive after the first render.
  const allowed = $derived.by(() => {
    void $userPermissions;
    void $mumaUser;
    return hasPermission(permission);
  });

  /** Opens the Beheer tab this link names. */
  function open() {
    activeManagementTab.set(tab);
    activeView.set('management');
  }
</script>

{#if allowed}
  <button
    type="button"
    class="inline-flex items-center gap-2 bg-transparent border border-white/20 hover:border-white text-muma-spotify-text hover:text-white rounded-full px-3 py-1 text-xs font-bold cursor-pointer transition-colors"
    onclick={open}
    data-testid="manage-link"
  >
    <Settings2 size={14} />
    {$t(labelKey)}
  </button>
{/if}
