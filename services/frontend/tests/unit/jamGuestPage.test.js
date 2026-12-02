import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/svelte";
import JamGuestPage from "../../src/lib/jam/JamGuestPage.svelte";
import { GUEST_SESSION_KEY, guestApi } from "../../src/lib/jam/jamGuest.js";
import { JamApiError } from "../../src/lib/jam/jamApi.js";

/** The public guest page at /jam (docs/designs/jam/functional.md, "Guest"). */

const SESSION = { jam_id: "j1", guest_id: "g1", secret: "s", nickname: "Sanne" };

/** A guest state of the contract. */
function state(overrides = {}) {
  return {
    jam_id: "j1",
    revision: 5,
    status: "active",
    guest_playback: false,
    host_online: true,
    host_device_name: "Pixel 8",
    playback: { status: "paused", position_ms: 30000, reported_at: new Date().toISOString() },
    now_playing: {
      occurrence: 1,
      track_uid: "u1",
      title: "Raise Your Fist",
      artist: "Angerfist",
      duration: 240,
      cover_url: "/api/jams/j1/guest/cover/1",
      added_by: null,
    },
    queue: [
      {
        occurrence: 2,
        track_uid: "u2",
        title: "Mine",
        artist: "A",
        duration: 200,
        added_by: "Sanne",
        mine: true,
        pending: false,
      },
      {
        occurrence: 3,
        track_uid: "u3",
        title: "Theirs",
        artist: "B",
        duration: 200,
        added_by: "Piet",
        mine: false,
        pending: true,
      },
    ],
    me: { guest_id: "g1", nickname: "Sanne", queued: 1, limit: 5 },
    ...overrides,
  };
}

