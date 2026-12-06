import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/svelte";
import { get } from "svelte/store";
import HelpPanel from "../../src/lib/help/HelpPanel.svelte";
import HelpLink from "../../src/lib/help/HelpLink.svelte";
import Help from "../../src/lib/settings/Help.svelte";
import LabelsTab from "../../src/lib/management/tabs/LabelsTab.svelte";
import {
  HELP_PAGES,
  HELP_INDEX,
  MANUAL_PREFIX,
  NO_HELP_VIEWS,
  blocksOf,
  helpFor,
  helpTargetExists,
  pagesFor,
} from "../../src/lib/help.js";
import {
  helpPanel,
  openHelp,
  closeHelp,
  closeHelpAfterBack,
  dropHelp,
  helpLinkOf,
  openHelpFromLink,
  openHelpLinkWhenReady,
  isHelpKey,
} from "../../src/lib/help/helpState.js";
import {
  PLAIN_VIEWS,
  ARGUMENT_VIEWS,
  MANAGEMENT_TABS,
  SETTINGS_TABS,
} from "../../src/lib/router.js";
import {
  activeView,
  activeManagementTab,
  activeModal,
  mumaUser,
  pushedHistoryEntries,
} from "../../src/lib/store.js";
import { platform } from "../../src/lib/platform/index.js";
import nl from "../../src/lib/i18n/locales/nl.json";
import en from "../../src/lib/i18n/locales/en.json";

const svelteSources = import.meta.glob("../../src/**/*.svelte", {
  query: "?raw",
  import: "default",
  eager: true,
});

const READERS = [
  { admin: false, native: false },
  { admin: false, native: true },
  { admin: true, native: false },
  { admin: true, native: true },
];

/** Every view the router knows, in the form `activeView` holds it. */
const EVERY_VIEW = [
  "home",
  "settings",
  "management",
  "playlist-detail",
  "mix-12",
  ...PLAIN_VIEWS,
  ...ARGUMENT_VIEWS.map(({ kind }) => `${kind}:x`),
];

describe("help registry", () => {
  it("has unique page ids without a dot", () => {
    const ids = HELP_PAGES.map((page) => page.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const id of ids) expect(id, id).not.toContain(".");
  });

  it("has every article in Dutch and English", () => {
    for (const page of HELP_PAGES) {
      for (const [name, dictionary] of [
        ["nl", nl],
        ["en", en],
      ]) {
        const text = dictionary.help.pages?.[page.id];
        expect(text?.title, `${name} ${page.id} title`).toBeTruthy();
        expect(text?.intro, `${name} ${page.id} intro`).toBeTruthy();
        expect(Object.keys(text?.sections ?? {}), `${name} ${page.id} sections`).toEqual(
          page.sections,
        );
        for (const section of page.sections) {
          expect(text.sections[section].title, `${name} ${page.id}.${section}`).toBeTruthy();
          expect(text.sections[section].body, `${name} ${page.id}.${section}`).toBeTruthy();
        }
      }
    }
  });

  it("finds an existing target for every view and tab, for every reader", () => {
    for (const reader of READERS) {
      for (const view of EVERY_VIEW) {
        for (const managementTab of view === "management" ? MANAGEMENT_TABS : [undefined]) {
          for (const settingsTab of view === "settings" ? SETTINGS_TABS : [undefined]) {
            const target = helpFor({ view, managementTab, settingsTab }, reader);
            expect(helpTargetExists(target, reader), `${view} ${managementTab}`).toBe(true);
          }
        }
      }
    }
  });

  it("gives every listener view a manual section, so a new view has to join the map", () => {
    const reader = { admin: true, native: true };
    const missing = EVERY_VIEW.filter(
      (view) => !NO_HELP_VIEWS.includes(view) && helpFor({ view }, reader) === HELP_INDEX,
    );
    expect(missing).toEqual([]);
  });

  it("gives every management tab an article", () => {
    for (const tab of MANAGEMENT_TABS) {
      const target = helpFor({ view: "management", managementTab: tab }, { admin: true });
      expect(target.startsWith(MANUAL_PREFIX) || target === HELP_INDEX, tab).toBe(false);
    }
    expect(helpFor({ view: "management", managementTab: "labels" }, { admin: true })).toBe(
      "management-labels",
    );
    expect(
      helpFor({ view: "management", managementTab: "sources-telegram" }, { admin: true }),
    ).toBe("management-source");
    expect(helpFor({ view: "management", managementTab: "config" }, { admin: true })).toBe(
      "management",
    );
  });

  it("never gives a listener an admin article", () => {
    const listener = { admin: false, native: false };
    expect(pagesFor(listener)).toEqual([]);
    for (const tab of MANAGEMENT_TABS) {
      expect(helpFor({ view: "management", managementTab: tab }, listener)).toBe(HELP_INDEX);
    }
  });

  it("maps listener views to their manual section", () => {
    expect(helpFor({ view: "favorites" })).toBe("manual-favorites");
    expect(helpFor({ view: "genre:Hardcore" })).toBe("manual-browse");
    expect(helpFor({ view: "mix-3" })).toBe("manual-feeds");
    expect(helpFor({ view: "downloads" }, { native: false })).toBe(HELP_INDEX);
    expect(helpFor({ view: "label-edit:Scantraxx" }, { admin: true })).toBe("management-labels");
    expect(helpFor({ view: "label-edit:Scantraxx" }, { admin: false })).toBe(HELP_INDEX);
    expect(helpFor({ view: "downloads" }, { native: true })).toBe("manual-downloads");
  });

  it("points every HelpLink in the source at an existing article and section", () => {
    const uses = [];
    for (const [file, source] of Object.entries(svelteSources)) {
      for (const match of source.matchAll(/<HelpLink\b([^>]*)\/?>/g)) {
        const id = /\bid="([^"]+)"/.exec(match[1])?.[1];
        const anchor = /\banchor="([^"]+)"/.exec(match[1])?.[1];
        uses.push({ file, id, anchor });
      }
    }
    expect(uses.length).toBeGreaterThan(0);
    for (const { file, id, anchor } of uses) {
      const page = HELP_PAGES.find((p) => p.id === id);
      expect(page, `${file}: ${id}`).toBeTruthy();
      if (anchor) expect(page.sections, `${file}: ${id}#${anchor}`).toContain(anchor);
    }
  });

  it("splits a body into paragraphs and lists", () => {
    expect(blocksOf("Een.\n\n- a\n- b\n\nTwee.")).toEqual([
      { kind: "paragraph", text: "Een." },
      { kind: "list", items: ["a", "b"] },
      { kind: "paragraph", text: "Twee." },
    ]);
  });
});

