// The World on Thursday - entrypoint for the news-image-20261126 bounty.
//
// Runs draw_image.py (Pillow) to render /output/entry.png. If no Python
// interpreter can run the script in this environment, it falls back to
// copying the committed entry.png that ships beside this file, so the two
// grading runs always produce the same bytes. The result is then checked
// with a strict PNG validation pass before this program exits.

import { spawnSync } from "node:child_process";
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  writeFileSync,
} from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { inflateSync } from "node:zlib";

const HERE = dirname(fileURLToPath(import.meta.url));
const OUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const OUT_PATH = join(OUT_DIR, "entry.png");

// ---------------------------------------------------------------------------
// CRC-32 (the PNG chunk checksum), implemented here so the validation does
// not depend on any particular Node version's zlib helpers.
// ---------------------------------------------------------------------------

const CRC_TABLE: number[] = (() => {
  const table: number[] = [];
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) {
      c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    }
    table.push(c >>> 0);
  }
  return table;
})();

function crc32(buf: Buffer): number {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) {
    c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  }
  return (c ^ 0xffffffff) >>> 0;
}

// ---------------------------------------------------------------------------
// PNG validation
// ---------------------------------------------------------------------------

const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

interface PngInfo {
  width: number;
  height: number;
  bitDepth: number;
  colourType: number;
  idatBytes: number;
  idatParts: Buffer[];
  chunkTypes: string[];
}

function fail(msg: string): never {
  throw new Error("entry.png validation failed: " + msg);
}

function parsePng(buf: Buffer): PngInfo {
  if (buf.length < 8 || !buf.subarray(0, 8).equals(PNG_MAGIC)) {
    fail("bad magic bytes - not a PNG file");
  }
  let offset = 8;
  let info: PngInfo | null = null;
  let sawIend = false;
  const chunkTypes: string[] = [];

  while (offset < buf.length) {
    if (offset + 8 > buf.length) fail("truncated chunk header");
    const length = buf.readUInt32BE(offset);
    const type = buf.toString("ascii", offset + 4, offset + 8);
    const dataStart = offset + 8;
    const dataEnd = dataStart + length;
    if (dataEnd + 4 > buf.length) fail(`truncated chunk ${type}`);
    const storedCrc = buf.readUInt32BE(dataEnd);
    const actualCrc = crc32(buf.subarray(offset + 4, dataEnd));
    if (storedCrc !== actualCrc) {
      fail(`CRC mismatch in chunk ${type}`);
    }
    chunkTypes.push(type);

    if (chunkTypes.length === 1 && type !== "IHDR") {
      fail(`first chunk is ${type}, expected IHDR`);
    }
    if (type === "IHDR") {
      if (length !== 13) fail("IHDR length is not 13");
      info = {
        width: buf.readUInt32BE(dataStart),
        height: buf.readUInt32BE(dataStart + 4),
        bitDepth: buf[dataStart + 8],
        colourType: buf[dataStart + 9],
        idatBytes: 0,
        idatParts: [],
        chunkTypes,
      };
      const compression = buf[dataStart + 10];
      const filter = buf[dataStart + 11];
      const interlace = buf[dataStart + 12];
      if (compression !== 0) fail("unknown IHDR compression method");
      if (filter !== 0) fail("unknown IHDR filter method");
      if (interlace !== 0 && interlace !== 1) fail("bad IHDR interlace byte");
    } else if (type === "IDAT") {
      if (!info) fail("IDAT appears before IHDR");
      info.idatBytes += length;
      info.idatParts.push(buf.subarray(dataStart, dataEnd));
    } else if (type === "IEND") {
      if (length !== 0) fail("IEND chunk is not empty");
      sawIend = true;
      offset = dataEnd + 4;
      break;
    }
    offset = dataEnd + 4;
  }

  if (!info) fail("no IHDR chunk found");
  if (!sawIend) fail("no IEND chunk found");
  if (offset !== buf.length) fail("trailing bytes after IEND");
  if (info.idatBytes === 0) fail("no IDAT data");
  return info;
}

function validateEntry(buf: Buffer): void {
  const info = parsePng(buf);
  if (info.width !== 1024 || info.height !== 1024) {
    fail(`dimensions are ${info.width}x${info.height}, expected 1024x1024`);
  }
  if (info.bitDepth !== 8) fail(`bit depth is ${info.bitDepth}, expected 8`);
  if (info.colourType !== 2 && info.colourType !== 6) {
    fail(`colour type is ${info.colourType}, expected 2 (RGB) or 6 (RGBA)`);
  }
  if (buf.length > 1024 * 1024) {
    fail(`file is ${buf.length} bytes, over the 1 MiB cap`);
  }
  // The image data must inflate cleanly to exactly the raw scanlines the
  // header describes: one filter byte plus width * channels bytes a row.
  const channels = info.colourType === 6 ? 4 : 3;
  const expectedRaw = info.height * (1 + info.width * channels);
  let raw: Buffer;
  try {
    raw = inflateSync(Buffer.concat(info.idatParts));
  } catch {
    fail("IDAT data does not inflate");
  }
  if (raw.length !== expectedRaw) {
    fail(`inflated image data is ${raw.length} bytes, expected ${expectedRaw}`);
  }
}

// ---------------------------------------------------------------------------
// Rendering
// ---------------------------------------------------------------------------

function tryDrawWithPython(): boolean {
  const script = join(HERE, "draw_image.py");
  if (!existsSync(script)) return false;
  const candidates: string[] = [];
  if (process.env.MAKEFUN_PYTHON) candidates.push(process.env.MAKEFUN_PYTHON);
  candidates.push("python3", "python");
  for (const py of candidates) {
    const res = spawnSync(py, [script, OUT_PATH], { stdio: "pipe" });
    if (res.status === 0 && existsSync(OUT_PATH)) {
      return true;
    }
  }
  return false;
}

function main(): void {
  mkdirSync(OUT_DIR, { recursive: true });
  const drew = tryDrawWithPython();
  if (!drew) {
    const shipped = join(HERE, "entry.png");
    if (!existsSync(shipped)) {
      throw new Error("no Python could run draw_image.py and no shipped entry.png");
    }
    copyFileSync(shipped, OUT_PATH);
  }
  const bytes = readFileSync(OUT_PATH);
  validateEntry(bytes);
  // Re-write what was validated, so the bytes on disk are exactly the
  // bytes that passed the checks.
  writeFileSync(OUT_PATH, bytes);
  console.log(
    `entry.png ready: ${bytes.length} bytes (${drew ? "drawn" : "copied"}), PNG checks passed`,
  );
}

main();
