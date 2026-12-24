"""WardSpire: the game app. Screens, input, the fixed-step loop, saving and sound.

The app owns one run at a time and moves between screens. The run is stepped at a fixed 120
steps a second whatever the frame rate, so the game plays the same at 30 or 144 frames a second
and the same inputs always give the same run. The loop is async: on the desktop it waits for
the next frame on a clock, in the browser it waits for the page's next animation frame.

Keyboard focus moves between a screen's buttons by their position: Down goes to the nearest
button below, Right to the nearest on the right, and so on. A click or Enter runs a button.

The game runs in English or Hebrew. It opens in the language saved in the settings, or while
that is "auto", in the host's: the system's on the desktop, the page's in the browser. Settings
switches it at once. In Hebrew the menus are drawn mirrored, and the world and its meters not.
"""

from __future__ import annotations

import asyncio
import math
from collections.abc import Awaitable, Callable

import pygame

from ..autopilot import Pilot
from ..catalog import HEROES
from ..config import HEIGHT, STEP, WARDENS, WIDTH
from ..expedition import Expedition
from ..records import (
    LAYOUTS,
    RECORDS_KEY,
    SETTINGS_KEY,
    load_records,
    load_settings,
    save,
)
from ..words import LANGUAGES, Language, current, language, say, use
from .arena_view import ArenaView
from .assets import Assets, actor_path
from .audio import Audio, MixerSpeaker
from .climb_view import ClimbView
from .host import ASSETS, Host
from .screens import Screens
from .ui import Painter

MENUS = ("title", "heroes", "trials", "records", "settings", "guide")
LIVE = ("play", "pause", "reward", "results", "loading")
FADE = 0.22
# Seconds the game keeps running after a fall or a won trial, before the results
ENDING = 1.4


