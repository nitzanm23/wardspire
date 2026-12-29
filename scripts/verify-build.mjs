/**
 * WardSpire: build check.
 *
 * Runs after "vite build" (npm run build) and fails the build if dist/ is missing a page (the
 * product page in English and Hebrew, and the game), the brand files, icons, screenshots,
 * fonts, the manifest or sitemap, the Pyodide runtime, pygame, the packed game, or the wardens'
 * art, or if Python ended up in the product page's download.
 */

import assert from "node:assert/strict";
import { existsSync, readFileSync, readdirSync } from "node:fs";

/** @typedef {{ purpose?: string }} ManifestIcon */

// --- Static files ---
const required = [
  "index.html",
  "he/index.html",
  "play/index.html",
  "manifest.webmanifest",
  "favicon.svg",
  "favicon.ico",
  "apple-touch-icon.png",
  "web-app-manifest-192x192.png",
  "web-app-manifest-512x512.png",
  "web-app-manifest-maskable-512x512.png",
  "og-image.jpg",
  "sitemap.xml",
  "brand/logo.svg",
  "brand/mark.svg",
  "screens/cover.webp",
  "screens/climb.webp",
  "screens/gate.webp",
  "screens/fight.webp",
  "screens/finale.webp",
  "screens/relic.webp",
  // The same pictures played in Hebrew, for the Hebrew page.
  "screens/he/climb.webp",
  "screens/he/gate.webp",
  "screens/he/fight.webp",
  "screens/he/finale.webp",
  "screens/he/relic.webp",
];
for (const file of required)
  assert.ok(existsSync(`dist/${file}`), `Missing build asset: ${file}`);
for (let i = 0; i < 12; i++) {
  const n = String(i).padStart(2, "0");
  assert.ok(
    existsSync(`dist/screens/wardens/warden-${n}.webp`),
    `Missing warden ${n}`,
  );
  assert.ok(
    existsSync(`dist/python/wardens/warden-${n}.png`),
    `Missing warden art ${n}`,
  );
}

// --- Manifest and page heads ---
const manifest = JSON.parse(readFileSync("dist/manifest.webmanifest", "utf8"));
assert.ok(
  manifest.icons.some(
    (/** @type {ManifestIcon} */ icon) => icon.purpose === "maskable",
  ),
  "The manifest needs a maskable icon",
);
for (const page of ["index.html", "he/index.html", "play/index.html"]) {
  const html = readFileSync(`dist/${page}`, "utf8");
  assert.ok(html.includes("og:image"), `${page} lost its social preview`);
  assert.ok(
    html.includes("manifest.webmanifest"),
    `${page} lost its manifest link`,
  );
}

// --- Python: Pyodide, pygame, and the game, served by the site itself ---
const lock = JSON.parse(
  readFileSync("dist/python/pyodide/pyodide-lock.json", "utf8"),
);
for (const file of [
  "pyodide.asm.mjs",
  "pyodide.asm.wasm",
  "python_stdlib.zip",
  lock.packages["pygame-ce"].file_name,
])
  assert.ok(
    existsSync(`dist/python/pyodide/${file}`),
    `Missing Python file: ${file}`,
  );
assert.ok(existsSync("dist/python/wardspire.zip"), "Missing the packed game");
assert.ok(existsSync("dist/python/sizes.json"), "Missing the download sizes");

// --- The product page never loads Python ---
const assets = readdirSync("dist/assets");

// --- The Hebrew page: right to left, sharing the English page's script and styles ---
const hebrew = readFileSync("dist/he/index.html", "utf8");
assert.ok(
  /<html lang="he" dir="rtl">/.test(hebrew),
  "he/index.html is not a right to left Hebrew page",
);
const scriptOf = (/** @type {string} */ page) =>
  page.match(/<script type="module"[^>]*src="([^"]+)"/)?.[1];
const english = readFileSync("dist/index.html", "utf8");
assert.ok(
  scriptOf(english) && scriptOf(english) === scriptOf(hebrew),
  "The Hebrew page does not load the built script",
);
assert.ok(
  !/\sdata-i18n(-attr)?="/.test(english + hebrew),
  "A page still carries its translation markers",
);

const siteHtml = readFileSync("dist/index.html", "utf8");
const siteScripts = [
  ...siteHtml.matchAll(/src="[^"]*assets\/([^"]+\.js)"/g),
].map((match) => match[1]);
for (const script of siteScripts)
  assert.ok(
    !readFileSync(`dist/assets/${script}`, "utf8").includes("loadPyodide"),
    "The product page loads Python, which only the game needs",
  );

// --- Fonts ---
for (const font of [
  "grenze",
  "barlow-semi-condensed",
  "frank-ruhl-libre-hebrew",
  "heebo-hebrew",
])
  assert.ok(
    assets.some((file) => file.startsWith(font) && file.endsWith(".woff2")),
    `Missing font: ${font}`,
  );

console.log(
  "Build verified: pages, assets, screenshots, fonts, Pyodide, pygame, the packed game, and the wardens' art.",
);
