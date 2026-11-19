<script>
  import DailyMixTiles from './DailyMixTiles.svelte';
  import ManageLink from './ManageLink.svelte';

  /**
   * The "Daily mixes" page, the one place to manage the mixes: reached from the sidebar, from
   * the Bladeren tile, from "Alles tonen" on Home and from the Home tile when the account's
   * daily-mix section is set to "Knop". The listener's mixes as
   * tiles, each playable and each with a pencil for its settings, and a "+" tile to add one
   * (docs/designs/custom-daily-mixes/). A person who may change the server's settings also
   * gets a link to them: every "Serverstandaard" in a mix comes from Beheer > Configuratie.
   */
  const { onnavigate } = $props();
</script>

<div class="flex flex-col gap-6 pb-12">
  <DailyMixTiles {onnavigate} headingTag="h1" headingClass="text-3xl font-black m-0">
    {#snippet actions()}
      <ManageLink permission="config.manage" tab="config" labelKey="mixEditor.serverDefaults" />
    {/snippet}
  </DailyMixTiles>
</div>