class App:
    """The whole game, from the title screen to the summit."""

    def __init__(self, host: Host, pilot: bool = False, fullscreen: bool = False) -> None:
        self.host = host
        # Only what the game uses: pygame.init() would also open pygame's mixer, which the
        # browser doesn't need, since the page plays the sound there
        pygame.display.init()
        pygame.font.init()
        speaker = host.speaker() or MixerSpeaker()
        flags = pygame.SCALED | pygame.RESIZABLE if host.name == "desktop" else 0
        if fullscreen and host.name == "desktop":
            flags = pygame.SCALED | pygame.FULLSCREEN
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
        pygame.display.set_caption("WardSpire")
        pygame.display.set_icon(pygame.image.load(ASSETS / "images" / "icon.png"))
        self.assets = Assets(host)
        self.paint = Painter(self.assets)
        self.screens = Screens(self.paint)
        self.climb = ClimbView(self.assets, self.paint)
        self.arena = ArenaView(self.assets, self.paint)
        self.settings = load_settings(host.store)
        self.records = load_records(host.store)
        # A ?lang= link on the web counts as the player's pick, and is saved like one
        asked = host.asked_language()
        if asked is not None:
            self.settings.language = asked
            save(host.store, SETTINGS_KEY, self.settings)
        picked = self.settings.language
        self.set_language(host.language() if picked == "auto" else language(picked))
        self.audio = Audio(speaker, self.settings)
        self.pilot = Pilot() if pilot else None
        self.state = "title"
        self.focus = ""
        self.back_to = "title"
        self.hero = 2
        self.start_realm = 0
        self.trial = 0
        self.run = Expedition(seed=1)
        self.recorded = False
        self.ending = 0.0
        self.news: list[str] = []
        self.binding: str | None = None
        self.message = ""
        self.fade = 0.0
        self.running = True
        self.accumulator = 0.0
        self.pressed = {"jump": False, "attack": False, "special": False, "dash": False}
        self.frames = 0

    # --- Screens ---

    @property
    def unlocked_realms(self) -> int:
        """How many realms a climb may start from: one more than the most wardens in a run."""
        return min(WARDENS, max(self.records.reached) + 1)

    def is_focused(self, action: str) -> bool:
        """Whether a button has the keyboard focus."""
        return self.focus == action

    def go(self, state: str, focus: str = "") -> None:
        """Move to another screen, with a short fade."""
        if state in ("settings", "guide") and self.state != state:
            self.back_to = self.state
        self.state = state
        self.focus = focus
        self.fade = FADE
        self.binding = None
        self.message = ""
        self.clear_input()

    def set_language(self, lang: Language) -> None:
        """Write the game in a language from now on, and tell the host."""
        use(lang)
        self.host.use_language(lang)

    def clear_input(self) -> None:
        """Forget presses that were not used yet."""
        for key in self.pressed:
            self.pressed[key] = False

    # --- Runs ---

    def start(self, trial: int | None = None) -> None:
        """Start a climb with the chosen hero, or a trial against one warden."""
        self.record_run()
        self.run = Expedition(hero_index=self.hero, first_realm=self.start_realm, trial=trial)
        self.host.request([actor_path("warden", self.run.realm_index)])
        self.recorded = False
        self.ending = 0.0
        self.news = []
        self.accumulator = 0.0
        self.climb.reset()
        self.go("play")

    def record_run(self) -> None:
        """Save what a run achieved, once, when it ends or is left."""
        run = self.run
        if self.recorded or not run.started:
            return
        self.recorded = True
        if run.trial is not None:
            won = run.completed and run.fights
            if won and self.records.finish_trial(run.trial, run.fights[-1].time):
                self.news = [say("new_fastest")]
        else:
            realms = [fight.warden for fight in run.fights]
            self.news = self.records.finish_run(
                run.hero_index, run.score, run.highest_floor, realms, run.completed
            )
        save(self.host.store, RECORDS_KEY, self.records)

    def save_settings(self) -> None:
        """Save the settings and apply the sound ones."""
        save(self.host.store, SETTINGS_KEY, self.settings)
        self.audio.apply()

    # --- Actions ---

    def act(self, action: str, change: int = 1) -> None:
        """Run a button's action. Change is the direction for adjustable buttons."""
        name, _, value = action.partition(":")
        sound = {
            "begin": "start",
            "trial": "start",
            "again": "start",
            "restart": "start",
            "adjust": "toggle",
            "toggle": "toggle",
            "back": "back",
            "title": "back",
            "hero": "move",
            "relic": "",
        }.get(name, "confirm")
        if sound:
            self.audio.play(sound)
        if name in ("climb",):
            self.go("heroes", "begin")
        elif name in ("trials", "records", "settings", "guide"):
            self.go(name, f"trial:{self.trial}" if name == "trials" else "")
        elif name == "quit":
            self.running = False
        elif name == "hero":
            self.hero = int(value)
            self.focus = action
        elif name == "begin":
            self.start()
        elif name == "trial":
            self.trial = int(value)
            self.start(self.trial)
        elif name == "relic":
            if self.run.choose_relic(int(value)):
                self.audio.play("relic")
                self.host.request([actor_path("warden", self.run.realm_index)])
                self.go("play")
        elif name == "adjust":
            self.adjust(value, change)
        elif name == "toggle":
            if value == "muted":
                self.settings.muted = not self.settings.muted
            else:
                self.settings.reduced_motion = not self.settings.reduced_motion
            self.save_settings()
        elif name == "bind":
            self.binding = value
        elif name == "resume":
            self.go("play")
        elif name in ("restart", "again"):
            self.start(self.run.trial)
        elif name == "change":
            self.record_run()
            self.go("trials" if self.run.trial is not None else "heroes", "begin")
        elif name == "title":
            self.record_run()
            self.go("title", "climb")
        elif name == "back":
            self.back()

    def adjust(self, what: str, change: int) -> None:
        """Change a value that cycles or slides."""
        s = self.settings
        if what == "realm":
            self.start_realm = (self.start_realm + change) % self.unlocked_realms
        elif what == "hero":
            self.hero = (self.hero + change) % len(HEROES)
        elif what == "language":
            # Two languages, so either way goes to the other one. A pick is no longer "auto"
            index = LANGUAGES.index(current())
            lang = LANGUAGES[(index + change) % len(LANGUAGES)]
            self.settings.language = lang
            self.set_language(lang)
            self.save_settings()
        elif what in ("music", "volume"):
            value = round(min(1.0, max(0.0, getattr(s, what) + change * 0.1)), 1)
            setattr(s, what, value)
            self.save_settings()
        elif what == "layout":
            names = list(LAYOUTS)
            index = names.index(s.layout) if s.layout in names else -1
            s.use_layout(names[(index + change) % len(names)])
            self.save_settings()

    def back(self) -> None:
        """Escape: leave a menu, or pause and resume the game."""
        if self.state not in ("results",):
            self.audio.play("back")
        if self.binding:
            self.binding = None
            return
        if self.state == "play":
            self.go("pause", "resume")
        elif self.state == "pause":
            self.go("play")
        elif self.state in ("settings", "guide"):
            target = self.back_to if self.back_to in ("title", "pause") else "title"
            self.go(target, "resume" if target == "pause" else self.state)
        elif self.state in ("heroes", "trials", "records"):
            self.go("title", "climb" if self.state == "heroes" else self.state)
        elif self.state == "results":
            self.act("title")

    # --- Input ---

    def key(self, key: int) -> None:
        """A key press."""
        if self.binding:
            if key == pygame.K_ESCAPE:
                self.binding = None
            elif self.settings.bind(self.binding, key):
                self.binding = None
                self.message = say("swapped")
                self.save_settings()
            else:
                self.audio.play("error")
                self.message = say("reserved")
            return
        if key == pygame.K_m:
            self.settings.muted = not self.settings.muted
            self.save_settings()
            return
        if key == pygame.K_F11 and self.host.name == "desktop":
            pygame.display.toggle_fullscreen()
            return
        if key == pygame.K_ESCAPE or (key == pygame.K_p and self.state in ("play", "pause")):
            self.back()
            return
        if self.state == "play":
            for action in self.pressed:
                if key == self.settings.keys[action]:
                    self.pressed[action] = True
            return
        if self.state == "reward" and pygame.K_1 <= key <= pygame.K_3:
            self.act(f"relic:{key - pygame.K_1}")
            return
        if (
            self.state == "heroes"
            and key in (pygame.K_LEFT, pygame.K_RIGHT)
            and self.focus != "adjust:realm"
        ):
            # The heroes are in a row, so Right moves along it: to the next one, or, in a
            # mirrored row that starts on the right, to the one before
            forward = (key == pygame.K_RIGHT) != (current() == "he")
            self.act("adjust:hero", 1 if forward else -1)
            return
        moves = {
            pygame.K_UP: (0, -1),
            pygame.K_DOWN: (0, 1),
            pygame.K_LEFT: (-1, 0),
            pygame.K_RIGHT: (1, 0),
            self.settings.keys["up"]: (0, -1),
            self.settings.keys["down"]: (0, 1),
        }
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if self.focus:
                self.act(self.focus)
        elif key in moves:
            dx, dy = moves[key]
            if self.focus.startswith("adjust:") and dx:
                self.act(self.focus, dx)
            else:
                self.move_focus(dx, dy)

    def move_focus(self, dx: int, dy: int) -> None:
        """Move the focus to the nearest button in a direction."""
        buttons = self.paint.buttons
        current = next((b for b in buttons if b.action == self.focus), None)
        if current is None:
            if buttons:
                self.focus = buttons[0].action
            return
        cx, cy = current.rect.center
        best, best_score = None, math.inf
        for b in buttons:
            if b is current:
                continue
            ox, oy = b.rect.centerx - cx, b.rect.centery - cy
            along = ox * dx + oy * dy
            if along <= 4:
                continue
            across = abs(ox * dy) + abs(oy * dx)
            score = along + across * 2.2
            if score < best_score:
                best, best_score = b, score
        if best:
            self.focus = best.action
            self.audio.play("move")

    def click(self, position: tuple[int, int], button: int) -> None:
        """A mouse click: attack and special in a fight, buttons everywhere else."""
        if self.state == "play":
            if button == 1:
                self.pressed["attack"] = True
            elif button == 3:
                self.pressed["special"] = True
            return
        if button != 1:
            return
        for b in reversed(self.paint.buttons):
            if b.rect.collidepoint(position):
                self.focus = b.action
                self.act(b.action)
                return

    def controls(self) -> tuple[int, bool, bool, bool, bool, int]:
        """This step's input from the held keys, the touch controls, the mouse, and the presses
        since the last step."""
        keys = pygame.key.get_pressed()
        bound = self.settings.keys
        touch = self.host.touch()
        mouse = pygame.mouse.get_pressed()

        def held(action: str) -> bool:
            return bool(keys[bound[action]]) or touch.get(action, False)

        return (
            int(held("right")) - int(held("left")),
            self.pressed["jump"] or held("jump"),
            self.pressed["attack"] or held("attack") or mouse[0],
            self.pressed["special"] or held("special") or mouse[2],
            self.pressed["dash"] or held("dash"),
            int(held("down")) - int(held("up")),
        )

    # --- The loop ---

    def update(self, dt: float) -> None:
        """Advance the game by a frame's time."""
        self.paint.time += dt
        self.fade = max(0.0, self.fade - dt)
        run = self.run
        if self.state == "loading" and not self.host.missing(
            [actor_path("warden", run.realm_index)]
        ):
            self.go("play")
        if self.state != "play":
            self.accumulator = 0.0
            return
        if run.phase == "arena" and self.host.missing([actor_path("warden", run.realm_index)]):
            self.go("loading")
            return
        self.accumulator = min(self.accumulator + dt, 0.25)
        reduced = self.settings.reduced_motion
        while self.accumulator >= STEP:
            self.accumulator -= STEP
            controls = self.pilot.next(run) if self.pilot else self.controls()
            self.clear_input()
            events = run.step(STEP, *controls)
            self.audio.frame()
            for event in events:
                self.audio.play(event)
            if run.phase == "arena" and run.arena is not None:
                self.arena.update(STEP, run.arena, events, reduced)
            else:
                self.climb.update(STEP, run, events, reduced)
            if run.phase == "reward" and not self.pilot:
                self.go("reward", "relic:0")
                return
        if run.dead or run.completed:
            self.ending += dt
            if self.ending >= ENDING:
                self.record_run()
                self.go("results", "again")

    def music(self) -> None:
        """The music for the current screen."""
        if self.state in MENUS:
            self.audio.music("menu")
        elif self.state in ("reward", "results"):
            self.audio.music("reward")
        elif self.run.phase == "arena":
            self.audio.music("combat")
        else:
            self.audio.music("climb")

    def draw(self) -> None:
        """Draw the current screen."""
        screen = self.screen
        self.paint.buttons = []
        self.paint.cursor = pygame.mouse.get_pos()
        self.paint.mirror = False
        reduced = self.settings.reduced_motion
        if self.state in LIVE:
            run = self.run
            arena = run.arena if run.phase in ("arena", "reward", "victory") else None
            shake = 0.0
            # The world is drawn straight onto the screen: a second full-screen copy costs
            # more than anything else in the browser. A shake scrolls the finished picture.
            if arena is not None and self.assets.ready("warden", arena.warden):
                self.arena.draw(screen, arena, reduced)
                shake = arena.shake
            else:
                self.climb.draw(screen, run, reduced)
            if shake and not reduced and self.state == "play":
                t = self.paint.time
                dx = round(math.sin(t * 91) * shake * 0.7)
                dy = round(math.cos(t * 73) * shake * 0.5)
                screen.scroll(dx, dy)
                if dx:
                    screen.fill((3, 4, 12), (0 if dx > 0 else WIDTH + dx, 0, abs(dx), HEIGHT))
                if dy:
                    screen.fill((3, 4, 12), (0, 0 if dy > 0 else HEIGHT + dy, WIDTH, abs(dy)))
            if self.state in ("play", "pause"):
                if arena is not None:
                    self.arena.hud(screen, arena, self.settings.keys, reduced)
                else:
                    self.climb.hud(screen, run, self.records.best_score)
            self.paint.mirror = current() == "he"
            {
                "pause": self.screens.pause,
                "reward": self.screens.reward,
                "results": self.screens.results,
                "loading": self.screens.loading,
            }.get(self.state, lambda s, a: None)(screen, self)
        else:
            self.paint.mirror = current() == "he"
            getattr(self.screens, self.state)(screen, self)
        self.paint.mirror = False
        if self.state not in ("play", "loading"):
            actions = [b.action for b in self.paint.buttons]
            if actions and self.focus not in actions:
                self.focus = actions[0]
        if self.fade:
            veil = pygame.Surface((WIDTH, HEIGHT))
            veil.set_alpha(round(255 * self.fade / FADE * 0.85))
            screen.blit(veil, (0, 0))

    def handle(self, event: pygame.event.Event) -> None:
        """One pygame event."""
        if event.type == pygame.QUIT:
            if self.host.can_quit:
                self.record_run()
                self.running = False
        elif event.type == pygame.KEYDOWN:
            self.key(event.key)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            self.click(event.pos, event.button)
        elif event.type == pygame.MOUSEMOTION and self.state not in ("play",):
            for b in self.paint.buttons:
                if b.rect.collidepoint(event.pos) and self.focus != b.action:
                    self.focus = b.action
                    self.audio.play("move")
        elif event.type in (pygame.WINDOWFOCUSLOST,) and self.state == "play" and not self.pilot:
            self.go("pause", "resume")

    async def loop(self, next_frame: Callable[[], Awaitable[float]], frames: int = 0) -> None:
        """Run until the player quits, or for a number of frames."""
        while self.running:
            dt = min(await next_frame(), 0.1)
            self.audio.frame()
            if self.host.pause_requested() and self.state in ("play", "pause"):
                self.back()
            for event in pygame.event.get():
                self.handle(event)
            self.update(dt)
            self.music()
            self.draw()
            self.host.show_state(self.state)
            pygame.display.flip()
            self.frames += 1
            if frames and self.frames >= frames:
                break


def clock_frames(fps: int = 60) -> Callable[[], Awaitable[float]]:
    """Frame pacing on the desktop: a pygame clock, yielding to asyncio each frame."""
    clock = pygame.time.Clock()

    async def next_frame() -> float:
        await asyncio.sleep(0)
        return clock.tick(fps) / 1000

    return next_frame
