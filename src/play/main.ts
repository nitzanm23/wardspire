/**
 * WardSpire: starts the Python game on the page.
 *
 * As soon as the page opens, it downloads Python, pygame, and the game into the browser's cache,
 * without running them, and the first bar fills. Pressing Enter the spire starts them, with a
 * second bar: Pyodide loads from that cache, the game's zip is unpacked into Pyodide's file
 * system, and the game takes over the canvas. Python runs only after the click, which also
 * lets the browser play the game's sound.
 *
 * From then on the game is Python: this script only keeps the page from scrolling on game keys,
 * offers full screen, plays the sound the game names (audio.ts), and on touch screens adds the
 * controls in touch.ts. The page and the game open in the same language (language.ts), which
 * the page hands to Python.
 */

import "@fontsource/grenze/700.css";
import "@fontsource/barlow-semi-condensed/500.css";
import "@fontsource/barlow-semi-condensed/600.css";
import "@fontsource/frank-ruhl-libre/hebrew-700.css";
import "@fontsource/heebo/hebrew-500.css";
import "@fontsource/heebo/hebrew-600.css";
import "../styles/tokens.css";
import "../styles/base.css";
import "../styles/play.css";

import { loadPyodide, type PyodideAPI } from "pyodide";
import { browserStorage, playLanguage } from "../i18n/lang";
import { type Player, startAudio } from "./audio";
import { applyPlayLanguage, words } from "./language";
import { TOUCH_ONLY, megabytes, readProgress, type Stage } from "./loading";
import { emptyState, startTouch, type TouchState } from "./touch";

const BASE = import.meta.env.BASE_URL;
const PYTHON = `${BASE}python/`;
const PYODIDE = `${PYTHON}pyodide/`;
// Keys that would scroll the page while the game has them.
const GAME_KEYS = new Set([
  " ",
  "ArrowUp",
  "ArrowDown",
  "ArrowLeft",
  "ArrowRight",
  "Tab",
]);

const canvas = document.querySelector<HTMLCanvasElement>("#canvas")!;
const frame = document.querySelector<HTMLElement>("[data-frame]")!;
const loader = document.querySelector<HTMLElement>("[data-loader]")!;
const status = document.querySelector<HTMLElement>("[data-status]")!;
const bar = document.querySelector<HTMLElement>("[data-progress]")!;
const startButton = document.querySelector<HTMLButtonElement>("[data-start]")!;
const note = document.querySelector<HTMLElement>("[data-note]")!;
// Set once the player presses Enter the spire, while the download may still be running.
let starting = false;
const fullscreen =
  document.querySelector<HTMLButtonElement>("[data-fullscreen]")!;

const language = playLanguage(
  location.search,
  browserStorage(),
  navigator.languages,
);
applyPlayLanguage(document, language.lang);
// The game tells the page when the player picks another language in its Settings.
(
  window as unknown as { wardspireLanguage: (lang: string) => void }
).wardspireLanguage = (lang) =>
  applyPlayLanguage(document, lang === "he" ? "he" : "en");

/** Shows a stage of the start-up and how far it got. */
function report(stage: Stage, done = 0, detail = ""): void {
  const { label, value } = readProgress(stage, done, language.lang);
  status.textContent = detail ? `${label}, ${detail}` : label;
  bar.style.width = `${Math.round(value * 100)}%`;
}

/**
 * Downloads files into the browser's cache, reporting the bytes as they arrive against their
 * real total, read from sizes.json.
 */
async function download(files: Record<string, number>): Promise<ArrayBuffer[]> {
  const total = Object.values(files).reduce((sum, size) => sum + size, 0);
  let received = 0;
  return Promise.all(
    Object.keys(files).map(async (file) => {
      const response = await fetch(`${PYTHON}${file}`);
      if (!response.ok || !response.body)
        throw new Error(`Could not download ${file} (HTTP ${response.status})`);
      const reader = response.body.getReader();
      const chunks: Uint8Array[] = [];
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        chunks.push(value);
        received += value.length;
        report(
          "download",
          received / total,
          `${megabytes(Math.min(received, total))} of ${megabytes(total)}`,
        );
      }
      return new Blob(chunks as BlobPart[]).arrayBuffer();
    }),
  );
}

