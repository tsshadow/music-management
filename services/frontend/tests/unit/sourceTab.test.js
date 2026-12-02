import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/svelte";
import { get } from "svelte/store";
import SourceTab from "../../src/lib/management/tabs/SourceTab.svelte";
import SourcesOverviewTab from "../../src/lib/management/tabs/SourcesOverviewTab.svelte";
import SourceLinksTab from "../../src/lib/management/tabs/SourceLinksTab.svelte";
import { activeManagementTab } from "../../src/lib/store.js";
import { linkChannelRequest } from "../../src/lib/management/sources.js";

const YOUTUBE = {
  key: "youtube",
  label: "YouTube",
  url_template: "https://www.youtube.com/{name}",
  add_example: "https://www.youtube.com/@qdance",
  coverage: true,
  modes: ["audio", "video"],
  links: true,
};

const TELEGRAM = {
  ...YOUTUBE,
  key: "telegram",
  label: "Telegram",
  coverage: false,
  modes: [],
  links: false,
};

const RATE_OK = { source: "youtube", multiplier: 1, cooldown_remaining: 0 };

const TOTALS = {
  configured: 2,
  counted: 1,
  complete: 0,
  with_backlog: 1,
  never_counted: 1,
  listed: 100,
  held: 60,
  excluded: 10,
  remaining: 30,
  accounts: 2,
  paused: 1,
  downloads_7d: 4,
  downloads_30d: 12,
  write_offs: [{ reason: "too_short", count: 3 }],
};

function account(overrides = {}) {
  return {
    name: "@qdance",
    active: true,
    modes: ["audio"],
    min_duration: { audio: 60 },
    soundcloud_id: null,
    url: "https://www.youtube.com/@qdance",
    forms: [
      {
        key: "@qdance",
        mode: "audio",
        listed: 100,
        held: 60,
        excluded: 10,
        remaining: 30,
        coverage: 0.7,
        state: "capped",
        snapshot_at: null,
      },
    ],
    listed: 100,
    held: 60,
    excluded: 10,
    remaining: 30,
    coverage: 0.7,
    counted: true,
    last_checked_at: null,
    last_download_at: null,
    channel: {
      id: 7,
      name: "Q-dance",
      label: null,
      artist: null,
      open_proposals: 0,
      platform: "youtube",
    },
    check: null,
    ...overrides,
  };
}

function detail(
  source = YOUTUBE,
  accounts = [
    account(),
    account({
      name: "@other",
      active: false,
      listed: null,
      remaining: null,
      coverage: null,
      forms: [],
    }),
  ],
) {
  return { source, rate_state: RATE_OK, totals: TOTALS, accounts };
}

function json(body, status = 200) {
  return { ok: status < 400, status, json: async () => body };
}

/** A fake API that records each call and answers from `routes`. */
function mockApi(routes) {
  const calls = [];
  const fetchMock = vi.fn(async (url, options = {}) => {
    const method = options.method || "GET";
    calls.push({ url, method, body: options.body ? JSON.parse(options.body) : undefined });
    for (const [match, answer] of routes) {
      if (match(url, method)) return typeof answer === "function" ? answer(url, options) : answer;
    }
    return json({});
  });
  return { fetchMock, calls };
}

function props(overrides = {}) {
  return {
    API_BASE: "/muma",
    getHeaders: (extra = {}) => ({ ...extra, "X-API-Key": "k" }),
    source: "youtube",
    onMessage: vi.fn(),
    onError: vi.fn(),
    ...overrides,
  };
}

/** The table row of one account. */
function rowOf(name) {
  return screen.getAllByTestId("source-row").find((row) => row.textContent.includes(name));
}

const isGet = (path) => (url, method) => method === "GET" && url.endsWith(path);

