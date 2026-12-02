/**
 * A small QR code encoder for the jam invite (docs/designs/jam/technical.md, "Web player").
 *
 * The jam sheet draws the QR code in the browser: the invite token must never reach an outside
 * service. The encoder supports what an invite address needs and nothing more: byte mode, error
 * correction level M, versions 1 to 10 (up to 213 bytes). It follows ISO/IEC 18004 and the
 * structure of Project Nayuki's reference encoder.
 */

/** Error correction codewords per block, level M, by version (index 0 is unused). */
const ECC_CODEWORDS_PER_BLOCK = [-1, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26];
/** Error correction blocks, level M, by version (index 0 is unused). */
const NUM_ERROR_CORRECTION_BLOCKS = [-1, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5];
/** The two format bits of level M. */
const ECL_M_FORMAT_BITS = 0;
/** The highest version this encoder makes. */
export const MAX_VERSION = 10;

/**
 * Bit `index` of `value`.
 *
 * @param {number} value
 * @param {number} index
 * @returns {boolean}
 */
function bit(value, index) {
  return ((value >>> index) & 1) !== 0;
}

/**
 * The number of modules that hold data and error correction bits in a symbol of a version.
 *
 * @param {number} version
 * @returns {number}
 */
function rawDataModules(version) {
  let result = (16 * version + 128) * version + 64;
  if (version >= 2) {
    const numAlign = Math.floor(version / 7) + 2;
    result -= (25 * numAlign - 10) * numAlign - 55;
    if (version >= 7) result -= 36;
  }
  return result;
}

/**
 * The number of data codewords a version holds at level M.
 *
 * @param {number} version
 * @returns {number}
 */
function dataCodewords(version) {
  return (
    Math.floor(rawDataModules(version) / 8) -
    ECC_CODEWORDS_PER_BLOCK[version] * NUM_ERROR_CORRECTION_BLOCKS[version]
  );
}

/**
 * The product of two elements of GF(2^8) over the QR polynomial 0x11D.
 *
 * @param {number} x
 * @param {number} y
 * @returns {number}
 */
function gfMultiply(x, y) {
  let z = 0;
  for (let i = 7; i >= 0; i--) {
    z = (z << 1) ^ ((z >>> 7) * 0x11d);
    z ^= ((y >>> i) & 1) * x;
  }
  return z;
}

/**
 * The Reed-Solomon generator polynomial of a degree, highest coefficient left out.
 *
 * @param {number} degree
 * @returns {number[]}
 */
function reedSolomonDivisor(degree) {
  const result = Array.from({ length: degree }, () => 0);
  result[degree - 1] = 1;
  let root = 1;
  for (let i = 0; i < degree; i++) {
    for (let j = 0; j < result.length; j++) {
      result[j] = gfMultiply(result[j], root);
      if (j + 1 < result.length) result[j] ^= result[j + 1];
    }
    root = gfMultiply(root, 0x02);
  }
  return result;
}

/**
 * The error correction codewords of one block.
 *
 * @param {number[]} data
 * @param {number[]} divisor
 * @returns {number[]}
 */
function reedSolomonRemainder(data, divisor) {
  const result = divisor.map(() => 0);
  for (const value of data) {
    const factor = value ^ result.shift();
    result.push(0);
    divisor.forEach((coefficient, i) => {
      result[i] ^= gfMultiply(coefficient, factor);
    });
  }
  return result;
}

/**
 * The positions of the alignment patterns on each axis.
 *
 * @param {number} version
 * @param {number} size
 * @returns {number[]}
 */
function alignmentPositions(version, size) {
  if (version === 1) return [];
  const numAlign = Math.floor(version / 7) + 2;
  const step = Math.ceil((version * 4 + 4) / (numAlign * 2 - 2)) * 2;
  const result = [6];
  for (let pos = size - 7; result.length < numAlign; pos -= step) result.splice(1, 0, pos);
  return result;
}

