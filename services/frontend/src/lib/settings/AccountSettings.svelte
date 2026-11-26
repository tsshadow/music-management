<script>
  /**
   * The Account settings tab: what belongs to this account and nobody else -- the password,
   * the defaults external apps get, the external services, and the import of this account's
   * own listen history (docs/designs/admin-vs-personal-navigation/).
   */
  import "./density.css";
  import { onMount } from 'svelte';
  import { t } from '../i18n/index.js';
  import { authParams, credentials, restUrl } from '../store.js';
  import { ACCOUNT_FIELDS, defaultsFor, loadLmsUserSettings, saveLmsUserSettings } from './lmsUserSettings.js';
  import ListenBrainzImport from './ListenBrainzImport.svelte';
  import SpotifyAccountSettings from './SpotifyAccountSettings.svelte';

  let settings = $state(defaultsFor(ACCOUNT_FIELDS));
  let isLoading = $state(true);
  let isSaving = $state(false);
  let message = $state('');
  let isError = $state(false);

  onMount(async () => {
    try {
      const loaded = await loadLmsUserSettings(ACCOUNT_FIELDS);
      if (loaded) settings = loaded;
    } catch (e) {
      console.error('Failed to fetch account settings', e);
    } finally {
      isLoading = false;
    }
  });

  /** Saves the external-app and service fields; LMS leaves the account's other settings alone. */
  async function saveSettings() {
    isSaving = true;
    message = '';
    isError = false;
    try {
      const result = await saveLmsUserSettings(settings);
      if (result.ok) {
        message = $t('settings.saved');
        setTimeout(() => (message = ''), 3000);
      } else {
        isError = true;
        message = $t('settings.saveFailed', { message: result.message || $t('common.unknownError') });
      }
    } catch (e) {
      isError = true;
      message = $t('settings.saveNetworkError');
      console.error(e);
    } finally {
      isSaving = false;
    }
  }

  let newPassword = $state('');
  let confirmPassword = $state('');
  let passwordMessage = $state('');
  let passwordError = $state(false);
  let isChangingPassword = $state(false);

  async function changePassword() {
    if (newPassword !== confirmPassword) {
      passwordMessage = $t('settings.advanced.passwordMismatch');
      passwordError = true;
      return;
    }
    if (newPassword.length < 4) {
      passwordMessage = $t('settings.advanced.passwordTooShort');
      passwordError = true;
      return;
    }

    isChangingPassword = true;
    passwordMessage = '';
    try {
      const resp = await fetch(restUrl(`/rest/updateUser?${$authParams}&username=${encodeURIComponent($credentials.username)}&password=${encodeURIComponent(newPassword)}`));
      const data = await resp.json();
      if (data['subsonic-response']?.status === 'ok') {
        passwordMessage = $t('settings.advanced.passwordChanged');
        passwordError = false;
        newPassword = '';
        confirmPassword = '';
      } else {
        passwordMessage = $t('settings.advanced.passwordFailed');
        passwordError = true;
      }
    } catch {
      passwordMessage = $t('settings.saveNetworkError');
      passwordError = true;
    } finally {
      isChangingPassword = false;
    }
  }
</script>

