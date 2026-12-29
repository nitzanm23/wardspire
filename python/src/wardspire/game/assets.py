"""Loading art and fonts, and keeping what was already prepared.

Everything is loaded the first time it is needed and kept in bounded caches, so a long session
uses the same memory as a short one. Actor frames come from atlases that the asset script
already cleaned and laid out on fixed canvases, with the feet at the bottom center of each.
Scaled frames are cached by a rounded scale, so a frame shrinking with depth doesn't fill the
cache with nearly identical copies.
"""

from __future__ import annotations

import json
from collections import OrderedDict
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

import pygame

from ..animation import Direction, cell
from ..config import WARDENS
from .host import ASSETS, Host

Color = tuple[int, int, int]
GROUPS = ("hero", "warden", "helper")
FONT_FILES = {
    "display": "Grenze-Black.ttf",
    "title": "Grenze-Bold.ttf",
    "body": "BarlowSemiCondensed-Medium.ttf",
    "strong": "BarlowSemiCondensed-SemiBold.ttf",
    "heavy": "BarlowSemiCondensed-Bold.ttf",
    # Hebrew, for any text with Hebrew in it: Frank Ruhl Libre for Grenze, Heebo for Barlow.
    # Both are cut down to Latin and Hebrew, at the weights the game uses.
    "he-display": "FrankRuhlLibre-Black.ttf",
    "he-title": "FrankRuhlLibre-Bold.ttf",
    "he-body": "Heebo-Medium.ttf",
    "he-strong": "Heebo-SemiBold.ttf",
    "he-heavy": "Heebo-Bold.ttf",
}
# Every sound in assets/sounds, by its file name. scripts/build_sounds.py composes them.
SOUNDS = sorted(path.stem for path in (ASSETS / "sounds").glob("*.ogg"))


def actor_path(group: str, index: int) -> Path:
    """The atlas file of an actor."""
    return ASSETS / "actors" / f"{group}-{index:02d}.png"


def warden_paths() -> list[Path]:
    """The wardens' atlases, the large files the web game fetches after it starts."""
    return [actor_path("warden", i) for i in range(WARDENS)]


class Bounded[K, V](OrderedDict[K, V]):
    """A dictionary that forgets the least recently used entry past a size."""

    def __init__(self, size: int) -> None:
        super().__init__()
        self.size = size

    def get_or(self, key: K, make: Callable[[], V]) -> V:
        """The value for key, made by calling make() when it is missing."""
        if key in self:
            self.move_to_end(key)
            return self[key]
        value = make()
        self[key] = value
        if len(self) > self.size:
            self.popitem(last=False)
        return value


