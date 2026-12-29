"""Settings and records, and how they are saved.

Both are plain dataclasses turned into JSON. Reading never fails: a missing, damaged, or older
value falls back to its default one field at a time, so one bad field can't erase the rest.
Where the text is kept is up to a `Store`. The desktop game keeps files in the user's data
folder and the web game keeps localStorage entries, under keys such as `wardspire:records:v1`.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
    from _typeshed import DataclassInstance

from .catalog import HEROES
from .config import WARDENS
from .words import say

# Actions the player can bind to a key. Their names on screen are words.py's action_ keys.
ACTIONS = ("left", "right", "up", "down", "jump", "attack", "special", "dash")
# The language setting: "auto" follows the system or the browser until the player picks one.
LANGUAGE_CHOICES = ("auto", "en", "he")
# pygame key codes, written out so this module does not import pygame.
KEY_CODES = {
    "a": 97,
    "d": 100,
    "w": 119,
    "s": 115,
    "j": 106,
    "k": 107,
    "l": 108,
    "z": 122,
    "x": 120,
    "c": 99,
    "space": 32,
    "left": 1073741904,
    "right": 1073741903,
    "up": 1073741906,
    "down": 1073741905,
    "lshift": 1073742049,
}
LAYOUTS: dict[str, dict[str, int]] = {
    "keyboard": {
        "left": KEY_CODES["a"],
        "right": KEY_CODES["d"],
        "up": KEY_CODES["w"],
        "down": KEY_CODES["s"],
        "jump": KEY_CODES["space"],
        "attack": KEY_CODES["j"],
        "special": KEY_CODES["k"],
        "dash": KEY_CODES["l"],
    },
    "arrows": {
        "left": KEY_CODES["left"],
        "right": KEY_CODES["right"],
        "up": KEY_CODES["up"],
        "down": KEY_CODES["down"],
        "jump": KEY_CODES["z"],
        "attack": KEY_CODES["x"],
        "special": KEY_CODES["c"],
        "dash": KEY_CODES["lshift"],
    },
}
# Keys the game keeps for itself: pause and back, confirm, and mute.
RESERVED = frozenset({27, 13, 109, 9})

SETTINGS_KEY = "wardspire:settings:v1"
RECORDS_KEY = "wardspire:records:v1"


class Store(Protocol):
    """Somewhere to keep short texts by key."""

    def read(self, key: str) -> str | None:
        """The text saved under a key, or None."""

    def write(self, key: str, text: str) -> None:
        """Save a text under a key."""


class MemoryStore:
    """A store that keeps texts only while the game runs. Used by tests and the self-test."""

    def __init__(self) -> None:
        self.texts: dict[str, str] = {}

    def read(self, key: str) -> str | None:
        """The text saved under a key, or None."""
        return self.texts.get(key)

    def write(self, key: str, text: str) -> None:
        """Save a text under a key."""
        self.texts[key] = text


class FileStore:
    """A store with one JSON file per key, in the user's data folder."""

    def __init__(self, folder: Path | None = None) -> None:
        self.folder = folder or data_folder()

    def _path(self, key: str) -> Path:
        return self.folder / (key.replace(":", "-") + ".json")

    def read(self, key: str) -> str | None:
        """The text saved under a key, or None when there is none or it can't be read."""
        try:
            return self._path(key).read_text(encoding="utf-8")
        except OSError:
            return None

    def write(self, key: str, text: str) -> None:
        """Save a text under a key. A full disk or a read-only folder loses it quietly."""
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            temporary = self._path(key).with_suffix(".tmp")
            temporary.write_text(text, encoding="utf-8")
            temporary.replace(self._path(key))
        except OSError:
            pass


def data_folder() -> Path:
    """The folder for saved data, by the usual rule of each operating system."""
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home())) / "WardSpire"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "WardSpire"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "wardspire"


