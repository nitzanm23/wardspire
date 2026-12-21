"""WardSpire: the tower, one floor at a time, always reachable.

Floors come in groups of six, each group with its own pattern: a sweep across the tower, a
switchback, rising terraces or a scatter. They get narrower and farther apart as the climb goes
on. Every 25th floor is a wide gate where a warden waits.

Each new floor is placed within reach of the one below for a jump from standing still, with a
margin. A running jump reaches farther, so a floor is never out of reach for a player who
stands on the one below it first.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from random import Random

from .config import (
    AIR_ACCELERATION,
    BASE_Y,
    FLOORS_PER_WARDEN,
    GRAVITY,
    JUMP_SPEED,
    RUN_SPEED,
    WIDTH,
)


@dataclass
class Platform:
    """One floor of the tower. Its y is the top surface, and positive y points down."""

    x: float
    y: float
    width: float
    number: int
    gate: bool = False
    shard: bool = False
    collected: bool = False

    @property
    def center(self) -> float:
        """The middle of the floor, across the tower."""
        return self.x + self.width / 2


def rest_jump_reach(gap: float) -> float:
    """How far across a jump from standing still travels before landing gap units higher.

    The climber accelerates in the air from the moment of the jump, so the reach is the
    distance covered by then, less a margin for timing.
    """
    discriminant = JUMP_SPEED**2 - 2 * GRAVITY * gap
    if discriminant < 0:
        return 0.0
    time = (JUMP_SPEED + math.sqrt(discriminant)) / GRAVITY
    accelerate_for = min(time, RUN_SPEED / AIR_ACCELERATION)
    distance = AIR_ACCELERATION * accelerate_for**2 / 2
    distance += RUN_SPEED * max(0.0, time - accelerate_for)
    return max(0.0, distance - 24)


def required_travel(source: Platform, target: Platform) -> float:
    """The distance across from a safe spot on source to a safe spot on target."""
    margin = 25
    return max(
        0.0,
        target.x + margin - (source.x + source.width - margin),
        source.x + margin - (target.x + target.width - margin),
    )


class TowerGenerator:
    """Makes the floors of one run from its seed, so the same seed gives the same tower."""

    PATTERNS = ("sweep", "switchback", "terraces", "scatter")

    def __init__(self, seed: int | None) -> None:
        self.random = Random(seed)
        self.last = Platform(0, BASE_Y, WIDTH, 0, gate=True)
        self.direction = self.random.choice((-1, 1))
        self.pattern = "sweep"
        self.group = -1

    def next(self) -> Platform:
        """The floor above the last one."""
        n = self.last.number + 1
        difficulty = min(1.0, n / 180)
        group = (n - 1) // 6
        if group != self.group:
            self.group = group
            self.pattern = self.random.choice([p for p in self.PATTERNS if p != self.pattern])
        gap = self.random.uniform(78 + 10 * difficulty, 88 + 17 * difficulty)
        if n % FLOORS_PER_WARDEN == 0:
            platform = Platform(20, self.last.y - gap, WIDTH - 40, n, gate=True)
        else:
            width = self.random.randrange(
                round(215 - 105 * difficulty), round(290 - 135 * difficulty)
            )
            center = self._center(n)
            reach = rest_jump_reach(gap)
            # The floor's left edge, kept where a standing jump from the last floor lands safely
            low = self.last.x + 50 - reach - width
            high = self.last.x + self.last.width - 50 + reach
            x = max(24.0, low, min(WIDTH - width - 24.0, high, center - width / 2))
            platform = Platform(x, self.last.y - gap, width, n, shard=n % 3 == 0)
            if x < 90 or x + width > WIDTH - 90:
                self.direction *= -1
        self.last = platform
        return platform

    def _center(self, n: int) -> float:
        """Where the pattern would put the middle of floor n, before the reach limit."""
        if self.last.gate:
            return self.random.uniform(150, WIDTH - 150)
        if self.pattern == "switchback":
            return self.last.center + (1 if n % 2 else -1) * self.random.uniform(180, 310)
        if self.pattern == "terraces":
            return self.last.center + self.direction * self.random.uniform(70, 170)
        if self.pattern == "scatter":
            return self.random.uniform(70, WIDTH - 70)
        return self.last.center + self.direction * self.random.uniform(160, 280)
