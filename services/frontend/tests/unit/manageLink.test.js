import { describe, it, expect, afterEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/svelte";
import { get } from "svelte/store";
import ManageLink from "../../src/lib/ManageLink.svelte";
import { activeManagementTab, activeView, mumaUser, userPermissions } from "../../src/lib/store.js";

describe("ManageLink", () => {
  afterEach(() => {
    mumaUser.set(null);
    userPermissions.set([]);
    activeView.set("home");
  });

  it("stays away from a listener without the permission", () => {
    mumaUser.set({ username: "listener" });
    userPermissions.set([]);

    render(ManageLink, { permission: "radio.manage", tab: "radio" });

    expect(screen.queryByTestId("manage-link")).toBeNull();
  });

  it("opens the Beheer tab it names for a curator with the permission", async () => {
    mumaUser.set({ username: "curator" });
    userPermissions.set(["radio.manage"]);
    activeView.set("radio");

    render(ManageLink, { permission: "radio.manage", tab: "radio" });
    await fireEvent.click(screen.getByTestId("manage-link"));

    expect(screen.getByTestId("manage-link").textContent).toContain("Beheren");
    expect(get(activeManagementTab)).toBe("radio");
    expect(get(activeView)).toBe("management");
  });

  it("appears when the permissions arrive after the first render", async () => {
    mumaUser.set({ username: "curator" });
    userPermissions.set([]);
    render(ManageLink, {
      permission: "config.manage",
      tab: "config",
      labelKey: "mixEditor.serverDefaults",
    });
    expect(screen.queryByTestId("manage-link")).toBeNull();

    userPermissions.set(["config.manage"]);

    expect(await screen.findByTestId("manage-link")).toBeTruthy();
  });
});
