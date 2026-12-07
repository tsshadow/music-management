/**
 * The names a filter picker offers, read from LMS: the whole genre, label, year and festival
 * lists, and artists by search. Shared by the preset builder and the daily-mix editor, so both
 * offer the same names.
 */
import { listOf, subsonicJson } from "./subsonic.js";

/** The name of one row of a cluster list. */
function nameOf(row) {
  return row?.value ?? row?.name ?? "";
}

/**
 * One cluster list, sorted. A server that refuses it (subsonicJson throws on a failed answer)
 * gives an empty list, so one refused list leaves only its own picker empty.
 *
 * @param {string} method
 * @param {string} path
 * @param {Object} [params]
 * @param {boolean} [newestFirst] - Sort descending, for years.
 * @returns {Promise<string[]>}
 */
async function namesOf(method, path, params, newestFirst = false) {
  try {
    const rows = listOf(await subsonicJson(method, params), path);
    const names = rows.map(nameOf).filter(Boolean);
    return names.sort((a, b) => (newestFirst ? b.localeCompare(a) : a.localeCompare(b)));
  } catch (error) {
    console.warn("Could not load a cluster list", method, error);
    return [];
  }
}

/**
 * The genre, label, year and festival names of the library.
 *
 * @returns {Promise<{genres: string[], labels: string[], years: string[], festivals: string[]}>}
 */
export async function loadClusterOptions() {
  const [genres, labels, years, festivals] = await Promise.all([
    namesOf("getGenres", "genres.genre"),
    namesOf("getRecordLabels", "recordLabels.recordLabel"),
    namesOf("getYears", "years.year", undefined, true),
    namesOf("getTags", "tags.tag", { name: "FESTIVAL" }),
  ]);
  return { genres, labels, years, festivals };
}

/**
 * Up to 12 artist names that match `query`; artists are too many for one list.
 *
 * @param {string} query
 * @returns {Promise<string[]>}
 */
export async function searchArtistNames(query) {
  const body = await subsonicJson("getArtistList", { type: "alphabetical", size: 12, query });
  return listOf(body, "artistList.artist")
    .map((row) => row?.name ?? "")
    .filter(Boolean);
}
