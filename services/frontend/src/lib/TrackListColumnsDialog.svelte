<script>
  /**
   * The column dialog of the song table: one checkbox per optional column. A change writes
   * `trackListHiddenColumns` at once, which follows the account, so every song table on every
   * signed-in device shows the same columns (docs/designs/track-table-columns/).
   */
  import Modal from './Modal.svelte';
  import { t } from './i18n/index.js';
  import { trackListHiddenColumns } from './store.js';
  import { OPTIONAL_COLUMNS } from './trackTableColumns.js';

  const { onclose } = $props();

  /**
   * Turns column `key` on or off.
   *
   * @param {string} key
   * @param {boolean} shown
   */
  function toggle(key, shown) {
    trackListHiddenColumns.update((hidden) => {
      const rest = (Array.isArray(hidden) ? hidden : []).filter((k) => k !== key);
      return shown ? rest : [...rest, key];
    });
  }
</script>

<Modal title={$t('trackTable.columns')} {onclose} widthClass="max-w-sm">
  <div class="flex flex-col gap-3 py-4" data-testid="columns-dialog">
    {#each OPTIONAL_COLUMNS as column (column.key)}
      <label class="flex items-center gap-3 text-white cursor-pointer">
        <input
          type="checkbox"
          class="w-4 h-4 accent-brand cursor-pointer"
          data-testid="column-{column.key}"
          checked={!$trackListHiddenColumns.includes(column.key)}
          onchange={(e) => toggle(column.key, e.currentTarget.checked)}
        />
        <span>{$t(column.label)}</span>
      </label>
    {/each}
    <p class="text-xs text-muma-spotify-text m-0 mt-2">{$t('trackTable.columnsNote')}</p>
  </div>
</Modal>
