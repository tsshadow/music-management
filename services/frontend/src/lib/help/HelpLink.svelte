<script>
  import { CircleQuestionMark } from '@lucide/svelte';
  import { t } from '../i18n/index.js';
  import { openHelp } from './helpState.js';

  /**
   * A small `?` beside one control: opens the help panel at one section of one
   * article. `id` and `anchor` are literals, so a test can check every use against
   * `HELP_PAGES` (tests/unit/helpPanel.test.js).
   */
  const { id, anchor = null } = $props();
</script>

<button
  type="button"
  class="inline-flex items-center justify-center w-8 h-8 pointer-coarse:w-11 pointer-coarse:h-11 shrink-0 rounded-full bg-transparent border-none text-muma-spotify-text hover:text-white transition-colors cursor-pointer"
  aria-label={$t('help.panel.about')}
  title={$t('help.panel.about')}
  data-testid="help-link"
  onclick={() => openHelp(id, anchor)}
>
  <CircleQuestionMark size={16} />
</button>
