/**
 * Generated cover art for demo mode (docs/designs/demo-mode/): a gradient with a few soft circles,
 * the same picture for the same seed. Kept apart from `demoMode.js` because `store.js` needs it and
 * `demoMode.js` needs `store.js`.
 */

/** FNV-1a: a small, stable string hash. */
export function hash(text) {
  let h = 0x811c9dc5;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return h >>> 0;
}

const PALETTE = [
  ["#ff5e62", "#ffc371"],
  ["#43cea2", "#185a9d"],
  ["#8e2de2", "#4a00e0"],
  ["#fc4a1a", "#f7b733"],
  ["#00b4db", "#0083b0"],
  ["#ee0979", "#ff6a00"],
  ["#11998e", "#38ef7d"],
  ["#6a3093", "#a044ff"],
  ["#ff512f", "#dd2476"],
  ["#1f4037", "#99f2c8"],
  ["#000428", "#004e92"],
  ["#f3904f", "#3b4371"],
];

/**
 * A generated cover for `seed`: a gradient with a few soft circles, as a data URL.
 *
 * @param {string|number} seed
 * @returns {string}
 */
export function demoCover(seed) {
  const h = hash(String(seed));
  const [a, b] = PALETTE[h % PALETTE.length];
  const circles = [0, 1, 2]
    .map((i) => {
      const v = Math.imul(h ^ (i + 1), 0x9e3779b1) >>> 0;
      const fill = i % 2 ? "#000" : "#fff";
      return `<circle cx="${v % 100}" cy="${(v >>> 8) % 100}" r="${18 + ((v >>> 16) % 30)}" fill="${fill}" fill-opacity="0.18"/>`;
    })
    .join("");
  const svg =
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" preserveAspectRatio="xMidYMid slice">` +
    `<defs><linearGradient id="g" x1="0" y1="0" x2="0.3" y2="1"><stop offset="0" stop-color="${a}"/>` +
    `<stop offset="1" stop-color="${b}"/></linearGradient></defs><rect width="100" height="100" fill="url(#g)"/>` +
    `${circles}</svg>`;
  return `data:image/svg+xml,${encodeURIComponent(svg)}`;
}
