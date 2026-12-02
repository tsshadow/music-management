<script>
  /**
   * The jam sheet of the signed-in player (docs/designs/jam/functional.md): start a jam with the
   * queue that plays, and while one runs, the invite (QR code, PIN, address), the guests, the
   * guest playback switch, a new code and End jam. A device that does not play the jam shows
   * "Playing on <device>" and sends play, pause, next and previous to the device that does.
   *
   * Mounting it opens it; `onclose` is what the caller unmounts it on, as with `Modal`.
   */
  import { t } from '../i18n/index.js';
  import Modal from '../Modal.svelte';
  import { notify } from '../notifications.js';
  import { encodeQr, qrPath } from './qrcode.js';
  import { formatPin } from './jamGuest.js';
  import {
    activeJam,
    endJam,
    jamQrUrl,
    newJamCode,
    publicOrigin,
    removeJamGuest,
    sendJamCommand,
    setGuestPlayback,
    startJam,
  } from './jamStore.js';

  /**
   * @typedef {Object} Props
   * @property {function(): void} onclose - Closes the sheet.
   */

  /** @type {Props} */
  let { onclose } = $props();

  let busy = $state(false);

  const jam = $derived($activeJam);
  const joinAddress = $derived(`${publicOrigin().replace(/^https?:\/\//, '')}/jam`);
  const qr = $derived.by(() => {
    if (!$jamQrUrl) return null;
    try {
      const symbol = encodeQr($jamQrUrl);
      return { size: symbol.size + 8, path: qrPath(symbol.modules) };
    } catch {
      return null;
    }
  });

  /**
   * Runs one action of the sheet, one at a time, and shows a failure.
   *
   * @param {function(): Promise<unknown>} action
   */
  async function run(action) {
    if (busy) return;
    busy = true;
    try {
      await action();
    } catch (error) {
      console.error('Jam action failed', error);
      notify.error($t('jam.error'), { detail: error?.detail ?? error?.message });
    } finally {
      busy = false;
    }
  }
</script>

<Modal title={$t('jam.title')} {onclose} widthClass="max-w-md">
  <div class="p-6 flex flex-col gap-5" data-testid="jam-sheet">
    {#if !jam}
      <p class="text-muma-spotify-text m-0">{$t('jam.intro')}</p>
      <button
        class="self-start rounded-full bg-brand text-black font-bold px-6 py-2 border-none cursor-pointer disabled:opacity-50"
        disabled={busy}
        onclick={() => run(startJam)}
      >
        {$t('jam.start')}
      </button>
    {:else}
      {#if !jam.is_host_device}
        <div class="flex flex-col gap-3">
          <p class="m-0 font-bold">{$t('jam.playingOn', { device: jam.host_device_name ?? '' })}</p>
          {#if jam.now_playing}
            <p class="m-0 text-muma-spotify-text">{jam.now_playing.title} · {jam.now_playing.artist}</p>
          {/if}
          <div class="flex gap-2">
            <button class="jam-ctl" disabled={busy} onclick={() => run(() => sendJamCommand('previous'))}>{$t('player.previous')}</button>
            {#if jam.playback?.status === 'playing'}
              <button class="jam-ctl" disabled={busy} onclick={() => run(() => sendJamCommand('pause'))}>{$t('player.pause')}</button>
            {:else}
              <button class="jam-ctl" disabled={busy} onclick={() => run(() => sendJamCommand('play'))}>{$t('jam.play')}</button>
            {/if}
            <button class="jam-ctl" disabled={busy} onclick={() => run(() => sendJamCommand('next'))}>{$t('player.next')}</button>
          </div>
        </div>
      {/if}

      <div class="flex flex-col items-center gap-3 text-center">
        {#if qr}
          <svg
            class="w-48 h-48 rounded-lg bg-white"
            viewBox="0 0 {qr.size} {qr.size}"
            role="img"
            aria-label={$t('jam.qrLabel')}
            shape-rendering="crispEdges"
          >
            <path d={qr.path} fill="#000" />
          </svg>
        {/if}
        {#if jam.pin}
          <p class="m-0 text-sm text-muma-spotify-text">{$t('jam.pinLabel')}</p>
          <p class="m-0 text-4xl font-bold tracking-widest tabular-nums" data-testid="jam-pin">{formatPin(jam.pin)}</p>
        {/if}
        <p class="m-0 text-sm text-muma-spotify-text">{$t('jam.joinAt', { address: joinAddress })}</p>
        <button
          class="bg-transparent border border-white/20 rounded-full px-4 py-1 text-sm cursor-pointer hover:border-white/50 disabled:opacity-50"
          disabled={busy}
          onclick={() => run(newJamCode)}
        >
          {$t('jam.newCode')}
        </button>
      </div>

      <label class="flex items-center justify-between gap-3 cursor-pointer">
        <span>
          <span class="block font-bold">{$t('jam.guestPlayback')}</span>
          <span class="block text-sm text-muma-spotify-text">{$t('jam.guestPlaybackHint')}</span>
        </span>
        <input
          type="checkbox"
          class="w-5 h-5 accent-brand"
          checked={jam.guest_playback}
          disabled={busy}
          onchange={(e) => {
            const on = e.currentTarget.checked;
            run(() => setGuestPlayback(on));
          }}
        />
      </label>

      <div>
        <h3 class="text-base font-bold m-0 mb-2">{$t('jam.guests')}</h3>
        {#if (jam.guests ?? []).length === 0}
          <p class="m-0 text-sm text-muma-spotify-text">{$t('jam.noGuests')}</p>
        {:else}
          <ul class="list-none m-0 p-0 flex flex-col gap-1">
            {#each jam.guests as guest (guest.guest_id)}
              <li class="flex items-center justify-between gap-2">
                <span class="truncate">{guest.nickname}</span>
                <button
                  class="bg-transparent border-none text-sm text-muma-spotify-text hover:text-white cursor-pointer"
                  disabled={busy}
                  onclick={() => run(() => removeJamGuest(guest.guest_id))}
                >
                  {$t('jam.remove')}
                </button>
              </li>
            {/each}
          </ul>
        {/if}
      </div>

      <button
        class="self-start rounded-full bg-transparent border border-red-400/60 text-red-300 px-6 py-2 cursor-pointer hover:border-red-300 disabled:opacity-50"
        disabled={busy}
        onclick={() => run(endJam)}
      >
        {$t('jam.end')}
      </button>
    {/if}
  </div>
</Modal>

<style>
  .jam-ctl {
    background: transparent;
    border: 1px solid rgb(255 255 255 / 0.2);
    border-radius: 9999px;
    padding: 0.25rem 1rem;
    cursor: pointer;
  }
  .jam-ctl:hover {
    border-color: rgb(255 255 255 / 0.5);
  }
</style>
