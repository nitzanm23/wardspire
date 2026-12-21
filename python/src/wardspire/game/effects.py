"""WardSpire: particles and trails. Only for the eye, never part of the game's rules.

Particles have their own random generator, so effects never change what the simulation does.
Every list has a limit, so a long combo can't slow the game down.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from random import Random

Color = tuple[int, int, int]

# Shot and impact colors, by weapon or attack style
STYLE_COLORS: dict[str, Color] = {
    "pulse": (91, 229, 225),
    "fire": (255, 150, 80),
    "blade": (226, 232, 246),
    "recall": (255, 196, 120),
    "star": (250, 214, 120),
    "spore": (170, 240, 110),
    "bolt": (150, 214, 255),
    "spark": (100, 240, 255),
    "gear": (240, 176, 80),
    "prism": (196, 150, 255),
    "ember": (255, 110, 70),
    "thorn": (150, 230, 100),
    "tide": (90, 170, 255),
    "frost": (150, 232, 255),
    "solar": (255, 210, 100),
    "clock": (232, 190, 120),
    "aurora": (130, 250, 210),
}


@dataclass
class Particle:
    """A dot that moves, slows, falls a little and fades."""

    x: float
    y: float
    vx: float
    vy: float
    life: float
    total: float
    size: float
    color: Color
    gravity: float = 0


@dataclass
class Label:
    """Text that rises and fades, in world coordinates."""

    x: float
    y: float
    text: str
    color: Color
    life: float = 1.1


class Particles:
    """Bursts of particles and rising labels in screen or world space."""

    def __init__(self, limit: int = 260) -> None:
        self.random = Random(891)
        self.items: list[Particle] = []
        self.labels: list[Label] = []
        self.limit = limit

    def burst(
        self,
        x: float,
        y: float,
        color: Color,
        count: int = 18,
        speed: float = 220,
        gravity: float = 0,
        spread: float = math.tau,
        angle: float = 0,
        size: tuple[float, float] = (1.5, 4.0),
    ) -> None:
        """Throw particles from a point in random directions within a spread."""
        for _ in range(count):
            direction = angle + self.random.uniform(-spread / 2, spread / 2)
            velocity = self.random.uniform(speed * 0.2, speed)
            life = self.random.uniform(0.3, 0.75)
            self.items.append(
                Particle(
                    x,
                    y,
                    math.cos(direction) * velocity,
                    math.sin(direction) * velocity,
                    life,
                    life,
                    self.random.uniform(*size),
                    color,
                    gravity,
                )
            )
        del self.items[: max(0, len(self.items) - self.limit)]

    def label(self, x: float, y: float, text: str, color: Color) -> None:
        """Show a short text that rises from a point, above any label still rising there."""
        for other in self.labels:
            if abs(other.x - x) < 160 and abs(other.y - y) < 28:
                y = other.y - 28
        self.labels.append(Label(x, y, text, color))
        del self.labels[: max(0, len(self.labels) - 6)]

    def update(self, dt: float) -> None:
        """Move and age everything, and drop what has faded."""
        for p in self.items:
            p.life -= dt
            p.vx *= 1 - min(1.0, dt * 2.2)
            p.vy = p.vy * (1 - min(1.0, dt * 2.2)) + p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
        self.items = [p for p in self.items if p.life > 0]
        for label in self.labels:
            label.life -= dt
            label.y -= 38 * dt
        self.labels = [label for label in self.labels if label.life > 0]