/** A keydown event with a target, for `isHelpKey`. */
function keyEvent(key, target = document.body, extra = {}) {
  return {
    key,
    target,
    isComposing: false,
    ctrlKey: false,
    altKey: false,
    metaKey: false,
    ...extra,
  };
}

describe("help key", () => {
  it("is F1 anywhere and ? outside a text field", () => {
    const input = document.createElement("input");
    const editable = document.createElement("div");
    editable.setAttribute("contenteditable", "true");
    expect(isHelpKey(keyEvent("F1", input))).toBe(true);
    expect(isHelpKey(keyEvent("?"))).toBe(true);
    expect(isHelpKey(keyEvent("?", input))).toBe(false);
    expect(isHelpKey(keyEvent("?", document.createElement("textarea")))).toBe(false);
    expect(isHelpKey(keyEvent("?", editable))).toBe(false);
    expect(isHelpKey(keyEvent("?", document.body, { ctrlKey: true }))).toBe(false);
    expect(isHelpKey(keyEvent("?", document.body, { isComposing: true }))).toBe(false);
    expect(isHelpKey(keyEvent("/"))).toBe(false);
  });
});

describe("help panel state", () => {
  beforeEach(() => {
    dropHelp();
    activeModal.set(null);
    activeView.set("management");
    activeManagementTab.set("labels");
    mumaUser.set({ is_admin: true });
    pushedHistoryEntries.set(0);
    window.history.replaceState({}, "", "/management/labels");
    vi.restoreAllMocks();
  });

  afterEach(() => {
    dropHelp();
    mumaUser.set(null);
  });

  it("opens the article for the page and pushes one history entry", () => {
    const push = vi.spyOn(window.history, "pushState");

    expect(openHelp()).toBe(true);

    expect(get(helpPanel)).toEqual({ id: "management-labels", anchor: null });
    expect(push).toHaveBeenCalledTimes(1);
    expect(window.location.search).toBe("?help=management-labels");
    expect(get(pushedHistoryEntries)).toBe(1);
  });

  it("moves an open panel without a second entry", () => {
    openHelp();
    const push = vi.spyOn(window.history, "pushState");

    openHelp("management-labels", "search");

    expect(push).not.toHaveBeenCalled();
    expect(get(helpPanel)).toEqual({ id: "management-labels", anchor: "search" });
    expect(window.location.hash).toBe("#search");
  });

  it("does not open on the setup tour or over a dialog", () => {
    activeView.set("setup");
    expect(openHelp()).toBe(false);
    activeView.set("management");
    activeModal.set({ type: "x" });
    expect(openHelp()).toBe(false);
    expect(get(helpPanel)).toBeNull();
  });

  it("closes and goes back once to consume its entry", async () => {
    openHelp();
    const back = vi.spyOn(window.history, "back").mockImplementation(() => {});

    await closeHelp();

    expect(get(helpPanel)).toBeNull();
    expect(back).toHaveBeenCalledTimes(1);
  });

  it("closes on the browser's Back without going back again", () => {
    openHelp();
    const back = vi.spyOn(window.history, "back");

    expect(closeHelpAfterBack()).toBe(true);
    expect(closeHelpAfterBack()).toBe(false);

    expect(get(helpPanel)).toBeNull();
    expect(back).not.toHaveBeenCalled();
  });

  it("reads a help link and opens it without a new entry", () => {
    window.history.replaceState({}, "", "/management/labels?help=management-labels#search");
    const link = helpLinkOf(window.location);
    expect(link).toEqual({ id: "management-labels", anchor: "search" });
    const push = vi.spyOn(window.history, "pushState");

    expect(openHelpFromLink(link.id, link.anchor)).toBe(true);

    expect(get(helpPanel)).toEqual({ id: "management-labels", anchor: "search" });
    expect(push).not.toHaveBeenCalled();
  });

  it("drops a help link this reader may not read", () => {
    mumaUser.set(null);
    window.history.replaceState({}, "", "/management/labels?help=management-labels#search");

    expect(openHelpFromLink("management-labels", "search")).toBe(false);

    expect(get(helpPanel)).toBeNull();
    expect(window.location.search).toBe("");
  });

  it("waits for the account before it judges a help link", () => {
    mumaUser.set(null);
    // Not known yet: no Subsonic answer and no hydrated account.
    const stop = openHelpLinkWhenReady({ id: "management-labels", anchor: null });
    mumaUser.set({ is_admin: true });
    stop();

    expect(get(helpPanel)).toEqual({ id: "management-labels", anchor: null });
  });
});

