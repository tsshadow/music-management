import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/svelte";
import SpotifyExportDialog from "../../src/lib/SpotifyExportDialog.svelte";
import SpotifyExportButton from "../../src/lib/SpotifyExportButton.svelte";
import SpotifyAccountSettings from "../../src/lib/settings/SpotifyAccountSettings.svelte";
import { resetSpotifyAccountCache } from "../../src/lib/spotifyExport.js";

const REPORT = {
  total: 4,
  matched: 1,
  review: 1,
  not_found: 1,
  skipped: 1,
  tracks: [
    {
      position: 1,
      track_uid: "a",
      artist: "D-Sturb",
      title: "Kut Uptempo",
      status: "matched",
      source: "label",
    },
    {
      position: 2,
      track_uid: "b",
      artist: "Rejecta",
      title: "Summoning Ritual",
      duration_secs: 225,
      status: "review",
      source: "label",
      spotify_track_id: "4uLU6hMCjMI75M1A2tKUQC",
      spotify_title: "Summoning Ritual",
      spotify_artists: "Rejecta",
      spotify_duration_ms: 226000,
      candidates: [
        { id: "4uLU6hMCjMI75M1A2tKUQC", title: "Summoning Ritual", artists: "Rejecta" },
        {
          id: "5uLU6hMCjMI75M1A2tKUQC",
          title: "Summoning Ritual (Radio Edit)",
          artists: "Rejecta",
        },
      ],
    },
    {
      position: 3,
      track_uid: "c",
      artist: "ijgenweis",
      title: "THE DEVIL",
      status: "not_found",
      source: "soundcloud",
    },
    {
      position: 4,
      track_uid: "d",
      artist: "Warface",
      title: "Live",
      status: "skipped",
      source: "youtube",
    },
  ],
};

/**
 * A fetch stub that routes on method and path. `routes` maps "METHOD /path" to a function
 * returning `[status, body]`.
 */
function routeFetch(routes) {
  return vi.fn(async (url, init = {}) => {
    const path = String(url)
      .replace(/^.*?\/api\/spotify/, "")
      .split("?")[0];
    const key = `${init.method || "GET"} ${path}`;
    const handler = routes[key];
    const [status, body] = handler ? handler(init) : [404, { detail: "not found" }];
    return {
      ok: status >= 200 && status < 300,
      status,
      json: async () => body,
    };
  });
}

const CONNECTED = () => [
  200,
  { configured: true, connected: true, display_name: "Listener", spotify_user_id: "u1" },
];

