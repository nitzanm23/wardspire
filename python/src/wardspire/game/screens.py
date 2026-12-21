"""WardSpire: the menus. Title, hero choice, trials, relics, results, settings and the guide.

Each screen draws itself from the app's state and records its buttons with the painter. The
app moves the focus between those buttons with the arrow keys, by their place on the screen,
and runs a button's action on Enter or a click. A button whose action starts with `adjust:`
takes Left and Right as a change of value instead, as a slider does.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

from .. import __version__
from ..catalog import HEROES, REALMS
from ..config import FLOORS_PER_WARDEN, HEIGHT, WARDENS, WIDTH
from ..items import ITEMS, preview
from ..records import ACTION_LABELS, ACTIONS
from .ui import GOLD, INK, LINE, MUTED, NIGHT, TEAL, Button, Color, Painter, mix

if TYPE_CHECKING:
    from .app import App


def mark(
    surface: pygame.Surface, center: tuple[float, float], size: float, color: Color = INK
) -> None:
    """The WardSpire mark: a stepped spire of four wards under a gem."""
    cx, cy = center
    unit = size / 64

    def p(x: float, y: float) -> tuple[float, float]:
        return cx + (x - 32) * unit, cy + (y - 32) * unit

    steps = [
        ((6, 56), (58, 56), (54, 50), (10, 50)),
        ((16, 47), (52, 47), (49, 41), (19, 41)),
        ((11, 38), (41, 38), (38, 32), (14, 32)),
        ((21, 29), (43, 29), (40, 23), (24, 23)),
    ]
    for i, quad in enumerate(steps):
        pygame.draw.polygon(surface, mix(TEAL, color, 0.35 + i * 0.22), [p(*q) for q in quad])
    pygame.draw.polygon(surface, GOLD, [p(32, 5), p(39.5, 13), p(32, 21), p(24.5, 13)])
    pygame.draw.polygon(surface, NIGHT, [p(32, 9), p(35.5, 13), p(32, 17), p(28.5, 13)])


class Screens:
    """Draws every menu screen."""

    def __init__(self, painter: Painter) -> None:
        self.paint = painter
        self.shades: dict[str, pygame.Surface] = {}

    def _shade(
        self, name: str, size: tuple[int, int] = (WIDTH, HEIGHT), offset: int = 0
    ) -> pygame.Surface:
        """Gradients for the menus, drawn once. Offset is where the screen starts in the image."""
        key = f"{name}-{size[0]}x{size[1]}-{offset}"
        if key not in self.shades:
            width, height = size
            image = pygame.Surface(size, pygame.SRCALPHA)
            for x in range(width):
                fade = round(235 * max(0.0, 1 - max(0, x - offset) / 620) ** 1.3)
                alpha = fade if name == "left" else 170
                pygame.draw.line(image, (*NIGHT, alpha), (x, 0), (x, height))
            if name == "left":
                # Drawn on its own layer and blended, so it darkens the side gradient further
                bottom = pygame.Surface(size, pygame.SRCALPHA)
                start = offset + HEIGHT - 160
                for y in range(start, height):
                    t = min(1.0, (y - start) / 160)
                    pygame.draw.line(bottom, (*NIGHT, round(200 * t)), (0, y), (width, y))
                image.blit(bottom, (0, 0))
            self.shades[key] = image
        return self.shades[key]

    def backdrop(self, screen: pygame.Surface, app: App, shade: str = "dim") -> None:
        """The cover painting under a shade, drifting slowly. The two are joined once."""
        covers = app.assets.covers
        if shade not in covers:
            image = app.assets.cover.copy()
            image.blit(self._shade(shade, image.get_size(), 40), (0, 0))
            covers[shade] = image
        drift = 0 if app.settings.reduced_motion else math.sin(self.paint.time * 0.05) * 30
        screen.blit(covers[shade], (-40 + round(drift), -40))

    def heading(self, screen: pygame.Surface, title: str, line: str = "") -> None:
        """A screen's title and a short line under it."""
        self.paint.text(screen, title, (64, 46), 52, INK, "display")
        if line:
            self.paint.text(screen, line, (66, 108), 20, MUTED)

    # --- Title ---

    def title(self, screen: pygame.Surface, app: App) -> None:
        """The first screen: the cover, the name and the main menu."""
        paint = self.paint
        self.backdrop(screen, app, "left")
        mark(screen, (100, 112), 88)
        paint.text(screen, "WardSpire", (156, 62), 84, INK, "display")
        paint.text(
            screen,
            "Climb the spire. Break the twelve wards.",
            (66, 178),
            23,
            (214, 220, 240),
            "strong",
        )
        items = [
            ("Climb", "climb"),
            ("Trials", "trials"),
            ("Records", "records"),
            ("Settings", "settings"),
            ("How to play", "guide"),
        ]
        if app.host.can_quit:
            items.append(("Quit", "quit"))
        for i, (label, action) in enumerate(items):
            paint.button(screen, (64, 248 + i * 58, 290, 48), label, action, app.is_focused(action))
        records = app.records
        if records.runs:
            cleared = sum(records.defeated)
            best = f"Best {records.best_score:,}  ·  Floor {records.best_floor}"
            line = f"{best}  ·  {cleared} of 12 wardens"
            paint.text(screen, line, (WIDTH - 36, HEIGHT - 66), 18, INK, "strong", "bottomright")
        paint.credit(screen, WIDTH - 36, HEIGHT - 46, __version__)
        paint.hint(
            screen, [("Up/Down", "Choose"), ("Enter", "Open")], (WIDTH / 2 - 150, HEIGHT - 36)
        )

    # --- Hero choice ---

    def heroes(self, screen: pygame.Surface, app: App) -> None:
        """Choose a hero and a starting realm for a climb."""
        paint = self.paint
        index = app.hero
        kit = HEROES[index]
        self.backdrop(screen, app)
        self.heading(
            screen, "Choose your climber", "Each hero fights the wardens in their own way."
        )
        pedestal = (250, 470)
        glow = app.assets.glow(190, kit.color, 80)
        screen.blit(
            glow,
            glow.get_rect(center=(pedestal[0], pedestal[1] - 110)),
            special_flags=pygame.BLEND_RGB_ADD,
        )
        ellipse = pygame.Rect(0, 0, 280, 66)
        ellipse.center = pedestal
        pygame.draw.ellipse(screen, mix(NIGHT, kit.color, 0.25), ellipse)
        pygame.draw.ellipse(screen, kit.color, ellipse, 2)
        cycle = paint.time % 6
        clip, progress = ("idle", None)
        if 2 < cycle < 2.5:
            clip, progress = "attack", (cycle - 2) / 0.5
        elif 4 < cycle < 5:
            clip, progress = "special", cycle - 4
        frame = app.assets.frame("hero", index, clip, "south", paint.time, progress, 2.0)
        screen.blit(frame, frame.get_rect(midbottom=(pedestal[0], pedestal[1] + 14)))

        x = 470
        paint.text(screen, kit.name, (x, 150), 64, kit.color, "display")
        paint.text(screen, kit.title, (x + 2, 226), 22, INK, "strong")
        y = paint.paragraph(screen, kit.summary, (x + 2, 262), 420, 20, (200, 208, 232))
        rows = [
            ("Weapon", kit.weapon, f"{kit.damage:.0f} damage every {kit.cooldown:.2f} s"),
            ("Special", kit.special, f"{kit.cost:.0f} energy"),
        ]
        y += 12
        for label, name, detail in rows:
            paint.text(screen, label, (x + 2, y), 16, MUTED, "strong")
            paint.text(screen, name, (x + 92, y - 3), 22, INK, "strong")
            paint.text(screen, detail, (x + 92, y + 23), 17, MUTED)
            y += 58
        reached = app.records.reached[index]
        if reached:
            paint.text(
                screen,
                f"Best run: {reached} warden{'s' if reached > 1 else ''} defeated",
                (x + 2, y + 4),
                17,
                GOLD,
                "strong",
            )

        for i, hero in enumerate(HEROES):
            box = pygame.Rect(64 + i * 82, 552, 72, 80)
            selected = i == index
            paint.panel(
                screen,
                box,
                (24, 32, 70, 230) if selected else (14, 20, 46, 200),
                hero.color if selected else LINE,
                8,
            )
            face = app.assets.portrait("hero", i, 62)
            screen.blit(face, face.get_rect(midbottom=(box.centerx, box.bottom - 6)))
            paint.buttons.append(Button(box, f"hero:{i}"))
            if app.is_focused(f"hero:{i}"):
                pygame.draw.rect(screen, GOLD, box.inflate(6, 6), 2, border_radius=10)
        realm = app.start_realm
        unlocked = app.unlocked_realms
        realm_label = (
            f"Start: realm {realm + 1}, {REALMS[realm].name}"
            if unlocked > 1
            else "Start: realm 1, Frostworks"
        )
        paint.button(
            screen,
            (600, 552, 300, 36),
            "Begin the climb",
            "begin",
            app.is_focused("begin"),
            kit.color,
        )
        paint.button(
            screen,
            (600, 596, 300, 36),
            realm_label,
            "adjust:realm",
            app.is_focused("adjust:realm"),
            size=18,
            enabled=unlocked > 1,
        )
        paint.button(screen, (600, 640, 300, 36), "Back", "back", app.is_focused("back"), size=20)
        paint.hint(
            screen,
            [("Left/Right", "Hero"), ("Enter", "Begin"), ("Esc", "Back")],
            (300, HEIGHT - 30),
        )

    # --- Trials ---

    def trials(self, screen: pygame.Surface, app: App) -> None:
        """Pick any warden to fight on its own, at the first warden's strength."""
        paint = self.paint
        self.backdrop(screen, app)
        self.heading(screen, "Trials", "Fight one warden for practice. Your fastest win is kept.")
        kit = HEROES[app.hero]
        paint.button(
            screen,
            (WIDTH - 330, 52, 266, 44),
            f"Hero: {kit.name}",
            "adjust:hero",
            app.is_focused("adjust:hero"),
            kit.color,
            20,
        )
        for i, realm in enumerate(REALMS):
            column, row = i % 4, i // 4
            box = pygame.Rect(64 + column * 212, 150 + row * 164, 200, 152)
            focused = app.is_focused(f"trial:{i}")
            paint.panel(
                screen,
                box,
                (24, 32, 70, 236) if focused else (14, 20, 46, 214),
                realm.color if focused else LINE,
                10,
            )
            face = app.assets.portrait("warden", i, 96)
            screen.blit(face, face.get_rect(midbottom=(box.centerx, box.y + 104)))
            paint.text(screen, realm.warden.name, (box.x + 12, box.y + 108), 19, INK, "strong")
            best = app.records.trial_times[i]
            status = f"Best {best:.1f} s" if best else realm.name
            paint.text(screen, status, (box.x + 12, box.y + 130), 15, GOLD if best else realm.color)
            paint.buttons.append(Button(box, f"trial:{i}"))
        paint.hint(
            screen,
            [("Arrows", "Choose"), ("Enter", "Fight"), ("Esc", "Back")],
            (WIDTH / 2, HEIGHT - 26),
        )

    # --- Relics ---

    def reward(self, screen: pygame.Surface, app: App) -> None:
        """Choose one of three relics after a warden falls."""
        paint = self.paint
        run = app.run
        screen.blit(self._shade("dim"), (0, 0))
        realm = REALMS[(run.realm_index - 1) % WARDENS]
        paint.text(
            screen,
            f"{realm.warden.name} has fallen",
            (WIDTH / 2, 92),
            22,
            realm.color,
            "strong",
            "center",
        )
        paint.text(screen, "Choose a relic", (WIDTH / 2, 140), 56, INK, "display", "center")
        paint.text(
            screen,
            "It lasts for the rest of the run.",
            (WIDTH / 2, 188),
            20,
            MUTED,
            anchor="center",
        )
        for i, relic in enumerate(run.reward_options):
            item = ITEMS[relic.key]
            box = pygame.Rect(90 + i * 268, 236, 244, 330)
            focused = app.is_focused(f"relic:{i}")
            lift = -8 if focused else 0
            box.move_ip(0, lift)
            paint.panel(
                screen,
                box,
                (24, 32, 70, 240) if focused else (14, 20, 46, 226),
                item.color if focused else LINE,
                12,
            )
            glow = app.assets.glow(70, item.color, 90 if focused else 50)
            screen.blit(
                glow,
                glow.get_rect(center=(box.centerx, box.y + 78)),
                special_flags=pygame.BLEND_RGB_ADD,
            )
            paint.gem(screen, (box.centerx, box.y + 78), 30, item.color)
            paint.text(screen, relic.name, (box.centerx, box.y + 132), 28, INK, "title", "center")
            y = paint.paragraph(
                screen, relic.effect, (box.x + 20, box.y + 168), box.width - 40, 18, (200, 208, 232)
            )
            for line in preview(run.hero, relic.key):
                paint.text(screen, line, (box.x + 20, y + 8), 17, item.color, "strong")
                y += 24
            paint.keycap(screen, str(i + 1), (box.centerx - 13, box.bottom - 28))
            paint.buttons.append(Button(box, f"relic:{i}"))
        paint.hint(
            screen,
            [("1-3", "Choose"), ("Left/Right", "Compare"), ("Enter", "Take")],
            (WIDTH / 2, HEIGHT - 40),
        )

    # --- Results ---

    def results(self, screen: pygame.Surface, app: App) -> None:
        """How the run or the trial went, and what it improved."""
        paint = self.paint
        run = app.run
        screen.blit(self._shade("dim"), (0, 0))
        if run.trial is not None:
            title = "Trial won" if run.completed else "Trial lost"
            line = f"{REALMS[run.trial].warden.name}  ·  {HEROES[run.hero_index].name}"
        elif run.completed:
            title, line = "Summit reached", "All twelve wards are broken."
        else:
            title = "The climb ends"
            line = f"{HEROES[run.hero_index].name} fell in {run.realm_name}"
        paint.text(screen, title, (WIDTH / 2, 70), 64, INK, "display", "center")
        paint.text(screen, line, (WIDTH / 2, 124), 22, MUTED, anchor="center")
        fights = run.fights
        if run.trial is not None:
            fight = fights[-1] if fights else None
            arena = run.arena
            dealt = fight.damage_dealt if fight else arena.damage_dealt if arena else 0.0
            taken = fight.damage_taken if fight else arena.damage_taken if arena else 0.0
            stats = [
                ("Time", f"{fight.time:.1f} s" if fight else "-"),
                ("Damage dealt", f"{dealt:,.0f}"),
                ("Damage taken", f"{taken:,.0f}"),
                (
                    "Perfect slips",
                    str(fight.slips if fight else run.arena.total_slips if run.arena else 0),
                ),
            ]
        else:
            minutes, seconds = divmod(int(run.total_time), 60)
            stats = [
                ("Score", f"{run.score:,}"),
                ("Highest floor", str(run.highest_floor)),
                ("Wardens", f"{run.wardens_cleared} of {WARDENS}"),
                ("Best combo", f"{run.combo.best} floors"),
                ("Skyshards", str(run.shards)),
                ("Time", f"{minutes}:{seconds:02d}"),
            ]
        box = pygame.Rect(WIDTH // 2 - 300, 168, 600, 64 + (len(stats) + 1) // 2 * 64)
        paint.panel(screen, box, (14, 20, 46, 230))
        for i, (label, value) in enumerate(stats):
            x = box.x + 36 + (i % 2) * 290
            y = box.y + 30 + (i // 2) * 64
            paint.text(screen, label, (x, y), 17, MUTED, "strong", shadow=False)
            paint.text(screen, value, (x, y + 20), 30, INK, "heavy", shadow=False)
        y = box.bottom + 20
        for news in app.news[:3]:
            paint.gem(
                screen,
                (WIDTH / 2 - paint.render(news, 20, GOLD, "strong").get_width() / 2 - 18, y + 12),
                7,
            )
            paint.text(screen, news, (WIDTH / 2, y + 12), 20, GOLD, "strong", "center")
            y += 30
        again = "Fight again" if run.trial is not None else "Climb again"
        y = max(y + 14, HEIGHT - 190)
        paint.button(
            screen, (WIDTH // 2 - 160, y, 320, 44), again, "again", app.is_focused("again")
        )
        paint.button(
            screen,
            (WIDTH // 2 - 160, y + 52, 320, 44),
            "Choose another hero" if run.trial is None else "Choose another warden",
            "change",
            app.is_focused("change"),
        )
        paint.button(
            screen, (WIDTH // 2 - 160, y + 104, 320, 44), "Title", "title", app.is_focused("title")
        )

    # --- Pause ---

    def pause(self, screen: pygame.Surface, app: App) -> None:
        """The pause menu, over the frozen game."""
        paint = self.paint
        screen.blit(self._shade("dim"), (0, 0))
        paint.text(screen, "Paused", (WIDTH / 2, 150), 64, INK, "display", "center")
        items = [
            ("Resume", "resume"),
            ("Restart", "restart"),
            ("Settings", "settings"),
            ("How to play", "guide"),
            ("Leave the run", "title"),
        ]
        for i, (label, action) in enumerate(items):
            paint.button(
                screen,
                (WIDTH // 2 - 150, 226 + i * 56, 300, 46),
                label,
                action,
                app.is_focused(action),
            )
        run = app.run
        if run.journal:
            paint.text(screen, "This run", (WIDTH / 2, 528), 16, MUTED, "strong", "center")
            for i, line in enumerate(run.journal[-3:]):
                paint.text(screen, line, (WIDTH / 2, 552 + i * 24), 17, INK, anchor="center")

    # --- Settings ---

    def settings(self, screen: pygame.Surface, app: App) -> None:
        """Sound, motion and keys."""
        paint = self.paint
        s = app.settings
        self.backdrop(screen, app)
        self.heading(screen, "Settings", "Saved as you change them.")
        left = [
            (f"Music  {round(s.music * 100)}%", "adjust:music"),
            (f"Effects  {round(s.volume * 100)}%", "adjust:volume"),
            (f"Sound  {'off' if s.muted else 'on'}", "toggle:muted"),
            (f"Reduced motion  {'on' if s.reduced_motion else 'off'}", "toggle:motion"),
            (f"Keys  {s.layout.title()}", "adjust:layout"),
        ]
        for i, (label, action) in enumerate(left):
            paint.button(
                screen, (64, 160 + i * 54, 340, 44), label, action, app.is_focused(action), size=21
            )
        paint.text(screen, "Key bindings", (470, 160), 18, MUTED, "strong")
        for i, action in enumerate(ACTIONS):
            box = (470, 188 + i * 46, 420, 40)
            waiting = app.binding == action
            key = "Press a key" if waiting else paint.key_label(s.keys[action])
            paint.button(
                screen,
                box,
                ACTION_LABELS[action],
                f"bind:{action}",
                app.is_focused(f"bind:{action}") or waiting,
                size=19,
            )
            paint.keycap(
                screen,
                key,
                (
                    box[0]
                    + box[2]
                    - 18
                    - max(26, paint.render(key, 17, INK, "heavy").get_width() + 14),
                    box[1] + 20,
                ),
            )
        paint.button(screen, (64, 446, 340, 44), "Back", "back", app.is_focused("back"), size=21)
        if app.binding:
            paint.text(
                screen,
                "Press the new key. Escape cancels.",
                (WIDTH / 2, HEIGHT - 70),
                20,
                GOLD,
                "strong",
                "center",
            )
        elif app.message:
            paint.text(screen, app.message, (WIDTH / 2, HEIGHT - 70), 20, GOLD, "strong", "center")
        paint.text(
            screen,
            "M mutes at any time. F11 switches full screen on the desktop.",
            (64, 516),
            17,
            MUTED,
        )

    # --- Guide ---

    def guide(self, screen: pygame.Surface, app: App) -> None:
        """How the climb and the fights work."""
        paint = self.paint
        keys = app.settings.keys
        left, right, jump, attack, special, dash = (
            paint.key_label(keys[action])
            for action in ("left", "right", "jump", "attack", "special", "dash")
        )
        self.backdrop(screen, app)
        self.heading(screen, "How to play")
        columns = [
            (
                "The climb",
                TEAL,
                [
                    f"Run with {left} and {right}, jump with {jump}.",
                    "Speed lifts you higher, so run before you jump.",
                    "Land two or more floors up in a row for a combo. Long combos score far more.",
                    "The view rises faster and faster. Falling below it ends the run.",
                    "Skyshards give energy. Every eighth floor holds a relic.",
                    f"Every {FLOORS_PER_WARDEN} floors a gate leads to a warden.",
                ],
            ),
            (
                "The fights",
                GOLD,
                [
                    f"Move anywhere with the four move keys. {jump} jumps, twice in the air.",
                    f"{attack} or the left mouse button attacks.",
                    f"{special} or the right mouse button is your special.",
                    "Gold marks where an attack will land. Red is the attack itself.",
                    "Rings travel along the floor: jump over them.",
                    f"Dash with {dash} through an attack as it lands: a Perfect slip.",
                    "Three slips release a pulse. Wardens grow stronger at 70% and 35%.",
                ],
            ),
        ]
        for i, (title, color, lines) in enumerate(columns):
            x = 64 + i * 430
            paint.text(screen, title, (x, 140), 30, color, "title")
            y = 186.0
            for line in lines:
                paint.gem(screen, (x + 6, y + 11), 5, color)
                y = paint.paragraph(screen, line, (x + 22, y), 380, 19, (210, 216, 236)) + 8
        paint.button(screen, (64, HEIGHT - 96, 240, 44), "Back", "back", app.is_focused("back"))

    # --- Records ---

    def records(self, screen: pygame.Surface, app: App) -> None:
        """Best results and every warden met so far."""
        paint = self.paint
        r = app.records
        self.backdrop(screen, app)
        self.heading(screen, "Records", "Kept on this device.")
        stats = [
            ("Best score", f"{r.best_score:,}"),
            ("Highest floor", str(r.best_floor)),
            ("Runs", str(r.runs)),
            ("Summits", str(r.summits)),
        ]
        for i, (label, value) in enumerate(stats):
            box = pygame.Rect(64 + i * 212, 150, 200, 84)
            paint.panel(screen, box, (14, 20, 46, 220))
            paint.text(screen, label, (box.x + 18, box.y + 14), 16, MUTED, "strong", shadow=False)
            paint.text(screen, value, (box.x + 18, box.y + 36), 32, INK, "heavy", shadow=False)
        paint.text(screen, "Wardens", (64, 262), 18, MUTED, "strong")
        for i, realm in enumerate(REALMS):
            x = 64 + (i % 2) * 424
            y = 292 + (i // 2) * 44
            done = r.defeated[i]
            paint.gem(screen, (x + 8, y + 12), 7, realm.color if done else (60, 68, 104))
            paint.text(screen, realm.warden.name, (x + 26, y), 20, INK if done else MUTED, "strong")
            best = r.trial_times[i]
            note = f"Trial {best:.1f} s" if best else ("Defeated" if done else "Not yet")
            paint.text(
                screen, note, (x + 400, y + 2), 17, GOLD if best else MUTED, anchor="topright"
            )
        paint.button(screen, (64, HEIGHT - 96, 240, 44), "Back", "back", app.is_focused("back"))

    # --- Loading ---

    def loading(self, screen: pygame.Surface, app: App) -> None:
        """Shown while a warden's art is still downloading in the browser."""
        paint = self.paint
        screen.blit(self._shade("dim"), (0, 0))
        realm = REALMS[app.run.realm_index]
        paint.text(
            screen, "The gate opens", (WIDTH / 2, HEIGHT / 2 - 40), 48, INK, "display", "center"
        )
        paint.text(
            screen,
            f"Bringing {realm.warden.name} into the arena",
            (WIDTH / 2, HEIGHT / 2 + 12),
            20,
            MUTED,
            anchor="center",
        )
        paint.bar(
            screen, (WIDTH // 2 - 160, HEIGHT // 2 + 50, 320, 6), app.host.progress(), realm.color
        )
