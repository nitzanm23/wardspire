"""WardSpire: sound effects for game events, and music for each part of the game.

The simulation reports what happened as event names, and this module decides what they sound
like. A sound that already played this frame is not played again, so ten hits in one step are
one hit, not a roar. Music changes with the scene and keeps playing across screens of the same
scene, so opening a menu doesn't restart the song.

What actually makes the sound is a speaker. On the desktop it is pygame's mixer. In the browser
the page plays the same files with the Web Audio API (src/play/audio.ts), which mixes off the
page's main thread, so a slow frame never makes the sound crackle.
"""

from __future__ import annotations

from contextlib import suppress
from typing import Protocol

import pygame

from ..records import Settings
from .assets import SOUNDS
from .host import ASSETS

# Which sound each event makes, when it isn't named the same
EVENT_SOUNDS = {
    "warden_down": "boss_down",
    "helper_down": "hit",
    "summon": "warning",
    "enrage": "level",
    "supply": "collect",
    "shard": "collect",
    "arena_start": "level",
    "pulse": "perfect",
}
# Each sound's level, set by ear against the others: loud, dense sounds are turned down
LEVELS = {
    "attack": 0.4,
    "hit": 0.45,
    "hurt": 0.55,
    "land": 0.5,
    "jump": 0.5,
    "wall": 0.5,
    "dash": 0.55,
    "move": 0.35,
    "toggle": 0.45,
    "confirm": 0.55,
    "back": 0.5,
    "error": 0.3,
    "collect": 0.6,
    "bank": 0.45,
}


class Speaker(Protocol):
    """What plays the files in assets/sounds and assets/music."""

    def sound(self, name: str, volume: float) -> None:
        """Play a sound once, at a volume from 0 to 1."""

    def song(self, scene: str) -> None:
        """Fade in a scene's music, looping, in place of the music playing."""

    def song_volume(self, volume: float) -> None:
        """Set the music's volume, from 0 to 1."""


class MixerSpeaker:
    """pygame's mixer. Without a sound device it stays silent, and the game still runs."""

    def __init__(self) -> None:
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        with suppress(pygame.error):
            pygame.mixer.init(44100, -16, 2, 512)
        if pygame.mixer.get_init():
            for name in SOUNDS:
                self.sounds[name] = pygame.mixer.Sound(ASSETS / "sounds" / f"{name}.ogg")

    def sound(self, name: str, volume: float) -> None:
        """Play a sound once, at a volume from 0 to 1."""
        sound = self.sounds.get(name)
        if sound is not None:
            sound.set_volume(volume)
            sound.play()

    def song(self, scene: str) -> None:
        """Fade in a scene's music, looping, in place of the music playing."""
        if pygame.mixer.get_init():
            with suppress(pygame.error):
                pygame.mixer.music.load(ASSETS / "music" / f"{scene}.ogg")
                pygame.mixer.music.play(-1, fade_ms=600)

    def song_volume(self, volume: float) -> None:
        """Set the music's volume, from 0 to 1."""
        if pygame.mixer.get_init():
            pygame.mixer.music.set_volume(volume)


class Audio:
    """Plays sounds and music, at the volumes in the settings."""

    def __init__(self, speaker: Speaker, settings: Settings) -> None:
        self.speaker = speaker
        self.settings = settings
        self.scene = ""
        self.played: set[str] = set()

    def frame(self) -> None:
        """Start a new frame, so each sound may play once more. Called every frame, menus too."""
        self.played.clear()

    def play(self, event: str) -> None:
        """Play the sound for an event, if it has one."""
        name = EVENT_SOUNDS.get(event, event)
        if name not in SOUNDS or name in self.played or self.settings.muted:
            return
        self.played.add(name)
        self.speaker.sound(name, self.settings.volume * LEVELS.get(name, 0.75))

    def music(self, scene: str) -> None:
        """Play a scene's music: menu, climb, combat or reward. The same scene keeps playing."""
        if scene == self.scene:
            return
        self.scene = scene
        self.speaker.song(scene)
        self.apply()

    def apply(self) -> None:
        """Use the current music volume and mute settings."""
        self.speaker.song_volume(0.0 if self.settings.muted else self.settings.music * 0.7)
