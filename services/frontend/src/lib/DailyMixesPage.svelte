<script>
  import DailyMixTiles from './DailyMixTiles.svelte';

  /**
   * The "Daily mixes" page, the one place to manage the mixes: reached from the sidebar, from
   * the Bladeren tile, from "Alles tonen" on Home and from the Home tile when the account's
   * daily-mix section is set to "Knop". The listener's mixes as
   * tiles, each playable and each with a pencil for its settings, and a "+" tile to add one
   * (docs/designs/custom-daily-mixes/).
   */
  const { onnavigate } = $props();
</script>

<div class="flex flex-col gap-6 pb-12">
  <DailyMixTiles {onnavigate} headingTag="h1" headingClass="text-3xl font-black m-0" />
</div>
