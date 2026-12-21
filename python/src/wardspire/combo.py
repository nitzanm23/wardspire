"""WardSpire: the climbing combo.

A combo jump lands at least two floors above the floor it left, on a floor never reached
before. Each one adds floors to the chain and raises the multiplier, and the next has to land
within three seconds. Three in a row start Overdrive. A jump that climbs less, or lands on an
old floor, banks the chain. Walls only turn the climber around, so bouncing off them can't
build a combo on its own.
"""

from __future__ import annotations

from dataclasses import dataclass

from .config import COMBO_WINDOW


@dataclass
class Combo:
    """The chain in progress, and the run's best and banked points."""

    jumps: int = 0
    floors: int = 0
    timer: float = 0
    best: int = 0
    bonus: int = 0
    last_banked: int = 0
    bank_flash: float = 0

    @property
    def active(self) -> bool:
        """Whether a chain is going."""
        return self.jumps > 0

    @property
    def multiplier(self) -> int:
        """The points multiplier, one more for every jump in the chain, up to 8."""
        return min(8, 1 + self.jumps)

    @property
    def overdrive(self) -> bool:
        """Three combo jumps in a row."""
        return self.jumps >= 3

    def tick(self, dt: float) -> bool:
        """Run the chain's timer, and return True on the step it runs out and banks."""
        self.bank_flash = max(0.0, self.bank_flash - dt)
        if not self.active:
            return False
        self.timer = max(0.0, self.timer - dt)
        if self.timer == 0:
            self.finish()
            return True
        return False

    def land(self, climbed: int, fresh: bool) -> bool:
        """Count a landing that climbed this many floors, and return whether it was a combo."""
        if climbed < 2 or not fresh:
            self.finish()
            return False
        if not self.active:
            self.last_banked = 0
        self.jumps += 1
        self.floors += climbed
        self.timer = COMBO_WINDOW
        self.best = max(self.best, self.floors)
        points = climbed * 20 * self.multiplier
        self.bonus += points
        self.last_banked += points
        return True

    def finish(self) -> None:
        """Bank the chain."""
        if self.active:
            self.bank_flash = 1.4
        self.jumps = self.floors = 0
        self.timer = 0