/**
 * The data codewords for a byte string: mode, length, data, terminator and padding.
 *
 * @param {Uint8Array} bytes
 * @param {number} version
 * @returns {number[]}
 */
function encodeData(bytes, version) {
  const bits = [];
  const push = (value, length) => {
    for (let i = length - 1; i >= 0; i--) bits.push((value >>> i) & 1);
  };
  push(0b0100, 4);
  push(bytes.length, version <= 9 ? 8 : 16);
  for (const value of bytes) push(value, 8);
  const capacity = dataCodewords(version) * 8;
  push(0, Math.min(4, capacity - bits.length));
  push(0, (8 - (bits.length % 8)) % 8);
  const codewords = [];
  for (let i = 0; i < bits.length; i += 8) {
    codewords.push(bits.slice(i, i + 8).reduce((acc, b) => (acc << 1) | b, 0));
  }
  for (let pad = 0xec; codewords.length < capacity / 8; pad ^= 0xec ^ 0x11) codewords.push(pad);
  return codewords;
}

/**
 * Splits the data into blocks, adds the error correction and interleaves the result.
 *
 * @param {number[]} data
 * @param {number} version
 * @returns {number[]}
 */
function addEccAndInterleave(data, version) {
  const numBlocks = NUM_ERROR_CORRECTION_BLOCKS[version];
  const blockEccLen = ECC_CODEWORDS_PER_BLOCK[version];
  const rawCodewords = Math.floor(rawDataModules(version) / 8);
  const numShortBlocks = numBlocks - (rawCodewords % numBlocks);
  const shortBlockLen = Math.floor(rawCodewords / numBlocks);
  const divisor = reedSolomonDivisor(blockEccLen);
  const blocks = [];
  for (let i = 0, k = 0; i < numBlocks; i++) {
    const dat = data.slice(k, k + shortBlockLen - blockEccLen + (i < numShortBlocks ? 0 : 1));
    k += dat.length;
    const ecc = reedSolomonRemainder(dat, divisor);
    if (i < numShortBlocks) dat.push(0);
    blocks.push(dat.concat(ecc));
  }
  const result = [];
  for (let i = 0; i < blocks[0].length; i++) {
    blocks.forEach((block, j) => {
      if (i !== shortBlockLen - blockEccLen || j >= numShortBlocks) result.push(block[i]);
    });
  }
  return result;
}

/** Whether mask `mask` flips the module at column `x`, row `y`. */
const MASKS = [
  (x, y) => (x + y) % 2 === 0,
  (_x, y) => y % 2 === 0,
  (x) => x % 3 === 0,
  (x, y) => (x + y) % 3 === 0,
  (x, y) => (Math.floor(x / 3) + Math.floor(y / 2)) % 2 === 0,
  (x, y) => ((x * y) % 2) + ((x * y) % 3) === 0,
  (x, y) => (((x * y) % 2) + ((x * y) % 3)) % 2 === 0,
  (x, y) => (((x + y) % 2) + ((x * y) % 3)) % 2 === 0,
];

/**
 * One symbol under construction: the modules and which of them are function patterns.
 *
 * @param {number} version
 */
function createSymbol(version) {
  const size = version * 4 + 17;
  const modules = Array.from({ length: size }, () => Array.from({ length: size }, () => false));
  const isFunction = Array.from({ length: size }, () => Array.from({ length: size }, () => false));
  const set = (x, y, dark) => {
    modules[y][x] = dark;
    isFunction[y][x] = true;
  };
  return { size, modules, isFunction, set };
}

/**
 * Draws the finder, timing and alignment patterns, and reserves the format and version areas.
 *
 * @param {ReturnType<typeof createSymbol>} symbol
 * @param {number} version
 */