describe("SpotifyExportDialog", () => {
  beforeEach(() => {
    resetSpotifyAccountCache();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("offers Koppel Spotify when no account is connected", async () => {
    globalThis.fetch = routeFetch({
      "GET /account": () => [200, { configured: true, connected: false }],
      "POST /connect": () => [200, { authorize_url: "https://accounts.spotify.com/authorize" }],
    });
    render(SpotifyExportDialog, { source: "lms", ref: "7", name: "Hardcore", onclose: vi.fn() });
    const button = await screen.findByRole("button", { name: "Koppel Spotify" });
    const assign = vi.fn();
    const original = window.location;
    Object.defineProperty(window, "location", {
      configurable: true,
      value: { ...original, pathname: "/playlist/7", search: "", assign },
    });
    try {
      await fireEvent.click(button);
      await waitFor(() =>
        expect(assign).toHaveBeenCalledWith("https://accounts.spotify.com/authorize"),
      );
      const call = globalThis.fetch.mock.calls.find(([, init]) => init?.method === "POST");
      expect(JSON.parse(call[1].body)).toEqual({ return_to: "/playlist/7" });
    } finally {
      Object.defineProperty(window, "location", { configurable: true, value: original });
    }
  });

  it("searches, shows the summary and review rows, and writes the playlist", async () => {
    const decisions = [];
    let writeBody = null;
    globalThis.fetch = routeFetch({
      "GET /account": CONNECTED,
      "GET /exports/last": () => [
        200,
        {
          spotify_playlist_url: "https://open.spotify.com/playlist/p1",
          exported_at: "2026-11-12T10:00:00Z",
        },
      ],
      "GET /jobs/current": () => [404, {}],
      "POST /exports": () => [202, { job_id: "j1" }],
      "GET /jobs/j1": () => [200, { job_id: "j1", phase: "ready", report: REPORT }],
      "PUT /matches/b": (init) => {
        decisions.push(JSON.parse(init.body));
        return [200, { ...REPORT.tracks[1], status: "matched" }];
      },
      "POST /jobs/j1/write": (init) => {
        writeBody = JSON.parse(init.body);
        return [202, {}];
      },
    });

    render(SpotifyExportDialog, { source: "lms", ref: "7", name: "Hardcore", onclose: vi.fn() });
    expect(await screen.findByText("Gekoppeld als Listener")).toBeInTheDocument();
    expect(await screen.findByText(/Eerder geëxporteerd op/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Privé" })).toHaveAttribute("aria-pressed", "true");

    await fireEvent.click(screen.getByRole("button", { name: "Zoeken op Spotify" }));
    expect(await screen.findByTestId("spotify-export-summary")).toHaveTextContent(
      "1 van 4 gevonden, 1 om na te kijken, 2 niet gevonden",
    );
    expect(screen.getByText("Niet gezocht: set of liveset (1)")).toBeInTheDocument();
    expect(screen.getByText("Niet gevonden (1)")).toBeInTheDocument();
    expect(screen.getAllByTestId("spotify-review-row")).toHaveLength(1);
    expect(screen.getByText("Rejecta - Summoning Ritual (Radio Edit)")).toBeInTheDocument();

    await fireEvent.click(screen.getByRole("button", { name: "Klopt" }));
    await waitFor(() =>
      expect(screen.getByTestId("spotify-export-summary")).toHaveTextContent(
        "2 van 4 gevonden, 0 om na te kijken",
      ),
    );
    expect(decisions).toEqual([{ action: "accept" }]);

    await fireEvent.click(screen.getByRole("button", { name: "Openbaar" }));
    await fireEvent.click(screen.getByRole("button", { name: "Playlist maken op Spotify" }));
    await waitFor(() => expect(writeBody).toEqual({ name: "Hardcore", public: true }));
  });

  it("collects a song list before it starts the job", async () => {
    let exportBody = null;
    globalThis.fetch = routeFetch({
      "GET /account": CONNECTED,
      "GET /jobs/current": () => [404, {}],
      "POST /exports": (init) => {
        exportBody = JSON.parse(init.body);
        return [202, { job_id: "j2" }];
      },
      "GET /jobs/j2": () => [200, { job_id: "j2", phase: "matching", progress: 37, total: 120 }],
    });
    const collectTracks = vi.fn(async (onProgress) => {
      onProgress(400);
      return ["11", "12"];
    });
    render(SpotifyExportDialog, {
      source: "list",
      ref: '{"lineup":"Friction/2026/Bound by Noise"}',
      name: "Friction/2026/Bound by Noise",
      definition: { lineup: "Friction/2026/Bound by Noise" },
      collectTracks,
      onclose: vi.fn(),
    });
    await fireEvent.click(await screen.findByRole("button", { name: "Zoeken op Spotify" }));
    expect(await screen.findByText("Track 37 van 120")).toBeInTheDocument();
    expect(exportBody).toEqual({
      source: "list",
      definition: { lineup: "Friction/2026/Bound by Noise" },
      name: "Friction/2026/Bound by Noise",
      lms_track_ids: ["11", "12"],
    });
  });

  it("finds a running job again and says when Spotify asks to wait", async () => {
    globalThis.fetch = routeFetch({
      "GET /account": CONNECTED,
      "GET /jobs/current": () => [
        200,
        { job_id: "j3", phase: "waiting", progress: 5, total: 10, source: "lms", ref: "1" },
      ],
      "GET /jobs/j3": () => [200, { job_id: "j3", phase: "waiting", progress: 5, total: 10 }],
    });
    render(SpotifyExportDialog, { source: "dynamic", ref: "4", name: "Mix", onclose: vi.fn() });
    expect(await screen.findByText("Spotify vraagt om even te wachten")).toBeInTheDocument();
  });

  it("shows the link once the playlist is written", async () => {
    globalThis.fetch = routeFetch({
      "GET /account": CONNECTED,
      "GET /jobs/current": () => [
        200,
        {
          job_id: "j4",
          phase: "done",
          source: "lms",
          ref: "7",
          report: REPORT,
          spotify_playlist_url: "https://open.spotify.com/playlist/p2",
        },
      ],
    });
    render(SpotifyExportDialog, { source: "lms", ref: "7", name: "Hardcore", onclose: vi.fn() });
    const link = await screen.findByRole("link", { name: /Openen in Spotify/ });
    expect(link).toHaveAttribute("href", "https://open.spotify.com/playlist/p2");
    expect(screen.getByText("De Spotify-playlist heeft 1 tracks.")).toBeInTheDocument();
  });

  it("shows why a failed search stopped and offers a retry", async () => {
    globalThis.fetch = routeFetch({
      "GET /account": CONNECTED,
      "GET /jobs/current": () => [
        200,
        { job_id: "j5", phase: "failed", source: "lms", ref: "7", message: "" },
      ],
    });
    render(SpotifyExportDialog, { source: "lms", ref: "7", name: "Hardcore", onclose: vi.fn() });
    expect(await screen.findByRole("alert")).toHaveTextContent("Spotify is niet bereikbaar");
    expect(screen.getByRole("button", { name: "Opnieuw proberen" })).toBeInTheDocument();
  });
});

describe("SpotifyExportButton", () => {
  beforeEach(() => resetSpotifyAccountCache());

  it("is hidden while the server has no Spotify app", async () => {
    globalThis.fetch = routeFetch({ "GET /account": () => [503, {}] });
    render(SpotifyExportButton, { source: "lms", ref: "7", name: "Hardcore" });
    await waitFor(() => expect(globalThis.fetch).toHaveBeenCalled());
    await Promise.resolve();
    expect(screen.queryByTestId("spotify-export-button")).toBeNull();
  });

  it("opens the dialog", async () => {
    globalThis.fetch = routeFetch({
      "GET /account": () => [200, { configured: true, connected: false }],
    });
    render(SpotifyExportButton, { source: "lms", ref: "7", name: "Hardcore" });
    await fireEvent.click(await screen.findByTestId("spotify-export-button"));
    expect(await screen.findByTestId("spotify-export-dialog")).toBeInTheDocument();
  });
});

describe("SpotifyAccountSettings", () => {
  beforeEach(() => resetSpotifyAccountCache());

  it("disconnects a connected account", async () => {
    let connected = true;
    globalThis.fetch = routeFetch({
      "GET /account": () => [200, { configured: true, connected, display_name: "Listener" }],
      "DELETE /account": () => {
        connected = false;
        return [204, null];
      },
    });
    render(SpotifyAccountSettings);
    await fireEvent.click(await screen.findByRole("button", { name: "Spotify ontkoppelen" }));
    expect(
      await screen.findByText("Niet gekoppeld. Koppel via de Spotify-knop bij een playlist."),
    ).toBeInTheDocument();
  });
});
