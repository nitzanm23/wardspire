"""WardSpire: what differs between the desktop game and the web game.

The game itself is the same Python on both. A `Host` gives it the few things that are not:
where settings are saved, whether a file is already on disk, whether the game may quit, and what
plays the sound.
The desktop host has every file from the start. The web host starts with everything but the
wardens' art, fetches that in the background, and lets the game wait for a file it needs.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from ..records import FileStore, MemoryStore, Store

if TYPE_CHECKING:
    from .audio import Speaker

ASSETS = Path(__file__).resolve().parents[1] / "assets"


@dataclass
class Host:
    """The desktop host, and the base for the others."""

    store: Store = field(default_factory=FileStore)
    can_quit: bool = True
    name: str = "desktop"
    found: set[Path] = field(default_factory=set, repr=False)

    def missing(self, paths: Iterable[Path]) -> list[Path]:
        """The files in paths that are not on disk yet. A file once found is not checked again."""
        missing = []
        for path in paths:
            if path in self.found:
                continue
            if path.exists():
                self.found.add(path)
            else:
                missing.append(path)
        return missing

    def request(self, paths: Iterable[Path]) -> None:
        """Ask for files to be fetched first. The desktop has them all already."""

    def progress(self) -> float:
        """How much of the background download is done, from 0 to 1."""
        return 1.0

    def touch(self) -> dict[str, bool]:
        """Actions held on a touch screen's controls, by action name. None on the desktop."""
        return {}

    def pause_requested(self) -> bool:
        """Whether the touch controls' pause button was pressed since the last frame."""
        return False

    def show_state(self, state: str) -> None:
        """Tell the page which screen is showing, so it shows touch controls only in play."""

    def speaker(self) -> Speaker | None:
        """What plays the sound, or None for pygame's mixer."""
        return None


def memory_host() -> Host:
    """A host that saves nothing, for tests and the self-test."""
    return Host(store=MemoryStore(), name="test")
