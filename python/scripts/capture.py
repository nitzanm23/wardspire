"""WardSpire: screenshots, the README's GIF and the website's pictures, from the real game.

Every picture is drawn by the game itself, off screen, while the bot plays fixed runs, so the
pictures always match the current game. Run it from the python folder:
    python scripts/capture.py

Writes docs/screenshots/*.png, docs/demo.gif and public/screens/**/*.webp at the repository's
root, and the Hebrew page's pictures to public/screens/he/, played in Hebrew. The GIF needs ffmpeg.
"""

from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from PIL import Image

from wardspire.autopilot import Pilot
from wardspire.config import WARDENS
from wardspire.desktop import instant_frames
from wardspire.expedition import Expedition
from wardspire.game.app import App
from wardspire.game.assets import ASSETS
from wardspire.game.host import memory_host
from wardspire.records import Records
from wardspire.words import Language

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "screenshots"
SITE = ROOT / "public" / "screens"


class Patient(Pilot):
    """The bot, but it leaves the relic choice to the screen, so the screen can be pictured."""

    def next(self, run: Expedition) -> tuple[int, bool, bool, bool, bool, int]:
        """The bot's input, or none while a relic waits to be chosen."""
        if run.phase == "reward":
            return (0, False, False, False, False, 0)
        return super().next(run)


class Camera:
    """Plays the game off screen and takes pictures of it."""

    def __init__(self, lang: Language = "en") -> None:
        self.lang = lang
        self.app = App(memory_host(lang), pilot=True)
        # Records make the menus look lived in, as they do for a returning player
        self.app.records = Records(best_score=48210, best_floor=131, runs=14, summits=1)
        self.app.records.defeated = [i < 7 for i in range(WARDENS)]
        self.app.records.reached = [3, 5, 7, 2, 4, 6]
        self.app.records.trial_times = [41.2, 0, 52.8, 0, 0, 63.1, 0, 0, 0, 0, 0, 0]

    def frames(self, count: int) -> None:
        """Let the game run for a number of frames."""
        asyncio.run(self.app.loop(instant_frames(), self.app.frames + count))

    def until(self, done: Callable[[], bool], limit: int = 60 * 600) -> None:
        """Run until a condition holds, a frame at a time."""
        for _ in range(limit):
            if done():
                return
            self.frames(1)
        raise RuntimeError("The moment never came")

    def run(self, hero: int, seed: int, trial: int | None = None) -> None:
        """Start a fixed run with the bot."""
        app = self.app
        app.hero = hero
        app.start(trial)
        app.run = Expedition(seed=seed, hero_index=hero, trial=trial)
        app.pilot = Pilot()

    def tall(self, name: str, center: float) -> None:
        """Save a 9:16 slice of the screen around a point, for the README's narrow columns."""
        if self.lang != "en":
            return
        raw = pygame.image.tobytes(self.app.screen, "RGB")
        image = Image.frombytes("RGB", self.app.screen.get_size(), raw)
        left = round(min(max(center - 202, 0), image.width - 405))
        image.crop((left, 0, left + 405, image.height)).save(DOCS / f"{name}-tall.png")

    def shot(self, name: str, site: bool = False, docs: bool = True) -> Image.Image:
        """Save what is on the screen now. The README shows the English game only."""
        raw = pygame.image.tobytes(self.app.screen, "RGB")
        image = Image.frombytes("RGB", self.app.screen.get_size(), raw)
        if docs and self.lang == "en":
            image.save(DOCS / f"{name}.png", optimize=True)
        if site:
            folder = SITE if self.lang == "en" else SITE / self.lang
            folder.mkdir(parents=True, exist_ok=True)
            image.save(folder / f"{name}.webp", quality=82, method=6)
        return image


def portraits() -> None:
    """The heroes' and wardens' portraits for the website, as WebP."""
    for group in ("hero", "warden"):
        folder = SITE / f"{group}es" if group == "hero" else SITE / f"{group}s"
        folder.mkdir(parents=True, exist_ok=True)
        for path in sorted((ASSETS / "portraits").glob(f"{group}-*.png")):
            Image.open(path).save(folder / f"{path.stem}.webp", quality=88, method=6)


def ffmpeg(*args: str) -> None:
    """Run ffmpeg quietly, overwriting its output."""
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


def gif(camera: Camera) -> None:
    """A short GIF of a climb into a warden fight, 640 pixels wide, at 12 frames a second."""
    folder = Path(tempfile.mkdtemp())
    count = 0

    def keep(frames: int, step: int = 5) -> None:
        nonlocal count
        for _ in range(frames):
            camera.frames(step)
            raw = pygame.image.tobytes(camera.app.screen, "RGB")
            image = Image.frombytes("RGB", (960, 720), raw).resize((640, 480), Image.LANCZOS)
            image.save(folder / f"{count:04d}.png")
            count += 1

    camera.run(hero=0, seed=11)
    camera.frames(30)
    keep(24)
    camera.run(hero=0, seed=11, trial=0)
    camera.until(lambda: camera.app.run.arena is not None and camera.app.run.arena.intro < 1.2)
    keep(90)
    palette = folder / "palette.png"
    frames = ("-framerate", "12", "-i", str(folder / "%04d.png"))
    ffmpeg(*frames, "-vf", "palettegen=max_colors=96:stats_mode=diff", str(palette))
    dither = "paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle"
    ffmpeg(*frames, "-i", str(palette), "-lavfi", dither, str(ROOT / "docs" / "demo.gif"))
    shutil.rmtree(folder)


def scenes(lang: Language) -> None:
    """Play the fixed runs in a language and picture them."""
    camera = Camera(lang)
    app = camera.app

    camera.frames(20)
    camera.shot("title")
    app.go("heroes", "begin")
    app.hero = 4
    camera.frames(140)
    camera.shot("heroes", site=True)
    app.go("trials", "trial:9")
    camera.frames(30)
    camera.shot("trials", site=True)

    camera.run(hero=2, seed=7)
    camera.until(lambda: app.run.combo.floors >= 6)
    camera.shot("climb", site=True)
    camera.tall("climb", app.run.player.x + 15)
    camera.until(lambda: app.run.highest_floor >= 22)
    camera.shot("gate", site=True, docs=False)

    camera.run(hero=5, seed=3, trial=9)
    app.run.arena.stage = 6  # type: ignore[union-attr]
    camera.until(lambda: app.run.arena is not None and app.run.arena.phase >= 2)
    camera.until(lambda: any(h.style == "beam" for h in app.run.arena.hazards))  # type: ignore[union-attr]
    camera.frames(20)
    camera.shot("fight", site=True)
    camera.until(lambda: app.run.arena is not None and app.run.arena.won)
    camera.frames(85)
    camera.shot("finale", site=True)

    camera.run(hero=3, seed=5)
    app.pilot = Patient()
    camera.until(lambda: app.run.phase == "reward")
    app.pilot = None
    app.go("reward", "relic:1")
    camera.frames(30)
    camera.shot("relic", site=True)
    camera.tall("relic", 480)


def main() -> None:
    """Take every picture."""
    DOCS.mkdir(parents=True, exist_ok=True)
    SITE.mkdir(parents=True, exist_ok=True)
    scenes("en")
    scenes("he")
    portraits()
    gif(Camera())
    print("Pictures written to docs/ and public/screens/")


if __name__ == "__main__":
    main()