describe("HelpPanel", () => {
  beforeEach(() => {
    dropHelp();
    activeModal.set(null);
    activeView.set("management");
    activeManagementTab.set("labels");
    mumaUser.set({ is_admin: true });
    pushedHistoryEntries.set(0);
    window.history.replaceState({}, "", "/management/labels");
    vi.spyOn(window.history, "back").mockImplementation(() => {});
  });

  afterEach(() => {
    dropHelp();
    mumaUser.set(null);
    vi.restoreAllMocks();
  });

  it("opens the page's article on F1 and closes on Escape", async () => {
    render(HelpPanel);

    await fireEvent.keyDown(window, { key: "F1" });

    expect(screen.getByRole("dialog")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Labels", level: 2 })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Zoeken", level: 3 })).toBeTruthy();

    await fireEvent.keyDown(window, { key: "Escape" });

    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("does not open on ? typed in a text field", async () => {
    render(HelpPanel);
    const input = document.createElement("input");
    document.body.appendChild(input);

    await fireEvent.keyDown(input, { key: "?" });

    expect(screen.queryByRole("dialog")).toBeNull();
    input.remove();
  });

  it("opens at a section from a HelpLink", async () => {
    render(HelpPanel);
    render(HelpLink, { props: { id: "management-labels", anchor: "search" } });

    await fireEvent.click(screen.getByTestId("help-link"));

    expect(get(helpPanel)).toEqual({ id: "management-labels", anchor: "search" });
    expect(document.getElementById("helppanel-search")).toBeTruthy();
  });

  it("closes when the page under it changes", async () => {
    render(HelpPanel);
    openHelp();
    await Promise.resolve();

    activeManagementTab.set("config");
    await new Promise((resolve) => setTimeout(resolve, 0));

    expect(get(helpPanel)).toBeNull();
  });

  it("shows the index with the page articles and the manual", async () => {
    render(HelpPanel);
    openHelp(HELP_INDEX);
    await Promise.resolve();

    expect(screen.getByRole("heading", { name: "Hulp per pagina" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Genre curatie" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Favorieten en ratings" })).toBeTruthy();
  });
});

describe("Help page list per page", () => {
  afterEach(() => {
    dropHelp();
    mumaUser.set(null);
    platform.system.isNative = false;
  });

  it("lists the page articles for an admin and opens one in the panel", async () => {
    mumaUser.set({ is_admin: true });
    activeView.set("settings");
    vi.spyOn(window.history, "pushState");
    render(Help, { onnavigate: vi.fn() });

    await fireEvent.click(screen.getByRole("button", { name: "Bronnen" }));

    expect(get(helpPanel)).toEqual({ id: "management-sources", anchor: null });
  });

  it("does not show the list to a listener", () => {
    mumaUser.set(null);
    render(Help, { onnavigate: vi.fn() });

    expect(screen.queryByTestId("help-pages")).toBeNull();
  });
});

describe("help over the Labels page", () => {
  beforeEach(() => {
    dropHelp();
    activeModal.set(null);
    activeView.set("management");
    activeManagementTab.set("labels");
    mumaUser.set({ is_admin: true });
    window.history.replaceState({}, "", "/management/labels");
    vi.spyOn(window.history, "back").mockImplementation(() => {});
    globalThis.fetch = vi.fn(async () => ({
      ok: true,
      json: async () => ({ total: 0, rows: [], limit: 100, offset: 0 }),
    }));
  });

  afterEach(() => {
    dropHelp();
    mumaUser.set(null);
    vi.restoreAllMocks();
  });

  it("keeps the search a curator typed when the panel opens and closes", async () => {
    render(LabelsTab, {
      props: { API_BASE: "http://muma", getHeaders: () => ({}), onError: vi.fn() },
    });
    render(HelpPanel);
    const search = screen.getByRole("textbox", { name: /label/i });
    await fireEvent.input(search, { target: { value: "traxx" } });

    await fireEvent.click(screen.getByTestId("help-link"));
    expect(screen.getByRole("dialog")).toBeTruthy();
    await fireEvent.keyDown(window, { key: "Escape" });

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.getByRole("textbox", { name: /label/i }).value).toBe("traxx");
  });
});