/** Fetches everything the game needs, so starting it later is quick. Returns the game's zip. */
async function warmUp(): Promise<ArrayBuffer> {
  report("download");
  const response = await fetch(`${PYTHON}sizes.json`);
  if (!response.ok) throw new Error("Could not read the game's file list");
  const sizes = (await response.json()) as Record<string, number>;
  const total = Object.values(sizes).reduce((sum, size) => sum + size, 0);
  note.textContent = words().note(megabytes(total));
  const files = await download(sizes);
  if (!starting) report("downloaded");
  return files[0]!;
}

/** Empties the bar at once, without its animation, for the second bar. */
function resetBar(): void {
  bar.style.transition = "none";
  bar.style.width = "0%";
  void bar.offsetWidth;
  bar.style.transition = "";
}

/** Waits for the page to draw, so a new label shows before Python takes the main thread. */
const painted = (ms = 0): Promise<void> =>
  new Promise((resolve) =>
    requestAnimationFrame(() => setTimeout(resolve, ms)),
  );

/** Starts Python and pygame from the cache, unpacks the game, and runs it. */
async function start(archive: Promise<ArrayBuffer>): Promise<void> {
  starting = true;
  startButton.hidden = true;
  const game = await archive;
  resetBar();
  report("python");
  await painted();
  const python: PyodideAPI = await loadPyodide({ indexURL: PYODIDE });
  python.canvas.setCanvas2D(canvas);
  report("pygame");
  await painted();
  await python.loadPackage("pygame-ce", { messageCallback: () => {} });
  report("game");
  await painted();
  python.unpackArchive(game, "zip", { extractDir: "/home/pyodide/game" });
  // pygame's greeting would be the console's only line, so it is turned off.
  python.runPython(
    "import os, sys\n" +
      "os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'\n" +
      "sys.path.insert(0, '/home/pyodide/game')",
  );
  // The local server exposes Python to the browser console, for profiling.
  if (import.meta.env.DEV)
    (window as unknown as { pyodide: PyodideAPI }).pyodide = python;
  report("ready");
  // The full bar shows for a moment, so the wait visibly ends.
  await painted(350);
  loader.hidden = true;
  fullscreen.hidden = !document.fullscreenEnabled;
  canvas.focus();
  python.globals.set("WARDENS_URL", `${PYTHON}wardens/`);
  python.globals.set("LANGUAGE", language.lang);
  python.globals.set("ASKED", language.asked);
  await python.runPythonAsync(
    "from wardspire.web import start\nawait start(WARDENS_URL, LANGUAGE, ASKED)",
  );
}

/** Shows what went wrong, with a way to try again. */
function fail(error: unknown): void {
  console.error(error);
  loader.hidden = false;
  startButton.hidden = true;
  status.textContent = words().failed;
}

window.addEventListener("keydown", (event) => {
  if (loader.hidden && GAME_KEYS.has(event.key)) event.preventDefault();
});
fullscreen.addEventListener("click", () => {
  if (document.fullscreenElement) void document.exitFullscreen();
  else void frame.requestFullscreen();
});

// Touch screens get the stick and the buttons, which the game reads as held keys.
if (matchMedia(TOUCH_ONLY).matches) {
  const state = emptyState();
  (window as unknown as { wardspireTouch: TouchState }).wardspireTouch = state;
  const controls = document.querySelector<HTMLElement>("[data-touch]")!;
  controls.hidden = false;
  startTouch(controls, state);
}

const archive = warmUp();
archive.catch(fail);
startButton.hidden = false;
startButton.addEventListener(
  "click",
  () => {
    // Made in the click itself, since browsers only let a page play sound after one.
    const player = startAudio();
    if (player)
      (window as unknown as { wardspireAudio: Player }).wardspireAudio = player;
    start(archive).catch(fail);
  },
  { once: true },
);