function drawFunctionPatterns(symbol, version) {
  const { size, set } = symbol;
  for (let i = 0; i < size; i++) {
    set(6, i, i % 2 === 0);
    set(i, 6, i % 2 === 0);
  }
  for (const [cx, cy] of [
    [3, 3],
    [size - 4, 3],
    [3, size - 4],
  ]) {
    for (let dy = -4; dy <= 4; dy++) {
      for (let dx = -4; dx <= 4; dx++) {
        const dist = Math.max(Math.abs(dx), Math.abs(dy));
        const x = cx + dx;
        const y = cy + dy;
        if (x >= 0 && x < size && y >= 0 && y < size) set(x, y, dist !== 2 && dist !== 4);
      }
    }
  }
  const positions = alignmentPositions(version, size);
  const last = positions.length - 1;
  positions.forEach((px, i) => {
    positions.forEach((py, j) => {
      if ((i === 0 && j === 0) || (i === 0 && j === last) || (i === last && j === 0)) return;
      for (let dy = -2; dy <= 2; dy++) {
        for (let dx = -2; dx <= 2; dx++) {
          set(px + dx, py + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
        }
      }
    });
  });
  drawFormatBits(symbol, 0);
  drawVersion(symbol, version);
}

/**
 * Draws the two copies of the format information for a mask.
 *
 * @param {ReturnType<typeof createSymbol>} symbol
 * @param {number} mask
 */
function drawFormatBits(symbol, mask) {
  const { size, set } = symbol;
  const data = (ECL_M_FORMAT_BITS << 3) | mask;
  let rem = data;
  for (let i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >>> 9) * 0x537);
  const bits = ((data << 10) | rem) ^ 0x5412;
  for (let i = 0; i <= 5; i++) set(8, i, bit(bits, i));
  set(8, 7, bit(bits, 6));
  set(8, 8, bit(bits, 7));
  set(7, 8, bit(bits, 8));
  for (let i = 9; i < 15; i++) set(14 - i, 8, bit(bits, i));
  for (let i = 0; i < 8; i++) set(size - 1 - i, 8, bit(bits, i));
  for (let i = 8; i < 15; i++) set(8, size - 15 + i, bit(bits, i));
  set(8, size - 8, true);
}

/**
 * Draws the two copies of the version information (version 7 and up).
 *
 * @param {ReturnType<typeof createSymbol>} symbol
 * @param {number} version
 */
function drawVersion(symbol, version) {
  if (version < 7) return;
  const { size, set } = symbol;
  let rem = version;
  for (let i = 0; i < 12; i++) rem = (rem << 1) ^ ((rem >>> 11) * 0x1f25);
  const bits = (version << 12) | rem;
  for (let i = 0; i < 18; i++) {
    const dark = bit(bits, i);
    const a = size - 11 + (i % 3);
    const b = Math.floor(i / 3);
    set(a, b, dark);
    set(b, a, dark);
  }
}

/**
 * Places the codewords in the zigzag order, around the function patterns.
 *
 * @param {ReturnType<typeof createSymbol>} symbol
 * @param {number[]} codewords
 */
function drawCodewords(symbol, codewords) {
  const { size, modules, isFunction } = symbol;
  let i = 0;
  for (let right = size - 1; right >= 1; right -= 2) {
    if (right === 6) right = 5;
    for (let vert = 0; vert < size; vert++) {
      for (let j = 0; j < 2; j++) {
        const x = right - j;
        const upward = ((right + 1) & 2) === 0;
        const y = upward ? size - 1 - vert : vert;
        if (!isFunction[y][x] && i < codewords.length * 8) {
          modules[y][x] = bit(codewords[i >>> 3], 7 - (i & 7));
          i++;
        }
      }
    }
  }
}

/**
 * Flips the data modules under a mask. Applying it twice undoes it.
 *
 * @param {ReturnType<typeof createSymbol>} symbol
 * @param {number} mask
 */
function applyMask(symbol, mask) {
  const { size, modules, isFunction } = symbol;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      if (!isFunction[y][x] && MASKS[mask](x, y)) modules[y][x] = !modules[y][x];
    }
  }
}