@dataclass
class Settings:
    """The player's choices: sound, motion, keys, and language."""

    volume: float = 0.8
    music: float = 0.6
    muted: bool = False
    reduced_motion: bool = False
    layout: str = "keyboard"
    keys: dict[str, int] = field(default_factory=lambda: dict(LAYOUTS["keyboard"]))
    language: str = "auto"

    def use_layout(self, name: str) -> None:
        """Replace every binding with one of the ready layouts."""
        self.layout = name
        self.keys = dict(LAYOUTS[name])

    def bind(self, action: str, key: int) -> bool:
        """Bind a key to an action. A key already in use swaps with the old one.

        Returns False, and changes nothing, for a reserved key.
        """
        if key in RESERVED or action not in ACTIONS:
            return False
        for other, code in self.keys.items():
            if code == key and other != action:
                self.keys[other] = self.keys[action]
        self.keys[action] = key
        self.layout = "custom"
        return True


@dataclass
class Records:
    """What the player has done so far."""

    best_score: int = 0
    best_floor: int = 0
    runs: int = 0
    summits: int = 0
    # The highest realm each hero reached, by hero.
    reached: list[int] = field(default_factory=lambda: [0] * len(HEROES))
    # Every warden ever defeated, by realm, and the fastest trial against each, in seconds.
    defeated: list[bool] = field(default_factory=lambda: [False] * WARDENS)
    trial_times: list[float] = field(default_factory=lambda: [0.0] * WARDENS)

    def finish_run(
        self, hero: int, score: int, floor: int, realms: list[int], summit: bool
    ) -> list[str]:
        """Add a finished run, and return what it improved, for the results screen."""
        news = []
        self.runs += 1
        if score > self.best_score:
            self.best_score = score
            news.append(say("new_best"))
        if floor > self.best_floor:
            self.best_floor = floor
            news.append(say("new_floor"))
        for realm in realms:
            if not self.defeated[realm]:
                self.defeated[realm] = True
                news.append(say("new_warden", number=realm + 1))
        self.reached[hero] = max(self.reached[hero], len(realms))
        if summit:
            self.summits += 1
        return news

    def finish_trial(self, warden: int, seconds: float) -> bool:
        """Add a won trial. Returns True when it is the fastest so far."""
        self.defeated[warden] = True
        best = self.trial_times[warden]
        if best == 0 or seconds < best:
            self.trial_times[warden] = round(seconds, 2)
            return True
        return False


def _load[T: DataclassInstance](kind: type[T], text: str | None) -> T:
    """A dataclass from JSON text, keeping every field that has the right type and shape."""
    result = kind()
    try:
        data = json.loads(text) if text else {}
    except ValueError:
        return result
    if not isinstance(data, dict):
        return result
    for item in fields(kind):
        value, default = data.get(item.name), getattr(result, item.name)
        if _same_shape(value, default):
            setattr(result, item.name, value)
    return result


def _same_shape(value: Any, default: Any) -> bool:
    if isinstance(default, bool) or isinstance(value, bool):
        return isinstance(value, bool) and isinstance(default, bool)
    if isinstance(default, float):
        return isinstance(value, int | float) and 0 <= value < 1e9
    if isinstance(default, int):
        return isinstance(value, int) and 0 <= value < 1e12
    if isinstance(default, str):
        return isinstance(value, str) and len(value) < 40
    if isinstance(default, list):
        return (
            isinstance(value, list)
            and len(value) == len(default)
            and all(_same_shape(v, default[0]) for v in value)
        )
    if isinstance(default, dict):
        return (
            isinstance(value, dict)
            and set(value) == set(default)
            and all(_same_shape(v, 0) for v in value.values())
        )
    return False


def load_settings(store: Store) -> Settings:
    """The saved settings, or the defaults."""
    settings = _load(Settings, store.read(SETTINGS_KEY))
    settings.volume = min(1.0, settings.volume)
    settings.music = min(1.0, settings.music)
    if len(set(settings.keys.values())) != len(ACTIONS):
        settings.use_layout("keyboard")
    if settings.language not in LANGUAGE_CHOICES:
        settings.language = "auto"
    return settings


def load_records(store: Store) -> Records:
    """The saved records, or empty ones."""
    return _load(Records, store.read(RECORDS_KEY))


def save(store: Store, key: str, value: Settings | Records) -> None:
    """Save settings or records under their key."""
    store.write(key, json.dumps(asdict(value), separators=(",", ":")))
