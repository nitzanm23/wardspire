"""WardSpire: drawing the climb. The realm behind, the ledges, the hero, and the climb's HUD.

The view only reads the run. Particles react to the run's events, but they live here and have
their own random numbers, so drawing can never change how the climb plays.
"""

from __future__ import annotations

import math

import pygame

from ..animation import Direction
from ..catalog import HEROES, REALMS
from ..config import COMBO_WINDOW, FLOORS_PER_WARDEN, HEIGHT, PLAYER_HEIGHT, PLAYER_WIDTH, WIDTH
from ..expedition import Expedition
from ..items import ITEMS, cache_relic
from ..words import say, tr
from .assets import Assets
from .effects import Particles
from .ui import ENERGY, GOLD, HEALTH, INK, MUTED, Painter, mix

# How tall the hero is drawn on the climb, as a share of the frame
HERO_SCALE = 0.62


class ClimbView:
    """Draws a run while it climbs."""

    def __init__(self, assets: Assets, painter: Painter) -> None:
        self.assets = assets
        self.paint = painter
        self.particles = Particles()
        self.previous_realm: int | None = None
        self.realm = -1
        self.fade = 0.0
        self.time = 0.0
        self.trail: list[tuple[float, float, int, float]] = []

    def reset(self) -> None:
        """Forget the last run's particles."""
        self.particles = Particles()
        self.trail = []
        self.realm = -1

    def update(self, dt: float, run: Expedition, events: list[str], reduced: bool) -> None:
        """Advance the effects and react to the run's events."""
        self.time += dt
        if run.realm_index != self.realm:
            self.previous_realm = self.realm if self.realm >= 0 else None
            self.realm = run.realm_index
            self.fade = 1.2 if self.previous_realm is not None else 0.0
        self.fade = max(0.0, self.fade - dt)
        p = run.player
        foot = (p.x + PLAYER_WIDTH / 2, p.y + PLAYER_HEIGHT)
        hero = HEROES[run.hero_index].color
        accent = REALMS[run.realm_index].color
        if not reduced:
            if "jump" in events:
                self.particles.burst(*foot, (200, 210, 235), 8, 120, 300, math.pi, -math.pi / 2)
            if "land" in events:
                self.particles.burst(
                    *foot, (190, 200, 225), 10, 140, 260, math.pi * 0.8, -math.pi / 2
                )
            if "combo" in events:
                self.particles.burst(
                    foot[0], foot[1] - 24, GOLD if run.combo.overdrive else hero, 30, 300
                )
            if "perfect" in events:
                self.particles.burst(foot[0], foot[1] - 10, accent, 22, 240)
            if "shard" in events or "collect" in events:
                self.particles.burst(foot[0], foot[1] - 40, GOLD, 26, 260)
            if "relic" in events:
                self.particles.burst(foot[0], foot[1] - 40, (220, 190, 255), 40, 320)
            if abs(p.vx) > 420 or p.spin > 0:
                self.trail.append((p.x, p.y, p.facing, 0.2))
        if "combo" in events and run.combo.floors >= 2:
            label = say("floors", count=run.combo.floors)
            self.particles.label(foot[0], foot[1] - 70, label, GOLD)
        if "perfect" in events:
            self.particles.label(foot[0], foot[1] - 70, say("clean_landing"), accent)
        self.trail = [(x, y, f, life - dt) for x, y, f, life in self.trail if life > dt][-8:]
        self.particles.update(dt)

    # --- Scene ---

    def draw(self, scene: pygame.Surface, run: Expedition, reduced: bool) -> None:
        """Draw the climb's world, without the HUD."""
        self._backdrop(scene, run, reduced)
        self._ledges(scene, run)
        self._hero(scene, run, reduced)
        self._particles(scene, run)

    def _backdrop(self, scene: pygame.Surface, run: Expedition, reduced: bool) -> None:
        drift = 0.0 if reduced else math.sin(self.time * 0.07) * 14
        offset = (-40 + round(drift), -40 + round((run.camera * 0.04) % 40 - 20))
        shade = self._shade()
        scene.blit(self.assets.backdrop(self.realm, shade), offset)
        if self.fade and self.previous_realm is not None:
            old = self.assets.backdrop(self.previous_realm, shade).copy()
            old.set_alpha(round(255 * self.fade / 1.2))
            scene.blit(old, offset)
        accent = REALMS[self.realm].color
        motes = 30 if not reduced else 0
        for i in range(motes):
            x = (i * 157 + math.sin(i + self.time * 0.3) * 30) % WIDTH
            y = (i * 91 + self.time * (8 + i % 7 * 3) - run.camera * 0.12) % HEIGHT
            color = mix((20, 26, 50), accent, 0.35 + 0.25 * math.sin(i) ** 2)
            pygame.draw.circle(scene, color, (round(x), round(y)), 1 + i % 3)

    def _shade(self) -> pygame.Surface:
        """A darker band at the top and bottom, so the HUD and the ledges stand out."""
        key = ("climb-shade",)

        def make() -> pygame.Surface:
            image = pygame.Surface((WIDTH + 80, HEIGHT + 80), pygame.SRCALPHA)
            for y in range(HEIGHT + 80):
                edge = max(0.0, 1 - min(y, HEIGHT + 80 - y) / 190)
                pygame.draw.line(
                    image, (6, 9, 24, round(40 + 150 * edge**1.6)), (0, y), (WIDTH + 80, y)
                )
            return image

        return self.paint.panels.get_or(key, make)

    def _ledges(self, scene: pygame.Surface, run: Expedition) -> None:
        for platform in run.platforms:
            y = round(platform.y - run.camera)
            if not -140 < y < HEIGHT + 50:
                continue
            # Floor 0 and the floors of a realm share its ledges. The gate belongs to its realm.
            realm = (run.first_realm + max(0, platform.number - 1) // FLOORS_PER_WARDEN) % 12
            if run.trial is not None:
                realm = run.trial
            accent = REALMS[realm].color
            x, width = round(platform.x), round(platform.width)
            height = 40 if platform.gate else 30
            pygame.draw.rect(scene, (4, 6, 18), (x + 4, y + 9, width, height), border_radius=6)
            scene.blit(self.assets.ledge(realm, width, height), (x, y))
            if platform.gate and platform.number:
                self._gate(scene, platform.number, y, x, width, realm)
            elif platform.number and platform.number % 5 == 0:
                self.paint.text(
                    scene, str(platform.number), (x + 10, y + 34), 16, mix(accent, INK, 0.6)
                )
            if platform.shard and not platform.collected:
                bob = math.sin(self.time * 3 + platform.number) * 4
                self._light(scene, (platform.center, y - 44 + bob), 30, GOLD)
                self.paint.gem(scene, (platform.center, y - 44 + bob), 10, GOLD)
            n = platform.number
            if n and n % 8 == 0 and n not in run.caches and run.trial is None:
                color = ITEMS[cache_relic(n)].color
                center = (platform.center - 30, y - 50 + math.sin(self.time * 2.4) * 3)
                self._light(scene, center, 40, color)
                pygame.draw.circle(scene, mix(color, (10, 10, 30), 0.5), center, 15)
                pygame.draw.circle(scene, color, center, 15, 3)
                self.paint.gem(scene, center, 7, color)

    def _gate(
        self, scene: pygame.Surface, number: int, y: int, x: int, width: int, realm: int
    ) -> None:
        accent = REALMS[realm].color
        warden = REALMS[realm].warden
        glow = 0.6 + 0.4 * math.sin(self.time * 2)
        for side in (x + 60, x + width - 60):
            pygame.draw.line(scene, accent, (side, y), (side, y - 110), 4)
            self._light(scene, (side, y - 118), 46, accent)
            self.paint.gem(scene, (side, y - 118), 12, mix(accent, INK, glow * 0.5))
        gate = say("gate", number=number)
        self.paint.text(scene, gate, (WIDTH / 2, y + 20), 20, INK, "strong", "center")
        self.paint.text(
            scene, tr(warden.name), (WIDTH / 2, y - 64), 34, accent, "display", "center"
        )
        self.paint.text(scene, say("land_here"), (WIDTH / 2, y - 30), 18, MUTED, anchor="center")

    def _light(
        self,
        scene: pygame.Surface,
        center: tuple[float, float],
        radius: int,
        color: tuple[int, int, int],
    ) -> None:
        glow = self.assets.glow(radius, color)
        scene.blit(
            glow,
            glow.get_rect(center=(round(center[0]), round(center[1]))),
            special_flags=pygame.BLEND_RGB_ADD,
        )

    def _hero(self, scene: pygame.Surface, run: Expedition, reduced: bool) -> None:
        p = run.player
        hero = HEROES[run.hero_index]
        direction: Direction = "east" if p.facing > 0 else "west"
        foot = (round(p.x + PLAYER_WIDTH / 2), round(p.y + PLAYER_HEIGHT - run.camera + 4))
        if not reduced:
            for x, y, facing, life in self.trail:
                ghost = self.assets.frame(
                    "hero",
                    run.hero_index,
                    "dash",
                    "east" if facing > 0 else "west",
                    scale=HERO_SCALE,
                ).copy()
                ghost.fill((*hero.color, 0), special_flags=pygame.BLEND_RGB_MULT)
                ghost.set_alpha(round(70 * life / 0.2))
                spot = (round(x + PLAYER_WIDTH / 2), round(y + PLAYER_HEIGHT - run.camera + 4))
                scene.blit(ghost, ghost.get_rect(midbottom=spot))
        if run.combo.active or p.spin > 0:
            color = GOLD if run.combo.overdrive else hero.color
            self._light(scene, (foot[0], foot[1] - 36), 70 if run.combo.overdrive else 52, color)
            if not reduced:
                radius = 42 if run.combo.overdrive else 34
                box = pygame.Rect(0, 0, radius * 2, radius * 2)
                box.center = (foot[0], foot[1] - 36)
                for i in range(3):
                    angle = self.time * 7 + i * math.tau / 3
                    pygame.draw.arc(scene, color, box, angle, angle + 1.3, 3)
        if not p.grounded:
            clip = "jump"
        elif abs(p.vx) > 24:
            clip = "run"
        else:
            clip = "idle"
        speed = 1 + abs(p.vx) / 400
        image = self.assets.frame(
            "hero", run.hero_index, clip, direction, p.animation_time * speed, scale=HERO_SCALE
        )
        if p.spin > 0 and not reduced:
            image = self.assets.frame("hero", run.hero_index, "dash", direction, scale=HERO_SCALE)
            image = pygame.transform.rotate(image, -p.facing * p.spin / 0.65 * 360)
            scene.blit(image, image.get_rect(center=(foot[0], foot[1] - 40)))
            return
        if p.landing > 0 and not reduced:
            squash = 1 - p.landing * 0.6
            image = pygame.transform.smoothscale(
                image, (round(image.get_width() * (2 - squash)), round(image.get_height() * squash))
            )
        scene.blit(image, image.get_rect(midbottom=foot))

    def _particles(self, scene: pygame.Surface, run: Expedition) -> None:
        for p in self.particles.items:
            y = p.y - run.camera
            if -10 <= y <= HEIGHT + 10:
                t = p.life / p.total
                radius = max(1, round(p.size * (0.4 + 0.6 * t)))
                pygame.draw.circle(
                    scene, mix((8, 10, 24), p.color, t), (round(p.x), round(y)), radius
                )
        for label in self.particles.labels:
            alpha = round(255 * min(1.0, label.life * 2.5))
            x = max(90, min(WIDTH - 90, label.x))
            self.paint.text(
                scene,
                label.text,
                (x, label.y - run.camera),
                22,
                label.color,
                "heavy",
                "center",
                alpha=alpha,
            )

    # --- HUD ---

    def hud(self, screen: pygame.Surface, run: Expedition, best: int) -> None:
        """Draw the climb's score, progress, combo and the hero's meters."""
        paint = self.paint
        realm = REALMS[run.realm_index]
        accent = realm.color
        paint.panel(screen, (18, 16, 214, 70), (10, 14, 36, 214))
        paint.text(screen, say("score"), (34, 26), 16, MUTED, "strong", shadow=False)
        paint.text(screen, f"{run.score:,}", (34, 42), 34, INK, "heavy", shadow=False)
        record = say("best", score=f"{best:,}")
        paint.text(screen, record, (214, 30), 15, MUTED, anchor="topright", shadow=False)

        gate = run.boundary if run.trial is None else FLOORS_PER_WARDEN
        start = gate - FLOORS_PER_WARDEN
        progress = (run.highest_floor - start) / FLOORS_PER_WARDEN
        paint.panel(screen, (WIDTH // 2 - 150, 16, 300, 70), (10, 14, 36, 214))
        paint.text(
            screen,
            say("floor", number=run.highest_floor),
            (WIDTH / 2 - 132, 24),
            28,
            INK,
            "heavy",
            shadow=False,
        )
        paint.text(
            screen,
            tr(realm.name),
            (WIDTH / 2 + 132, 30),
            17,
            accent,
            "strong",
            "topright",
            shadow=False,
        )
        paint.bar(screen, (WIDTH // 2 - 132, 66, 248, 8), progress, accent)
        paint.gem(screen, (WIDTH / 2 + 128, 70), 9, GOLD if progress >= 1 else accent)

        paint.panel(screen, (WIDTH - 232, 16, 214, 70), (10, 14, 36, 214))
        if run.combo.active:
            label = say("overdrive") if run.combo.overdrive else say("combo")
            color = GOLD if run.combo.overdrive else HEROES[run.hero_index].color
            paint.text(screen, label, (WIDTH - 216, 24), 18, color, "strong", shadow=False)
            paint.text(
                screen,
                f"x{run.combo.multiplier}",
                (WIDTH - 34, 22),
                30,
                INK,
                "heavy",
                "topright",
                shadow=False,
            )
            floors = say("floors", count=run.combo.floors)
            paint.text(screen, floors, (WIDTH - 216, 48), 17, MUTED, shadow=False)
            paint.bar(screen, (WIDTH - 216, 72, 182, 6), run.combo.timer / COMBO_WINDOW, color)
        else:
            shards = say("skyshards")
            paint.text(screen, shards, (WIDTH - 216, 26), 18, MUTED, "strong", shadow=False)
            paint.gem(screen, (WIDTH - 206, 62), 9, GOLD)
            paint.text(screen, str(run.shards), (WIDTH - 188, 46), 30, INK, "heavy", shadow=False)
            paint.text(
                screen,
                say("best_combo_count", count=run.combo.best),
                (WIDTH - 34, 56),
                16,
                MUTED,
                anchor="topright",
                shadow=False,
            )

        self.vitals(screen, run)
        if run.banner_time > 0:
            alpha = round(
                255 * min(1.0, run.banner_time / 0.6, (3.0 - run.banner_time) / 0.4 + 0.01)
            )
            number = run.realm_index + 1
            paint.text(
                screen,
                say("realm", number=number),
                (WIDTH / 2, 150),
                22,
                accent,
                "strong",
                "center",
                alpha=alpha,
            )
            paint.text(
                screen, tr(realm.name), (WIDTH / 2, 196), 62, INK, "display", "center", alpha=alpha
            )
            paint.text(
                screen, tr(realm.line), (WIDTH / 2, 244), 22, MUTED, anchor="center", alpha=alpha
            )
        elif run.message_time > 0:
            paint.text(screen, run.message, (WIDTH / 2, 130), 26, GOLD, "heavy", "center")
        elif run.combo.overdrive:
            paint.text(screen, say("overdrive"), (WIDTH / 2, 130), 34, GOLD, "display", "center")
        if run.notice_time > 0:
            alpha = round(255 * min(1.0, run.notice_time * 2))
            paint.text(
                screen,
                run.notice_text,
                (WIDTH / 2, HEIGHT - 118),
                20,
                INK,
                "strong",
                "center",
                alpha=alpha,
            )
        elif run.hint_time > 0:
            paint.text(screen, run.hint, (WIDTH / 2, HEIGHT - 118), 20, GOLD, "strong", "center")
        elif run.highest_floor == 0 and run.wardens_cleared == 0:
            paint.text(
                screen,
                say("climb_tip"),
                (WIDTH / 2, HEIGHT - 118),
                20,
                INK,
                "strong",
                "center",
            )

    def vitals(self, screen: pygame.Surface, run: Expedition) -> None:
        """The hero's portrait with health and energy, at the bottom left."""
        paint = self.paint
        hero = run.hero
        kit = HEROES[run.hero_index]
        paint.panel(screen, (18, HEIGHT - 86, 300, 68), (10, 14, 36, 222))
        portrait = self.assets.portrait("hero", run.hero_index, 52)
        screen.blit(portrait, portrait.get_rect(midbottom=(52, HEIGHT - 26)))
        paint.text(screen, tr(kit.name), (86, HEIGHT - 80), 18, kit.color, "strong", shadow=False)
        health = max(0.0, hero.health) / hero.max_health
        paint.bar(screen, (86, HEIGHT - 56, 214, 10), health, HEALTH)
        paint.bar(screen, (86, HEIGHT - 38, 214, 8), hero.energy / hero.max_energy, ENERGY)
        paint.text(
            screen,
            f"{math.ceil(max(0.0, hero.health))}",
            (300, HEIGHT - 80),
            16,
            INK,
            "strong",
            "topright",
            shadow=False,
        )
        if hero.shield > 0:
            paint.text(
                screen,
                say("shield", value=f"{hero.shield:.0f}"),
                (196, HEIGHT - 80),
                15,
                (107, 228, 237),
                anchor="topright",
                shadow=False,
            )
