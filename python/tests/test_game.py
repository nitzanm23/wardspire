"""WardSpire: game tests. The real screens, drawn off screen, driven by keys and clicks."""

from __future__ import annotations

import asyncio
import os
from collections.abc import Iterator

import pygame
import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from wardspire.arena import BOUNDS
from wardspire.config import HEIGHT, WIDTH
from wardspire.desktop import instant_frames
from wardspire.game.app import App
from wardspire.game.arena_view import project
from wardspire.game.assets import SOUNDS
from wardspire.game.audio import MixerSpeaker
from wardspire.game.host import memory_host
from wardspire.records import RECORDS_KEY, SETTINGS_KEY, load_records


@pytest.fixture
def app() -> Iterator[App]:
    game = App(memory_host())
    yield game
    pygame.quit()


def frames(app: App, count: int) -> None:
    """Run the real loop for a number of frames of 1/60 s."""
    asyncio.run(app.loop(instant_frames(), app.frames + count))


def press(app: App, *keys: int) -> None:
    """Press keys, one frame apart, as a player would."""
    for key in keys:
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
        frames(app, 1)


def test_the_whole_arena_is_on_screen() -> None:
    left, right, near, far = BOUNDS
    for x, z in ((left, near), (right, near), (left, far), (right, far)):
        sx, sy, scale = project(x, z)
        assert 0 <= sx <= WIDTH
        assert 120 < sy < HEIGHT - 60
        assert 0.3 < scale < 0.7
    assert project(0, near)[2] > project(0, far)[2]


def test_the_menu_is_driven_by_the_keyboard(app: App) -> None:
    frames(app, 2)
    assert app.state == "title"
    assert app.focus == "climb"
    press(app, pygame.K_DOWN)
    assert app.focus == "trials"
    press(app, pygame.K_RETURN)
    assert app.state == "trials"
    press(app, pygame.K_RIGHT, pygame.K_DOWN)
    assert app.focus == "trial:5"
    press(app, pygame.K_ESCAPE)
    assert app.state == "title"


def test_choosing_a_hero_and_starting_a_climb(app: App) -> None:
    app.go("heroes", "begin")
    frames(app, 2)
    press(app, pygame.K_RIGHT)
    assert app.hero == 3
    press(app, pygame.K_RETURN)
    assert app.state == "play"
    assert app.run.hero_index == 3
    assert app.run.phase == "climb"
    frames(app, 30)
    assert app.run.player.grounded


def test_pause_resume_and_leave_a_run(app: App) -> None:
    app.start()
    frames(app, 5)
    press(app, pygame.K_ESCAPE)
    assert app.state == "pause"
    press(app, pygame.K_ESCAPE)
    assert app.state == "play"
    press(app, pygame.K_ESCAPE, pygame.K_DOWN, pygame.K_DOWN, pygame.K_DOWN, pygame.K_DOWN)
    assert app.focus == "title"
    press(app, pygame.K_RETURN)
    assert app.state == "title"


def test_a_click_runs_a_button(app: App) -> None:
    frames(app, 2)
    trials = next(b for b in app.paint.buttons if b.action == "trials")
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=trials.rect.center, button=1))
    frames(app, 1)
    assert app.state == "trials"


def test_a_won_trial_is_recorded_and_shows_its_results() -> None:
    app = App(memory_host(), pilot=True)
    app.hero = 2
    app.start(trial=0)
    frames(app, 60 * 60)
    assert app.state == "results"
    assert app.run.completed
    records = load_records(app.host.store)
    assert records.defeated[0]
    assert records.trial_times[0] > 0
    assert app.news == ["New fastest win"]
    pygame.quit()


def test_a_climb_reaches_the_warden_and_the_relics(app: App) -> None:
    app.pilot = __import__("wardspire.autopilot", fromlist=["Pilot"]).Pilot()
    app.hero = 5
    app.start()
    seen = set()
    for _ in range(80):
        frames(app, 30)
        seen.add(app.run.phase)
        if app.run.wardens_cleared:
            break
    assert {"climb", "arena"} <= seen
    assert app.run.wardens_cleared == 1
    assert app.run.hero.relics or app.run.phase == "climb"


