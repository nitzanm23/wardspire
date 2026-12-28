/**
 * WardSpire: game packing tests.
 *
 * The zip the browser unpacks must be a valid archive with every module and asset of the game,
 * and without the wardens' art, which the game fetches on its own after it starts.
 */

import { existsSync, readFileSync, readdirSync } from "node:fs";
import { crc32, inflateRawSync } from "node:zlib";
import { describe, expect, it } from "vitest";
import { packGame, zip } from "../scripts/pack-game.mjs";

/** Every file in a zip, read back through its central directory, with the CRC checked. */
function unzip(archive: Buffer): Map<string, Buffer> {
  const end = archive.lastIndexOf(Buffer.from([0x50, 0x4b, 0x05, 0x06]));
  const count = archive.readUInt16LE(end + 10);
  let at = archive.readUInt32LE(end + 16);
  const files = new Map<string, Buffer>();
  for (let i = 0; i < count; i++) {
    expect(archive.readUInt32LE(at)).toBe(0x02014b50);
    const method = archive.readUInt16LE(at + 10);
    const crc = archive.readUInt32LE(at + 16);
    const size = archive.readUInt32LE(at + 20);
    const nameLength = archive.readUInt16LE(at + 28);
    const extra = archive.readUInt16LE(at + 30);
    const offset = archive.readUInt32LE(at + 42);
    const name = archive.toString("utf8", at + 46, at + 46 + nameLength);
    const local = offset + 30 + archive.readUInt16LE(offset + 26);
    const body = archive.subarray(local, local + size);
    const data = method === 8 ? inflateRawSync(body) : Buffer.from(body);
    expect(crc32(data)).toBe(crc);
    files.set(name, data);
    at += 46 + nameLength + extra;
  }
  return files;
}

describe("the zip writer", () => {
  it("writes archives that read back byte for byte", () => {
    const files: [string, Buffer][] = [
      ["a/code.py", Buffer.from("print('hello')\n".repeat(40))],
      ["a/art.png", Buffer.from([1, 2, 3, 4, 5])],
      ["empty.txt", Buffer.alloc(0)],
    ];
    const read = unzip(zip(files));
    expect([...read.keys()]).toEqual(files.map(([name]) => name));
    for (const [name, data] of files) expect(read.get(name)).toEqual(data);
  });
});

describe("the packed game", () => {
  packGame();
  const files = unzip(readFileSync("public/python/wardspire.zip"));

  it("has every Python module of the package", () => {
    const modules = ["", "game/"].flatMap((folder) =>
      readdirSync(`python/src/wardspire/${folder}`)
        .filter((name) => name.endsWith(".py"))
        .map((name) => `wardspire/${folder}${name}`),
    );
    for (const module of modules) expect(files.has(module)).toBe(true);
  });

  it("leaves the wardens' atlases out, and copies them for the game to fetch", () => {
    const names = [...files.keys()];
    expect(names.some((name) => /actors\/warden-/.test(name))).toBe(false);
    expect(
      names.filter((name) => /portraits\/warden-/.test(name)),
    ).toHaveLength(12);
    for (let i = 0; i < 12; i++)
      expect(
        existsSync(
          `public/python/wardens/warden-${String(i).padStart(2, "0")}.png`,
        ),
      ).toBe(true);
  });

  it("has no caches", () => {
    expect([...files.keys()].some((name) => name.includes("__pycache__"))).toBe(
      false,
    );
  });
});