class Assets:
    """The game's art and fonts."""

    def __init__(self, host: Host) -> None:
        self.host = host
        manifest = json.loads((ASSETS / "actors" / "actors.json").read_text())
        self.canvas = {(a["group"], a["index"]): a["canvas"] for a in manifest["actors"]}
        self.atlases: Bounded[tuple[str, int], pygame.Surface] = Bounded(8)
        self.frames: Bounded[tuple[object, ...], pygame.Surface] = Bounded(900)
        self.backdrops: Bounded[tuple[int, bool], pygame.Surface] = Bounded(4)
        self.ledge_strips = [
            pygame.image.load(ASSETS / "ledges" / f"ledge-{i:02d}.png").convert_alpha()
            for i in range(WARDENS)
        ]
        self.cover = pygame.image.load(ASSETS / "images" / "cover.jpg").convert()
        self.covers: dict[str, pygame.Surface] = {}
        self.fonts: dict[tuple[str, int], pygame.font.Font] = {}

    # --- Fonts ---
    def font(self, family: str, size: int) -> pygame.font.Font:
        """A font by family name and pixel size."""
        key = (family, size)
        if key not in self.fonts:
            self.fonts[key] = pygame.font.Font(ASSETS / "fonts" / FONT_FILES[family], size)
        return self.fonts[key]

    # --- Scenes ---
    def backdrop(self, realm: int, shade: pygame.Surface | None = None) -> pygame.Surface:
        """A realm's painted backdrop, a little larger than the screen for parallax.

        A shade, when given, is drawn into the backdrop once, so the screen doesn't blend a
        full-screen layer every frame.
        """

        def load() -> pygame.Surface:
            image = pygame.image.load(ASSETS / "realms" / f"realm-{realm:02d}.jpg").convert()
            if shade is not None:
                image.blit(shade, (0, 0))
            return image

        return self.backdrops.get_or((realm, shade is not None), load)

    @lru_cache(maxsize=160)  # noqa: B019 - one Assets lives for the whole game
    def ledge(self, realm: int, width: int, height: int) -> pygame.Surface:
        """A ledge of any width: the strip's two ends, with its middle repeated between them."""
        strip = self.ledge_strips[realm]
        if strip.get_height() != height:
            ratio = height / strip.get_height()
            strip = pygame.transform.smoothscale(strip, (round(strip.get_width() * ratio), height))
        cap = min(26, width // 3, strip.get_width() // 4)
        middle = strip.subsurface((cap, 0, strip.get_width() - 2 * cap, height))
        result = pygame.Surface((width, height), pygame.SRCALPHA)
        for x in range(cap, width - cap, middle.get_width()):
            result.blit(middle, (x, 0), (0, 0, min(middle.get_width(), width - cap - x), height))
        result.blit(strip, (0, 0), (0, 0, cap, height))
        result.blit(strip, (width - cap, 0), (strip.get_width() - cap, 0, cap, height))
        return result

    # --- Actors ---
    def ready(self, group: str, index: int) -> bool:
        """Whether an actor's atlas is on disk. On the web, wardens arrive after the start."""
        return not self.host.missing([actor_path(group, index)])

    def atlas(self, group: str, index: int) -> pygame.Surface:
        """An actor's whole atlas."""

        def load() -> pygame.Surface:
            return pygame.image.load(actor_path(group, index)).convert_alpha()

        return self.atlases.get_or((group, index), load)

    def frame(
        self,
        group: str,
        index: int,
        clip: str,
        direction: Direction,
        time: float = 0,
        progress: float | None = None,
        scale: float = 1.0,
        flash: bool = False,
    ) -> pygame.Surface:
        """One frame of an animation clip, facing a direction, scaled, and maybe flashing.

        Its feet are at the bottom center, so it is drawn with its midbottom on the ground.
        """
        row, column, mirror = cell(clip, direction, time, progress)
        scale = max(0.1, round(scale * 20) / 20)
        key = (group, index, row, column, mirror, scale, flash)

        def make() -> pygame.Surface:
            size = self.canvas[group, index]
            image = self.atlas(group, index).subsurface((column * size, row * size, size, size))
            if scale != 1.0:
                image = pygame.transform.smoothscale(
                    image, (max(1, round(size * scale)), max(1, round(size * scale)))
                )
            if mirror:
                image = pygame.transform.flip(image, True, False)
            if flash:
                # Lighten the figure's own color only. Clear pixels stay clear.
                image = image.copy()
                image.fill((120, 120, 120), special_flags=pygame.BLEND_RGB_ADD)
            return image

        return self.frames.get_or(key, make)

    @lru_cache(maxsize=40)  # noqa: B019 - one Assets lives for the whole game
    def portrait(self, group: str, index: int, height: int) -> pygame.Surface:
        """An actor's idle pose, trimmed to its figure and scaled to a height.

        Portraits are small files of their own, so a menu of twelve wardens doesn't load
        twelve whole atlases.
        """
        image = pygame.image.load(ASSETS / "portraits" / f"{group}-{index:02d}.png")
        image = image.convert_alpha()
        ratio = height / image.get_height()
        return pygame.transform.smoothscale(
            image, (max(1, round(image.get_width() * ratio)), height)
        )

    @staticmethod
    @lru_cache(maxsize=128)
    def glow(radius: int, color: Color, strength: int = 70) -> pygame.Surface:
        """A soft round light, meant to be drawn with additive blending."""
        image = pygame.Surface((radius * 2, radius * 2))
        for r in range(radius, 0, -2):
            light = strength * (1 - r / radius) ** 1.7 / 255
            pygame.draw.circle(image, tuple(round(c * light) for c in color), (radius, radius), r)
        return image
