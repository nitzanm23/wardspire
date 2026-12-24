"""WardSpire: what differs between the desktop game and the web game.

The game itself is the same Python on both. A `Host` gives it the few things that are not:
where settings are saved, whether a file is already on disk, whether the game may quit, and what
plays the sound.
The desktop host has every file from the start. The web host starts with everything but the
wardens' art, fetches that in the background, and lets the game wait for a file it needs.

Each also says which language the game opens in until the player picks one: the system's on the
desktop, and on the web whatever the page chose (src/play/language.ts).
"""

from __future__ import annotations

import locale
import os
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from ..records import FileStore, MemoryStore, Store
from ..words import Language, language

if TYPE_CHECKING:
    from .audio import Speaker

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def system_language() -> Language:
    """The computer's language: Hebrew for a Hebrew system, English otherwise.

    Windows and macOS keep the display language apart from the locale variables, which a game
    opened from the Start menu or the Dock may not have, so those two are asked first.
    """
    if sys.platform == "win32":
        import ctypes

        # The primary language id of the user's display language. 0x0D is Hebrew
        ui = ctypes.windll.kernel32.GetUserDefaultUILanguage()  # type: ignore[attr-defined]
        return "he" if ui & 0x3FF == 0x0D else "en"
    if sys.platform == "darwin":
        try:
            found = subprocess.run(
                ["defaults", "read", "-g", "AppleLanguages"],
                capture_output=True,
                text=True,
                timeout=2,
                check=False,
            ).stdout
            first = found.strip('()\n "').split(",")[0].strip().strip('"')
            if first:
                return language(first)
        except (OSError, subprocess.SubprocessError):
            pass
    for name in ("LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG"):
        if value := os.environ.get(name):
            return language(value)
    return language(locale.getlocale()[0])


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

    def language(self) -> Language:
        """The language to open in while the setting is "auto"."""
        return system_language()

    def asked_language(self) -> Language | None:
        """A language asked for from outside the game, which is saved as the player's pick."""
        return None

    def use_language(self, lang: Language) -> None:
        """Tell the page the game's language. Nothing to tell on the desktop."""


@dataclass
class TestHost(Host):
    """A host that saves nothing, in English unless told otherwise, for tests and the
    self-test."""

    lang: Language = "en"

    def language(self) -> Language:
        """The language the test asked for."""
        return self.lang


def memory_host(lang: Language = "en") -> Host:
    """A host that saves nothing, for tests and the self-test."""
    return TestHost(store=MemoryStore(), name="test", lang=lang)
