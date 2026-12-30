<a id="top"></a>

<div align="center">

  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./public/brand/logo.svg" />
    <img src="./public/brand/logo-light.svg" alt="WardSpire logo" width="420" />
  </picture>

  <h1>🗼 WardSpire</h1>

  <h3>A climbing game with warden fights, written in Python with pygame. Race up a tower that rises faster the higher you get, and every 25 floors, break the ward of the realm's warden in a perspective arena where every attack warns before it lands. The same Python runs as a desktop game for macOS and Windows and in the browser through Pyodide.</h3>

  <p>
    <a href="https://nitzanm23.github.io/wardspire/">
      <img src="https://img.shields.io/badge/🎮_Play_Now-Live_Demo-4CAF50?style=for-the-badge" alt="Play the live demo" />
    </a>
    <a href="https://github.com/nitzanm23/wardspire/releases/latest">
      <img src="https://img.shields.io/badge/⬇️_Download-macOS_&_Windows-F4B43C?style=for-the-badge" alt="Download the desktop game" />
    </a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/pygame--ce-2E7D32?logo=python&logoColor=white" alt="pygame-ce" />
    <img src="https://img.shields.io/badge/Pyodide-654FF0?logo=webassembly&logoColor=white" alt="Pyodide" />
    <img src="https://img.shields.io/badge/PyInstaller-3776AB?logo=python&logoColor=white" alt="PyInstaller" />
    <img src="https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white" alt="TypeScript" />
    <img src="https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white" alt="Vite" />
    <img src="https://img.shields.io/badge/Tests-pytest_+_Vitest-0A9EDC?logo=pytest&logoColor=white" alt="Tested with pytest and Vitest" />
    <a href="https://github.com/nitzanm23/wardspire/actions/workflows/ci.yml">
      <img src="https://github.com/nitzanm23/wardspire/actions/workflows/ci.yml/badge.svg" alt="CI status" />
    </a>
  </p>

</div>

<p align="center">
  <img src="./docs/demo.gif" alt="WardSpire demo: an axolotl engineer runs and jumps up icy ledges with a combo building, then fights the Rimeforge Titan in the arena, dodging a gold warning and jumping a frost ring" width="640" />
</p>

---

## 🎯 Overview

**WardSpire** is a climb with boss fights. The tower is built from twelve realms of 25 floors each. On the climb you run, jump, and chain floors into combos while the view rises faster and faster under you. At the top of each realm a gate opens into an arena, and the realm's warden waits there with its helpers. Break its ward, choose one of three relics, and climb into the next realm. Twelve wardens stand between the first floor and the summit.

The fights are built to be hard and fair. Every attack marks the floor in gold before it lands in red, and the mark never moves. Rings roll along the floor and are jumped. Dashing through a hit as it lands is a Perfect slip, and three slips release a pulse. Each warden has its own patterns, two kinds of helpers, three phases, and from its second phase a signature move of its own: a leap at your mark, a charge down a lane, a crossing of light, a field of roots, an attack that strikes twice. Six heroes climb the same way and fight differently, each with a weapon and a special.

