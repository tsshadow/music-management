import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { get } from "svelte/store";

import {
  anonymize,
  demoCover,
  fakeName,
  realName,
  realUrl,
  resetDemoNames,
  wrapFetch,
} from "../../src/lib/demoMode.js";
import { credentials, currentTrack, demoMode, restUrl } from "../../src/lib/store.js";
import { getArtistImageUrl } from "../../src/lib/utils.js";

beforeEach(() => {
  resetDemoNames();
  demoMode.set(false);
  credentials.set({ url: "https://music.example.com", username: "owner" });
  localStorage.clear();
});

afterEach(() => {
  demoMode.set(false);
});

describe("fakeName", () => {
  it("gives the same real name the same made-up name", () => {
    const first = fakeName("artist", "Real Artist");
    expect(fakeName("artist", "Real Artist")).toBe(first);
    resetDemoNames();
    expect(fakeName("artist", "Real Artist")).toBe(first);
  });

  it("makes up each artist of a list on its own and keeps the separators", () => {
    const list = fakeName("artist", "One Name, Other Name & Third Name");
    expect(list).toBe(
      `${fakeName("artist", "One Name")}, ${fakeName("artist", "Other Name")} & ${fakeName("artist", "Third Name")}`,
    );
  });

  it("keeps a version marker and makes up the remixer", () => {
    expect(fakeName("work", "Some Song (Extended Mix)")).toBe(
      `${fakeName("work", "Some Song")} (Extended Mix)`,
    );
    expect(fakeName("work", "Some Song (Real Remixer Remix)")).toBe(
      `${fakeName("work", "Some Song")} (${fakeName("artist", "Real Remixer")} Remix)`,
    );
  });

  it("calls the signed-in user demo", () => {
    expect(fakeName("user", "owner")).toBe("demo");
    expect(fakeName("user", "someone")).toMatch(/^listener\d{3}$/);
  });

  it("leaves index letters and non-strings alone", () => {
    expect(fakeName("artist", "A")).toBe("A");
    expect(fakeName("artist", 42)).toBe(42);
  });

  it("gives two real names that collide different made-up names", () => {
    const seen = new Map();
    for (let i = 0; i < 2000; i++) {
      const fake = fakeName("label", `Label ${i}`);
      expect(seen.has(fake) ? seen.get(fake) : `Label ${i}`).toBe(`Label ${i}`);
      seen.set(fake, `Label ${i}`);
    }
  });
});

describe("realName", () => {
  it("turns made-up names back into the real ones", () => {
    expect(realName(fakeName("label", "Real Label"))).toBe("Real Label");
    expect(realName(fakeName("artist", "One Name, Other Name"))).toBe("One Name, Other Name");
    expect(realName(fakeName("work", "Some Song (Real Remixer Remix)"))).toBe(
      "Some Song (Real Remixer Remix)",
    );
    expect(realName(fakeName("path", "Labels/Real Label/REAL001/01 Song.flac"))).toBe(
      "Labels/Real Label/REAL001/01 Song.flac",
    );
  });

  it("leaves a string it never made up alone", () => {
    expect(realName("what someone typed")).toBe("what someone typed");
  });
});

describe("anonymize", () => {
  it("makes up the names in a Subsonic song and keeps the genre and the ids", () => {
    const song = {
      id: "tr-1",
      title: "Real Title",
      album: "Real Album",
      artist: "Real Artist",
      albumId: "al-1",
      coverArt: "al-1",
      genre: "Hardstyle",
      genres: [{ name: "Hardstyle" }],
      artists: [{ id: "ar-1", name: "Real Artist" }],
      recordLabels: [{ name: "Real Label" }],
      year: 2019,
    };
    const out = anonymize({ "subsonic-response": { song: [song] } }, "/rest/getSongs");
    const [fake] = out["subsonic-response"].song;
    expect(fake.title).toBe(fakeName("work", "Real Title"));
    expect(fake.album).toBe(fakeName("work", "Real Album"));
    expect(fake.artist).toBe(fakeName("artist", "Real Artist"));
    expect(fake.artists[0]).toEqual({
      id: "ar-1",
      name: fakeName("artist", "Real Artist"),
    });
    expect(fake.recordLabels[0].name).toBe(fakeName("label", "Real Label"));
    expect(fake.genre).toBe("Hardstyle");
    expect(fake.genres[0].name).toBe("Hardstyle");
    expect(fake.id).toBe("tr-1");
    expect(fake.coverArt).toBe("al-1");
    expect(fake.year).toBe(2019);
  });

  it("gives an album the same made-up name as the album field of its songs", () => {
    const out = anonymize({
      album: {
        name: "Real Album",
        artist: "Real Artist",
        song: [{ album: "Real Album" }],
      },
    });
    expect(out.album.name).toBe(out.album.song[0].album);
  });

  it("reads a bare name field from the URL", () => {
    expect(anonymize([{ name: "Real Label" }], "/api/labels")[0].name).toBe(
      fakeName("label", "Real Label"),
    );
    expect(anonymize([{ name: "Hardcore" }], "/api/genres")[0].name).toBe("Hardcore");
  });
});

