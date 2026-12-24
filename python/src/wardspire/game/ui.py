"""WardSpire: the look of every screen. Colors, type, panels, bars and buttons.

Screens describe what to show and the painter draws it the same way everywhere. Rendered
text and panels are cached, because drawing the same words every frame is the most expensive
thing a menu does, above all in the browser.

Buttons are recorded with their rectangles while a screen draws, and the app checks a click
against them, so a screen never handles the mouse itself.

Hebrew is drawn in its own fonts, reordered for pygame (bidi.py). In Hebrew the menus also read
from the right: with `mirror` on, the painter places everything as if the screen were flipped
(a left edge becomes a right edge, a text's left anchor its right one), while the text itself
reads normally. Screens keep describing their layout from the left, and use `place` and `at`
for what they draw themselves. The world and the in-game meters are never mirrored.
"""

from __future__ import annotations

import math
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

import pygame

from ..bidi import has_hebrew, visual
from ..config import WIDTH
from ..words import say
from .assets import Assets, Bounded

Color = tuple[int, int, int]

# Where an anchor goes when the layout is mirrored
FLIPPED = {
    "topleft": "topright",
    "topright": "topleft",
    "midleft": "midright",
    "midright": "midleft",
    "bottomleft": "bottomright",
    "bottomright": "bottomleft",
}

NIGHT: Color = (11, 16, 38)
DEEP: Color = (20, 28, 60)
LINE: Color = (58, 70, 112)
INK: Color = (231, 235, 247)
MUTED: Color = (152, 162, 196)
GOLD: Color = (244, 180, 60)
TEAL: Color = (79, 224, 207)
DANGER: Color = (255, 98, 112)
HEALTH: Color = (104, 232, 160)
ENERGY: Color = (168, 152, 255)


@dataclass
class Button:
    """A clickable area and the action it stands for."""

    rect: pygame.Rect
    action: str


def mix(a: Color, b: Color, t: float) -> Color:
    """The color a fraction t of the way from a to b."""
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
    )


