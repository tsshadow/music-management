import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/svelte";
import { get } from "svelte/store";
import SidebarHeader from "../../src/lib/SidebarHeader.svelte";
import { activeView } from "../../src/lib/store.js";

describe("SidebarHeader", () => {
  beforeEach(() => {
    activeView.set("home");
  });

  // The logo is the way out of Beheer and Instellingen, so there is no separate back button.
  it.each(["management", "settings", "home"])("offers no back button on %s", (view) => {
    activeView.set(view);

    render(SidebarHeader);

    expect(screen.queryByText("Terug")).toBeNull();
  });

  it.each(["management", "settings", "artists"])(
    "goes home from %s through the navigation handler",
    async (view) => {
      activeView.set(view);
      const onnavigate = vi.fn();
      render(SidebarHeader, { props: { onnavigate } });

      await fireEvent.click(screen.getByRole("button", { name: "Home" }));

      expect(onnavigate).toHaveBeenCalledWith("home");
    },
  );

  it("sets the home view itself when no navigation handler is given", async () => {
    activeView.set("management");
    render(SidebarHeader);

    await fireEvent.click(screen.getByRole("button", { name: "Home" }));

    expect(get(activeView)).toBe("home");
  });
});