describe("realUrl", () => {
  it("puts real names back in the path and the query", () => {
    const label = fakeName("label", "Real Label");
    const artist = fakeName("artist", "Real Artist");
    const url = realUrl(
      `https://music.example.com/api/labels/${encodeURIComponent(label)}?artist=${encodeURIComponent(artist)}`,
    );
    expect(url).toBe("https://music.example.com/api/labels/Real%20Label?artist=Real+Artist");
  });

  it("returns a URL without made-up names unchanged", () => {
    expect(realUrl("/rest/search3?query=typed")).toBe("/rest/search3?query=typed");
  });
});

describe("wrapFetch", () => {
  const json = (body) =>
    new Response(JSON.stringify(body), {
      status: 200,
      headers: { "content-type": "application/json" },
    });

  it("leaves everything alone while demo mode is off", async () => {
    const scope = { fetch: vi.fn(async () => json({ artist: "Real Artist" })) };
    wrapFetch(scope);
    const body = await (await scope.fetch("/rest/getSong")).json();
    expect(body.artist).toBe("Real Artist");
  });

  it("rewrites answers and requests while demo mode is on", async () => {
    const original = vi.fn(async () => json({ artist: "Real Artist" }));
    const scope = { fetch: original };
    wrapFetch(scope);
    demoMode.set(true);
    const body = await (await scope.fetch("/rest/getSong")).json();
    expect(body.artist).toBe(fakeName("artist", "Real Artist"));

    await scope.fetch(`/api/artists/${encodeURIComponent(body.artist)}`, {
      method: "PATCH",
      body: JSON.stringify({ favorite: body.artist }),
    });
    const [url, init] = original.mock.calls.at(-1);
    expect(url).toBe("/api/artists/Real%20Artist");
    expect(JSON.parse(init.body)).toEqual({ favorite: "Real Artist" });
  });

  it("keeps the answer of a settings call real but still sends real names", async () => {
    const original = vi.fn(async () => json({ favoriteLabels: ["Real Label"] }));
    const scope = { fetch: original };
    wrapFetch(scope);
    demoMode.set(true);
    const fake = fakeName("label", "Real Label");
    const body = await (
      await scope.fetch("/api/users/1/settings/frontend", {
        method: "PATCH",
        body: JSON.stringify({ favoriteLabels: [fake] }),
      })
    ).json();
    expect(body.favoriteLabels).toEqual(["Real Label"]);
    expect(JSON.parse(original.mock.calls[0][1].body)).toEqual({
      favoriteLabels: ["Real Label"],
    });
  });

  it("leaves other hosts' answers and non-JSON answers alone", async () => {
    const scope = { fetch: vi.fn(async () => json({ artist: "Real Artist" })) };
    wrapFetch(scope);
    demoMode.set(true);
    expect((await (await scope.fetch("/images/x.json")).json()).artist).toBe("Real Artist");
  });
});

describe("covers and storage", () => {
  it("gives the same seed the same generated cover", () => {
    expect(demoCover("al-1")).toBe(demoCover("al-1"));
    expect(demoCover("al-1")).not.toBe(demoCover("al-2"));
    expect(demoCover("al-1")).toMatch(/^data:image\/svg\+xml,/);
  });

  it("serves generated covers and artist images only in demo mode", () => {
    expect(restUrl("/rest/getCoverArt?id=al-1&size=300")).toBe(
      "https://music.example.com/rest/getCoverArt?id=al-1&size=300",
    );
    demoMode.set(true);
    expect(restUrl("/rest/getCoverArt?id=al-1&size=300")).toBe(demoCover("al-1"));
    expect(restUrl("/rest/ping")).toBe("https://music.example.com/rest/ping");
    expect(getArtistImageUrl({ name: "Someone" }, "u=x")).toBe(demoCover("Someone"));
  });

  it("does not store the made-up current track", () => {
    currentTrack.set({ id: "tr-1", title: "Real Title" });
    demoMode.set(true);
    currentTrack.set({ id: "tr-1", title: fakeName("work", "Real Title") });
    expect(JSON.parse(localStorage.getItem("lms_current_track")).title).toBe("Real Title");
    expect(get(demoMode)).toBe(true);
  });
});