The whole game is one Python package. The rules (the climb, the fights, the relics, the bot) are plain Python with no screen attached, in `python/src/wardspire/`. The game over them, every screen and menu included, is pygame-ce, in `python/src/wardspire/game/`. On a computer that package is a native window, packed with PyInstaller into a `.dmg` and a Windows installer. On the [website](https://nitzanm23.github.io/wardspire/play/) the same package runs in the browser: Pyodide runs Python compiled to WebAssembly, and pygame draws on the page's canvas. TypeScript is used only for the product page and for starting Python on the game page.

> **Scope:** A portfolio demonstration. The installers are not signed with a paid Apple or Microsoft certificate yet, so the first launch needs one extra click (the [product page](https://nitzanm23.github.io/wardspire/#download) shows how).

---

## 🎮 How to Play

1. **Climb:** Run with <kbd>A</kbd> and <kbd>D</kbd> and jump with <kbd>Space</kbd>. Speed lifts you higher, so run before you jump. Land two or more floors up in a row for a combo. Falling below the rising view ends the run.
2. **Gather:** Skyshards give energy and points. Every eighth floor holds a relic cache.
3. **Fight:** At floor 25 the gate opens. Move anywhere with <kbd>W</kbd> <kbd>A</kbd> <kbd>S</kbd> <kbd>D</kbd>, attack with <kbd>J</kbd> or the left mouse button, use your special with <kbd>K</kbd> or the right button, dash with <kbd>L</kbd>, and jump twice with <kbd>Space</kbd>. Gold marks where an attack will land. Step out of it, jump the rings, or dash through the hit as it lands.
4. **Choose a relic:** Each one says exactly what it would change before you take it, and it lasts for the run.
5. **Practice:** Trials fight any warden on its own, and keep your fastest win.

<kbd>Esc</kbd> pauses, <kbd>M</kbd> mutes, and <kbd>F11</kbd> switches full screen on the desktop. Every key can be rebound in Settings, and there is a ready layout for the arrow keys.

---

## ✨ Features

- **A climb that pushes back:** The view rises faster with every floor and every 30 seconds. A running jump goes higher than a standing one, and the combo rewards keeping up the pace.
- **Twelve wardens, each fought its own way:** Twelve attack patterns built from four kinds of attack (rings, marks, beams, and volleys), twelve signature moves, three phases each, and six kinds of helpers that flank, hunt, or shoot from range.
- **Fair by design:** Every attack warns first, at a spot fixed when the warning starts. The camera is fixed and shows the whole arena, so nothing hits from off screen.
- **Six heroes:** Rapid pulses, burning fire, piercing blades, seeking stars, poison seeds, and a lance of lightning, each with its own special: faster fire, a fan of flames, blades that come back, time slowed, a healing bloom, a thunderclap.
- **Feel:** Damage numbers, hit stop on heavy blows, screen shake, a boss bar that drains with a trail, a cinematic card for each warden, and a two-second fall with its own light when a ward breaks.
- **Relics with no guessing:** Each relic previews its exact effect on your hero before you take it, and says when a stat is already at its limit.
- **Menus for keyboard, mouse, and touch:** Arrow keys move between buttons by their place on the screen, and every key can be rebound, with swaps instead of conflicts.
- **Touch screens:** On a phone or tablet held sideways, a stick and four buttons sit beside the canvas, so thumbs never cover the game. Menus work with taps.
- **Sound composed in code:** Every effect and the four music loops (menus, the climb, the fights, the rest between) are built by `scripts/build_sounds.py` from oscillators, noise, FM bells, and drums, with reverb. Menus tick, confirm, and step back with their own sounds.
- **Records:** Best score, highest floor, wardens defeated, and the fastest win against each warden, saved on the device.
- **Reduced motion:** One setting turns off screen shake, trails, and particles.
- **English and Hebrew:** The game, its menus and its guide, the game page, and the product page all come in both languages, with a Hebrew product page at [`/he/`](https://nitzanm23.github.io/wardspire/he/). In Hebrew the menus read from the right, and every hero, realm, warden, and relic has a Hebrew name. The game opens in the system's or the browser's language, the choice in Settings is remembered, and the Windows installer speaks Hebrew on a Hebrew Windows.

---

## 🧠 Technical Highlights

- **Rules with no screen:** The climb, the arena, the expedition, and the relics are plain dataclasses stepped at a fixed 120 steps a second. They never touch pygame, so they are tested on their own and run the same at any frame rate. The same seed and the same inputs give the same run.
- **No tunneling:** Landings are checked where the feet cross a floor's surface during the step, not where they end up, and every shot hits along its whole path in a step, so nothing passes through anything between two steps.
- **A bot that plays through the keys:** `autopilot.py` presses only left, right, jump, attack, special, and dash. On the climb it tries run-ups of several lengths on copies of the climb and plays the best landing. In a fight it circles, steps out of warnings, and dashes into hits. The tests use it to beat every warden with every hero, and to play whole runs.
- **2.5D with a fixed camera:** The arena is a floor in perspective with sprites standing on it. The floor is laid on the ground plane once per fight, one screen row at a time, and the pillars are drawn once and sorted by depth with the actors, so a hero behind a pillar is hidden by it.
- **60 frames a second in the browser:** pygame in WebAssembly has no fast blitters, so the game avoids every full-screen layer it can. The world is drawn straight onto the screen, a shake scrolls the finished picture, see-through floor marks are cached ellipses of their size, shades are baked into the backdrops once, and rendered text is cached. A fight draws in about 9 ms in the browser.
- **The art pipeline fixes the art:** The generated sprite sheets had faint background squares that showed as a box around a warden when it flashed. `scripts/build_assets.py` clears them with an alpha ramp, floods the Volt Hydra's grey halo away from the edges in, lays every frame on a fixed canvas with its feet at the bottom center, and quantizes the atlases to 8-bit PNGs. A flash now lightens only the figure's own pixels.
- **One package, two homes:** A small `Host` is the only thing that differs. The desktop host saves JSON files in the user's data folder. The web host saves in localStorage, waits for the browser's animation frames, and fetches the wardens' art in the background, the next warden first, so the first download is smaller.
- **Sound on Web Audio in the browser:** pygame's mixer in WebAssembly mixes on the page's main thread, through an audio node browsers have deprecated, so a slow frame could crackle. In the browser a small `Speaker` hands each file to the page once, and the page plays them with the Web Audio API on its own thread. A browser that can't decode the files falls back to pygame's mixer.
- **A quiet console:** Pyodide makes a shared memory as it loads, for a sleep the game never uses, and browsers warn about that on any site that isn't cross-origin isolated, which GitHub Pages can't be. The build changes that one line so the memory is made on first use (`scripts/lazy-memory.mjs`, with a test), and the page turns off pygame's greeting.
- **A game page that loads quickly:** The page downloads Python, pygame, and the game into the browser's cache as it opens, but runs them only after the click on Enter the spire, which also lets the browser play sound. One bar fills as the files download, and a second as Python, pygame, and the game start. The pygame wheel is downloaded once at build time and kept only if its SHA-256 matches Pyodide's lock file.
- **The engine from a terminal:** `wardspire-bot` prints the cast, draws a tower from a seed, and lets the bot fight any warden or play a run, with no window, which makes a balance change quick to check.
- **Saves that can't break the game:** Settings and records are loaded field by field, and a damaged or old field falls back to its default without losing the rest. Desktop saves are written to a temporary file and moved into place.
- **Hebrew in pygame:** pygame draws characters in the order they are stored, and Hebrew is stored in reading order. `bidi.py` reorders each line the way a browser would, following the Unicode Bidirectional Algorithm for a right to left line, so names, numbers and keys inside Hebrew stay left to right ("קומה 131 · 7" keeps its numbers apart). Text with Hebrew is drawn in Frank Ruhl Libre and Heebo, cut down to Latin and Hebrew.
- **Mirrored menus from one layout:** The screens describe their layout from the left once. In Hebrew the painter places every panel, button, text, and hit area as if the screen were flipped, while the text reads normally, so clicks and arrow keys follow what is on screen. The world and the in-game meters are not mirrored.
- **Words apart from the rules:** Every line on screen comes from `words.py` in the language in use, and the catalog's Hebrew names live in `catalog_he.py`, keyed by the English ones, so the numbers stay in one place. Tests check that both languages take the same values and that every name a screen shows has its Hebrew.
- **Installers built in CI:** On a version tag, GitHub Actions builds the app with PyInstaller on macOS (Apple silicon and Intel) and Windows, runs `--self-test` on each build (a climb and a warden fight played by the bot through the real screens, off screen), then makes the `.dmg` images and an Inno Setup installer and publishes a release.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    rules["python/src/wardspire<br/>climb, arena, expedition,<br/>relics, records, autopilot"] --> game["wardspire/game<br/>pygame: screens, views,<br/>sound, input, assets"]
    game --> desktop["wardspire/desktop.py<br/>native window, file saves"]
    game --> web["wardspire/web.py<br/>Pyodide, localStorage,<br/>background downloads"]
    web --> page["play/ and src/play<br/>loads Python, the canvas"]
    site["index.html, src/site<br/>product page, downloads"]
```

| Part                         | Responsibility                                                                     | Runs on               |
| ---------------------------- | ---------------------------------------------------------------------------------- | --------------------- |
| `python/src/wardspire/`      | The climb, the arena, a whole run, heroes, wardens, relics, records, the bot       | Python 3.12+, Pyodide |
| `python/src/wardspire/game/` | The app and its screens, the climb and arena views, the HUDs, assets, sound, input | Python with pygame-ce |
| `wardspire/desktop.py`       | The desktop entry point, its options, and its self-test                            | macOS, Windows, Linux |
| `wardspire/cli.py`           | `wardspire-bot`: the cast, towers, and the bot's fights and runs, in a terminal    | Python 3.12+          |
| `wardspire/web.py`           | The browser host: localStorage, animation frames, the wardens' downloads           | Browser (Pyodide)     |
| `python/scripts/`            | The art pipeline, the composed sounds and music, and the pictures from the game    | Development machine   |
| `src/play/`                  | Downloads and starts Python, pygame, and the game, and the touch controls          | Browser               |
| `src/site/`                  | The product page's download button and its Menu button on narrow screens           | Browser               |
| `src/i18n/`                  | The language of each page, the game page's words, the Hebrew product page text     | Browser               |
| `scripts/`                   | Prepares Pyodide and pygame, packs the game, checks the build                      | Node.js, CI           |
| `packaging/`                 | The PyInstaller spec, app icons, the Windows installer, the macOS disk image       | GitHub Actions        |

---

## 🧪 Testing

**167 Python tests** with pytest, and **54 TypeScript tests** with Vitest:

```bash
cd python && pytest    # the rules, the bot's runs, and the real screens drawn off screen
npm test               # the pages, the game page's loader and sound, the packed game
```

| File                           | What it checks                                                                                                                                                                                      |
| ------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `python/tests/test_climb.py`   | Combos, landings at speed, walls, pickups, the rising view, reachable floors over 12 seeds of 1,000 floors, and real inputs to floor 75                                                             |
| `python/tests/test_arena.py`   | Warnings before damage, depth and height in collisions, no tunneling, slips and pulses, specials, phases, signature moves, fairness                                                                 |
| `python/tests/test_run.py`     | The gate, relics and their limits and previews, trials, every hero against a warden and every warden beaten, a run through two wardens                                                              |
| `python/tests/test_records.py` | Default, saved, and damaged settings and records, key binding with swaps, what a run improved, file saves that never raise                                                                          |
| `python/tests/test_cli.py`     | `wardspire-bot`: names and numbers, the cast, a tower's gate, a fight, and a run from the terminal                                                                                                  |
| `python/tests/test_hebrew.py`  | Both languages' messages, every catalog name in Hebrew, the line order pygame draws, the language setting, the mirrored menus, clicks on them, relic cards that fit, a climb, and a fight in Hebrew |
| `python/tests/test_game.py`    | The real app drawn off screen: keyboard focus, clicks, a climb, pause, a trial won and recorded, a warden beaten, settings, rebinding, menu sounds, touch input, the sound speaker, the credit      |
| `tests/pages.test.ts`          | Both pages' heads, icons, the download links, the wardens and heroes as the game names them, the footer, the sitemap, the version                                                                   |
| `tests/i18n.test.ts`           | The Hebrew product page, the first visit script, how the game page picks its language, its words in both languages, the font preloads                                                               |
| `tests/menu.test.ts`           | The Menu button on narrow screens: hidden without the script, opens with focus on the first link, closes on Escape, a link, or a click outside                                                      |
| `tests/site.test.ts`           | Which installer each computer is offered, the loader's stages, and the touch stick                                                                                                                  |
| `tests/pack.test.ts`           | The zip writer read back byte for byte, every module in the packed game, and the wardens' art left out of it                                                                                        |
| `tests/audio.test.ts`          | The web sound player: sounds and songs that play once decoded, songs swapped by scene, and files the browser can't decode                                                                           |
| `tests/lazy-memory.test.ts`    | The change to Pyodide's shared memory, made against the real Pyodide file                                                                                                                           |

CI also runs Ruff and mypy in strict mode on the Python package on Python 3.12 and 3.14, plays a climb and a fight through the real screens with `wardspire --self-test`, validates the HTML, and runs Lighthouse.

---

## 🧰 Tech Stack

- **Python 3.12+** and **pygame-ce 2.5** for the whole game
- **Pyodide 314** (Python 3.14 in WebAssembly) for the web game, with Pyodide's own build of pygame-ce
- **PyInstaller** for the desktop app, **Inno Setup** for the Windows installer
- **TypeScript 6.0 (strict)** and **Vite 8** for the product page and the game page's loader
- **Pillow, NumPy, SciPy, and imagequant** for the asset pipeline, **ffmpeg** for sound and the GIF
- **Fonts:** Grenze and Barlow Semi Condensed, and Frank Ruhl Libre and Heebo for Hebrew, in the game and on the site (self-hosted with Fontsource)
- **pytest**, **Ruff**, **mypy** (strict), **Vitest** with **happy-dom**, **ESLint 10 + typescript-eslint**, **Prettier**
- **GitHub Actions:** Python checks, site checks, HTML validation, Lighthouse CI, GitHub Pages deployment, and release builds for macOS and Windows

---

## 📁 Project Structure

```text
wardspire/
├── python/                      # The game, as one Python package
│   ├── src/wardspire/
│   │   ├── config.py            # Screen size, the step, physics
│   │   ├── catalog.py           # Heroes, realms, wardens, signatures, helpers, relics
│   │   ├── generation.py        # The tower's floors, always reachable
│   │   ├── climb.py             # The climb, step by step
│   │   ├── combo.py             # Combos and overdrive
│   │   ├── arena.py             # A warden fight, in full
│   │   ├── expedition.py        # A whole run: climbs, fights, and relics
│   │   ├── hero.py, items.py    # The hero's stats, relics and their previews
│   │   ├── animation.py         # Animation clips and facing
│   │   ├── records.py           # Settings, records, and where they are saved
│   │   ├── words.py, catalog_he.py # Every line on screen in English and Hebrew
│   │   ├── bidi.py              # Hebrew lines in the order pygame draws them
│   │   ├── autopilot.py         # The bot that plays through the keys
│   │   ├── desktop.py           # The desktop game, its options, and its self-test
│   │   ├── cli.py               # wardspire-bot: the rules from a terminal
│   │   ├── web.py               # The web game's host
│   │   ├── game/                # pygame: app, screens, views, HUDs, assets, sound
│   │   └── assets/              # Built art, portraits, backdrops, ledges, sounds, fonts
│   ├── scripts/                 # build_assets.py, build_sounds.py, capture.py
│   └── tests/
├── index.html                   # The product page
├── play/index.html              # The web game's page
├── src/
│   ├── i18n/                    # The pages' languages, the game page's words, the Hebrew product page
│   ├── site/                    # The product page's script and its Menu button
│   ├── play/                    # Starts Python on the game page, its sound, and the touch controls
│   └── styles/                  # Tokens, base, the product page, the game page
├── public/                      # Icons, brand, screens, manifest, sitemap
├── scripts/                     # hebrew-page, prepare-python, lazy-memory, pack-game, verify-build
├── tests/                       # Vitest: pages, site scripts, sound, Pyodide, the packed game
├── packaging/                   # PyInstaller spec, icons, Inno Setup, the disk image
├── docs/                        # Screenshots, the GIF, signatures
└── .github/                     # CI, releases, Dependabot, Lighthouse, and HTML checks
```

---

## 🚀 Getting Started

### The desktop game

Download it from the [releases page](https://github.com/nitzanm23/wardspire/releases/latest): a `.dmg` for macOS 12 or later (Apple silicon or Intel), or an installer for Windows 10 or 11.

To run it from the source, you need Python 3.12 or newer. Run these from the repository's folder (the one with this README), in a virtual environment so nothing is installed for the whole computer:

```bash
python3 -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate
pip install -e "./python[dev]"
wardspire
```

| Command                     | Purpose                                                               |
| --------------------------- | --------------------------------------------------------------------- |
| `wardspire`                 | Play in a window (F11 switches full screen)                           |
| `wardspire --fullscreen`    | Play full screen                                                      |
| `wardspire --data <folder>` | Keep the settings and records in another folder, as a new player      |
| `wardspire --self-test`     | A climb and a warden fight played by the bot through the real screens |
| `cd python && pytest`       | Run the Python tests                                                  |

### The engine from a terminal

The rules work on their own, with no window and no pygame. `wardspire-bot` runs them:

```bash
wardspire-bot cast                       # the heroes, the realms, and their wardens
wardspire-bot tower --seed 42            # the first 25 floors a seed makes
wardspire-bot trial rook rimeforge       # the bot as Rook against the Rimeforge Titan
wardspire-bot trials zephyr              # Zephyr against all twelve wardens
wardspire-bot run --hero pip --wardens 3 # a run through three wardens
```

### The website and the web game

Requires Node.js 24 (see `.nvmrc`) or 22.13+:

```bash
npm ci
npm run dev
```

`npm run dev`, `npm run build`, and `npm test` first copy Pyodide from `node_modules` into `public/python/`, download pygame-ce for Pyodide once (checked against its SHA-256), and pack the game. Then open the address Vite prints (usually `http://localhost:5173`), and `/play/` for the game.

| Command           | Purpose                                                         |
| ----------------- | --------------------------------------------------------------- |
| `npm run dev`     | Development server for the product page and the web game        |
| `npm run python`  | Prepare Pyodide and pygame, and pack the game again             |
| `npm test`        | Run the TypeScript tests                                        |
| `npm run check`   | Type check, ESLint, Prettier check, and tests                   |
| `npm run build`   | Type check, production build to `dist/`, and build verification |
| `npm run preview` | Serve the production build                                      |

### The art, the sound, and the pictures

The shipped art is built from the original generated sheets, which are kept outside the repository. The sounds and the music are composed in code. The README's and the website's pictures are taken from the running game, and the Hebrew page's pictures from the game played in Hebrew. All three need ffmpeg:

```bash
pip install -e "./python[assets]"
python python/scripts/build_assets.py <source assets folder>
python python/scripts/build_sounds.py
python python/scripts/capture.py
```

### CI, deployment & releases

Every push and pull request runs [`ci.yml`](.github/workflows/ci.yml) with two jobs. The Python job runs Ruff, mypy, pytest, and the self-test on Python 3.12 and 3.14. The site job runs `npm run check`, the production build with `DEPLOY_BASE=/wardspire/`, `html-validate` on every page, and Lighthouse CI, which fails the run if Accessibility, Best Practices, or SEO drop below 95, if Performance drops below 80 on the median of three runs, or if a page's JavaScript outgrows its budget. Pushes to `main` that pass both publish that same `dist/` folder to GitHub Pages.

A version tag runs [`release.yml`](.github/workflows/release.yml), which builds, self-tests, and packs the app on three runners and publishes a GitHub release. To release, raise the version in `python/pyproject.toml`, `python/src/wardspire/__init__.py`, and `package.json` (a test checks they match), then:

```bash
git tag -s v1.1.1 -m "WardSpire 1.1.1" && git push origin v1.1.1
```

Dependabot opens grouped quarterly updates for npm, pip, and the workflows' actions.

---

## 📸 Screenshots

<table>
  <tr>
    <td width="64%" valign="top"><img src="./docs/screenshots/fight.png" alt="A warden fight: the Volt Hydra in its second phase charges along a lane marked in gold, while Zephyr fights its helpers in a pink-lit arena with four crystal pillars" width="100%" /></td>
    <td width="18%" valign="top"><img src="./docs/screenshots/climb-tall.png" alt="The climb: Rook mid-combo between icy ledges, with six floors chained" width="100%" /></td>
    <td width="18%" valign="top"><img src="./docs/screenshots/relic-tall.png" alt="A relic card after a warden falls: Star reservoir, with the exact energy it would add" width="100%" /></td>
  </tr>
</table>

<details>
  <summary>More views (the title, heroes, trials, a ward breaking, relics, the climb)</summary>
  <br />
  <img src="./docs/screenshots/title.png" alt="The title screen: the cover painting of the spire, the WardSpire mark, and the main menu" width="49%" />
  <img src="./docs/screenshots/heroes.png" alt="Choosing a hero: Moss with its weapon and special, and the six heroes below" width="49%" />
  <img src="./docs/screenshots/trials.png" alt="Trials: the twelve wardens in a grid, with the best times so far" width="49%" />
  <img src="./docs/screenshots/finale.png" alt="A ward breaks: the Volt Hydra falls, with the words Ward broken across the arena" width="49%" />
  <img src="./docs/screenshots/relic.png" alt="Choosing a relic: three cards, each with the exact change it would make" width="49%" />
  <img src="./docs/screenshots/climb.png" alt="The climb in Frostworks, with the score, the floor, and a combo of six floors" width="49%" />
</details>

---

## 🔭 Possible Improvements

- Signing and notarizing the installers with an Apple Developer ID and a Windows code signing certificate, so the first launch needs no extra click.
- A gamepad, so the game plays from the couch, and touch controls that can be moved and resized.
- Hand-made scenic backdrops for the six inner realms, which use their wall textures today, and a theme of its own for each warden.
- A daily run with a shared seed, and an online board of the day's best climbs.
- Caching Pyodide and the game with a service worker, so a second visit works offline.

---

## 🙏 Credits & License

- **Artwork:** The characters, wardens, realms, ledges, and the cover painting are AI-generated artwork from the original prototype of this game, cleaned and laid out by `python/scripts/build_assets.py`. The logo, the mark, and the app icon are my own design.
- **Sounds and music:** Composed in code for this game by `python/scripts/build_sounds.py`, with no recordings or samples.
- **Libraries:** pygame-ce (LGPL 2.1), Pyodide (MPL 2.0, with the one change in `scripts/lazy-memory.mjs` made at build time), PyInstaller (GPL 2.0 with an exception that allows any license for the apps it builds).
- **Fonts:** Grenze, Barlow Semi Condensed, Frank Ruhl Libre, and Heebo (all OFL 1.1). The Hebrew two are cut down to the weights and the Latin and Hebrew letters the game uses. The game ships them with their licenses, and the site self-hosts them with [Fontsource](https://fontsource.org/).
- **Inspiration:** The climb is a tribute to the classic tower-climbing arcade games. WardSpire uses none of their code, art, or sound.
- **License:** My own code is released under the [MIT License](LICENSE). Third-party assets above keep their own terms.

---

## 👤 About Me

<div align="center">

  <h3>NM Dev · Nitzan Mizrachi</h3>

  <p>
    <a href="https://nm-dev.com">
      <img src="https://img.shields.io/badge/Portfolio-Visit-FF5722?style=for-the-badge&logo=google-chrome&logoColor=white" alt="Visit my portfolio" />
    </a>
    <a href="https://www.linkedin.com/in/nitzan-mizrachi/">
      <img src="https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white" alt="Connect on LinkedIn" />
    </a>
    <a href="mailto:nitzanm23@gmail.com">
      <img src="https://img.shields.io/badge/Email-Contact-D14836?style=for-the-badge&logo=gmail&logoColor=white" alt="Contact by email" />
    </a>
    <a href="https://github.com/nitzanm23">
      <img src="https://img.shields.io/badge/GitHub-Profile-181717?style=for-the-badge&logo=github&logoColor=white" alt="View my GitHub profile" />
    </a>
  </p>

  <table align="center">
    <tr>
      <td align="center">
        <img src="./docs/branding/ascii-signature.png" alt="NM Dev ASCII signature" width="250" />
      </td>
      <td align="center">
        <img src="./docs/branding/handwritten-signature.png" alt="Nitzan Mizrachi handwritten signature" width="250" />
      </td>
    </tr>
  </table>

  <p><a href="#top">⬆ Back to top</a></p>

</div>
