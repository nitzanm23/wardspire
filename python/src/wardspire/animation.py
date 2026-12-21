"""WardSpire: which drawing of a character to show, and when an attack lets go.

Every character has one sheet of 8 columns and 6 rows. Rows 0, 1 and 2 are the front, back and
side views of moving, and rows 3, 4 and 5 the same three views of fighting. The left view is
the right view flipped. The columns hold the poses:

    column    moving rows          fighting rows
    0, 1      two idle breaths     attack windup, attack release
    2         run stride 1         attack recovery
    3, 4, 5   run strides 2 to 4   special windup, release, recovery
    6         in the air           hurt
    7         dashing              defeated

ActionClock times an attack in simulation time. Its release marker is when the shot leaves, so
the pose on screen and the damage in the game happen at the same moment, at any frame rate.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Direction = Literal["south", "north", "east", "west"]

# Each clip: whether it is on the fighting rows, its columns, and its frames per second
CLIPS: dict[str, tuple[bool, tuple[int, ...], float]] = {
    "idle": (False, (0, 1), 3),
    "run": (False, (2, 3, 4, 5), 11),
    "jump": (False, (6,), 1),
    "dash": (False, (7,), 1),
    "attack": (True, (0, 1, 2), 12),
    "special": (True, (3, 4, 5), 7.5),
    "hurt": (True, (6,), 1),
    "defeat": (True, (7,), 1),
}
ROWS: dict[Direction, int] = {"south": 0, "north": 1, "east": 2, "west": 2}


def facing(dx: float, dz: float, previous: Direction = "south") -> Direction:
    """The view that faces a direction on the arena floor, keeping the last one when still.

    Positive dz points away from the camera, so moving that way shows the character's back.
    Diagonals take the nearer axis, with a small bias toward the side views.
    """
    if abs(dx) + abs(dz) < 0.01:
        return previous
    if abs(dz) > abs(dx) * 1.15:
        return "north" if dz > 0 else "south"
    return "east" if dx >= 0 else "west"


def cell(
    clip: str, direction: Direction, time: float = 0, progress: float | None = None
) -> tuple[int, int, bool]:
    """The row, the column and whether to flip, for a clip at a time or at an action's progress.

    Looping clips pick their frame from the time. Attacks pass their progress from 0 to 1, so
    the windup, release and recovery poses follow the ActionClock.
    """
    fighting, frames, fps = CLIPS[clip]
    if progress is not None:
        index = min(len(frames) - 1, max(0, int(progress * len(frames))))
    else:
        index = int(time * fps) % len(frames)
    row = ROWS[direction] + (3 if fighting else 0)
    return row, frames[index], direction == "west"


@dataclass
class ActionClock:
    """An attack in progress: its kind, how long it has run, and when it releases."""

    kind: str = ""
    elapsed: float = 0
    duration: float = 0.24
    release: float = 0.08
    fired: bool = False

    @property
    def active(self) -> bool:
        """Whether an action is still playing."""
        return bool(self.kind) and self.elapsed < self.duration

    @property
    def progress(self) -> float:
        """How far the pose has come, from 0 to 1, with the release at one third."""
        if self.elapsed < self.release:
            return self.elapsed / max(1e-9, self.release) / 3
        recovery = self.duration - self.release
        return min(1.0, 1 / 3 + (self.elapsed - self.release) / max(1e-9, recovery) * 2 / 3)

    def start(self, kind: str, duration: float, release: float) -> None:
        """Begin an action that lasts duration seconds and releases after release seconds."""
        self.kind, self.elapsed, self.duration = kind, 0.0, duration
        self.release, self.fired = release, False

    def tick(self, dt: float) -> bool:
        """Advance the action, and return True on the one step that crosses the release."""
        if not self.active:
            return False
        self.elapsed = min(self.duration, self.elapsed + dt)
        if not self.fired and self.elapsed + 1e-9 >= self.release:
            self.fired = True
            return True
        return False
