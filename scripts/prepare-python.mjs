/**
 * WardSpire: puts Python and pygame in public/python/ before "vite dev", "vite build" and the
 * tests, and packs the game for the browser.
 *
 * Pyodide (Python compiled to WebAssembly) is copied from node_modules, so the page never loads
 * Python from a CDN, with its shared memory made on first use (scripts/lazy-memory.mjs).
 * pygame-ce is not in the npm package: its wheel is downloaded once from Pyodide's release
 * files and kept only if its SHA-256 matches pyodide-lock.json. Then the game is packed
 * (scripts/pack-game.mjs).
 */

import { createHash } from "node:crypto";
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { lazySharedMemory } from "./lazy-memory.mjs";
import { packGame } from "./pack-game.mjs";

const OUT = "public/python/pyodide";
const PYODIDE = "node_modules/pyodide";
const FILES = ["pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"];

mkdirSync(OUT, { recursive: true });
for (const file of FILES) {
  const from = `${PYODIDE}/${file}`;
  const to = `${OUT}/${file}`;
  // Copy only what is missing or older than node_modules, so "npm test" stays quick.
  if (
    !existsSync(to) ||
    statSync(to).size !== statSync(from).size ||
    statSync(to).mtimeMs < statSync(from).mtimeMs
  )
    copyFileSync(from, to);
}

// Pyodide's JavaScript is copied through the change, and written only when it differs.
const loader = lazySharedMemory(
  readFileSync(`${PYODIDE}/pyodide.asm.mjs`, "utf8"),
);
if (!loader.changed)
  console.warn("Pyodide's shared memory code changed: copied it unchanged");
const asm = `${OUT}/pyodide.asm.mjs`;
if (!existsSync(asm) || readFileSync(asm, "utf8") !== loader.code)
  writeFileSync(asm, loader.code);

const lock = JSON.parse(readFileSync(`${PYODIDE}/pyodide-lock.json`, "utf8"));
const { version } = JSON.parse(readFileSync(`${PYODIDE}/package.json`, "utf8"));
const pygame = lock.packages["pygame-ce"];
const wheel = `${OUT}/${pygame.file_name}`;

/**
 * The SHA-256 of a file's bytes, in hex.
 * @param {Buffer} bytes
 */
const sha256 = (bytes) => createHash("sha256").update(bytes).digest("hex");

if (!existsSync(wheel) || sha256(readFileSync(wheel)) !== pygame.sha256) {
  const url = `https://cdn.jsdelivr.net/pyodide/v${version}/full/${pygame.file_name}`;
  console.log(`Downloading ${pygame.file_name}`);
  const response = await fetch(url);
  if (!response.ok)
    throw new Error(`Could not download pygame-ce: HTTP ${response.status}`);
  const bytes = Buffer.from(await response.arrayBuffer());
  if (sha256(bytes) !== pygame.sha256)
    throw new Error("The pygame-ce wheel does not match pyodide-lock.json");
  writeFileSync(wheel, bytes);
}

packGame();

// The real sizes of the files the game page downloads first. Servers may send them compressed,
// and then the size in their headers is not what arrives, so the page reads its total here.
const sizes = Object.fromEntries(
  [
    "wardspire.zip",
    "pyodide/pyodide.asm.wasm",
    "pyodide/python_stdlib.zip",
    "pyodide/pyodide.asm.mjs",
    `pyodide/${pygame.file_name}`,
  ].map((file) => [file, statSync(`public/python/${file}`).size]),
);
writeFileSync(
  "public/python/sizes.json",
  JSON.stringify(sizes, null, 2) + "\n",
);
console.log("Python, pygame, and the game are ready in public/python/");
