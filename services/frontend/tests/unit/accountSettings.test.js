import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/svelte";
import AccountSettings from "../../src/lib/settings/AccountSettings.svelte";
import { credentials, mumaUser } from "../../src/lib/store.js";

/**
 * A fetch that answers per endpoint: the LMS user, the account's earlier imports and the
 * password change. `updateUser` answers `status`; every call is kept on the mock.
 */
function server({ status = "ok", imports = [], user = {} } = {}) {
  return vi.fn(async (url, init) => {
    const href = String(url);
    if (href.includes("/rest/getUser")) {
      return {
        ok: true,
        json: async () => ({
          "subsonic-response": { status: "ok", user: { username: "demo-user", ...user } },
        }),
      };
    }
    if (href.includes("/api/scrobble/import/latest")) {
      return { ok: true, status: 200, json: async () => imports };
    }
    if (href.includes("/api/scrobble/import/listenbrainz")) {
      const body = JSON.parse(init.body);
      return { ok: true, json: async () => ({ lb_username: body.lb_username || body.username }) };
    }
    return { ok: true, json: async () => ({ "subsonic-response": { status } }) };
  });
}

/** The `updateUser` URLs the component sent. */
function updates() {
  return globalThis.fetch.mock.calls
    .map(([url]) => String(url))
    .filter((url) => url.includes("/rest/updateUser"));
}

async function submitPassword(newPassword, confirmation = newPassword) {
  await fireEvent.input(screen.getByLabelText("Nieuw Wachtwoord"), {
    target: { value: newPassword },
  });
  await fireEvent.input(screen.getByLabelText("Bevestig Wachtwoord"), {
    target: { value: confirmation },
  });
  await fireEvent.click(screen.getByText("Wachtwoord Bijwerken"));
}

describe("Account settings", () => {
  beforeEach(() => {
    credentials.set({ url: "", username: "demo-user", password: "pw" });
    mumaUser.set({ username: "demo-user" });
    globalThis.fetch = server();
  });

  afterEach(() => {
    mumaUser.set(null);
    vi.restoreAllMocks();
  });

  it("refuses two passwords that do not match", async () => {
    render(AccountSettings);

    await submitPassword("hardcore", "uptempo");

    expect(screen.getByText("Wachtwoorden komen niet overeen")).toBeTruthy();
    expect(updates()).toEqual([]);
  });

  it("refuses a password that is too short", async () => {
    render(AccountSettings);

    await submitPassword("abc");

    expect(screen.getByText("Wachtwoord moet minimaal 4 tekens bevatten")).toBeTruthy();
    expect(updates()).toEqual([]);
  });

  it("sends the new password for the logged-in user and clears the fields", async () => {
    render(AccountSettings);

    await submitPassword("hardcore");

    await waitFor(() => expect(screen.getByText("Wachtwoord succesvol gewijzigd!")).toBeTruthy());
    const [url] = updates();
    expect(url).toContain("/rest/updateUser?");
    expect(url).toContain("username=demo-user");
    expect(url).toContain("password=hardcore");
    expect(screen.getByLabelText("Nieuw Wachtwoord").value).toBe("");
    expect(screen.getByLabelText("Bevestig Wachtwoord").value).toBe("");
  });

  it("reports a server that refused the change", async () => {
    globalThis.fetch = server({ status: "failed" });
    render(AccountSettings);

    await submitPassword("hardcore");

    await waitFor(() => expect(screen.getByText("Fout bij wijzigen wachtwoord")).toBeTruthy());
    expect(screen.getByLabelText("Nieuw Wachtwoord").value).toBe("hardcore");
  });

  it("reports a change that never reached the server", async () => {
    render(AccountSettings);
    globalThis.fetch = vi.fn(async () => {
      throw new Error("network down");
    });

    await submitPassword("hardcore");

    await waitFor(() => expect(screen.getByText("Netwerkfout bij opslaan")).toBeTruthy());
  });

  it("cannot submit an empty password", () => {
    render(AccountSettings);

    expect(screen.getByText("Wachtwoord Bijwerken").disabled).toBe(true);
  });

  it("saves only the account's own fields, so the Weergave tab's settings stay as they are", async () => {
    render(AccountSettings);
    const save = screen.getByRole("button", { name: "Wijzigingen opslaan" });
    await waitFor(() => expect(save.disabled).toBe(false));

    await fireEvent.click(save);

    await waitFor(() => expect(updates()).toHaveLength(1));
    const [url] = updates();
    expect(url).toContain("feedbackBackend=0");
    expect(url).toContain("subsonicArtistListMode=0");
    expect(url).not.toContain("uiArtistReleaseSortMethod");
    expect(url).not.toContain("password=");
  });

  it("imports the account's own ListenBrainz history under its own name", async () => {
    render(AccountSettings);
    const form = screen.getByTestId("listenbrainz-import");

    await fireEvent.input(screen.getByLabelText("ListenBrainz-gebruikersnaam"), {
      target: { value: "lb-demo" },
    });
    await fireEvent.click(screen.getByRole("button", { name: "Importeren" }));

    await waitFor(() => expect(form.textContent).toContain("Import gestart voor lb-demo."));
    const post = globalThis.fetch.mock.calls.find(([url]) =>
      String(url).includes("/api/scrobble/import/listenbrainz"),
    );
    expect(JSON.parse(post[1].body)).toEqual({ username: "demo-user", lb_username: "lb-demo" });
  });

  it("lists only this account's imports, also for an admin who gets everyone's", async () => {
    globalThis.fetch = server({
      imports: [
        {
          id: 1,
          username: "Demo-User",
          lb_username: "lb-demo",
          status: "truncated",
          processed: 3,
          total_found: 9,
          started_at: "2026-11-01T10:00:00",
        },
        {
          id: 2,
          username: "someone-else",
          lb_username: "lb-other",
          status: "completed",
          processed: 5,
          total_found: 5,
          started_at: "2026-11-02T10:00:00",
        },
      ],
    });

    render(AccountSettings);
    const form = screen.getByTestId("listenbrainz-import");

    await waitFor(() => expect(form.textContent).toContain("lb-demo"));
    expect(form.textContent).toContain("Deels: start opnieuw voor de rest");
    expect(form.textContent).not.toContain("lb-other");
  });
});
