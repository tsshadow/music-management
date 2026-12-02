import { describe, it, expect } from "vitest";
import {
  MAX_VERSION,
  encodeQr,
  penaltyScore,
  qrPath,
  versionFor,
} from "../../src/lib/jam/qrcode.js";

/**
 * The QR encoder of the jam sheet. A scanner decoded every version and mask it makes when it was
 * written; these tests pin the structure that decoding depends on.
 */

describe("QR encoder", () => {
  it("picks the smallest version for the length, level M, byte mode", () => {
    expect(versionFor(1)).toBe(1);
    expect(versionFor(14)).toBe(1);
    expect(versionFor(15)).toBe(2);
    expect(versionFor(60)).toBe(4);
    expect(versionFor(213)).toBe(10);
    expect(versionFor(214)).toBe(null);
  });

  it("makes a symbol of 17 + 4 x version modules", () => {
    const url = "https://music.example.org/jam#t=Zq3v9XbE2mH7kP0sLw4yRt8uNc1aDf6g";
    const symbol = encodeQr(url);
    expect(symbol.version).toBe(versionFor(new TextEncoder().encode(url).length));
    expect(symbol.size).toBe(17 + 4 * symbol.version);
    expect(symbol.modules).toHaveLength(symbol.size);
    expect(symbol.modules.every((row) => row.length === symbol.size)).toBe(true);
  });

  it("draws the three finder patterns", () => {
    const { modules, size } = encodeQr("hello");
    for (const [x, y] of [
      [0, 0],
      [size - 7, 0],
      [0, size - 7],
    ]) {
      expect(modules[y][x]).toBe(true);
      expect(modules[y + 1][x + 1]).toBe(false);
      expect(modules[y + 3][x + 3]).toBe(true);
    }
  });

  it("chooses the mask with the lowest penalty unless one is asked for", () => {
    const chosen = encodeQr("https://example.org/jam");
    const scores = Array.from({ length: 8 }, (_, mask) =>
      penaltyScore(encodeQr("https://example.org/jam", { mask }).modules),
    );
    expect(penaltyScore(chosen.modules)).toBe(Math.min(...scores));
    expect(encodeQr("x", { mask: 5 }).mask).toBe(5);
  });

  it("refuses a text past the largest version", () => {
    expect(MAX_VERSION).toBe(10);
    expect(() => encodeQr("x".repeat(300))).toThrow(RangeError);
  });

  it("draws one square per dark module, inside the quiet zone", () => {
    const { modules } = encodeQr("a");
    const dark = modules.flat().filter(Boolean).length;
    const path = qrPath(modules);
    expect(path.match(/M/g)).toHaveLength(dark);
    expect(path.startsWith("M4 4h1v1h-1z")).toBe(true);
    expect(qrPath(modules, 0).startsWith("M0 0")).toBe(true);
  });
});
