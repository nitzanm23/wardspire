"""WardSpire: the desktop game, in a native window.

`wardspire` opens the game in a window, and `--fullscreen` opens it full screen. `--data`
keeps the settings and records in another folder, which is handy for trying the game as a
new player. `--self-test` plays a climb and a warden fight with the bot through the real
screens, off screen, and exits with an error if anything fails. The release workflow runs it
on the packaged app before publishing it.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path

from . import __version__


def instant_frames() -> Callable[[], Awaitable[float]]:
    """Frame pacing for the self-test: every frame is a sixtieth of a second, at once."""

    async def next_frame() -> float:
        return 1 / 60

    return next_frame


async def self_test() -> int:
    """Play a climb and a trial with the bot, drawing every frame. Return an exit code."""
    from .game.app import App
    from .game.host import memory_host

    app = App(memory_host(), pilot=True)
    app.hero = 5
    app.start()
    await app.loop(instant_frames(), 60 * 40)
    climbed = app.run.highest_floor
    app.start(trial=3)
    await app.loop(instant_frames(), app.frames + 60 * 50)
    fight = app.run
    print(f"WardSpire {__version__} self-test: climbed to floor {climbed}, ", end="")
    print(f"trial {'won' if fight.completed else 'not won'} in {fight.total_time:.1f} s")
    return 0 if climbed >= 10 and fight.completed else 1


def main() -> None:
    """Open the game, or run the self-test."""
    parser = argparse.ArgumentParser(prog="wardspire", description="WardSpire, a climbing game.")
    parser.add_argument("--self-test", action="store_true", help="play off screen and exit")
    parser.add_argument("--fullscreen", action="store_true", help="open full screen")
    parser.add_argument("--data", type=Path, metavar="FOLDER", help="keep saves in this folder")
    parser.add_argument("--version", action="version", version=f"WardSpire {__version__}")
    args = parser.parse_args()
    if args.self_test:
        # Off screen and silent, even on a computer with a display
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        sys.exit(asyncio.run(self_test()))
    from .game.app import App, clock_frames
    from .game.host import Host
    from .records import FileStore

    app = App(Host(store=FileStore(args.data)), fullscreen=args.fullscreen)
    try:
        asyncio.run(app.loop(clock_frames()))
    finally:
        import pygame

        pygame.quit()


if __name__ == "__main__":
    main()