class Painter:
    """Draws text, panels, bars and buttons in the game's style."""

    def __init__(self, assets: Assets) -> None:
        self.assets = assets
        self.texts: Bounded[tuple[object, ...], pygame.Surface] = Bounded(400)
        self.panels: Bounded[tuple[object, ...], pygame.Surface] = Bounded(80)
        self.buttons: list[Button] = []
        self.cursor = (-1.0, -1.0)
        self.time = 0.0
        # Lay the screen out from the right, for the Hebrew menus
        self.mirror = False

    # --- Mirroring ---

    def at(self, x: float) -> float:
        """A distance from the left edge, from the right edge when mirrored."""
        return WIDTH - x if self.mirror else x

    def place(self, rect: pygame.Rect | tuple[int, int, int, int]) -> pygame.Rect:
        """A rectangle on the screen, flipped across when mirrored."""
        box = pygame.Rect(rect)
        if self.mirror:
            box.x = WIDTH - box.right
        return box

    @contextmanager
    def unmirrored(self) -> Iterator[None]:
        """Draw with coordinates that are already on the screen."""
        mirror, self.mirror = self.mirror, False
        try:
            yield
        finally:
            self.mirror = mirror

    # --- Text ---

    def font(self, text: str, family: str, size: int) -> pygame.font.Font:
        """The font for a text: the Hebrew one of the family when the text has Hebrew."""
        return self.assets.font(f"he-{family}" if has_hebrew(text) else family, size)

    def render(self, text: str, size: int, color: Color, family: str = "body") -> pygame.Surface:
        """A line of text as an image, cached."""
        key = (text, size, color, family)
        font = self.font(text, family, size)
        return self.texts.get_or(key, lambda: font.render(visual(text), True, color))

    def text(
        self,
        surface: pygame.Surface,
        text: str,
        position: tuple[float, float],
        size: int = 22,
        color: Color = INK,
        family: str = "body",
        anchor: str = "topleft",
        shadow: bool = True,
        alpha: int = 255,
    ) -> pygame.Rect:
        """Draw a line of text placed by one of its anchors, such as center or midtop."""
        image = self.render(text, size, color, family)
        if self.mirror:
            anchor = FLIPPED.get(anchor, anchor)
        x = self.at(position[0])
        rect = image.get_rect(**{anchor: (round(x), round(position[1]))})
        if alpha < 255:
            image = image.copy()
            image.set_alpha(alpha)
        if shadow:
            dark = self.render(text, size, (4, 6, 16), family)
            if alpha < 255:
                dark = dark.copy()
                dark.set_alpha(alpha)
            surface.blit(dark, rect.move(0, 2))
        surface.blit(image, rect)
        return rect

    def wrap(self, text: str, size: int, width: int, family: str = "body") -> list[str]:
        """Split text into lines that fit a width."""
        font = self.font(text, family, size)
        lines: list[str] = []
        line = ""
        for word in text.split():
            candidate = f"{line} {word}".strip()
            if font.size(candidate)[0] <= width or not line:
                line = candidate
            else:
                lines.append(line)
                line = word
        return [*lines, line] if line else lines

    def paragraph(
        self,
        surface: pygame.Surface,
        text: str,
        position: tuple[float, float],
        width: int,
        size: int = 20,
        color: Color = MUTED,
        leading: float = 1.35,
    ) -> float:
        """Draw wrapped text, and return the y below its last line."""
        x, y = position
        for line in self.wrap(text, size, width):
            self.text(surface, line, (x, y), size, color, shadow=False)
            y += size * leading
        return y

    def panel(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect | tuple[int, int, int, int],
        fill: tuple[int, int, int, int] = (14, 20, 46, 226),
        border: Color | None = LINE,
        radius: int = 10,
    ) -> pygame.Rect:
        """Draw a rounded, see-through panel."""
        rect = self.place(rect)
        key = (rect.size, fill, border, radius)

        def make() -> pygame.Surface:
            image = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.rect(image, fill, image.get_rect(), border_radius=radius)
            if border:
                pygame.draw.rect(image, border, image.get_rect(), 1, border_radius=radius)
            return image

        surface.blit(self.panels.get_or(key, make), rect)
        return rect

    def bar(
        self,
        surface: pygame.Surface,
        rect: tuple[int, int, int, int],
        value: float,
        color: Color,
        trail: float | None = None,
        back: Color = (30, 36, 70),
    ) -> None:
        """A horizontal meter. The trail shows recent loss in a lighter color. Mirrored, it fills
        from the right."""
        if self.mirror:
            self._bar_from_right(surface, self.place(rect), value, color, back)
            return
        x, y, w, h = rect
        radius = h // 2
        pygame.draw.rect(surface, back, rect, border_radius=radius)
        if trail is not None and trail > value:
            pygame.draw.rect(
                surface,
                mix(color, INK, 0.6),
                (x, y, round(w * min(1, trail)), h),
                border_radius=radius,
            )
        fill = round(w * max(0, min(1, value)))
        if fill:
            pygame.draw.rect(surface, color, (x, y, fill, h), border_radius=radius)
            pygame.draw.line(
                surface, mix(color, INK, 0.45), (x + radius, y + 1), (x + fill - radius, y + 1)
            )

    def _bar_from_right(
        self, surface: pygame.Surface, rect: pygame.Rect, value: float, color: Color, back: Color
    ) -> None:
        radius = rect.height // 2
        pygame.draw.rect(surface, back, rect, border_radius=radius)
        fill = round(rect.width * max(0, min(1, value)))
        if fill:
            pygame.draw.rect(
                surface, color, (rect.right - fill, rect.y, fill, rect.height), border_radius=radius
            )

    def gem(
        self, surface: pygame.Surface, center: tuple[float, float], size: float, color: Color = GOLD
    ) -> None:
        """The brand's diamond, used as a marker and as the focus sign in menus."""
        x, y = self.at(center[0]), center[1]
        points = [(x, y - size), (x + size * 0.8, y), (x, y + size), (x - size * 0.8, y)]
        pygame.draw.polygon(surface, color, points)
        inner = [
            (x, y - size * 0.45),
            (x + size * 0.36, y),
            (x, y + size * 0.45),
            (x - size * 0.36, y),
        ]
        pygame.draw.polygon(surface, NIGHT, inner)

    def button(
        self,
        surface: pygame.Surface,
        rect: tuple[int, int, int, int],
        label: str,
        action: str,
        focused: bool = False,
        accent: Color = GOLD,
        size: int = 24,
        enabled: bool = True,
    ) -> bool:
        """A menu button. Returns whether it is in focus, by keyboard or by the pointer.
        Mirrored, its marker and label start from its right edge."""
        box = self.place(rect)
        hovered = enabled and box.collidepoint(self.cursor)
        active = enabled and (focused or hovered)
        fill = (36, 44, 88, 236) if active else (16, 22, 50, 214)
        color = INK if enabled else (92, 100, 132)
        mirror = self.mirror
        with self.unmirrored():
            self.panel(surface, box, fill, accent if active else LINE, 8)
            if active:
                self.gem(
                    surface, (box.right - 20 if mirror else box.x + 20, box.centery), 7, accent
                )
            inset = 36 if active else 22
            self.text(
                surface,
                label,
                (box.right - inset if mirror else box.x + inset, box.centery),
                size,
                color,
                "strong",
                "midright" if mirror else "midleft",
            )
        if enabled:
            self.buttons.append(Button(box, action))
        return active

    def key_label(self, key: int) -> str:
        """A short readable name for a key, such as Space or Shift."""
        name = pygame.key.name(key)
        names = {
            "left shift": "Shift",
            "right shift": "R Shift",
            "space": "Space",
            "return": "Enter",
        }
        if name in names:
            return names[name]
        return name.upper() if len(name) == 1 else name.title()

    def keycap(
        self, surface: pygame.Surface, label: str, position: tuple[float, float], size: int = 17
    ) -> pygame.Rect:
        """A key drawn as a small cap, for control hints. Mirrored, the position is its right
        edge."""
        image = self.render(label, size, INK, "heavy")
        rect = pygame.Rect(0, 0, max(26, image.get_width() + 14), size + 10)
        if self.mirror:
            rect.midright = (round(self.at(position[0])), round(position[1]))
        else:
            rect.midleft = (round(position[0]), round(position[1]))
        pygame.draw.rect(surface, (10, 14, 32), rect.move(0, 2), border_radius=5)
        pygame.draw.rect(surface, (44, 54, 96), rect, border_radius=5)
        pygame.draw.rect(surface, (88, 100, 150), rect, 1, border_radius=5)
        surface.blit(image, image.get_rect(center=rect.center))
        return rect

    def hint(
        self, surface: pygame.Surface, items: list[tuple[str, str]], center: tuple[float, float]
    ) -> None:
        """A row of key caps with what they do, centered on a point."""
        widths = []
        for key, label in items:
            cap = max(26, self.render(key, 17, INK, "heavy").get_width() + 14)
            widths.append(cap + 8 + self.render(label, 18, MUTED).get_width())
        x = center[0] - (sum(widths) + 26 * (len(items) - 1)) / 2
        mirror = self.mirror
        for (key, label), width in zip(items, widths, strict=True):
            box = self.keycap(surface, key, (x, center[1]))
            # The label follows its key in reading order: on its right, or mirrored on its left
            with self.unmirrored():
                if mirror:
                    self.text(surface, label, (box.x - 8, center[1]), 18, MUTED, anchor="midright")
                else:
                    self.text(
                        surface, label, (box.right + 8, center[1]), 18, MUTED, anchor="midleft"
                    )
            x += width + 26

    def code_mark(self, surface: pygame.Surface, rect: pygame.Rect, color: Color) -> None:
        """The NM Dev mark, </>, drawn from lines like the one on the websites."""
        x, y, w, h = rect
        width = max(2, round(h / 9))
        pygame.draw.lines(
            surface,
            color,
            False,
            [(x + w * 0.3, y + h * 0.25), (x + w * 0.05, y + h * 0.5), (x + w * 0.3, y + h * 0.75)],
            width,
        )
        pygame.draw.lines(
            surface,
            color,
            False,
            [(x + w * 0.7, y + h * 0.25), (x + w * 0.95, y + h * 0.5), (x + w * 0.7, y + h * 0.75)],
            width,
        )
        pygame.draw.line(
            surface, color, (x + w * 0.6, y + h * 0.12), (x + w * 0.4, y + h * 0.88), width
        )

    def credit(self, surface: pygame.Surface, right: float, middle: float, version: str) -> None:
        """The version and the credit line, with the NM Dev mark, ending at a right edge.
        Mirrored, it starts at the left edge and reads from the right, ending with the name."""
        lead = self.render(say("credit", version=version), 16, MUTED)
        name = self.render("NM Dev", 16, INK, "strong")
        mark = 18
        if self.mirror:
            x = round(self.at(right))
            self.code_mark(surface, pygame.Rect(x, round(middle - mark / 2), mark, mark), INK)
            surface.blit(name, name.get_rect(midleft=(x + mark + 4, middle)))
            # The lead's own trailing space sits on its left once it is reordered
            surface.blit(lead, lead.get_rect(midleft=(x + mark + 4 + name.get_width(), middle)))
            return
        x = round(right - lead.get_width() - mark - 4 - name.get_width())
        surface.blit(lead, lead.get_rect(midleft=(x, middle)))
        x += lead.get_width()
        self.code_mark(surface, pygame.Rect(x, round(middle - mark / 2), mark, mark), INK)
        surface.blit(name, name.get_rect(midleft=(x + mark + 4, middle)))

    def pulse(self, speed: float = 3.0) -> float:
        """A value going smoothly from 0 to 1 and back, for things that breathe."""
        return 0.5 + 0.5 * math.sin(self.time * speed)