<div class="settings-density max-w-4xl pb-24">
  <header class="mb-8 flex justify-between items-end gap-4">
    <div class="min-w-0">
      <h1 class="text-3xl font-bold mb-2">{$t('settings.account.title')}</h1>
      <p class="text-muma-spotify-text">{$t('settings.account.subtitle')}</p>
    </div>
    <button
      onclick={saveSettings}
      disabled={isSaving || isLoading}
      class="bg-brand text-black font-bold py-3 px-8 rounded-full hover:scale-105 transition-transform disabled:opacity-50 disabled:hover:scale-100 whitespace-nowrap shrink-0"
    >
      {isSaving ? $t('common.saving') : $t('common.saveChanges')}
    </button>
  </header>

  {#if message}
    <div
      class="mb-6 p-4 rounded text-center font-medium {isError
        ? 'bg-red-500/10 border border-red-500/20 text-red-400'
        : 'bg-brand/10 border border-brand/20 text-brand'}"
    >
      {message}
    </div>
  {/if}

  <div class="flex flex-col gap-8">
    <!-- Security Section -->
    <section class="bg-muma-spotify-panel rounded-lg p-6 shadow-lg border border-white/5">
      <h2 class="text-xl font-bold mb-6 border-b border-white/10 pb-2">{$t('settings.advanced.security')}</h2>

      <div>
        <h3 class="text-lg font-bold mb-4">{$t('settings.advanced.changePassword')}</h3>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4 max-w-2xl">
          <div class="flex flex-col gap-2">
            <label for="new-password" class="text-xs font-bold text-muma-spotify-text uppercase">{$t('settings.advanced.newPassword')}</label>
            <input
              id="new-password"
              type="password"
              bind:value={newPassword}
              class="bg-muma-spotify-light text-white px-4 py-2 rounded border border-white/10 outline-none focus:border-brand"
            />
          </div>
          <div class="flex flex-col gap-2">
            <label for="confirm-password" class="text-xs font-bold text-muma-spotify-text uppercase">{$t('settings.advanced.confirmPassword')}</label>
            <input
              id="confirm-password"
              type="password"
              bind:value={confirmPassword}
              class="bg-muma-spotify-light text-white px-4 py-2 rounded border border-white/10 outline-none focus:border-brand"
            />
          </div>
        </div>
        <button
          onclick={changePassword}
          disabled={isChangingPassword || !newPassword}
          class="mt-6 bg-muma-spotify-hover hover:bg-[#444] text-white font-bold py-2 px-8 rounded-full transition-colors whitespace-nowrap shrink-0 disabled:opacity-50"
        >
          {isChangingPassword ? $t('settings.advanced.changing') : $t('settings.advanced.updatePassword')}
        </button>
        {#if passwordMessage}
          <p class="mt-2 text-sm {passwordError ? 'text-red-500' : 'text-brand'}">{passwordMessage}</p>
        {/if}
      </div>
    </section>

    <!-- Subsonic Section -->
    <section class="bg-muma-spotify-panel rounded-lg p-6 shadow-lg border border-white/5">
      <h2 class="text-xl font-bold mb-6 border-b border-white/10 pb-2">{$t('settings.general.externalClients')}</h2>

      <p class="text-xs text-muma-spotify-text mb-6">
        {$t('settings.general.apiKeyHelp')}
      </p>

      <div class="flex flex-col gap-6">
        <div class="grid grid-cols-2 gap-8">
            <div class="flex flex-col gap-2">
                <h3 class="font-bold">{$t('settings.general.artistListMode')}</h3>
                <p class="text-xs text-muma-spotify-text mb-2">{$t('settings.general.artistListModeHelp')}</p>
                <select bind:value={settings.subsonicArtistListMode} aria-label={$t('settings.general.artistListMode')} class="bg-muma-spotify-light text-white px-4 py-2 rounded border border-white/10 outline-none focus:border-brand">
                    <option value={0}>{$t('settings.general.allArtists')}</option>
                    <option value={1}>{$t('settings.general.releaseArtists')}</option>
                    <option value={2}>{$t('settings.general.trackArtists')}</option>
                </select>
            </div>

            <div class="flex items-center justify-between">
                <div class="flex flex-col gap-1">
                    <h3 class="font-bold">{$t('settings.general.transcodingDefault')}</h3>
                    <p class="text-xs text-muma-spotify-text">{$t('settings.general.transcodingHelp')}</p>
                </div>
                <label class="relative inline-flex items-center cursor-pointer">
                    <input type="checkbox" class="sr-only peer" bind:checked={settings.subsonicEnableTranscodingByDefault}>
                    <div class="w-11 h-6 bg-muma-spotify-hover peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-brand"></div>
                </label>
            </div>
        </div>

        <div class="grid grid-cols-2 gap-8">
            <div class="flex flex-col gap-2">
                <h3 class="font-bold">{$t('settings.general.subsonicFormat')}</h3>
                <select bind:value={settings.subsonicDefaultTranscodeFormat} aria-label={$t('settings.general.subsonicFormat')} class="bg-muma-spotify-light text-white px-4 py-2 rounded border border-white/10 outline-none focus:border-brand">
                    <option value={1}>MP3</option>
                    <option value={2}>OGG Opus</option>
                    <option value={3}>OGG Vorbis</option>
                </select>
            </div>
            <div class="flex flex-col gap-2">
                <h3 class="font-bold">{$t('settings.general.subsonicBitrate')}</h3>
                <select bind:value={settings.subsonicDefaultTranscodeBitrate} aria-label={$t('settings.general.subsonicBitrate')} class="bg-muma-spotify-light text-white px-4 py-2 rounded border border-white/10 outline-none focus:border-brand">
                    <option value={64000}>64 kbps</option>
                    <option value={96000}>96 kbps</option>
                    <option value={128000}>128 kbps</option>
                    <option value={192000}>192 kbps</option>
                    <option value={256000}>256 kbps</option>
                    <option value={320000}>320 kbps</option>
                </select>
            </div>
        </div>
      </div>
    </section>

    <!-- Services Section -->
    <section class="bg-muma-spotify-panel rounded-lg p-6 shadow-lg border border-white/5">
      <h2 class="text-xl font-bold mb-6 border-b border-white/10 pb-2">{$t('settings.general.externalServices')}</h2>

      <div class="flex flex-col gap-6">
        <div class="flex flex-col gap-2">
          <h3 class="font-bold">{$t('settings.general.feedbackSystem')}</h3>
          <select bind:value={settings.feedbackBackend} aria-label={$t('settings.general.feedbackSystem')} class="bg-muma-spotify-light text-white px-4 py-2 rounded border border-white/10 outline-none focus:border-brand">
            <option value={0}>{$t('settings.general.internal')}</option>
            <option value={1}>ListenBrainz</option>
            <option value={2}>Muma Rating Service</option>
          </select>
        </div>

        <div class="flex flex-col gap-2">
          <h3 class="font-bold">{$t('settings.general.listenBrainzToken')}</h3>
          <p class="text-xs text-muma-spotify-text mb-2">
            {$t('settings.general.listenBrainzHelp')}
          </p>
          <input
            type="password"
            bind:value={settings.listenbrainzToken}
            placeholder={$t('settings.general.listenBrainzPlaceholder')}
            class="bg-muma-spotify-light text-white px-4 py-2 rounded border border-white/10 outline-none focus:border-brand w-full"
          />
        </div>
      </div>
    </section>

    <ListenBrainzImport />

    <SpotifyAccountSettings />
  </div>
</div>

<style>
  .bg-brand {
    background-color: #1ed760;
  }
  .text-brand {
    color: #1ed760;
  }
</style>
