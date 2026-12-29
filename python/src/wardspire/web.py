"""The web game, run by Pyodide on the page's canvas.

The page loads Python, pygame, and this package, then calls `start(base)`. Saves go to the
browser's localStorage. The wardens' art, the largest files, is not in the first download:
a background task fetches it one warden at a time, the next warden needed first, while the
player is still on the title screen or climbing. If a fight starts before its warden arrived,
the game shows a short loading screen until it has.

Frames follow the browser's animation frames, so the game draws once per screen refresh and
stops while its tab is hidden. On a touch screen the page draws a stick and buttons beside the
canvas, and the game reads what they hold each step, the same way it reads held keys.

The page plays the sound (src/play/audio.ts): the game hands it each file once, and then only
names what to play. A browser that can't decode the files gets pygame's mixer instead.

The page also picks the language the game opens in (src/i18n/lang.ts), and the game tells the
page when the player picks another one, so the page's own words and the product page follow.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable
from contextlib import suppress
from pathlib import Path
from typing import Protocol

import js
from pyodide.ffi import create_once_callable, to_js
from pyodide.http import pyfetch

from .game.app import App
from .game.assets import SOUNDS, warden_paths
from .game.audio import Speaker
from .game.host import ASSETS, Host
from .records import ACTIONS
from .words import Language, language

# Where a picked language is kept for the product page and the game page, as on the other sites.
LANG_KEY = "wardspire:lang:v1"

TOUCH_ACTIONS = ACTIONS


class LocalStore:
    """Settings and records in the browser's localStorage."""

    def read(self, key: str) -> str | None:
        """The text saved under a key, or None. Private windows may refuse storage."""
        try:
            value = js.localStorage.getItem(key)
        except Exception:
            return None
        return None if value is None else str(value)

    def write(self, key: str, text: str) -> None:
        """Save a text under a key. A full or refused storage loses it quietly."""
        with suppress(Exception):
            js.localStorage.setItem(key, text)


class PagePlayer(Protocol):
    """The calls the page's Web Audio player (src/play/audio.ts) answers."""

    def play(self, name: str, volume: float) -> None: ...

    def music(self, scene: str) -> None: ...

    def volume(self, volume: float) -> None: ...


class WebSpeaker:
    """The page's Web Audio player, which already has the files."""

    def __init__(self, player: PagePlayer) -> None:
        self.player = player

    def sound(self, name: str, volume: float) -> None:
        """Play a sound once, at a volume from 0 to 1."""
        self.player.play(name, volume)

    def song(self, scene: str) -> None:
        """Fade in a scene's music, looping, in place of the music playing."""
        self.player.music(scene)

    def song_volume(self, volume: float) -> None:
        """Set the music's volume, from 0 to 1."""
        self.player.volume(volume)


async def web_speaker() -> WebSpeaker | None:
    """The page's player with the game's sounds, or None if this browser can't decode them.

    One short sound is decoded first, as a test. The rest are handed over without waiting, and
    each plays from the moment it is decoded.
    """
    player = getattr(js, "wardspireAudio", None)
    if player is None:
        return None
    files = {name: ASSETS / "sounds" / f"{name}.ogg" for name in SOUNDS}
    files |= {f"music:{path.stem}": path for path in sorted((ASSETS / "music").glob("*.ogg"))}
    first = next(iter(files))
    if not await player.add(first, to_js(files.pop(first).read_bytes())):
        return None
    for name, path in files.items():
        player.add(name, to_js(path.read_bytes()))
    return WebSpeaker(player)


class WebHost(Host):
    """The browser: saves in localStorage, no Quit button, wardens fetched in the background."""

    def __init__(
        self,
        base: str,
        speaker: Speaker | None = None,
        lang: Language = "en",
        asked: bool = False,
    ) -> None:
        super().__init__(store=LocalStore(), can_quit=False, name="web")
        self.base = base
        self.web_speaker = speaker
        self.lang = lang
        self.asked = asked
        self.queue = [path for path in warden_paths() if not path.exists()]
        self.total = max(1, len(self.queue))
        self.state = ""

    def request(self, paths: Iterable[Path]) -> None:
        """Fetch these files next."""
        for path in reversed(list(paths)):
            if path in self.queue:
                self.queue.remove(path)
                self.queue.insert(0, path)

    def progress(self) -> float:
        """How much of the background download is done, from 0 to 1."""
        return 1 - len(self.queue) / self.total

    def touch(self) -> dict[str, bool]:
        """Actions held on the page's touch controls (src/play/touch.ts)."""
        state = getattr(js, "wardspireTouch", None)
        if state is None:
            return {}
        return {action: bool(getattr(state, action, False)) for action in TOUCH_ACTIONS}

    def pause_requested(self) -> bool:
        """Whether the touch pause button was pressed since the last frame."""
        state = getattr(js, "wardspireTouch", None)
        if state is None or not state.pause:
            return False
        state.pause = False
        return True

    def show_state(self, state: str) -> None:
        """Mark the page with the screen showing, for the touch controls' styles."""
        if self.state != state:
            self.state = state
            js.document.body.dataset.game = state

    def speaker(self) -> Speaker | None:
        """The page's Web Audio player, or None for pygame's mixer."""
        return self.web_speaker

    def language(self) -> Language:
        """The language the page chose, from its address, a pick, or the browser."""
        return self.lang

    def asked_language(self) -> Language | None:
        """The language a ?lang= link asked for, which counts as the player's pick."""
        return self.lang if self.asked else None

    def use_language(self, lang: Language) -> None:
        """Remember the language for the other pages, and let this page's words follow it."""
        self.store.write(LANG_KEY, lang)
        follow = getattr(js, "wardspireLanguage", None)
        if follow is not None:
            follow(lang)

    async def fetch_all(self) -> None:
        """Fetch every missing warden, the most wanted first. A failed fetch is tried again."""
        failures = 0
        while self.queue:
            path = self.queue[0]
            try:
                response = await pyfetch(f"{self.base}{path.name}")
                if not response.ok:
                    raise OSError(f"HTTP {response.status}")
                data = await response.bytes()
                temporary = path.with_suffix(".part")
                temporary.write_bytes(data)
                temporary.replace(path)
                self.queue.remove(path)
                failures = 0
            except Exception as error:
                failures += 1
                js.console.warn(f"WardSpire: could not fetch {path.name}: {error}")
                await asyncio.sleep(min(30, 2**failures))


def animation_frames() -> Callable[[], Awaitable[float]]:
    """Frame pacing in the browser: wait for the page's next animation frame."""
    last: list[float] = []

    async def next_frame() -> float:
        future = asyncio.get_running_loop().create_future()
        js.requestAnimationFrame(create_once_callable(future.set_result))
        now = float(await future)
        dt = (now - last[0]) / 1000 if last else 1 / 60
        last[:] = [now]
        return dt

    return next_frame


async def start(base: str, lang: str = "en", asked: bool = False) -> None:
    """Run the game on the page. Base is the URL of the folder with the wardens' art, lang the
    language the page chose, and asked whether its address asked for it."""
    host = WebHost(base, await web_speaker(), language(lang), asked)
    app = App(host)
    downloads = asyncio.ensure_future(host.fetch_all())
    try:
        await app.loop(animation_frames())
    finally:
        downloads.cancel()
