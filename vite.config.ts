/**
 * WardSpire: Vite config for the website.
 *
 * The website has two pages: the product page at / and the game at /play/. DEPLOY_BASE sets
 * the base path, such as /wardspire/ on GitHub Pages. The game itself is not built by Vite: it
 * is the Python package, packed into public/python/ by scripts/prepare-python.mjs, which the
 * game page loads into Pyodide at run time.
 */

import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { defineConfig } from "vitest/config";

const { version } = JSON.parse(readFileSync("package.json", "utf8")) as {
  version: string;
};

export default defineConfig({
  base: process.env.DEPLOY_BASE || "/",
  define: {
    __APP_VERSION__: JSON.stringify(version),
  },
  // Pyodide loads its own files at run time, so Vite must leave it as it is
  optimizeDeps: { exclude: ["pyodide"] },
  build: {
    target: "es2022",
    sourcemap: false,
    outDir: "dist",
    emptyOutDir: true,
    rollupOptions: {
      input: { site: resolve("index.html"), play: resolve("play/index.html") },
    },
  },
  // Vitest reads this file too. Page tests opt into a simulated browser per file
  test: {
    include: ["tests/**/*.test.ts"],
    environment: "node",
    restoreMocks: true,
  },
});