def test_settings_change_with_left_and_right_and_are_saved(app: App) -> None:
    app.go("settings", "adjust:music")
    frames(app, 2)
    before = app.settings.music
    press(app, pygame.K_LEFT)
    assert app.settings.music == pytest.approx(before - 0.1)
    assert app.host.store.read(SETTINGS_KEY)
    press(app, pygame.K_m)
    assert app.settings.muted


def test_rebinding_a_key(app: App) -> None:
    app.go("settings", "bind:attack")
    frames(app, 2)
    press(app, pygame.K_RETURN)
    assert app.binding == "attack"
    press(app, pygame.K_ESCAPE)
    assert app.binding is None
    assert app.state == "settings"
    press(app, pygame.K_RETURN, pygame.K_f)
    assert app.settings.keys["attack"] == pygame.K_f


def test_leaving_a_started_run_records_it(app: App) -> None:
    app.start()
    app.run.started = True
    app.run.highest_floor = 12
    app.act("title")
    records = load_records(app.host.store)
    assert records.runs == 1
    assert records.best_floor == 12
    assert app.host.store.read(RECORDS_KEY)


@pytest.mark.parametrize("state", ["title", "heroes", "trials", "records", "settings", "guide"])
def test_every_menu_draws_with_buttons(app: App, state: str) -> None:
    app.go(state)
    frames(app, 2)
    assert app.paint.buttons
    assert app.focus in {b.action for b in app.paint.buttons}


def test_menus_make_a_sound_on_every_move_and_press(
    app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    played: list[str] = []
    monkeypatch.setattr(app.audio, "play", played.append)
    frames(app, 2)
    press(app, pygame.K_DOWN, pygame.K_UP, pygame.K_DOWN)
    assert played == ["move", "move", "move"]
    press(app, pygame.K_RETURN, pygame.K_ESCAPE)
    assert played[-2:] == ["confirm", "back"]


class FakeSpeaker:
    """A speaker that writes down what it was asked to play."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []

    def sound(self, name: str, volume: float) -> None:
        self.calls.append(("sound", name))

    def song(self, scene: str) -> None:
        self.calls.append(("song", scene))

    def song_volume(self, volume: float) -> None:
        self.calls.append(("volume", round(volume, 2)))


def test_the_desktop_plays_through_pygames_mixer_with_every_sound(app: App) -> None:
    speaker = app.audio.speaker
    assert isinstance(speaker, MixerSpeaker)
    assert pygame.mixer.get_init() is not None
    assert sorted(speaker.sounds) == SOUNDS


def test_a_host_speaker_plays_instead_of_pygames_mixer(monkeypatch: pytest.MonkeyPatch) -> None:
    pygame.quit()
    speaker = FakeSpeaker()
    host = memory_host()
    monkeypatch.setattr(host, "speaker", lambda: speaker)
    app = App(host)
    try:
        # The browser plays the sound itself, so pygame's mixer is never opened there
        assert pygame.mixer.get_init() is None
        app.audio.play("jump")
        app.audio.play("jump")
        app.audio.play("no-such-sound")
        app.audio.music("climb")
        app.audio.music("climb")
        assert speaker.calls == [("sound", "jump"), ("song", "climb"), ("volume", 0.42)]
        app.settings.muted = True
        app.audio.apply()
        app.audio.frame()
        app.audio.play("jump")
        assert speaker.calls[-1] == ("volume", 0.0)
    finally:
        pygame.quit()


def test_touch_controls_move_the_hero_like_held_keys(
    app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    held = {"right": True}
    monkeypatch.setattr(app.host, "touch", lambda: held)
    app.start()
    frames(app, 30)
    assert app.run.player.vx > 0
    held.clear()
    held["left"] = True
    frames(app, 40)
    assert app.run.player.vx < 0


def test_the_title_credits_nm_dev_with_its_mark(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    marks: list[pygame.Rect] = []
    monkeypatch.setattr(app.paint, "code_mark", lambda surface, rect, color: marks.append(rect))
    frames(app, 2)
    assert marks
    assert all(rect.right > 800 for rect in marks)