describe("SourceTab", () => {
  let api;

  beforeEach(() => {
    api = mockApi([[isGet("/api/sources/youtube"), json(detail())]]);
    globalThis.fetch = api.fetchMock;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("lists every account with a link to it and its completeness", async () => {
    render(SourceTab, props());

    const link = await screen.findByRole("link", { name: /@qdance/ });
    expect(link.getAttribute("href")).toBe("https://www.youtube.com/@qdance");
    expect(screen.getAllByTestId("source-row")).toHaveLength(2);
    expect(screen.getByText(/70%/)).toBeTruthy();
    expect(within(rowOf("@other")).getByText("Gepauzeerd")).toBeTruthy();
  });

  it("follows pasted links in the chosen forms and keeps what was not understood", async () => {
    api = mockApi([
      [
        (url, method) => method === "POST" && url.endsWith("/accounts"),
        json({ added: ["@a"], known: [], invalid: ["x!"] }),
      ],
      [isGet("/api/sources/youtube"), json(detail())],
    ]);
    globalThis.fetch = api.fetchMock;
    const p = props();
    render(SourceTab, p);
    await screen.findByRole("link", { name: /@qdance/ });

    await fireEvent.click(screen.getByRole("button", { name: /Toevoegen/ }));
    await fireEvent.input(screen.getByLabelText("Links, handles of namen"), {
      target: { value: "https://www.youtube.com/@a\nx!" },
    });
    await fireEvent.click(screen.getByLabelText("Video"));
    await fireEvent.click(screen.getByRole("button", { name: "Volgen" }));

    await waitFor(() => expect(p.onMessage).toHaveBeenCalled());
    const post = api.calls.find((call) => call.method === "POST");
    expect(post.body).toEqual({
      input: "https://www.youtube.com/@a\nx!",
      modes: ["audio", "video"],
    });
    expect(p.onMessage).toHaveBeenCalledWith("1 toegevoegd. Niet herkend: x!.");
    expect(screen.getByLabelText("Links, handles of namen").value).toBe("x!");
  });

  it("asks the worker to check an account now and shows that it waits", async () => {
    api = mockApi([
      [
        (url, method) => method === "POST" && url.endsWith("/check"),
        json({ id: 1, state: "queued", account: "@qdance" }),
      ],
      [isGet("/api/sources/youtube"), json(detail())],
    ]);
    globalThis.fetch = api.fetchMock;
    render(SourceTab, props());
    await screen.findByRole("link", { name: /@qdance/ });

    await fireEvent.click(within(rowOf("@qdance")).getByRole("button", { name: "Nu checken" }));

    await screen.findByText("Wacht op de worker");
    expect(api.calls.find((call) => call.url.endsWith("/check")).body).toEqual({ name: "@qdance" });
    expect(within(rowOf("@qdance")).getByRole("button", { name: "Nu checken" }).disabled).toBe(
      true,
    );
  });

  it("says why a check of a parked source is refused", async () => {
    api = mockApi([
      [
        (url, method) => method === "POST" && url.endsWith("/check"),
        json({ detail: { reason: "parked", cooldown_remaining: 600 } }, 409),
      ],
      [isGet("/api/sources/youtube"), json(detail())],
    ]);
    globalThis.fetch = api.fetchMock;
    const p = props();
    render(SourceTab, p);
    await screen.findByRole("link", { name: /@qdance/ });

    await fireEvent.click(within(rowOf("@qdance")).getByRole("button", { name: "Nu checken" }));

    await waitFor(() => expect(p.onError).toHaveBeenCalled());
    expect(p.onError.mock.calls[0][0]).toContain("10 min");
  });

  it("pauses an account and adds a form with one PATCH each", async () => {
    render(SourceTab, props());
    await screen.findByRole("link", { name: /@qdance/ });
    const row = rowOf("@qdance");

    await fireEvent.click(within(row).getByRole("button", { name: "@qdance pauzeren" }));
    await fireEvent.click(within(row).getByRole("button", { name: "Video" }));

    await waitFor(() =>
      expect(api.calls.filter((call) => call.method === "PATCH")).toHaveLength(2),
    );
    const patches = api.calls.filter((call) => call.method === "PATCH").map((call) => call.body);
    expect(patches).toEqual([
      { name: "@qdance", active: false },
      { name: "@qdance", modes: ["audio", "video"] },
    ]);
  });

  it("never lets the last form of a channel be switched off", async () => {
    render(SourceTab, props());
    await screen.findByRole("link", { name: /@qdance/ });
    const row = rowOf("@qdance");

    expect(within(row).getByRole("button", { name: "Audio" }).disabled).toBe(true);
  });

  it("saves a minimum duration typed in minutes as seconds", async () => {
    render(SourceTab, props());
    await screen.findByRole("link", { name: /@qdance/ });

    await fireEvent.click(screen.getByRole("button", { name: "Details van @qdance" }));
    const input = screen.getByLabelText("Minimale duur Audio (minuten)");
    expect(input.value).toBe("1");
    await fireEvent.input(input, { target: { value: "3" } });
    await fireEvent.click(screen.getByRole("button", { name: "Duur opslaan" }));

    await waitFor(() => expect(api.calls.some((call) => call.method === "PATCH")).toBe(true));
    expect(api.calls.find((call) => call.method === "PATCH").body).toEqual({
      name: "@qdance",
      min_duration: { audio: 180 },
    });
  });

  it("sends a channel without a link to the Links page with that channel", async () => {
    render(SourceTab, props());
    await screen.findByRole("link", { name: /@qdance/ });

    await fireEvent.click(within(rowOf("@qdance")).getByRole("button", { name: "koppelen" }));

    expect(get(activeManagementTab)).toBe("sources-links");
    expect(get(linkChannelRequest)).toMatchObject({ id: 7 });
    linkChannelRequest.set(null);
  });

  it("names the reason when the page cannot be loaded", async () => {
    globalThis.fetch = vi.fn(async () =>
      json({ detail: "Could not read the accounts: down" }, 503),
    );
    render(SourceTab, props());

    await screen.findByText("Could not read the accounts: down");
  });

  it("explains the environment fallback on an empty Telegram page", async () => {
    globalThis.fetch = mockApi([
      [isGet("/api/sources/telegram"), json(detail(TELEGRAM, []))],
    ]).fetchMock;
    render(SourceTab, props({ source: "telegram" }));

    await screen.findByText(/telegram_accounts/);
  });
});

describe("SourceTab timing", () => {
  const FIELDS = [
    {
      key: "sweep_interval",
      value: 900,
      default: 900,
      minimum: 60,
      maximum: 604800,
      unit: "seconds",
      description: "",
    },
  ];

  it("saves only the changed knob of this source", async () => {
    const api = mockApi([
      [
        (url, method) => method === "POST" && url.endsWith("/api/downloaders/settings"),
        json({ status: "success" }),
      ],
      [
        isGet("/api/downloaders/settings"),
        json({ sources: [{ source: "youtube", fields: FIELDS }] }),
      ],
      [isGet("/api/sources/youtube"), json(detail())],
    ]);
    globalThis.fetch = api.fetchMock;
    render(SourceTab, props());
    await screen.findByRole("link", { name: /@qdance/ });

    await fireEvent.click(screen.getByRole("button", { name: /Timing/ }));
    const input = await screen.findByLabelText("sweep interval");
    await fireEvent.input(input, { target: { value: "1800" } });
    await fireEvent.click(screen.getByRole("button", { name: "OPSLAAN" }));

    await waitFor(() => expect(api.calls.some((call) => call.method === "POST")).toBe(true));
    expect(api.calls.find((call) => call.method === "POST").body).toEqual({
      source: "youtube",
      updates: { sweep_interval: 1800 },
    });
  });

  it("names the reason on screen when the settings cannot be loaded", async () => {
    globalThis.fetch = mockApi([
      [isGet("/api/downloaders/settings"), json({ detail: "Connection refused" }, 503)],
      [isGet("/api/sources/youtube"), json(detail())],
    ]).fetchMock;
    render(SourceTab, props());
    await screen.findByRole("link", { name: /@qdance/ });

    await fireEvent.click(screen.getByRole("button", { name: /Timing/ }));

    await screen.findByText("Connection refused");
  });
});

describe("SourcesOverviewTab", () => {
  it("shows a card per source that opens its page", async () => {
    globalThis.fetch = vi.fn(async () =>
      json({
        sources: [
          { ...YOUTUBE, rate_state: RATE_OK, totals: TOTALS, error: null, open_proposals: 2 },
          {
            ...TELEGRAM,
            rate_state: null,
            totals: { ...TOTALS, paused: 0 },
            error: null,
            open_proposals: 0,
          },
        ],
      }),
    );
    render(SourcesOverviewTab, props());

    expect((await screen.findAllByTestId("source-card")).length).toBe(2);
    expect(screen.getByText("2 open koppelvoorstellen")).toBeTruthy();
    await fireEvent.click(screen.getByRole("button", { name: /Telegram/ }));
    expect(get(activeManagementTab)).toBe("sources-telegram");
  });
});

describe("SourceLinksTab", () => {
  it("takes the channel a source page asked for once", async () => {
    globalThis.fetch = vi.fn(async () => json([]));
    linkChannelRequest.set({ id: 7, name: "Q-dance" });

    render(SourceLinksTab, props());

    expect(get(linkChannelRequest)).toBeNull();
  });
});
