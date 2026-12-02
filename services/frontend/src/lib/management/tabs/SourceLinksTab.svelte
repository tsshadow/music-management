<!--
  Beheer > Bronnen > Koppelingen: the channel links of every source. A source page that asked for
  a link by hand passes its channel through `linkChannelRequest`, taken once on open.
-->
<script>
  import { get } from 'svelte/store';
  import { t } from '../../i18n/index.js';
  import ChannelLinkProposals from '../ChannelLinkProposals.svelte';
  import { linkChannelRequest } from '../sources.js';

  let { API_BASE, getHeaders, onMessage = () => {}, onError = () => {} } = $props();

  /** The channel a source page asked for, cleared so a later visit starts empty. */
  function takeRequest() {
    const channel = get(linkChannelRequest);
    if (channel) linkChannelRequest.set(null);
    return channel;
  }

  const initialChannel = takeRequest();
</script>

<section class="space-y-6 animate-in fade-in duration-300">
  <div>
    <h1 class="text-5xl font-extrabold tracking-tighter">{$t('management.tabs.sourcesLinks')}</h1>
    <p class="text-muma-spotify-text text-sm mt-2 max-w-3xl">{$t('management.sources.linksHelp')}</p>
  </div>
  <ChannelLinkProposals {API_BASE} {getHeaders} {onMessage} {onError} {initialChannel} />
</section>
