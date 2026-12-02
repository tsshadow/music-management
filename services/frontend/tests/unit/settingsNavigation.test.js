import { describe, it, expect, vi, beforeAll, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/svelte";
import { get } from "svelte/store";
import Settings from "../../src/lib/Settings.svelte";
import SettingsSidebar from "../../src/lib/SettingsSidebar.svelte";
import { activeSettingsTab, credentials, mumaUser } from "../../src/lib/store.js";
import { platform } from "../../src/lib/platform/index.js";
import { t } from "../../src/lib/i18n/index.js";
import { settingsTabs } from "../../src/lib/lazyViews.js";
import { LAZY_HOOK_TIMEOUT_MS, loadSettingsTab, lazyWait } from "./lazyTestUtils.js";

// The settings tabs are separate chunks (issue #119). General is loaded before the tests, so the
// ones about what it shows render it on the first frame (issue #120).
beforeAll(() => loadSettingsTab("general"), LAZY_HOOK_TIMEOUT_MS);

/** A promise with its resolve/reject handed out, to hold a chunk "on its way". */
function deferred() {
  let resolve;
  const promise = new Promise((res) => {
    resolve = res;
  });
  return { promise, resolve };
}

function mockUser() {
  return vi.fn(async () => ({
    ok: true,
    json: async () => ({
      "subsonic-response": {
        status: "ok",
        user: { username: "demo-user", adminRole: true, uiArtistReleaseSortMethod: 8 },
      },
    }),
  }));
}

describe("player settings navigation", () => {
  beforeEach(() => {
    globalThis.fetch = mockUser();
    credentials.set({ url: "", username: "demo-user", password: "pw" });
    activeSettingsTab.set("general");
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("only offers the personal tabs -- server administration lives in the management view", () => {
    render(SettingsSidebar, { onnavigate: () => {} });

    // The MuMa logo above the tabs is the button home, not a tab.
    const labels = screen
      .getAllByRole("button")
      .filter((button) => button.getAttribute("aria-label") !== "Home")
      .map((button) => button.textContent.trim());
    expect(labels).toEqual(["Account", "Weergave", "Over", "Handleiding"]);
    // Over and Handleiding sit under one heading, apart from the account's own settings.
    expect(screen.getByRole("heading", { name: "Over en hulp" })).toBeTruthy();

    for (const gone of ["Bibliotheken", "Scan Instellingen", "Scanner", "Gebruikers"]) {
      expect(screen.queryByText(gone)).toBeNull();
    }
  });

  // The device settings are a Kotlin plugin; a browser has nothing for the tab to show but
  // demo mode, and only an admin may switch that on.
  it("hides the device tab from a listener outside a native shell", () => {
    render(SettingsSidebar, { onnavigate: () => {} });

    expect(screen.queryByText("Dit apparaat")).toBeNull();
  });

  it("offers the device tab to an admin in a browser, for demo mode", () => {
    mumaUser.set({ username: "demo-user", is_admin: true });
    try {
      render(SettingsSidebar, { onnavigate: () => {} });

      expect(screen.getByText("Dit apparaat")).toBeTruthy();
    } finally {
      mumaUser.set(null);
    }
  });

  it("offers the device tab inside a native shell", () => {
    platform.system.isNative = true;
    try {
      render(SettingsSidebar, { onnavigate: () => {} });

      expect(screen.getByText("Dit apparaat")).toBeTruthy();
    } finally {
      platform.system.isNative = false;
    }
  });

  it("falls back to the general tab when a removed admin tab is still persisted", async () => {
    // An account that last had "scanner" open would otherwise land on a blank screen.
    activeSettingsTab.set("scanner");

    render(Settings);

    await waitFor(() => expect(get(activeSettingsTab)).toBe("general"));
    // General is loaded up front (beforeAll), so it is on screen as soon as the tab is.
    expect(
      screen.getByRole("heading", { level: 1, name: get(t)("settings.general.title") }),
    ).toBeTruthy();
  });

  it("opens Account when the removed Geavanceerd tab is still persisted", async () => {
    activeSettingsTab.set("advanced");

    render(Settings);

    await waitFor(() => expect(get(activeSettingsTab)).toBe("account"));
  });

  describe("each tab is its own chunk (issue #119)", () => {
    it("shows a form-shaped skeleton while the tab loads, then the tab", async () => {
      const Account = await settingsTabs.load("account");
      const held = deferred();
      const peek = settingsTabs.peek.bind(settingsTabs);
      const load = settingsTabs.load.bind(settingsTabs);
      vi.spyOn(settingsTabs, "peek").mockImplementation((name) =>
        name === "account" ? null : peek(name),
      );
      vi.spyOn(settingsTabs, "load").mockImplementation((name) =>
        name === "account" ? held.promise : load(name),
      );
      activeSettingsTab.set("account");

      render(Settings);

      expect(screen.getByTestId("settings-tab-loading")).toBeTruthy();
      expect(screen.queryByText(get(t)("settings.account.title"))).toBeNull();

      held.resolve(Account);

      expect(await screen.findByText(get(t)("settings.account.title"))).toBeTruthy();
      expect(screen.queryByTestId("settings-tab-loading")).toBeNull();
    });

    it("renders a tab that is already in on the first frame", () => {
      render(Settings);

      expect(screen.queryByTestId("settings-tab-loading")).toBeNull();
      expect(
        screen.getByRole("heading", { level: 1, name: get(t)("settings.general.title") }),
      ).toBeTruthy();
    });

    it("fetches the next tab in the sidebar once the page is idle", async () => {
      const idle = vi.fn((cb) => setTimeout(cb, 0));
      vi.stubGlobal("requestIdleCallback", idle);
      // Over may already be in from an earlier test; the preload only runs for a tab that
      // is not, so report it as missing.
      const peek = settingsTabs.peek.bind(settingsTabs);
      vi.spyOn(settingsTabs, "peek").mockImplementation((name) =>
        name === "about" ? null : peek(name),
      );
      const loadSpy = vi.spyOn(settingsTabs, "load");
      try {
        render(Settings);

        await waitFor(() => expect(loadSpy).toHaveBeenCalledWith("about"), lazyWait);
        expect(idle).toHaveBeenCalled();
      } finally {
        vi.unstubAllGlobals();
      }
    });

    it("starts a tab's fetch when a finger goes down on it in the sidebar", async () => {
      const loadSpy = vi.spyOn(settingsTabs, "load").mockResolvedValue(null);
      render(SettingsSidebar, { onnavigate: () => {} });

      await fireEvent.pointerDown(screen.getByText("Over"));

      expect(loadSpy).toHaveBeenCalledWith("about");
      expect(get(activeSettingsTab)).toBe("general");
    });
  });
});
