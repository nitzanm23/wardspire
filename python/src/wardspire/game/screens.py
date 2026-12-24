"""WardSpire: the menus. Title, hero choice, trials, relics, results, settings and the guide.

Each screen draws itself from the app's state and records its buttons with the painter. The
app moves the focus between those buttons with the arrow keys, by their place on the screen,
and runs a button's action on Enter or a click. A button whose action starts with `adjust:`
takes Left and Right as a change of value instead, as a slider does.

Every word comes from words.py in the language in use. In Hebrew the painter mirrors the
layout, so the screens still place everything from the left, and use `paint.place` and
`paint.at` for the pictures they draw themselves.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

from .. import __version__
from ..catalog import HEROES, REALMS
from ..config import FLOORS_PER_WARDEN, HEIGHT, WARDENS, WIDTH
from ..items import ITEMS, preview
from ..records import ACTIONS
from ..words import NATIVE, counted, current, say, tr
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
        """The cover painting under a shade, drifting slowly. The two are joined once. The side
        shade darkens the side the menu is on, the right one when the menu is mirrored."""
        covers = app.assets.covers
        key = f"{shade}-mirrored" if self.paint.mirror and shade == "left" else shade
        if key not in covers:
            image = app.assets.cover.copy()
            layer = self._shade(shade, image.get_size(), 40)
            if key != shade:
                layer = pygame.transform.flip(layer, True, False)
            image.blit(layer, (0, 0))
            covers[key] = image
        shade = key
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
        mark(screen, (paint.at(100), 112), 88)
        paint.text(screen, "WardSpire", (156, 62), 84, INK, "display")
        paint.text(screen, say("tagline"), (66, 178), 23, (214, 220, 240), "strong")
        items = [
            (say("climb"), "climb"),
            (say("trials"), "trials"),
            (say("records"), "records"),
            (say("settings"), "settings"),
            (say("guide"), "guide"),
        ]
        if app.host.can_quit:
            items.append((say("quit"), "quit"))
        for i, (label, action) in enumerate(items):
            paint.button(screen, (64, 248 + i * 58, 290, 48), label, action, app.is_focused(action))
        records = app.records
        if records.runs:
            line = say(
                "title_best",
                score=f"{records.best_score:,}",
                floor=records.best_floor,
                cleared=sum(records.defeated),
            )
            paint.text(screen, line, (WIDTH - 36, HEIGHT - 66), 18, INK, "strong", "bottomright")
        paint.credit(screen, WIDTH - 36, HEIGHT - 46, __version__)
        paint.hint(
            screen,
            [(say("key_updown"), say("choose")), ("Enter", say("open"))],
            (WIDTH / 2 - 150, HEIGHT - 36),
        )

    # --- Hero choice ---

    def heroes(self, screen: pygame.Surface, app: App) -> None:
        """Choose a hero and a starting realm for a climb."""
        paint = self.paint
        index = app.hero
        kit = HEROES[index]
        self.backdrop(screen, app)
        self.heading(screen, say("heroes_title"), say("heroes_line"))
        pedestal = (paint.at(250), 470)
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
        paint.text(screen, tr(kit.name), (x, 150), 64, kit.color, "display")
        paint.text(screen, tr(kit.title), (x + 2, 226), 22, INK, "strong")
        y = paint.paragraph(screen, tr(kit.summary), (x + 2, 262), 420, 20, (200, 208, 232))
        detail = say("weapon_detail", damage=f"{kit.damage:.0f}", cooldown=f"{kit.cooldown:.2f}")
        rows = [
            (say("weapon"), tr(kit.weapon), detail),
            (say("special"), tr(kit.special), say("special_detail", cost=f"{kit.cost:.0f}")),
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
                counted(reached, "best_run_one", "best_run"),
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
            spot = paint.place(box)
            screen.blit(face, face.get_rect(midbottom=(spot.centerx, spot.bottom - 6)))
            paint.buttons.append(Button(spot, f"hero:{i}"))
            if app.is_focused(f"hero:{i}"):
                pygame.draw.rect(screen, GOLD, spot.inflate(6, 6), 2, border_radius=10)
        realm = app.start_realm
        unlocked = app.unlocked_realms
        realm_label = say("start_realm", number=realm + 1, name=tr(REALMS[realm].name))
        paint.button(
            screen,
            (600, 552, 300, 36),
            say("begin"),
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
        paint.button(
            screen, (600, 640, 300, 36), say("back"), "back", app.is_focused("back"), size=20
        )
        paint.hint(
            screen,
            [
                (say("key_leftright"), say("hero_key")),
                ("Enter", say("begin_key")),
                ("Esc", say("back")),
            ],
            (300, HEIGHT - 30),
        )

    # --- Trials ---

    def trials(self, screen: pygame.Surface, app: App) -> None:
        """Pick any warden to fight on its own, at the first warden's strength."""
        paint = self.paint
        self.backdrop(screen, app)
        self.heading(screen, say("trials"), say("trials_line"))
        kit = HEROES[app.hero]
        paint.button(
            screen,
            (WIDTH - 330, 52, 266, 44),
            say("trial_hero", name=tr(kit.name)),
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
            spot = paint.place(box)
            screen.blit(face, face.get_rect(midbottom=(spot.centerx, box.y + 104)))
            name = tr(realm.warden.name)
            paint.text(screen, name, (box.x + 12, box.y + 108), 19, INK, "strong")
            best = app.records.trial_times[i]
            status = say("trial_best", time=f"{best:.1f}") if best else tr(realm.name)
            paint.text(screen, status, (box.x + 12, box.y + 130), 15, GOLD if best else realm.color)
            paint.buttons.append(Button(spot, f"trial:{i}"))
        paint.hint(
            screen,
            [(say("key_arrows"), say("choose")), ("Enter", say("fight_key")), ("Esc", say("back"))],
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
            say("fallen", name=tr(realm.warden.name)),
            (WIDTH / 2, 92),
            22,
            realm.color,
            "strong",
            "center",
        )
        paint.text(screen, say("choose_relic"), (WIDTH / 2, 140), 56, INK, "display", "center")
        paint.text(
            screen,
            say("relic_lasts"),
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
            spot = paint.place(box)
            screen.blit(
                glow,
                glow.get_rect(center=(spot.centerx, box.y + 78)),
                special_flags=pygame.BLEND_RGB_ADD,
            )
            paint.gem(screen, (box.centerx, box.y + 78), 30, item.color)
            name = tr(relic.name)
            paint.text(screen, name, (box.centerx, box.y + 132), 28, INK, "title", "center")
            y = paint.paragraph(
                screen,
                tr(relic.effect),
                (box.x + 20, box.y + 168),
                box.width - 40,
                18,
                (200, 208, 232),
            )
            for line in preview(run.hero, relic.key):
                paint.text(screen, line, (box.x + 20, y + 8), 17, item.color, "strong")
                y += 24
            paint.keycap(screen, str(i + 1), (box.centerx - 13, box.bottom - 28))
            paint.buttons.append(Button(spot, f"relic:{i}"))
        paint.hint(
            screen,
            [
                ("1-3", say("choose")),
                (say("key_leftright"), say("compare")),
                ("Enter", say("take")),
            ],
            (WIDTH / 2, HEIGHT - 40),
        )

    # --- Results ---

    def results(self, screen: pygame.Surface, app: App) -> None:
        """How the run or the trial went, and what it improved."""
        paint = self.paint
        run = app.run
        screen.blit(self._shade("dim"), (0, 0))
        hero = tr(HEROES[run.hero_index].name)
        if run.trial is not None:
            title = say("trial_won") if run.completed else say("trial_lost")
            line = f"{tr(REALMS[run.trial].warden.name)}  ·  {hero}"
        elif run.completed:
            title, line = say("summit"), say("summit_line")
        else:
            title = say("climb_ends")
            line = say("fell_in", hero=hero, realm=run.realm_name)
        paint.text(screen, title, (WIDTH / 2, 70), 64, INK, "display", "center")
        paint.text(screen, line, (WIDTH / 2, 124), 22, MUTED, anchor="center")
        fights = run.fights
        if run.trial is not None:
            fight = fights[-1] if fights else None
            arena = run.arena
            dealt = fight.damage_dealt if fight else arena.damage_dealt if arena else 0.0
            taken = fight.damage_taken if fight else arena.damage_taken if arena else 0.0
            stats = [
                (say("time"), say("seconds", time=f"{fight.time:.1f}") if fight else "-"),
                (say("dealt"), f"{dealt:,.0f}"),
                (say("taken"), f"{taken:,.0f}"),
                (
                    say("perfect_slips"),
                    str(fight.slips if fight else run.arena.total_slips if run.arena else 0),
                ),
            ]
        else:
            minutes, seconds = divmod(int(run.total_time), 60)
            stats = [
                (say("score"), f"{run.score:,}"),
                (say("highest_floor"), str(run.highest_floor)),
                (say("wardens"), say("of", count=run.wardens_cleared, total=WARDENS)),
                (say("best_combo"), say("floors", count=run.combo.best)),
                (say("skyshards"), str(run.shards)),
                (say("time"), f"{minutes}:{seconds:02d}"),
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
        again = say("fight_again") if run.trial is not None else say("climb_again")
        y = max(y + 14, HEIGHT - 190)
        paint.button(
            screen, (WIDTH // 2 - 160, y, 320, 44), again, "again", app.is_focused("again")
        )
        paint.button(
            screen,
            (WIDTH // 2 - 160, y + 52, 320, 44),
            say("another_hero") if run.trial is None else say("another_warden"),
            "change",
            app.is_focused("change"),
        )
        paint.button(
            screen,
            (WIDTH // 2 - 160, y + 104, 320, 44),
            say("title"),
            "title",
            app.is_focused("title"),
        )

    # --- Pause ---

    def pause(self, screen: pygame.Surface, app: App) -> None:
        """The pause menu, over the frozen game."""
        paint = self.paint
        screen.blit(self._shade("dim"), (0, 0))
        paint.text(screen, say("paused"), (WIDTH / 2, 150), 64, INK, "display", "center")
        items = [
            (say("resume"), "resume"),
            (say("restart"), "restart"),
            (say("settings"), "settings"),
            (say("guide"), "guide"),
            (say("leave"), "title"),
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
            paint.text(screen, say("this_run"), (WIDTH / 2, 528), 16, MUTED, "strong", "center")
            for i, line in enumerate(run.journal[-3:]):
                paint.text(screen, line, (WIDTH / 2, 552 + i * 24), 17, INK, anchor="center")

    # --- Settings ---

    def settings(self, screen: pygame.Surface, app: App) -> None:
        """Sound, motion, keys and language."""
        paint = self.paint
        s = app.settings
        self.backdrop(screen, app)
        self.heading(screen, say("settings"), say("settings_line"))
        left = [
            (say("music", value=round(s.music * 100)), "adjust:music"),
            (say("effects", value=round(s.volume * 100)), "adjust:volume"),
            (say("sound_off" if s.muted else "sound_on"), "toggle:muted"),
            (say("motion_on" if s.reduced_motion else "motion_off"), "toggle:motion"),
            (say("keys", layout=say(f"layout_{s.layout}")), "adjust:layout"),
            (say("language", name=NATIVE[current()]), "adjust:language"),
        ]
        for i, (label, action) in enumerate(left):
            paint.button(
                screen, (64, 160 + i * 54, 340, 44), label, action, app.is_focused(action), size=21
            )
        paint.text(screen, say("bindings"), (470, 160), 18, MUTED, "strong")
        for i, action in enumerate(ACTIONS):
            box = (470, 188 + i * 46, 420, 40)
            waiting = app.binding == action
            key = say("press_key") if waiting else paint.key_label(s.keys[action])
            paint.button(
                screen,
                box,
                say(f"action_{action}"),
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
        paint.button(
            screen, (64, 500, 340, 44), say("back"), "back", app.is_focused("back"), size=21
        )
        if app.binding:
            paint.text(
                screen,
                say("press_new"),
                (WIDTH / 2, HEIGHT - 70),
                20,
                GOLD,
                "strong",
                "center",
            )
        elif app.message:
            paint.text(screen, app.message, (WIDTH / 2, HEIGHT - 70), 20, GOLD, "strong", "center")
        paint.text(screen, say("settings_note"), (64, 570), 17, MUTED)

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
        self.heading(screen, say("guide"))
        columns = [
            (
                say("the_climb"),
                TEAL,
                [
                    say("guide_run", left=left, right=right, jump=jump),
                    say("guide_speed"),
                    say("guide_combo"),
                    say("guide_view"),
                    say("guide_shards"),
                    say("guide_gate", floors=FLOORS_PER_WARDEN),
                ],
            ),
            (
                say("the_fights"),
                GOLD,
                [
                    say("guide_move", jump=jump),
                    say("guide_attack", attack=attack),
                    say("guide_special", special=special),
                    say("guide_marks"),
                    say("guide_rings"),
                    say("guide_slip", dash=dash),
                    say("guide_pulse"),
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
        paint.button(
            screen, (64, HEIGHT - 96, 240, 44), say("back"), "back", app.is_focused("back")
        )

    # --- Records ---

    def records(self, screen: pygame.Surface, app: App) -> None:
        """Best results and every warden met so far."""
        paint = self.paint
        r = app.records
        self.backdrop(screen, app)
        self.heading(screen, say("records"), say("records_line"))
        stats = [
            (say("best_score"), f"{r.best_score:,}"),
            (say("highest_floor"), str(r.best_floor)),
            (say("runs"), str(r.runs)),
            (say("summits"), str(r.summits)),
        ]
        for i, (label, value) in enumerate(stats):
            box = pygame.Rect(64 + i * 212, 150, 200, 84)
            paint.panel(screen, box, (14, 20, 46, 220))
            paint.text(screen, label, (box.x + 18, box.y + 14), 16, MUTED, "strong", shadow=False)
            paint.text(screen, value, (box.x + 18, box.y + 36), 32, INK, "heavy", shadow=False)
        paint.text(screen, say("wardens"), (64, 262), 18, MUTED, "strong")
        for i, realm in enumerate(REALMS):
            x = 64 + (i % 2) * 424
            y = 292 + (i // 2) * 44
            done = r.defeated[i]
            paint.gem(screen, (x + 8, y + 12), 7, realm.color if done else (60, 68, 104))
            name = tr(realm.warden.name)
            paint.text(screen, name, (x + 26, y), 20, INK if done else MUTED, "strong")
            best = r.trial_times[i]
            if best:
                note = say("record_trial", time=f"{best:.1f}")
            else:
                note = say("defeated") if done else say("not_yet")
            paint.text(
                screen, note, (x + 400, y + 2), 17, GOLD if best else MUTED, anchor="topright"
            )
        paint.button(
            screen, (64, HEIGHT - 96, 240, 44), say("back"), "back", app.is_focused("back")
        )

    # --- Loading ---

    def loading(self, screen: pygame.Surface, app: App) -> None:
        """Shown while a warden's art is still downloading in the browser."""
        paint = self.paint
        screen.blit(self._shade("dim"), (0, 0))
        realm = REALMS[app.run.realm_index]
        paint.text(
            screen, say("gate_opens"), (WIDTH / 2, HEIGHT / 2 - 40), 48, INK, "display", "center"
        )
        paint.text(
            screen,
            say("bringing", name=tr(realm.warden.name)),
            (WIDTH / 2, HEIGHT / 2 + 12),
            20,
            MUTED,
            anchor="center",
        )
        paint.bar(
            screen, (WIDTH // 2 - 160, HEIGHT // 2 + 50, 320, 6), app.host.progress(), realm.color
        )