/**
 * The penalty score of a finished symbol (ISO/IEC 18004, 7.8.3). Lower reads better.
 *
 * @param {boolean[][]} modules
 * @returns {number}
 */
export function penaltyScore(modules) {
  const size = modules.length;
  let score = 0;
  const lines = [];
  for (let i = 0; i < size; i++) {
    lines.push(modules[i]);
    lines.push(modules.map((row) => row[i]));
  }
  const finderLike = [true, false, true, true, true, false, true];
  for (const line of lines) {
    let runLength = 1;
    for (let i = 1; i <= size; i++) {
      if (i < size && line[i] === line[i - 1]) {
        runLength++;
      } else {
        if (runLength >= 5) score += 3 + (runLength - 5);
        runLength = 1;
      }
    }
    for (let i = 0; i + 7 <= size; i++) {
      if (!finderLike.every((dark, k) => line[i + k] === dark)) continue;
      const lightBefore = i >= 4 && [1, 2, 3, 4].every((k) => !line[i - k]);
      const lightAfter = i + 11 <= size && [7, 8, 9, 10].every((k) => !line[i + k]);
      if (lightBefore || lightAfter) score += 40;
    }
  }
  let dark = 0;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      if (modules[y][x]) dark++;
      if (
        x + 1 < size &&
        y + 1 < size &&
        modules[y][x] === modules[y][x + 1] &&
        modules[y][x] === modules[y + 1][x] &&
        modules[y][x] === modules[y + 1][x + 1]
      ) {
        score += 3;
      }
    }
  }
  const total = size * size;
  const k = Math.ceil(Math.abs(dark * 20 - total * 10) / total) - 1;
  return score + Math.max(0, k) * 10;
}

/**
 * The smallest version whose data capacity holds `length` bytes, or null when none does.
 *
 * @param {number} length
 * @returns {number|null}
 */
export function versionFor(length) {
  for (let version = 1; version <= MAX_VERSION; version++) {
    const headerBits = 4 + (version <= 9 ? 8 : 16);
    if (headerBits + length * 8 <= dataCodewords(version) * 8) return version;
  }
  return null;
}

/**
 * Encodes text as a QR code.
 *
 * @param {string} text - Encoded as UTF-8.
 * @param {{mask?: number}} [options] - A fixed mask (0 to 7); by default the lowest penalty wins.
 * @returns {{size: number, version: number, mask: number, modules: boolean[][]}} `modules[y][x]`
 *   is true for a dark module. The caller draws a quiet zone of four modules around it.
 * @throws {RangeError} When the text is longer than version 10 holds.
 */
export function encodeQr(text, options = {}) {
  const bytes = new TextEncoder().encode(text);
  const version = versionFor(bytes.length);
  if (version === null) throw new RangeError("Text too long for a QR code");
  const codewords = addEccAndInterleave(encodeData(bytes, version), version);
  const symbol = createSymbol(version);
  drawFunctionPatterns(symbol, version);
  drawCodewords(symbol, codewords);

  let mask = options.mask;
  if (mask === undefined) {
    let best = Infinity;
    for (let candidate = 0; candidate < 8; candidate++) {
      applyMask(symbol, candidate);
      drawFormatBits(symbol, candidate);
      const score = penaltyScore(symbol.modules);
      if (score < best) {
        best = score;
        mask = candidate;
      }
      applyMask(symbol, candidate);
    }
  }
  applyMask(symbol, mask);
  drawFormatBits(symbol, mask);
  return { size: symbol.size, version, mask, modules: symbol.modules };
}

/**
 * The SVG path data of the dark modules, one unit per module, offset by a quiet zone.
 *
 * @param {boolean[][]} modules
 * @param {number} [margin] - The quiet zone in modules.
 * @returns {string}
 */
export function qrPath(modules, margin = 4) {
  const parts = [];
  modules.forEach((row, y) => {
    row.forEach((dark, x) => {
      if (dark) parts.push(`M${x + margin} ${y + margin}h1v1h-1z`);
    });
  });
  return parts.join("");
}