describe("jam guest page", () => {
  beforeEach(() => {
    sessionStorage.clear();
    window.history.replaceState(null, "", "/jam");
    vi.spyOn(guestApi, "search").mockResolvedValue({ results: [], nextOffset: null });
    vi.spyOn(guestApi, "facets").mockResolvedValue({ genres: [], labels: [] });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    sessionStorage.clear();
  });

  it("joins with the token from the QR code and drops it from the address", async () => {
    window.history.replaceState(null, "", "/jam#t=tok123");
    const join = vi
      .spyOn(guestApi, "join")
      .mockResolvedValue({ jam_id: "j1", guest_id: "g1", secret: "s" });
    vi.spyOn(guestApi, "state").mockResolvedValue(state());
    render(JamGuestPage);

    expect(window.location.hash).toBe("");
    expect(screen.queryByTestId("jam-pin-input")).toBeNull();
    await fireEvent.input(screen.getByTestId("jam-nickname-input"), {
      target: { value: " Sanne " },
    });
    await fireEvent.click(screen.getByText("Meedoen"));

    expect(join).toHaveBeenCalledWith({ token: "tok123", nickname: "Sanne" });
    expect(await screen.findByText("Raise Your Fist")).toBeTruthy();
    expect(JSON.parse(sessionStorage.getItem(GUEST_SESSION_KEY)).secret).toBe("s");
  });

  it("joins with a PIN and shows why a code does not work", async () => {
    vi.spyOn(guestApi, "join").mockRejectedValue(new JamApiError(404, "not_found", null));
    render(JamGuestPage);

    const button = screen.getByText("Meedoen");
    await fireEvent.input(screen.getByTestId("jam-nickname-input"), { target: { value: "Sanne" } });
    await fireEvent.input(screen.getByTestId("jam-pin-input"), { target: { value: "482 91" } });
    expect(button.disabled).toBe(true);
    await fireEvent.input(screen.getByTestId("jam-pin-input"), { target: { value: "482 913" } });
    expect(button.disabled).toBe(false);
    await fireEvent.click(button);

    expect(await screen.findByText(/Deze code werkt niet/)).toBeTruthy();
  });

  it("shows the queue, who added what, and a remove button for own songs only", async () => {
    sessionStorage.setItem(GUEST_SESSION_KEY, JSON.stringify(SESSION));
    vi.spyOn(guestApi, "state").mockResolvedValue(state());
    const command = vi.spyOn(guestApi, "command").mockResolvedValue({ seq: 1 });
    render(JamGuestPage);

    expect(await screen.findByText("Mine")).toBeTruthy();
    expect(screen.getByText(/toegevoegd door Piet/)).toBeTruthy();
    expect(screen.getByText(/wordt toegevoegd/)).toBeTruthy();
    const removes = screen.getAllByText("Verwijderen");
    expect(removes).toHaveLength(1);
    await fireEvent.click(removes[0]);
    expect(command).toHaveBeenCalledWith(SESSION, { kind: "remove", target_occurrence: 2 });
    // No playback control unless the owner allows it.
    expect(screen.queryByTestId("jam-guest-transport")).toBeNull();
  });

  it("controls playback when the owner allows it, naming the song for next", async () => {
    sessionStorage.setItem(GUEST_SESSION_KEY, JSON.stringify(SESSION));
    vi.spyOn(guestApi, "state").mockResolvedValue(state({ guest_playback: true }));
    const command = vi.spyOn(guestApi, "command").mockResolvedValue({ seq: 1 });
    render(JamGuestPage);

    await screen.findByTestId("jam-guest-transport");
    await fireEvent.click(screen.getByText("Volgende"));
    expect(command).toHaveBeenCalledWith(SESSION, { kind: "next", target_occurrence: 1 });
    await fireEvent.click(screen.getByText("Afspelen"));
    expect(command).toHaveBeenLastCalledWith(SESSION, { kind: "play" });
  });

  it("lists the newest songs before the guest types", async () => {
    sessionStorage.setItem(GUEST_SESSION_KEY, JSON.stringify(SESSION));
    vi.spyOn(guestApi, "state").mockResolvedValue(state());
    const search = vi.spyOn(guestApi, "search").mockResolvedValue({
      results: [{ track_uid: "u8", title: "Newest", artist: "N", duration: 185, cover_url: null }],
      nextOffset: null,
    });
    render(JamGuestPage);

    expect(await screen.findByText("Newest")).toBeTruthy();
    expect(screen.getByText("Nieuw in de bibliotheek")).toBeTruthy();
    expect(screen.getByText(/3:05/)).toBeTruthy();
    expect(search).toHaveBeenCalledWith(SESSION, "", { genreId: null, labelId: null, offset: 0 });
  });

  it("searches after typing stops and adds a song", async () => {
    sessionStorage.setItem(GUEST_SESSION_KEY, JSON.stringify(SESSION));
    vi.spyOn(guestApi, "state").mockResolvedValue(state());
    const search = vi
      .spyOn(guestApi, "search")
      .mockResolvedValue({
        results: [{ track_uid: "u9", title: "Found", artist: "C" }],
        nextOffset: null,
      });
    const command = vi.spyOn(guestApi, "command").mockResolvedValue({ seq: 2 });
    render(JamGuestPage);
    await waitFor(() => expect(search).toHaveBeenCalledTimes(1));

    vi.useFakeTimers();
    const input = screen.getByTestId("jam-search-input");
    await fireEvent.input(input, { target: { value: "f" } });
    await fireEvent.input(input, { target: { value: "fo" } });
    await fireEvent.input(input, { target: { value: "fou" } });
    await vi.advanceTimersByTimeAsync(400);
    vi.useRealTimers();

    expect(search).toHaveBeenCalledTimes(2);
    expect(search).toHaveBeenLastCalledWith(SESSION, "fou", {
      genreId: null,
      labelId: null,
      offset: 0,
    });
    await fireEvent.click(await screen.findByText("Toevoegen"));
    expect(command).toHaveBeenCalledWith(SESSION, { kind: "add", track_uid: "u9" });
    await waitFor(() => expect(screen.getByText("In de wachtrij")).toBeTruthy());
  });

  it("narrows the list with a genre from the sheet and clears it again", async () => {
    sessionStorage.setItem(GUEST_SESSION_KEY, JSON.stringify(SESSION));
    vi.spyOn(guestApi, "state").mockResolvedValue(state());
    vi.spyOn(guestApi, "facets").mockResolvedValue({
      genres: [
        { id: 4, name: "Hardstyle", count: 12 },
        { id: 5, name: "Techno", count: 3 },
      ],
      labels: [],
    });
    const search = vi
      .spyOn(guestApi, "search")
      .mockResolvedValue({
        results: [{ track_uid: "u9", title: "Found", artist: "C" }],
        nextOffset: null,
      });
    render(JamGuestPage);

    await fireEvent.click(await screen.findByTestId("jam-chip-genre"));
    await fireEvent.input(screen.getByTestId("jam-sheet-filter"), { target: { value: "hard" } });
    expect(screen.queryByText("Techno")).toBeNull();
    await fireEvent.click(screen.getByText("Hardstyle"));
    await waitFor(() =>
      expect(search).toHaveBeenLastCalledWith(SESSION, "", {
        genreId: 4,
        labelId: null,
        offset: 0,
      }),
    );

    await fireEvent.click(screen.getByTestId("jam-clear-genre"));
    await waitFor(() =>
      expect(search).toHaveBeenLastCalledWith(SESSION, "", {
        genreId: null,
        labelId: null,
        offset: 0,
      }),
    );
  });

  it("loads the next page below the first", async () => {
    sessionStorage.setItem(GUEST_SESSION_KEY, JSON.stringify(SESSION));
    vi.spyOn(guestApi, "state").mockResolvedValue(state());
    vi.spyOn(guestApi, "search")
      .mockResolvedValueOnce({
        results: [{ track_uid: "a", title: "First", artist: "" }],
        nextOffset: 25,
      })
      .mockResolvedValueOnce({
        results: [{ track_uid: "b", title: "Second", artist: "" }],
        nextOffset: null,
      });
    render(JamGuestPage);

    await fireEvent.click(await screen.findByTestId("jam-load-more"));
    expect(await screen.findByText("Second")).toBeTruthy();
    expect(screen.getByText("First")).toBeTruthy();
    expect(screen.queryByTestId("jam-load-more")).toBeNull();
  });

  it("offers to clear the filters when nothing matches", async () => {
    sessionStorage.setItem(GUEST_SESSION_KEY, JSON.stringify(SESSION));
    vi.spyOn(guestApi, "state").mockResolvedValue(state());
    vi.spyOn(guestApi, "facets").mockResolvedValue({
      genres: [],
      labels: [{ id: 9, name: "Scantraxx", count: 5 }],
    });
    render(JamGuestPage);

    await fireEvent.click(await screen.findByTestId("jam-chip-label"));
    await fireEvent.click(screen.getByText("Scantraxx"));
    expect(await screen.findByText("Filters weghalen")).toBeTruthy();
  });

  it("says when the host device is away", async () => {
    sessionStorage.setItem(GUEST_SESSION_KEY, JSON.stringify(SESSION));
    vi.spyOn(guestApi, "state").mockResolvedValue(state({ host_online: false }));
    render(JamGuestPage);

    expect(await screen.findByTestId("jam-guest-waiting")).toBeTruthy();
  });

  it("says when the jam ended, and forgets the session", async () => {
    sessionStorage.setItem(GUEST_SESSION_KEY, JSON.stringify(SESSION));
    vi.spyOn(guestApi, "state").mockRejectedValue(new JamApiError(410, "ended", null));
    render(JamGuestPage);

    expect(await screen.findByTestId("jam-guest-ended")).toBeTruthy();
    expect(sessionStorage.getItem(GUEST_SESSION_KEY)).toBeNull();
  });

  it("says when the owner removed the guest", async () => {
    sessionStorage.setItem(GUEST_SESSION_KEY, JSON.stringify(SESSION));
    vi.spyOn(guestApi, "state").mockRejectedValue(new JamApiError(401, null, null));
    render(JamGuestPage);

    expect(await screen.findByTestId("jam-guest-removed")).toBeTruthy();
  });

  it("leaves the jam", async () => {
    sessionStorage.setItem(GUEST_SESSION_KEY, JSON.stringify(SESSION));
    vi.spyOn(guestApi, "state").mockResolvedValue(state());
    const leave = vi.spyOn(guestApi, "leave").mockResolvedValue(undefined);
    render(JamGuestPage);

    await fireEvent.click(await screen.findByText("Jam verlaten"));
    expect(leave).toHaveBeenCalledWith(SESSION);
    expect(screen.getByText("Je hebt de jam verlaten.")).toBeTruthy();
  });
});
