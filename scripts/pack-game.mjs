/**
 * WardSpire: packs the Python game for the browser.
 *
 * Writes public/python/wardspire.zip with the wardspire package and its assets, which the page
 * unpacks into Pyodide's file system, and copies the wardens' art to public/python/wardens/.
 * The wardens are left out of the zip: they are most of the game's size, and the game fetches
 * them in the background after it starts (python/src/wardspire/web.py).
 *
 * The zip is written here with Node's zlib, so packing needs no other tool. Text files and fonts
 * are compressed, which halves the fonts. Images and sounds are stored as they are, since they
 * are compressed already.
 */

import {
  copyFileSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  rmSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { join, relative, sep } from "node:path";
import { crc32, deflateRawSync } from "node:zlib";

const PACKAGE = "python/src/wardspire";
const OUT = "public/python";
const WARDEN = /^warden-\d\d\.png$/;
const STORED = /\.(png|jpg|ogg)$/;

/**
 * Every file under a folder, as paths, skipping caches.
 * @param {string} folder
 * @returns {string[]}
 */
function walk(folder) {
  return readdirSync(folder).flatMap((name) => {
    const path = join(folder, name);
    if (name === "__pycache__" || name.endsWith(".pyc")) return [];
    return statSync(path).isDirectory() ? walk(path) : [path];
  });
}

/**
 * A zip archive of files, given as [name in the archive, bytes]. Dates are fixed, so the same
 * files always give the same zip.
 * @param {[string, Buffer][]} files
 * @returns {Buffer}
 */
export function zip(files) {
  const locals = [];
  const central = [];
  let offset = 0;
  for (const [name, data] of files) {
    const nameBytes = Buffer.from(name, "utf8");
    const store = STORED.test(name);
    const body = store ? data : deflateRawSync(data, { level: 9 });
    const header = Buffer.alloc(30);
    header.writeUInt32LE(0x04034b50, 0);
    header.writeUInt16LE(20, 4);
    header.writeUInt16LE(0x0800, 6);
    header.writeUInt16LE(store ? 0 : 8, 8);
    header.writeUInt16LE(0, 10);
    header.writeUInt16LE(0x5a21, 12);
    header.writeUInt32LE(crc32(data), 14);
    header.writeUInt32LE(body.length, 18);
    header.writeUInt32LE(data.length, 22);
    header.writeUInt16LE(nameBytes.length, 26);
    header.writeUInt16LE(0, 28);
    const entry = Buffer.alloc(46);
    entry.writeUInt32LE(0x02014b50, 0);
    entry.writeUInt16LE(20, 4);
    entry.writeUInt16LE(20, 6);
    header.copy(entry, 8, 6, 26);
    entry.writeUInt16LE(nameBytes.length, 28);
    entry.writeUInt32LE(offset, 42);
    locals.push(header, nameBytes, body);
    central.push(entry, nameBytes);
    offset += header.length + nameBytes.length + body.length;
  }
  const directory = Buffer.concat(central);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0);
  end.writeUInt16LE(files.length, 8);
  end.writeUInt16LE(files.length, 10);
  end.writeUInt32LE(directory.length, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...locals, directory, end]);
}

/**
 * Writes the game zip and copies the wardens' art. Returns the zip's size in bytes.
 * @returns {number}
 */
export function packGame() {
  /** @type {[string, Buffer][]} */
  const files = walk(PACKAGE)
    .filter(
      (path) =>
        !(
          path.includes(`assets${sep}actors`) &&
          WARDEN.test(path.split(sep).pop() ?? "")
        ),
    )
    .sort()
    .map((path) => [
      `wardspire/${relative(PACKAGE, path).replaceAll("\\", "/")}`,
      readFileSync(path),
    ]);
  const archive = zip(files);
  mkdirSync(OUT, { recursive: true });
  writeFileSync(`${OUT}/wardspire.zip`, archive);
  rmSync(`${OUT}/wardens`, { recursive: true, force: true });
  mkdirSync(`${OUT}/wardens`);
  for (const name of readdirSync(`${PACKAGE}/assets/actors`))
    if (WARDEN.test(name))
      copyFileSync(
        `${PACKAGE}/assets/actors/${name}`,
        `${OUT}/wardens/${name}`,
      );
  return archive.length;
}
