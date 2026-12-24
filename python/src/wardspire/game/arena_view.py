"""WardSpire: drawing a warden's arena in perspective, and the fight's HUD.

The camera is fixed and shows the whole arena, so every warning is on screen and the fight is
fair. A fixed camera also means the floor and the pillars are drawn once per fight, not once
per frame, which is what keeps the browser build at 60 frames a second.

The floor is a flat texture laid on the ground plane row by row: each screen row is a line of
the texture at the depth that row sees, scaled to that depth's width. Actors are sprites
standing on the floor, sorted far to near, and pillars are sorted with them, so a hero behind
a pillar is hidden by it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import pygame

from ..arena import BOUNDS, DEATH_TIME, INVULNERABLE, PILLARS, Arena
from ..catalog import HEROES, REALMS
from ..config import HEIGHT, WIDTH
from ..items import ITEMS
from ..words import say, tr
from .assets import Assets
from .effects import STYLE_COLORS, Particles
from .ui import DANGER, ENERGY, GOLD, HEALTH, INK, MUTED, NIGHT, TEAL, Color, Painter, mix

# The fixed camera: its height above the floor, its downward tilt, its lens and its place
CAMERA_HEIGHT = 1300.0
PITCH = 0.88
FOCAL = 760.0
CAMERA_Z = -425.0
HORIZON = 345.0
SIN, COS = math.sin(PITCH), math.cos(PITCH)
# How large each kind of actor is drawn, against its depth
SIZE = {"hero": 1.6, "warden": 2.05, "helper": 1.55}


def project(x: float, z: float, h: float = 0) -> tuple[float, float, float]:
    """A point of the arena on the screen: x, y and the scale at its depth."""
    dy, dz = h - CAMERA_HEIGHT, z - CAMERA_Z
    depth = -SIN * dy + COS * dz
    scale = FOCAL / max(80.0, depth)
    return WIDTH / 2 + x * scale, HORIZON - (COS * dy + SIN * dz) * scale, scale


def point(x: float, z: float, h: float = 0) -> tuple[int, int]:
    """A point of the arena on the screen, rounded to pixels."""
    sx, sy, _ = project(x, z, h)
    return round(sx), round(sy)


def ground_circle(
    x: float, z: float, radius: float, h: float = 2, sides: int = 40
) -> tuple[tuple[int, int], ...]:
    """The outline of a circle on the floor, as screen points. Cached by whole units."""
    return _circle(round(x), round(z), round(radius), round(h), sides)


@lru_cache(maxsize=512)
def _circle(x: int, z: int, radius: int, h: int, sides: int) -> tuple[tuple[int, int], ...]:
    return tuple(
        point(
            x + math.cos(i * math.tau / sides) * radius,
            z + math.sin(i * math.tau / sides) * radius,
            h,
        )
        for i in range(sides)
    )


@dataclass
class Prop:
    """Something drawn once and placed in the depth order, like a pillar."""

    z: float
    image: pygame.Surface
    position: tuple[int, int]
    light: tuple[int, int]
    color: Color


class ArenaView:
    """Draws a fight and its HUD."""

    def __init__(self, assets: Assets, painter: Painter) -> None:
        self.assets = assets
        self.paint = painter
        self.stage: pygame.Surface | None = None
        self.props: list[Prop] = []
        self.warden = -1
        self.decals = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        # Where the decals were drawn last frame: only that part is cleared and drawn
        self.dirty: list[pygame.Rect] = []
        self.particles = Particles(320)
        self.boss_trail = 1.0
        self.time = 0.0

    # --- Built once per fight ---

    def prepare(self, warden: int) -> None:
        """Draw the floor, the edges and the pillars of a warden's arena."""
        if warden == self.warden and self.stage is not None:
            return
        self.warden = warden
        self.particles = Particles(320)
        self.boss_trail = 1.0
        accent = REALMS[warden].color
        stage = pygame.Surface((WIDTH, HEIGHT))
        backdrop = self.assets.backdrop(warden)
        stage.blit(backdrop, (-40, -110))
        veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        veil.fill((*NIGHT, 120))
        stage.blit(veil, (0, 0))
        self._slab(stage, accent)
        stage.blit(self._floor(warden, accent), (0, 0))
        for z in (BOUNDS[2], BOUNDS[3]):
            pygame.draw.line(stage, accent, point(BOUNDS[0], z, 3), point(BOUNDS[1], z, 3), 3)
        for x in (BOUNDS[0], BOUNDS[1]):
            pygame.draw.line(stage, accent, point(x, BOUNDS[2], 3), point(x, BOUNDS[3], 3), 3)
        self.stage = stage
        self.props = [self._pillar(x, z, r, accent) for x, z, r in PILLARS]

    def _slab(self, stage: pygame.Surface, accent: Color) -> None:
        """The arena's stone slab: its front and sides, below the floor's edge."""
        left, right, near, far = BOUNDS
        depth = 90
        front = [
            point(left, near),
            point(right, near),
            point(right, near, -depth),
            point(left, near, -depth),
        ]
        pygame.draw.polygon(stage, mix(NIGHT, accent, 0.12), front)
        for x in (left, right):
            side = [point(x, near), point(x, far), point(x, far, -depth), point(x, near, -depth)]
            pygame.draw.polygon(stage, mix(NIGHT, accent, 0.07), side)
        pygame.draw.polygon(stage, mix(NIGHT, accent, 0.5), front, 2)

    def _floor(self, warden: int, accent: Color) -> pygame.Surface:
        left, right, near, far = BOUNDS
        width, depth = round(right - left) + 40, round(far - near) + 40
        texture = pygame.Surface((width, depth))
        texture.fill(mix(NIGHT, accent, 0.08))
        strip = self.assets.ledge_strips[warden]
        tile = pygame.transform.smoothscale(
            strip.subsurface(
                (strip.get_width() // 3, 6, strip.get_width() // 3, strip.get_height() - 12)
            ),
            (200, 100),
        )
        tile.fill((70, 76, 96), special_flags=pygame.BLEND_RGB_MULT)
        for tz in range(0, depth, 100):
            for tx in range(0, width, 200):
                offset = 100 if (tz // 100) % 2 else 0
                texture.blit(tile, (tx - offset, tz))
                texture.blit(tile, (tx - offset + width, tz))
                pygame.draw.rect(texture, (8, 12, 26), (tx - offset, tz, 200, 100), 2)
        middle = (width // 2, depth // 2)
        for radius, line in ((330, 3), (300, 1), (140, 2)):
            pygame.draw.circle(texture, mix(NIGHT, accent, 0.45), middle, radius, line)
        for i in range(12):
            angle = i * math.tau / 12
            center = (middle[0] + math.cos(angle) * 315, middle[1] + math.sin(angle) * 315)
            pygame.draw.circle(texture, mix(NIGHT, accent, 0.7), center, 7)
        floor = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        top, bottom = point(0, far)[1], point(0, near)[1]
        for y in range(top, bottom + 1):
            ny = (HORIZON - y) / FOCAL
            denominator = SIN - ny * COS
            if denominator <= 0:
                continue
            dz = CAMERA_HEIGHT * (COS + ny * SIN) / denominator
            z = dz + CAMERA_Z
            row = round(z - near + 20)
            if not 0 <= row < depth:
                continue
            scale = FOCAL / (SIN * CAMERA_HEIGHT + COS * dz)
            strip = texture.subsurface((0, depth - 1 - row, width, 1))
            span = max(1, round(width * scale))
            floor.blit(
                pygame.transform.scale(strip, (span, 1)), (round(WIDTH / 2 - width / 2 * scale), y)
            )
        # Light falls off toward the back of the arena
        haze = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for y in range(top, bottom + 1):
            t = (y - top) / max(1, bottom - top)
            pygame.draw.line(haze, (*NIGHT, round(120 * (1 - t) ** 2)), (0, y), (WIDTH, y))
        floor.blit(haze, (0, 0))
        return floor

    def _pillar(self, x: float, z: float, radius: float, accent: Color) -> Prop:
        height = 170.0
        image = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        sides = 6
        faces = []
        for i in range(sides):
            a, b = i * math.tau / sides, (i + 1) * math.tau / sides
            mid = (a + b) / 2
            quad = [
                (x + math.cos(a) * radius, z + math.sin(a) * radius, 0),
                (x + math.cos(b) * radius, z + math.sin(b) * radius, 0),
                (x + math.cos(b) * radius * 0.7, z + math.sin(b) * radius * 0.7, height),
                (x + math.cos(a) * radius * 0.7, z + math.sin(a) * radius * 0.7, height),
            ]
            # Faces turned toward the camera are drawn last, and lit from the left
            faces.append((math.sin(mid), 0.35 + 0.35 * (1 - math.cos(mid)) / 2, quad))
        pygame.draw.polygon(image, (4, 6, 16), ground_circle(x, z, radius * 1.25, 1, 24))
        for _, light, quad in sorted(faces):
            color = mix((14, 18, 40), accent, light * 0.55)
            pygame.draw.polygon(image, color, [point(*p) for p in quad])
            pygame.draw.polygon(image, mix(color, INK, 0.12), [point(*p) for p in quad], 1)
        top = ground_circle(x, z, radius * 0.7, height, sides)
        pygame.draw.polygon(image, mix((14, 18, 40), accent, 0.6), top)
        crystal = point(x, z, height + 40)
        cx, cy = crystal
        pygame.draw.polygon(
            image,
            mix(accent, INK, 0.4),
            [(cx, cy - 22), (cx + 10, cy), (cx, cy + 22), (cx - 10, cy)],
        )
        rect = image.get_bounding_rect()
        return Prop(z, image.subsurface(rect).copy(), rect.topleft, crystal, accent)

    # --- Every frame ---

    def update(self, dt: float, arena: Arena, events: list[str], reduced: bool) -> None:
        """Advance the view's own effects."""
        self.time += dt
        target = arena.hp / arena.max_hp
        self.boss_trail = (
            target
            if target > self.boss_trail
            else self.boss_trail - (self.boss_trail - target) * min(1.0, dt * 2.5)
        )
        accent = REALMS[arena.warden].color
        if reduced:
            self.particles.update(dt)
            return
        b = arena.boss
        if "warden_down" in events:
            x, y, _ = project(b.x, b.z, b.h + 90)
            self.particles.burst(x, y, accent, 70, 520, 200)
            self.particles.burst(x, y, INK, 30, 380, 150)
        if arena.won and DEATH_TIME * 0.15 < arena.death_time < DEATH_TIME * 0.8:
            x, y, scale = project(b.x, b.z, b.h)
            for _ in range(2):
                spread = self.particles.random.uniform(-90, 90) * scale
                self.particles.burst(
                    x + spread,
                    y - self.particles.random.uniform(0, 190) * scale,
                    accent,
                    1,
                    60,
                    -260,
                )
        if "enrage" in events:
            x, y, _ = project(b.x, b.z, 60)
            self.particles.burst(x, y, DANGER, 40, 420)
        if "pulse" in events:
            x, y, _ = project(arena.fighter.x, arena.fighter.z, 40)
            self.particles.burst(x, y, GOLD, 40, 480)
        self.particles.update(dt)

    def draw(self, scene: pygame.Surface, arena: Arena, reduced: bool) -> None:
        """Draw the arena and everything in it, without the HUD."""
        self.prepare(arena.warden)
        assert self.stage is not None
        scene.blit(self.stage, (0, 0))
        for rect in self.dirty:
            self.decals.fill((0, 0, 0, 0), rect)
        self.dirty = []
        # Marks on the floor stay on the floor, even a ring that has rolled past its edge
        left, right, near, far = BOUNDS
        top, bottom = point(0, far)[1], point(0, near)[1]
        scene.set_clip(
            pygame.Rect(
                point(left, near)[0],
                top - 6,
                point(right, near)[0] - point(left, near)[0],
                bottom - top + 12,
            )
        )
        self._hazards(scene, arena)
        self._pickups(scene, arena)
        self._ground_effects(scene, arena)
        scene.set_clip(None)
        self._actors(scene, arena, reduced)
        self._shots(scene, arena)
        self._air_effects(scene, arena, reduced)
        for p in self.particles.items:
            t = p.life / p.total
            pygame.draw.circle(
                scene,
                mix(NIGHT, p.color, t),
                (round(p.x), round(p.y)),
                max(1, round(p.size * (0.4 + 0.6 * t))),
            )

    def _light(
        self,
        scene: pygame.Surface,
        center: tuple[float, float],
        radius: int,
        color: Color,
        strength: int = 70,
    ) -> None:
        if radius < 2:
            return
        glow = self.assets.glow(radius, color, strength)
        scene.blit(
            glow,
            glow.get_rect(center=(round(center[0]), round(center[1]))),
            special_flags=pygame.BLEND_RGB_ADD,
        )

    def _fill(
        self, scene: pygame.Surface, x: float, z: float, radius: float, color: Color, alpha: int
    ) -> None:
        """A see-through disc on the floor, drawn as a cached ellipse of its size on screen."""
        cx, _, scale = project(x, z)
        near = project(x, z - radius)[1]
        far = project(x, z + radius)[1]
        width = max(4, round(radius * scale * 2 / 4) * 4)
        height = max(2, round((near - far) / 2) * 2)
        alpha = alpha // 16 * 16
        key = ("disc", width, height, color, alpha)

        def make() -> pygame.Surface:
            image = pygame.Surface((width, height), pygame.SRCALPHA)
            pygame.draw.ellipse(image, (*color, alpha), image.get_rect())
            return image

        image = self.paint.panels.get_or(key, make)
        scene.blit(image, image.get_rect(center=(round(cx), round((near + far) / 2))))

    def _ring(
        self,
        scene: pygame.Surface,
        x: float,
        z: float,
        radius: float,
        color: Color,
        width: int,
        sides: int = 40,
    ) -> None:
        """A circle's outline on the floor."""
        pygame.draw.polygon(scene, color, ground_circle(x, z, radius, 3, sides), width)

    def _beam(
        self, scene: pygame.Surface, quad: list[tuple[int, int]], color: Color, alpha: int
    ) -> None:
        """A see-through band on the floor, drawn on the decal layer in its own area only."""
        rect = pygame.draw.polygon(self.decals, (*color, alpha), quad)
        self.dirty.append(rect)
        area = rect.clip(self.decals.get_rect())
        scene.blit(self.decals, area, area)

    def _hazards(self, scene: pygame.Surface, arena: Arena) -> None:
        for h in arena.hazards:
            color = DANGER if h.active else GOLD
            if h.style == "beam":
                dx, dz = h.tx - h.x, h.tz - h.z
                length = max(1.0, math.hypot(dx, dz))
                nx, nz = -dz / length * h.radius, dx / length * h.radius
                quad = [
                    point(h.x + nx, h.z + nz, 3),
                    point(h.tx + nx, h.tz + nz, 3),
                    point(h.tx - nx, h.tz - nz, 3),
                    point(h.x - nx, h.z - nz, 3),
                ]
                self._beam(scene, quad, color, 150 if h.active else 60)
                width = 4 if h.active else 2
                pygame.draw.line(scene, color, point(h.x, h.z, 4), point(h.tx, h.tz, 4), width)
            elif h.style == "ring":
                if h.active:
                    self._ring(scene, h.x, h.z, h.ring_radius, DANGER, 6, 56)
                    self._ring(scene, h.x, h.z, max(4, h.ring_radius - 14), INK, 2, 56)
                else:
                    progress = 1 - min(1.0, h.delay / max(0.01, arena.warning_delay))
                    self._fill(scene, h.x, h.z, max(8, 120 * progress), GOLD, 90)
                    self._ring(scene, h.x, h.z, 120, GOLD, 2)
            elif h.style == "volley":
                if h.warning:
                    dim = mix(NIGHT, GOLD, 0.6)
                    pygame.draw.line(scene, dim, point(h.x, h.z, 4), point(h.tx, h.tz, 4), 2)
                    self._ring(scene, h.tx, h.tz, 46, GOLD, 2, 24)
            else:
                self._fill(scene, h.x, h.z, h.radius, color, 70 if h.warning else 150)
                self._ring(scene, h.x, h.z, h.radius, color, 3 if h.active else 2)
                if h.warning:
                    inner = h.radius * (1 - min(1.0, max(0.0, h.delay) / 1.1))
                    self._ring(scene, h.x, h.z, max(4, inner), color, 2, 28)
                elif h.style == "meteor":
                    sx, sy, scale = project(h.x, h.z)
                    top = (sx, sy - 260 * scale)
                    pygame.draw.line(scene, color, (sx, sy), top, max(6, round(22 * scale)))
                    pygame.draw.line(
                        scene, INK, (sx, sy), (sx, sy - 220 * scale), max(3, round(10 * scale))
                    )

    def _pickups(self, scene: pygame.Surface, arena: Arena) -> None:
        for pickup in arena.pickups:
            self._fill(scene, pickup.x, pickup.z, 26, ITEMS[pickup.kind].color, 96)

    def _ground_effects(self, scene: pygame.Surface, arena: Arena) -> None:
        accent = REALMS[arena.warden].color
        for e in arena.effects:
            t = 1 - e.life / e.total
            if e.kind == "shockwave":
                self._ring(scene, e.x, e.z, 60 + t * 700, mix(NIGHT, DANGER, 1 - t), 5, 56)
            elif e.kind == "pulse":
                self._ring(scene, e.x, e.z, 30 + t * 420, mix(NIGHT, GOLD, 1 - t), 5, 56)
            elif e.kind == "summon":
                self._ring(scene, e.x, e.z, 20 + t * 60, mix(NIGHT, accent, 1 - t), 3, 24)
            elif e.kind == "finale":
                for k in range(3):
                    r = 40 + ((t * 3 + k / 3) % 1) * 520
                    self._ring(scene, e.x, e.z, r, mix(NIGHT, accent, 1 - t), 3, 56)

    def _actors(self, scene: pygame.Surface, arena: Arena, reduced: bool) -> None:
        items: list[tuple[float, int, object]] = [(prop.z, 0, prop) for prop in self.props]
        items.append((arena.boss.z, 1, arena.boss))
        items.append((arena.fighter.z, 2, arena.fighter))
        items.extend((m.z, 3, m) for m in arena.helpers)
        items.extend((f.z, 4, f) for f in arena.fallen)
        for _, kind, thing in sorted(items, key=lambda item: -item[0]):
            if kind == 0:
                assert isinstance(thing, Prop)
                scene.blit(thing.image, thing.position)
                strength = 80 + round(30 * math.sin(self.time * 2 + thing.z))
                self._light(scene, thing.light, 46, thing.color, strength)
            elif kind == 1:
                self._warden(scene, arena, reduced)
            elif kind == 2:
                self._hero(scene, arena, reduced)
            elif kind == 3:
                self._helper(scene, arena, thing)
            else:
                self._fallen(scene, thing)

    def _shadow(self, scene: pygame.Surface, x: float, z: float, h: float, radius: float) -> None:
        sx, sy, scale = project(x, z)
        width = max(6, round(radius * 2 * scale * max(0.5, 1 - h / 400)))
        key = ("shadow", width)

        def make() -> pygame.Surface:
            image = pygame.Surface((width, max(3, width // 3)), pygame.SRCALPHA)
            pygame.draw.ellipse(image, (2, 3, 10, 120), image.get_rect())
            return image

        image = self.paint.panels.get_or(key, make)
        scene.blit(image, image.get_rect(center=(round(sx), round(sy))))

    def _hero(self, scene: pygame.Surface, arena: Arena, reduced: bool) -> None:
        p = arena.fighter
        kit = HEROES[arena.hero_index]
        self._shadow(scene, p.x, p.z, p.h, 34)
        moving = math.hypot(p.vx, p.vz) > 30
        if arena.hero.health <= 0:
            clip = "defeat"
        elif arena.invulnerable > INVULNERABLE - 0.22 and not arena.dash_time:
            clip = "hurt"
        elif arena.hero_action.active:
            clip = arena.hero_action.kind
        elif arena.dash_time:
            clip = "dash"
        elif p.h > 0:
            clip = "jump"
        else:
            clip = "run" if moving else "idle"
        progress = arena.hero_action.progress if clip in ("attack", "special") else None
        sx, sy, scale = project(p.x, p.z, p.h)
        ring = ground_circle(p.x, p.z, 34, 2, 24)
        pygame.draw.polygon(scene, kit.color, ring, 2)
        if arena.overclock or arena.counter_time:
            self._light(
                scene,
                (sx, sy - 50 * scale),
                round(70 * scale),
                GOLD if arena.counter_time else kit.color,
            )
        image = self.assets.frame(
            "hero",
            arena.hero_index,
            clip,
            arena.hero_direction,
            arena.time,
            progress,
            scale * SIZE["hero"],
        )
        blink = arena.invulnerable > 0 and not arena.dash_time and int(arena.time * 20) % 2 == 0
        if blink and not reduced:
            image = image.copy()
            image.set_alpha(120)
        scene.blit(image, image.get_rect(midbottom=(round(sx), round(sy) + 4)))

    def _warden(self, scene: pygame.Surface, arena: Arena, reduced: bool) -> None:
        b = arena.boss
        accent = REALMS[arena.warden].color
        if not self.assets.ready("warden", arena.warden):
            return
        sx, sy, scale = project(b.x, b.z, b.h)
        moving = math.hypot(b.vx, b.vz) > 12
        alpha = 255
        flash = bool(arena.boss_flash)
        if arena.won:
            clip = "defeat"
            t = arena.death_time / DEATH_TIME
            flash = t < 0.3 and int(arena.death_time * 24) % 2 == 0
            alpha = round(255 * max(0.0, min(1.0, (0.85 - t) / 0.45)))
            if not reduced:
                self._light(
                    scene, (sx, sy - 120 * scale), round(220 * scale * (1 - t)), accent, 120
                )
        elif arena.boss_action.active:
            clip = arena.boss_action.kind
        else:
            clip = "run" if moving else "idle"
        progress = arena.boss_action.progress if clip in ("attack", "special") else None
        if alpha <= 0:
            return
        self._shadow(scene, b.x, b.z, b.h, 95)
        if arena.boss_action.active and arena.boss_action.kind == "special" and not arena.won:
            self._light(scene, (sx, sy - 110 * scale), round(160 * scale), GOLD, 60)
        image = self.assets.frame(
            "warden",
            arena.warden,
            clip,
            arena.boss_direction,
            arena.time,
            progress,
            scale * SIZE["warden"],
            flash,
        )
        if alpha < 255:
            image = image.copy()
            image.set_alpha(alpha)
        scene.blit(image, image.get_rect(midbottom=(round(sx), round(sy) + 8)))

    def _helper(self, scene: pygame.Surface, arena: Arena, m: object) -> None:
        from ..arena import Helper

        assert isinstance(m, Helper)
        self._shadow(scene, m.x, m.z, m.h, 26)
        if m.flash:
            clip = "hurt"
        elif m.action.active:
            clip = m.action.kind
        else:
            clip = "run" if m.moving else "idle"
        progress = m.action.progress if clip in ("attack", "special") else None
        sx, sy, scale = project(m.x, m.z, m.h)
        image = self.assets.frame(
            "helper",
            m.kind,
            clip,
            m.direction,
            arena.time + m.uid,
            progress,
            scale * SIZE["helper"],
            bool(m.flash),
        )
        scene.blit(image, image.get_rect(midbottom=(round(sx), round(sy) + 4)))
        top = round(sy - image.get_height() * 0.78)
        width = 40
        pygame.draw.rect(
            scene, (30, 20, 34), (round(sx) - width // 2, top, width, 4), border_radius=2
        )
        pygame.draw.rect(
            scene,
            DANGER,
            (round(sx) - width // 2, top, round(width * max(0.0, m.hp / m.max_hp)), 4),
            border_radius=2,
        )

    def _fallen(self, scene: pygame.Surface, f: object) -> None:
        from ..arena import Fallen

        assert isinstance(f, Fallen)
        sx, sy, scale = project(f.x, f.z, f.h)
        image = self.assets.frame(
            "helper", f.kind, "defeat", f.direction, scale=scale * SIZE["helper"]
        ).copy()
        image.set_alpha(round(255 * min(1.0, f.life / 0.65)))
        scene.blit(image, image.get_rect(midbottom=(round(sx), round(sy) + 4)))

    def _shots(self, scene: pygame.Surface, arena: Arena) -> None:
        for s in arena.shots:
            color = STYLE_COLORS.get(s.style, INK)
            sx, sy, scale = project(s.x, s.z, s.h)
            radius = max(3, round(s.radius * scale * 1.4))
            tail = point(s.x - s.vx * 0.04, s.z - s.vz * 0.04, s.h - s.vh * 0.04)
            pygame.draw.line(
                scene, mix(NIGHT, color, 0.7), tail, (round(sx), round(sy)), max(2, radius)
            )
            self._light(scene, (sx, sy), radius * 4, color, 90 if s.hostile else 60)
            if s.hostile:
                pygame.draw.circle(
                    scene, mix(color, DANGER, 0.25), (round(sx), round(sy)), radius + 2
                )
                pygame.draw.circle(scene, INK, (round(sx), round(sy)), max(2, radius - 2))
            elif s.style in ("blade", "recall"):
                angle = self.time * 18
                length = radius * 2
                ends = [
                    (
                        sx + math.cos(angle + k * math.pi) * length,
                        sy + math.sin(angle + k * math.pi) * length * 0.5,
                    )
                    for k in (0, 1)
                ]
                pygame.draw.line(scene, color, ends[0], ends[1], 3)
            else:
                pygame.draw.circle(scene, color, (round(sx), round(sy)), radius)
                pygame.draw.circle(
                    scene, mix(color, INK, 0.7), (round(sx), round(sy)), max(1, radius // 2)
                )

    def _air_effects(self, scene: pygame.Surface, arena: Arena, reduced: bool) -> None:
        kit = HEROES[arena.hero_index]
        for e in arena.effects:
            t = 1 - e.life / e.total
            sx, sy, scale = project(e.x, e.z, e.h)
            if e.kind == "number":
                rise = 46 * t
                alpha = round(255 * min(1.0, (1 - t) * 3))
                size = 26 if e.color == (255, 98, 110) else 22
                self.paint.text(
                    scene,
                    f"{e.value:.0f}",
                    (sx, sy - rise),
                    size,
                    e.color,
                    "heavy",
                    "center",
                    alpha=alpha,
                )
            elif e.kind == "heal":
                self.paint.text(
                    scene,
                    f"+{e.value:.0f}",
                    (sx, sy - 40 * t),
                    24,
                    HEALTH,
                    "heavy",
                    "center",
                    alpha=round(255 * (1 - t)),
                )
            elif e.kind in ("slip", "counter"):
                label = say("slip") if e.kind == "slip" else say("counter")
                self.paint.text(
                    scene,
                    label,
                    (sx, sy - 60 - 30 * t),
                    24,
                    GOLD,
                    "heavy",
                    "center",
                    alpha=round(255 * min(1.0, (1 - t) * 2)),
                )
                if not reduced:
                    pygame.draw.circle(
                        scene, GOLD, (round(sx), round(sy)), max(2, round(80 * t * scale + 10)), 2
                    )
            elif e.kind == "lightning":
                if not reduced and t < 0.5:
                    top = (sx + self.particles.random.uniform(-20, 20), sy - 420 * scale)
                    points = [top]
                    for k in range(1, 6):
                        points.append(
                            (
                                sx + self.particles.random.uniform(-26, 26) * scale,
                                top[1] + (sy - top[1]) * k / 5,
                            )
                        )
                    pygame.draw.lines(scene, (190, 230, 255), False, points, 3)
                    self._light(scene, (sx, sy), round(80 * scale), (150, 214, 255))
            elif e.kind in ("hit", "hurt", "burst") or e.kind in STYLE_COLORS:
                color = (
                    DANGER
                    if e.kind == "hurt"
                    else e.color
                    if e.kind == "burst"
                    else STYLE_COLORS.get(e.kind, kit.color)
                )
                if e.kind == "hit":
                    color = kit.color
                radius = max(2, round((14 + 60 * t) * scale))
                if not reduced:
                    pygame.draw.circle(
                        scene, mix(color, NIGHT, t), (round(sx), round(sy)), radius, 2
                    )
                    for k in range(6):
                        angle = k * math.tau / 6 + e.x
                        end = (
                            sx + math.cos(angle) * radius * 1.3,
                            sy + math.sin(angle) * radius * 1.3,
                        )
                        start = (
                            sx + math.cos(angle) * radius * 0.6,
                            sy + math.sin(angle) * radius * 0.6,
                        )
                        pygame.draw.line(scene, color, start, end, 2)
        if arena.pulse_flash and not reduced:
            sx, sy, scale = project(arena.fighter.x, arena.fighter.z, 40)
            self._light(scene, (sx, sy), round(260 * scale * arena.pulse_flash), GOLD, 90)

    # --- HUD ---

    def hud(
        self, screen: pygame.Surface, arena: Arena, keys: dict[str, int], reduced: bool
    ) -> None:
        """The warden's bar, the hero's meters and abilities, and the fight's messages."""
        paint = self.paint
        realm = REALMS[arena.warden]
        accent = realm.color
        spec = realm.warden
        if arena.intro > 0:
            self._intro(screen, arena)
            return
        box = pygame.Rect(WIDTH // 2 - 290, 14, 580, 74)
        paint.panel(screen, box, (10, 14, 36, 226), mix(accent, NIGHT, 0.3))
        paint.text(screen, tr(spec.name), (box.x + 18, box.y + 8), 26, INK, "title", shadow=False)
        paint.text(
            screen,
            tr(spec.epithet),
            (box.right - 18, box.y + 14),
            16,
            MUTED,
            anchor="topright",
            shadow=False,
        )
        color = DANGER if arena.phase == 3 else accent
        paint.bar(
            screen,
            (box.x + 18, box.y + 46, box.width - 110, 12),
            arena.hp / arena.max_hp,
            color,
            self.boss_trail,
        )
        for i in range(3):
            filled = i < arena.phase
            paint.gem(
                screen,
                (box.right - 74 + i * 24, box.y + 52),
                8,
                (DANGER if arena.phase == 3 else GOLD) if filled else (60, 68, 104),
            )
        if arena.tell_time > 0 and not arena.won:
            # The warning sits on its own dark plate, so a warden behind it can't hide it
            width = paint.render(arena.tell, 22, GOLD, "heavy").get_width() + 36
            plate = pygame.Rect(0, 0, width, 34)
            plate.center = (WIDTH // 2, 112)
            paint.panel(screen, plate, (10, 14, 36, 214), mix(GOLD, NIGHT, 0.4), 17)
            paint.text(screen, arena.tell, plate.center, 22, GOLD, "heavy", "center")
        if arena.counter_time and not arena.won:
            paint.text(
                screen,
                say("counter_ready", time=f"{arena.counter_time:.1f}"),
                (WIDTH / 2, 138),
                20,
                GOLD,
                "strong",
                "center",
            )
        if arena.won:
            t = arena.death_time / DEATH_TIME
            if t > 0.25:
                alpha = round(255 * min(1.0, (t - 0.25) * 4))
                screen.blit(self._band(alpha), (0, round(HEIGHT * 0.3) - 62))
                paint.text(
                    screen,
                    say("ward_broken"),
                    (WIDTH / 2, HEIGHT * 0.3),
                    72,
                    INK,
                    "display",
                    "center",
                    alpha=alpha,
                )
                paint.text(
                    screen,
                    say("falls", name=tr(spec.name)),
                    (WIDTH / 2, HEIGHT * 0.3 + 54),
                    22,
                    accent,
                    "strong",
                    "center",
                    alpha=alpha,
                )
        self._vitals(screen, arena)
        self._abilities(screen, arena, keys)
        if arena.hurt_flash and not reduced:
            screen.blit(self._vignette(round(180 * arena.hurt_flash / 0.35)), (0, 0))

    def _intro(self, screen: pygame.Surface, arena: Arena) -> None:
        paint = self.paint
        realm = REALMS[arena.warden]
        t = 1 - arena.intro / 2.2
        bar = round(84 * min(1.0, t * 5, arena.intro * 4))
        pygame.draw.rect(screen, (3, 4, 12), (0, 0, WIDTH, bar))
        pygame.draw.rect(screen, (3, 4, 12), (0, HEIGHT - bar, WIDTH, bar))
        alpha = round(255 * min(1.0, t * 4, arena.intro * 3))
        slide = round((1 - min(1.0, t * 3)) * 40)
        paint.text(
            screen,
            say("realm_line", number=arena.warden + 1, name=tr(realm.name)),
            (WIDTH / 2, 150),
            20,
            realm.color,
            "strong",
            "center",
            alpha=alpha,
        )
        paint.text(
            screen,
            tr(realm.warden.name),
            (WIDTH / 2 - slide, 212),
            76,
            INK,
            "display",
            "center",
            alpha=alpha,
        )
        paint.text(
            screen,
            tr(realm.warden.epithet),
            (WIDTH / 2 + slide, 268),
            24,
            MUTED,
            anchor="center",
            alpha=alpha,
        )
        paint.text(
            screen,
            tr(realm.warden.tell),
            (WIDTH / 2, HEIGHT - 132),
            22,
            GOLD,
            "heavy",
            "center",
            alpha=alpha,
        )

    def _vitals(self, screen: pygame.Surface, arena: Arena) -> None:
        paint = self.paint
        hero = arena.hero
        kit = HEROES[arena.hero_index]
        paint.panel(screen, (18, HEIGHT - 86, 300, 68), (10, 14, 36, 226))
        portrait = self.assets.portrait("hero", arena.hero_index, 52)
        screen.blit(portrait, portrait.get_rect(midbottom=(52, HEIGHT - 26)))
        paint.text(screen, tr(kit.name), (86, HEIGHT - 80), 18, kit.color, "strong", shadow=False)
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
        paint.bar(
            screen, (86, HEIGHT - 56, 214, 10), max(0.0, hero.health) / hero.max_health, HEALTH
        )
        paint.bar(screen, (86, HEIGHT - 38, 214, 8), hero.energy / hero.max_energy, ENERGY)
        if hero.shield > 0:
            paint.text(
                screen,
                say("shield", value=f"{hero.shield:.0f}"),
                (210, HEIGHT - 80),
                15,
                TEAL,
                anchor="topright",
                shadow=False,
            )

    def _abilities(self, screen: pygame.Surface, arena: Arena, keys: dict[str, int]) -> None:
        paint = self.paint
        kit = HEROES[arena.hero_index]
        box = pygame.Rect(WIDTH - 470, HEIGHT - 86, 452, 68)
        paint.panel(screen, box, (10, 14, 36, 226))
        ready = arena.hero.energy >= kit.cost and arena.special_cooldown <= 0
        slots = [
            ("attack", tr(kit.weapon), True, 1.0, kit.color),
            (
                "special",
                f"{tr(kit.special)}  {kit.cost:.0f}",
                ready,
                1 - arena.special_cooldown / 4,
                GOLD,
            ),
            ("dash", say("dash"), arena.dash_cooldown <= 0, 1 - arena.dash_cooldown / 1.05, TEAL),
        ]
        x = box.x + 14
        for action, label, available, charge, color in slots:
            cap = paint.keycap(screen, paint.key_label(keys[action]), (x, box.y + 22))
            width = 130 if action != "special" else 150
            # A long name, as some are in Hebrew, gets smaller type rather than run into the next
            room, size = x + width - 6 - (cap.right + 8), 17
            while size > 12 and paint.render(label, size, INK, "strong").get_width() > room:
                size -= 1
            paint.text(
                screen,
                label,
                (cap.right + 8, box.y + 22),
                size,
                INK if available else MUTED,
                "strong",
                "midleft",
                shadow=False,
            )
            paint.bar(
                screen,
                (x, box.y + 44, width - 14, 5),
                max(0.0, min(1.0, charge)),
                color if available else (80, 88, 120),
            )
            x += width
        for i in range(3):
            paint.gem(
                screen,
                (box.right - 54 + i * 18, box.y + 46),
                6,
                GOLD if i < arena.slips else (60, 68, 104),
            )
        paint.text(
            screen,
            say("slips"),
            (box.right - 14, box.y + 12),
            14,
            MUTED,
            anchor="topright",
            shadow=False,
        )

    def _band(self, alpha: int) -> pygame.Surface:
        """A dark band that fades at its edges, behind the words of a warden's fall."""
        alpha = max(0, min(255, alpha)) // 32 * 32

        def make() -> pygame.Surface:
            image = pygame.Surface((WIDTH, 140), pygame.SRCALPHA)
            for y in range(140):
                edge = 1 - abs(y - 70) / 70
                pygame.draw.line(
                    image, (*NIGHT, round(alpha * 0.8 * edge**0.6)), (0, y), (WIDTH, y)
                )
            return image

        return self.paint.panels.get_or(("band", alpha), make)

    def _vignette(self, alpha: int) -> pygame.Surface:
        alpha = max(0, min(255, alpha)) // 16 * 16

        def make() -> pygame.Surface:
            image = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            for i in range(60):
                pygame.draw.rect(
                    image,
                    (200, 30, 50, round(alpha * (1 - i / 60) ** 2 * 0.5)),
                    (i * 2, i * 2, WIDTH - i * 4, HEIGHT - i * 4),
                    2,
                )
            return image

        return self.paint.panels.get_or(("vignette", alpha), make)
