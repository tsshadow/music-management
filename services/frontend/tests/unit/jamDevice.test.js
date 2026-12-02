import { describe, it, expect } from "vitest";
import { DEVICE_ID_KEY, browserName, jamDeviceId } from "../../src/lib/jam/jamDevice.js";

/** Who this browser is to the jam API. */

describe("jam device", () => {
  it("makes a device id once and keeps it", () => {
    localStorage.removeItem(DEVICE_ID_KEY);
    const first = jamDeviceId();
    expect(first).toMatch(/^web-[0-9a-f]{32}$/);
    expect(jamDeviceId()).toBe(first);
    expect(localStorage.getItem(DEVICE_ID_KEY)).toBe(first);
  });

  it("keeps one id for the page when storage throws", () => {
    const broken = {
      getItem: () => {
        throw new Error("denied");
      },
    };
    const id = jamDeviceId(broken);
    expect(id).toMatch(/^web-/);
    expect(jamDeviceId(broken)).toBe(id);
  });

  it("names the browser and the system", () => {
    expect(
      browserName("Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0"),
    ).toBe("Firefox (Linux)");
    expect(
      browserName(
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36 Edg/131.0",
      ),
    ).toBe("Edge (Windows)");
    expect(
      browserName(
        "Mozilla/5.0 (Linux; Android 15) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36",
      ),
    ).toBe("Chrome (Android)");
    expect(
      browserName(
        "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 Version/18.1 Mobile/15E148 Safari/604.1",
      ),
    ).toBe("Safari (iOS)");
    expect(
      browserName(
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7) AppleWebKit/537.36 Chrome/131.0 Safari/537.36 OPR/115.0",
      ),
    ).toBe("Opera (macOS)");
    expect(
      browserName(
        "Mozilla/5.0 (X11; CrOS x86_64 16002.44.0) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
      ),
    ).toBe("Chrome (ChromeOS)");
    expect(browserName("curl/8")).toBe("Browser");
  });
});
