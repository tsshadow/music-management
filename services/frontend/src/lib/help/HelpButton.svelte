<script>
  import { CircleQuestionMark } from '@lucide/svelte';
  import { t } from '../i18n/index.js';
  import { activeView } from '../store.js';
  import { NO_HELP_VIEWS } from '../help.js';
  import { openHelp } from './helpState.js';

  /**
   * The `?` in the top bar: opens the help panel at the article for the page that is
   * open. Hidden where help does not open (car mode, sign-in, the setup tour).
   */
</script>

{#if !NO_HELP_VIEWS.includes($activeView)}
  <button
    type="button"
    class="flex items-center justify-center w-9 h-9 shrink-0 rounded-full bg-transparent border-none text-white hover:bg-muma-spotify-light transition-colors cursor-pointer"
    aria-label={$t('help.panel.open')}
    title={$t('help.panel.open')}
    data-testid="help-button"
    onclick={() => openHelp()}
  >
    <CircleQuestionMark size={20} />
  </button>
{/if}
