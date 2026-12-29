"""A warden's arena, the fight in full, with no screen attached.

The arena is a floor seen in perspective. X runs across it and Z away from the camera, and H is
the height of a jump, so the hero can run in any direction and jump over attacks that travel
along the ground. Four stone pillars block movement but not shots.

The warden attacks in patterns that always warn first. The warning marks where the attack will
land, and the spot is fixed when the warning starts, so moving out of it in time always works.
Gold marks a warning and red an attack in progress. At 70% and 35% of its health the warden
enters a new phase: more helpers, more attacks, shorter pauses. Later wardens hit harder,
faster and more often.

Dashing through an attack at the moment it would hit is a Perfect Slip: no damage, energy back
and a stronger next attack. Three Slips release a pulse that clears enemy shots around the hero
and hurts every foe in reach.

Shots move in three dimensions and hit along their whole path in a step, so a fast shot can't
pass through a target between two steps. Everything here is deterministic: the same inputs from
the same seed always give the same fight.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass, field
from random import Random

from .animation import ActionClock, Direction, facing
from .catalog import CHARGERS, HELPERS, HEROES, REALMS, SIGNATURES, SUMMONS
from .climb import Player
from .hero import HeroState
from .items import ITEMS, changes, notice, snapshot
from .words import say, tr

Point = tuple[float, float, float]

# The arena floor, as left, right, near, and far edges.
BOUNDS = (-780.0, 780.0, 20.0, 1280.0)
# The four pillars, as x, z, and radius.
PILLARS = ((-440.0, 430.0, 62.0), (440.0, 430.0, 62.0), (-440.0, 970.0, 62.0), (440.0, 970.0, 62.0))
# Seconds the hero is safe after a hit, and the length of a dash.
INVULNERABLE = 0.75
DASH_TIME = 0.19
DASH_COOLDOWN = 1.05
# Seconds from the final blow to the end of the warden's fall.
DEATH_TIME = 2.4


def clamp(value: float, low: float, high: float) -> float:
    """Value, kept between low and high."""
    return max(low, min(high, value))


def unit(x: float, z: float) -> tuple[float, float]:
    """The direction of (x, z), as a vector of length 1, or (0, 0) for no direction."""
    length = math.hypot(x, z)
    return (x / length, z / length) if length else (0.0, 0.0)


def segment_distance(point: Iterable[float], start: Iterable[float], end: Iterable[float]) -> float:
    """The shortest distance from a point to the segment from start to end, in any dimension."""
    p, a, b = tuple(point), tuple(start), tuple(end)
    delta = tuple(e - s for s, e in zip(a, b, strict=True))
    length = sum(v * v for v in delta)
    t = clamp(
        sum((pi - ai) * d for pi, ai, d in zip(p, a, delta, strict=True)) / max(1e-9, length), 0, 1
    )
    return math.sqrt(sum((pi - ai - t * d) ** 2 for pi, ai, d in zip(p, a, delta, strict=True)))


@dataclass
class Body:
    """A position on the arena floor, with height and velocity."""

    x: float
    z: float
    h: float = 0
    vh: float = 0
    vx: float = 0
    vz: float = 0


@dataclass
class Shot:
    """A projectile in flight. Hostile shots hurt the hero, the others hurt the enemies."""

    x: float
    z: float
    h: float
    vx: float
    vz: float
    vh: float
    damage: float
    hostile: bool = False
    style: str = "pulse"
    radius: float = 10
    life: float = 3.5
    piercing: bool = False
    hits: set[int] = field(default_factory=set)
    age: float = 0


@dataclass
class Helper:
    """A helper the warden called into the fight."""

    uid: int
    x: float
    z: float
    hp: float
    kind: int
    role: str
    h: float = 0
    timer: float = 2.5
    flash: float = 0
    moving: bool = False
    action: ActionClock = field(default_factory=ActionClock)
    direction: Direction = "south"
    attacks: int = 0
    aim: Point = (0.0, 0.0, 0.0)
    charge_time: float = 0
    charge_vector: tuple[float, float] = (0.0, 0.0)
    max_hp: float = 1


@dataclass
class Pickup:
    """Health or energy lying on the floor."""

    uid: int
    kind: str
    x: float
    z: float
    life: float = 35


@dataclass
class Hazard:
    """A warden's area attack: a warning first, then the attack itself."""

    x: float
    z: float
    radius: float = 100
    style: str = "meteor"
    delay: float = 1.0
    duration: float = 0.45
    tx: float = 0
    tz: float = 0
    damage: float = 15
    age: float = 0
    triggered: bool = False

    @property
    def warning(self) -> bool:
        """Whether this is still only a warning."""
        return self.delay > 0

    @property
    def active(self) -> bool:
        """Whether the attack is happening now."""
        return self.delay <= 0 < self.duration

    def contains(self, x: float, z: float, h: float) -> bool:
        """Whether a point is inside the attack. Rings and roots stay low, so a jump clears them."""
        if self.style == "ring":
            return h < 55 and abs(math.hypot(x - self.x, z - self.z) - self.ring_radius) < 38
        if self.style == "beam":
            return segment_distance((x, z), (self.x, self.z), (self.tx, self.tz)) < self.radius + 18
        inside = math.hypot(x - self.x, z - self.z) < self.radius + 18
        return inside and (h < 65 or self.style == "meteor")

    @property
    def ring_radius(self) -> float:
        """The radius of a ring attack, which grows as it travels."""
        return self.age * 360 + 25


@dataclass
class Effect:
    """A short-lived mark for the screen to draw: an impact, a number, or a dash trail."""

    x: float
    z: float
    h: float
    life: float
    kind: str
    value: float = 0
    color: tuple[int, int, int] = (255, 255, 255)
    total: float = 0

    def __post_init__(self) -> None:
        self.total = self.total or self.life


@dataclass
class Fallen:
    """A defeated helper, shown in its defeated pose while it fades. It no longer fights."""

    x: float
    z: float
    h: float
    kind: int
    direction: Direction
    life: float = 0.65


@dataclass
class Motion:
    """The warden's own move across the arena: a leap through the air or a charge on the floor.

    It starts at the end of the warning, so the warden is still while the warning shows where
    it will go. A leap rises during the second half of the warning and lands as it ends.
    """

    kind: str
    start: tuple[float, float]
    end: tuple[float, float]
    begin: float
    length: float
    elapsed: float = 0

    @property
    def progress(self) -> float:
        """How far the move has gone, from 0 before it begins to 1 when it is over."""
        return clamp((self.elapsed - self.begin) / self.length, 0, 1)

    @property
    def done(self) -> bool:
        """Whether the move is over."""
        return self.elapsed >= self.begin + self.length


class Arena:
    """One fight against one warden and its helpers."""

    def __init__(
        self, player: Player, hero: HeroState, hero_index: int, warden: int, stage: int, seed: int
    ) -> None:
        self.player, self.hero = player, hero
        self.hero_index, self.warden, self.stage = hero_index, warden, stage
        self.kit = HEROES[hero_index]
        self.realm = REALMS[warden]
        self.spec = self.realm.warden
        self.random = Random(seed)
        self.fighter = Body(0, 260)
        self.boss = Body(0, 940)
        self.max_hp = 620 + 85 * stage
        self.hp = float(self.max_hp)
        self.phase = 1
        self.time = 0.0
        self.intro = 2.2
        self.attack_timer = 1.0
        self.reinforcements = 2.4
        self.shots: list[Shot] = []
        self.helpers: list[Helper] = []
        self.hazards: list[Hazard] = []
        self.effects: list[Effect] = []
        self.fallen: list[Fallen] = []
        self.events: list[str] = []
        self.pickups = [Pickup(1, "health", -600, 650), Pickup(2, "energy", 600, 650)]
        self.pickup_uid = 2
        self.pickup_notice = ""
        self.cooldown = self.special_cooldown = self.dash_cooldown = self.invulnerable = 0.0
        self.dash_time = self.slow_time = self.overclock = self.poison = self.boss_flash = 0.0
        self.tell_time = self.special_flash = self.counter_time = self.pulse_flash = 0.0
        self.hurt_flash = 0.0
        # Presentation: a short freeze on heavy hits, and how hard the camera shakes.
        self.hitstop = 0.0
        self.shake = 0.0
        self.slips = self.total_slips = 0
        self.slip_awarded = False
        self.dash_vector = (0.0, 1.0)
        self.last_vector = (0.0, 1.0)
        self.jump_latch = False
        self.air_jumps = 0
        self.fired = self.helper_uid = self.attack_count = 0
        self.damage_dealt = self.damage_taken = 0.0
        self.hero_action = ActionClock()
        self.boss_action = ActionClock()
        self.basic_timer = 3.8
        self.hero_direction: Direction = "north"
        self.boss_direction: Direction = "south"
        self.tell = self.last_special = ""
        self.signature = SIGNATURES[warden]
        self.motion: Motion | None = None
        self.echo_timer = 0.0
        self.won = False
        self.death_time = 0.0
        player.vx = player.vy = 0
        player.grounded = True

    # --- Small helpers ---
    def _effect(
        self,
        x: float,
        z: float,
        h: float,
        kind: str = "hit",
        life: float = 0.55,
        value: float = 0,
        color: tuple[int, int, int] = (255, 255, 255),
    ) -> None:
        self.effects.append(Effect(x, z, h, life, kind, value, color))
        self.effects = self.effects[-96:]

    def _solid(self, body: Body | Helper, radius: float) -> None:
        """Keep a body inside the arena and outside the pillars."""
        body.x = clamp(body.x, BOUNDS[0] + radius, BOUNDS[1] - radius)
        body.z = clamp(body.z, BOUNDS[2] + radius, BOUNDS[3] - radius)
        for x, z, r in PILLARS:
            dx, dz = body.x - x, body.z - z
            distance = math.hypot(dx, dz)
            if distance < r + radius:
                nx, nz = unit(dx, dz) if distance else (1.0, 0.0)
                body.x, body.z = x + nx * (r + radius), z + nz * (r + radius)

    def _shoot(
        self,
        source: Point,
        target: Point,
        damage: float,
        speed: float = 760,
        style: str = "pulse",
        hostile: bool = False,
        spread: float = 0,
        piercing: bool = False,
    ) -> None:
        x, z, h = source
        tx, tz, th = target
        angle = math.atan2(tz - z, tx - x) + spread
        planar = max(1.0, math.hypot(tx - x, tz - z))
        self.shots.append(
            Shot(
                x,
                z,
                h,
                math.cos(angle) * speed,
                math.sin(angle) * speed,
                (th - h) / planar * speed,
                damage,
                hostile,
                style,
                12 if hostile else 9,
                piercing=piercing,
            )
        )

    def _target(self) -> Point:
        """What the hero aims at: the nearest helper within reach, otherwise the warden."""
        p = self.fighter
        near = [m for m in self.helpers if math.hypot(m.x - p.x, m.z - p.z) < 290]
        if near:
            m = min(near, key=lambda m: math.hypot(m.x - p.x, m.z - p.z))
            return m.x, m.z, m.h + 45
        return self.boss.x, self.boss.z, self.boss.h + 45

    # --- The hero ---
    def _attack(self) -> None:
        if self.hero_action.active:
            return
        rate = self.hero.cooldown_multiplier * (0.5 if self.overclock else 1)
        self.cooldown = self.kit.cooldown * rate
        duration = min(0.24, self.cooldown * 0.95)
        self.hero_action.start("attack", duration, duration / 3)
        target = self._target()
        self.hero_direction = facing(
            target[0] - self.fighter.x, target[1] - self.fighter.z, self.hero_direction
        )

    def _release_attack(self) -> None:
        p = self.fighter
        target = self._target()
        damage = self.kit.damage * self.hero.damage_multiplier
        if self.counter_time:
            damage *= 1.65
            self.counter_time = 0
            self._effect(p.x, p.z, p.h + 35, "counter")
        style = self.kit.style
        for angle in (-0.12, 0.0, 0.12) if style == "fire" else (0.0,):
            self._shoot(
                (p.x, p.z, p.h + 35),
                target,
                damage,
                1300 if style == "bolt" else 780,
                style,
                spread=angle,
                piercing=style in ("bolt", "blade"),
            )
        self.fired += 1
        if self.hero.echo and self.fired % 5 == 0:
            echo = 9 * self.hero.echo * self.hero.damage_multiplier
            self._shoot((p.x, p.z, p.h + 40), target, echo, 650, "star")
        self.player.facing = 1 if target[0] >= p.x else -1
        self.events.append("attack")

    def _special(self) -> None:
        if self.hero.energy < self.kit.cost or self.special_cooldown > 0 or self.hero_action.active:
            return
        self.hero.energy -= self.kit.cost
        self.special_cooldown = 4
        self.hero_action.start("special", 0.48, 0.16)
        target = self._target()
        self.hero_direction = facing(
            target[0] - self.fighter.x, target[1] - self.fighter.z, self.hero_direction
        )

    def _release_special(self) -> None:
        self.special_flash = 1.2
        self.last_special = self.kit.special
        self.hitstop = max(self.hitstop, 0.06)
        p = self.fighter
        index = self.hero_index
        if index == 0:
            self.overclock = 4
        elif index == 3:
            self.slow_time = 4
        elif index == 4:
            before = self.hero.health
            self.hero.heal(24)
            self._effect(p.x, p.z, p.h + 70, "heal", 1.0, self.hero.health - before)
        elif index == 5:
            # A field of lightning around the hero, not a hit on the whole arena.
            b = self.boss
            if math.hypot(b.x - p.x, b.z - p.z) < 650:
                self._damage_boss(44 * self.hero.damage_multiplier, heavy=True)
                self._effect(b.x, b.z, b.h + 45, "lightning")
            for m in self.helpers:
                if math.hypot(m.x - p.x, m.z - p.z) < 650:
                    self._damage_helper(m, 32 * self.hero.damage_multiplier)
                    self._effect(m.x, m.z, m.h + 45, "lightning")
            self.invulnerable = max(self.invulnerable, 0.5)
            self.shake = max(self.shake, 9)
        if index != 5:
            count = 9 if index == 1 else 3 if index == 2 else 5
            damage = (23 if index == 2 else 12) * self.hero.damage_multiplier
            for i in range(count):
                self._shoot(
                    (p.x, p.z, p.h + 40),
                    self._target(),
                    damage,
                    820,
                    "recall" if index == 2 else self.kit.style,
                    spread=(i - (count - 1) / 2) * 0.14,
                    piercing=index == 2,
                )
        self.events.append("special")

    def _damage_boss(self, damage: float, heavy: bool = False) -> None:
        self.hp = max(0.0, self.hp - damage)
        self.damage_dealt += damage
        self.boss_flash = 0.12
        b = self.boss
        self._effect(b.x, b.z, b.h + 60)
        self._effect(b.x, b.z, b.h + 150, "number", 0.8, damage, (255, 236, 179))
        if heavy:
            self.hitstop = max(self.hitstop, 0.05)
        self.events.append("hit")

    def _damage_helper(self, helper: Helper, damage: float) -> None:
        helper.hp -= damage
        helper.flash = 0.12
        self.damage_dealt += damage
        self._effect(helper.x, helper.z, helper.h + 25)
        self._effect(helper.x, helper.z, helper.h + 75, "number", 0.7, damage, (255, 255, 255))

    def _damage_player(self, damage: float) -> None:
        if self.intro or self.won or self.hp <= 0:
            return
        if self.dash_time:
            self._slip()
            return
        if self.invulnerable <= 0:
            before = self.hero.health + self.hero.shield
            self.hero.hurt(damage)
            taken = before - self.hero.health - self.hero.shield
            self.damage_taken += taken
            self.invulnerable = INVULNERABLE
            self.hurt_flash = 0.35
            self.shake = max(self.shake, 7)
            self.hitstop = max(self.hitstop, 0.04)
            p = self.fighter
            self._effect(p.x, p.z, 35, "hurt")
            self._effect(p.x, p.z, p.h + 90, "number", 0.8, taken, (255, 98, 110))
            self.events.append("hurt")

    def _slip(self) -> None:
        """A dash through a real hit: no damage, energy back, and a stronger next attack."""
        if self.slip_awarded:
            return
        self.slip_awarded = True
        self.slips += 1
        self.total_slips += 1
        self.hero.charge(8)
        self.counter_time = 3
        self.hitstop = max(self.hitstop, 0.08)
        self.events.append("perfect")
        p = self.fighter
        self._effect(p.x, p.z, 45, "slip")
        if self.slips >= 3:
            self.slips = 0
            self.pulse_flash = 0.8
            self.shake = max(self.shake, 10)
            self.shots = [
                s for s in self.shots if not s.hostile or math.hypot(s.x - p.x, s.z - p.z) > 420
            ]
            if math.hypot(self.boss.x - p.x, self.boss.z - p.z) < 420:
                self._damage_boss(32 * self.hero.damage_multiplier, heavy=True)
            for m in self.helpers:
                if math.hypot(m.x - p.x, m.z - p.z) < 420:
                    self._damage_helper(m, 35)
            self._effect(p.x, p.z, 0, "pulse", 0.8)
            self.events.append("pulse")

    def _move_player(
        self, dt: float, direction: int, jump: bool, dash: bool, vertical: int
    ) -> None:
        p = self.fighter
        dx, dz = unit(direction, -vertical)
        if dx or dz:
            self.last_vector = (dx, dz)
            if not self.hero_action.active:
                self.hero_direction = facing(dx, dz, self.hero_direction)
            self.player.facing = 1 if dx >= 0 else -1
        if dash and self.dash_cooldown <= 0:
            self.dash_vector = (dx, dz) if dx or dz else self.last_vector
            self.dash_time = DASH_TIME
            self.dash_cooldown = DASH_COOLDOWN
            self.slip_awarded = False
            self.events.append("dash")
        # One jump from the ground and one more in the air.
        if jump and not self.jump_latch and (p.h <= 0 or self.air_jumps < 1):
            self.air_jumps += int(p.h > 0)
            p.vh = 540
            self.events.append("jump")
        self.jump_latch = jump
        if self.dash_time:
            p.vx, p.vz = (v * 1030 for v in self.dash_vector)
            self._effect(p.x, p.z, p.h, "trail", 0.22)
        else:
            p.vx += (dx * 340 - p.vx) * min(1.0, dt * 16)
            p.vz += (dz * 340 - p.vz) * min(1.0, dt * 16)
        p.x += p.vx * dt
        p.z += p.vz * dt
        self._solid(p, 23)
        p.vh -= 1450 * dt
        p.h = max(0.0, p.h + p.vh * dt)
        if p.h == 0:
            p.vh = 0
            self.air_jumps = 0
        self.player.animation_time += dt
        self.player.grounded = p.h == 0
        self.player.vx = p.vx
        self.player.vy = -p.vh

    # --- The warden and its helpers ---
    @property
    def warning_delay(self) -> float:
        """Seconds between a warning and its attack, shorter for later wardens."""
        return max(0.65, 1.05 - self.stage * 0.018)

    def _call_helpers(self, count: int) -> None:
        cap = min(7, 3 + self.stage // 3 + self.phase)
        for _ in range(min(count, cap - len(self.helpers))):
            self.helper_uid += 1
            angle = self.helper_uid * 2.4
            kind = SUMMONS[self.warden][self.helper_uid % 2]
            hp = 24 + self.stage * 3
            m = Helper(
                self.helper_uid,
                math.cos(angle) * 610,
                650 + math.sin(angle) * 480,
                hp,
                kind,
                HELPERS[kind].role,
                timer=1.8 + self.random.random(),
                max_hp=hp,
            )
            self._solid(m, 24)
            self.helpers.append(m)
            self._effect(m.x, m.z, 0, "summon", 0.7)
        self.events.append("summon")

    def _boss_attack(self) -> None:
        """The warden's next attack: its pattern, or from phase 2 on, sometimes its signature."""
        self.attack_count += 1
        every = 3 if self.phase == 2 else 2
        if self.phase >= 2 and self.attack_count % every == 0 and self.motion is None:
            self._signature()
        else:
            self._pattern()

    def _pattern(self) -> None:
        delay = self.warning_delay
        self.boss_action.start("special", delay + 0.32, delay)
        self.tell, self.tell_time = tr(self.spec.tell), 1.2
        self.events.append("warning")
        p, b = self.fighter, self.boss
        pattern = self.spec.pattern
        damage = 13 + self.stage * 0.7
        if pattern in ("stomp", "tide", "aurora"):
            self.hazards.append(
                Hazard(b.x, b.z, style="ring", delay=delay, duration=3.5, damage=damage)
            )
        if pattern in ("roots", "lattice", "storm", "spores", "aurora"):
            for i in range(self.phase + 1):
                angle = i * math.tau / (self.phase + 1)
                offset = 0 if i == 0 else 150
                self.hazards.append(
                    Hazard(
                        clamp(p.x + math.cos(angle) * offset, -690, 690),
                        clamp(p.z + math.sin(angle) * offset, 80, 1220),
                        85 if pattern == "storm" else 110,
                        "meteor" if pattern in ("storm", "aurora") else "roots",
                        delay + i * 0.16,
                        damage=damage,
                    )
                )
        if pattern in ("sweep", "lances", "lattice", "clock"):
            for i in range(self.phase):
                angle = math.atan2(p.z - b.z, p.x - b.x) + (i - (self.phase - 1) / 2) * 0.35
                self.hazards.append(
                    Hazard(
                        b.x,
                        b.z,
                        25,
                        "beam",
                        delay,
                        0.48,
                        b.x + math.cos(angle) * 1800,
                        b.z + math.sin(angle) * 1800,
                        damage,
                    )
                )
        if pattern in ("volley", "orbit", "spores", "clock") or self.phase >= 2:
            # The volley leaves when its warning ends, aimed where the warning was locked.
            self.hazards.append(Hazard(b.x, b.z, 65, "volley", delay, 0.1, p.x, p.z, damage))
        self.hazards = self.hazards[-24:]

    def _signature(self) -> None:
        """The warden's own move. It warns a little longer than a pattern, as it hits harder."""
        delay = self.warning_delay + 0.15
        sign = self.signature
        self.boss_action.start("special", delay + 0.32, delay)
        self.tell, self.tell_time = tr(sign.tell), 1.5
        self.events.append("warning")
        p, b = self.fighter, self.boss
        damage = (13 + self.stage * 0.7) * 1.25
        left, right, near, far = BOUNDS
        if sign.kind == "leap":
            tx, tz = clamp(p.x, left + 90, right - 90), clamp(p.z, near + 90, far - 90)
            self.hazards.append(Hazard(tx, tz, 150, "meteor", delay, 0.3, damage=damage))
            self.hazards.append(
                Hazard(tx, tz, style="ring", delay=delay, duration=2.6, damage=damage * 0.8)
            )
            self.motion = Motion("leap", (b.x, b.z), (tx, tz), delay * 0.45, delay * 0.55)
        elif sign.kind == "charge":
            dx, dz = unit(p.x - b.x, p.z - b.z)
            if not dx and not dz:
                dx = 1.0
            # Run to the arena's edge, through where the hero stands now.
            reach = min(
                (right - 90 - b.x) / dx if dx > 0 else (left + 90 - b.x) / dx if dx < 0 else 9e9,
                (far - 90 - b.z) / dz if dz > 0 else (near + 90 - b.z) / dz if dz < 0 else 9e9,
            )
            tx, tz = b.x + dx * reach, b.z + dz * reach
            self.hazards.append(Hazard(b.x, b.z, 70, "beam", delay, 0.45, tx, tz, damage))
            self.motion = Motion("charge", (b.x, b.z), (tx, tz), delay, 0.42)
        elif sign.kind == "cross":
            tx, tz = p.x, p.z
            for x0, z0, x1, z1 in ((left, tz, right, tz), (tx, near, tx, far)):
                self.hazards.append(Hazard(x0, z0, 34, "beam", delay, 0.5, x1, z1, damage))
            if self.phase == 3:
                for angle in (math.pi / 4, -math.pi / 4):
                    ox, oz = math.cos(angle) * 1600, math.sin(angle) * 1600
                    self.hazards.append(
                        Hazard(
                            tx - ox, tz - oz, 30, "beam", delay + 0.5, 0.5, tx + ox, tz + oz, damage
                        )
                    )
        elif sign.kind == "field":
            style = "roots" if self.spec.pattern == "roots" else "meteor"
            for i in range(6 + self.phase):
                # The first mark is always under the hero, the rest anywhere on the floor.
                x = p.x if i == 0 else self.random.uniform(left + 100, right - 100)
                z = p.z if i == 0 else self.random.uniform(near + 100, far - 100)
                self.hazards.append(Hazard(x, z, 105, style, delay + i * 0.06, damage=damage))
        else:
            self._pattern()
            self.tell, self.tell_time = tr(sign.tell), 1.5
            self.echo_timer = 1.0
        self.hazards = self.hazards[-24:]

    def _move_warden(self, dt: float) -> None:
        p, b = self.fighter, self.boss
        if self.motion is not None:
            self._move_signature(self.motion, dt)
            return
        dx, dz = unit(p.x - b.x, p.z - b.z)
        distance = math.hypot(p.x - b.x, p.z - b.z)
        orbit = 1 if self.warden % 2 else -1
        speed = 75 + self.stage * 3 + self.phase * 12
        # Circle the hero at about 400 units, slowing down while a warning is up.
        b.vx = dx * (distance - 400) * 0.45 - dz * speed * orbit
        b.vz = dz * (distance - 400) * 0.45 + dx * speed * orbit
        length = max(1.0, math.hypot(b.vx, b.vz) / speed)
        b.vx /= length
        b.vz /= length
        if any(h.warning for h in self.hazards):
            b.vx *= 0.15
            b.vz *= 0.15
        b.x += b.vx * dt
        b.z += b.vz * dt
        hovers = self.warden in (2, 5, 6, 7, 10, 11)
        b.h = (55 + math.sin(self.time * 2) * 18) if hovers else 0
        self._solid(b, 80)
        self.boss_direction = facing(p.x - b.x, p.z - b.z, self.boss_direction)
        if math.hypot(p.x - b.x, p.z - b.z) < 102 and abs(p.h - b.h) < 100:
            self._damage_player(13 + self.stage)

    def _move_signature(self, m: Motion, dt: float) -> None:
        """Move the warden along a leap or a charge. It doesn't hurt by touch while it moves."""
        b = self.boss
        m.elapsed += dt
        t = m.progress
        (sx, sz), (tx, tz) = m.start, m.end
        b.x, b.z = sx + (tx - sx) * t, sz + (tz - sz) * t
        b.vx = b.vz = 0.0
        if m.kind == "leap":
            b.h = math.sin(math.pi * t) * 340
        if 0 < t < 1:
            b.vx, b.vz = (tx - sx) / m.length, (tz - sz) / m.length
            self.boss_direction = facing(tx - sx, tz - sz, self.boss_direction)
        if m.done:
            b.h = 0
            self.motion = None
            self.shake = max(self.shake, 12 if m.kind == "leap" else 8)
            self._effect(b.x, b.z, 0, "shockwave", 0.8)
            self.events.append("slam")

    def _move_helpers(self, dt: float) -> None:
        p = self.fighter
        for m in self.helpers:
            m.flash = max(0.0, m.flash - dt)
            dx, dz = unit(p.x - m.x, p.z - m.z)
            distance = math.hypot(p.x - m.x, p.z - m.z)
            # Rangers keep their distance, hunters close in, and flankers come from the side.
            desired = 310 if m.role == "ranger" else 90
            approach = clamp((distance - desired) / 100, -1, 1)
            side = (1 if m.uid % 2 else -1) * (0.8 if m.role == "flanker" else 0.15)
            vx, vz = unit(dx * approach - dz * side, dz * approach + dx * side)
            speed = 95 + self.stage * 3
            if m.charge_time > 0:
                m.charge_time = max(0.0, m.charge_time - dt)
                vx, vz = m.charge_vector
                speed = 460
            m.x += vx * speed * dt
            m.z += vz * speed * dt
            self._solid(m, 24)
            m.h = 18 + math.sin(self.time * 4 + m.uid) * 12 if m.kind % 2 == 0 else 0
            m.direction = facing(dx, dz, m.direction)
            m.moving = abs(vx) + abs(vz) > 0.2
            if m.action.tick(dt):
                self._helper_release(m)
            m.timer -= dt
            if m.timer <= 0 and not m.action.active:
                m.attacks += 1
                special = m.attacks % 3 == 0
                if special:
                    m.action.start("special", 0.6, 0.2)
                else:
                    m.action.start("attack", 0.42, 0.14)
                # Aim a little ahead of a moving hero.
                m.aim = (p.x + p.vx * 0.12, p.z + p.vz * 0.12, p.h + 30)
                m.timer = max(1.5, 3.1 - self.stage * 0.06)
            if distance < 45 and p.h < 55:
                self._damage_player(8)

    def _helper_release(self, m: Helper) -> None:
        spec = HELPERS[m.kind]
        special = m.action.kind == "special"
        if special and m.kind in CHARGERS:
            m.charge_time = 0.32
            m.charge_vector = unit(m.aim[0] - m.x, m.aim[1] - m.z)
        count = spec.burst if special else spec.shots
        for i in range(count):
            self._shoot(
                (m.x, m.z, m.h + 28),
                m.aim,
                7 + self.stage * 0.35,
                spec.speed + self.stage * 4,
                spec.style,
                True,
                (i - (count - 1) / 2) * (0.19 if special else 0.13),
            )
        self._effect(m.x, m.z, m.h + 28, spec.style)

    def _hazards(self, dt: float) -> None:
        p = self.fighter
        for h in self.hazards:
            h.delay -= dt
            if not h.active:
                continue
            if not h.triggered:
                h.triggered = True
                self.shake = max(self.shake, 4 if h.style == "volley" else 6)
                if h.style == "volley":
                    self._volley(h)
            h.age += dt
            h.duration -= dt
            if h.style != "volley" and h.contains(p.x, p.z, p.h):
                self._damage_player(h.damage)
        self.hazards = [h for h in self.hazards if h.delay > 0 or h.duration > 0]

    def _volley(self, h: Hazard) -> None:
        ring = self.spec.pattern in ("orbit", "clock")
        count = 7 + self.phase * 2 if ring else 3 + self.phase * 2
        for i in range(count):
            angle = i * math.tau / count if ring else (i - (count - 1) / 2) * 0.18
            self._shoot(
                (h.x, h.z, self.boss.h + 45),
                (h.tx, h.tz, 35),
                h.damage,
                260 + self.stage * 5,
                self.spec.style,
                True,
                angle,
            )

    # --- Shots and pickups ---
    def _projectiles(self, dt: float) -> None:
        p = self.fighter
        removed: set[int] = set()
        # A Slip pulse can replace the list during the loop, so this goes over a copy.
        for s in list(self.shots):
            old = (s.x, s.z, s.h)
            s.age += dt
            if not s.hostile and (s.style == "star" or (s.style == "recall" and s.age > 0.7)):
                self._steer(s, dt, p)
            s.life -= dt
            s.x += s.vx * dt
            s.z += s.vz * dt
            s.h += s.vh * dt
            end = (s.x, s.z, s.h)
            if s.hostile:
                if segment_distance((p.x, p.z, p.h + 32), old, end) < s.radius + 24:
                    self._damage_player(s.damage)
                    removed.add(id(s))
            elif self._hit_enemies(s, old, end):
                removed.add(id(s))
        self.shots = [
            s
            for s in self.shots
            if id(s) not in removed
            and s.life > 0
            and -1100 < s.x < 1100
            and -300 < s.z < 1600
            and s.h > -80
        ][-180:]

    def _steer(self, s: Shot, dt: float, p: Body) -> None:
        """Stars seek the target, and recalled blades turn back to the hero."""
        recall = s.style == "recall"
        target = (p.x, p.z, p.h + 35) if recall else self._target()
        speed = math.sqrt(s.vx * s.vx + s.vz * s.vz + s.vh * s.vh)
        dx, dz, dh = target[0] - s.x, target[1] - s.z, target[2] - s.h
        length = max(1.0, math.sqrt(dx * dx + dz * dz + dh * dh))
        turn = min(1.0, dt * (7 if recall else 4))
        s.vx += (dx / length * speed - s.vx) * turn
        s.vz += (dz / length * speed - s.vz) * turn
        s.vh += (dh / length * speed - s.vh) * turn
        if recall and length < 30:
            s.life = 0

    def _hit_enemies(self, s: Shot, old: Point, end: Point) -> bool:
        """Hit the enemies along the shot's path, nearest first. Return True to remove the shot."""
        targets: list[tuple[int, Body | Helper, float]] = [(0, self.boss, 65)]
        targets += [(m.uid, m, 26) for m in self.helpers if m.hp > 0]
        targets.sort(
            key=lambda t: sum(
                (a - b) ** 2 for a, b in zip((t[1].x, t[1].z, t[1].h + 40), old, strict=True)
            )
        )
        for key, target, radius in targets:
            centre = (target.x, target.z, target.h + 40)
            if key in s.hits or segment_distance(centre, old, end) >= radius + s.radius:
                continue
            s.hits.add(key)
            if isinstance(target, Helper):
                self._damage_helper(target, s.damage)
            else:
                self._damage_boss(s.damage)
                if s.style in ("fire", "spore"):
                    self.poison = 2
            if not s.piercing:
                return True
        return False

    def _pickups(self, dt: float) -> None:
        p = self.fighter
        for item in self.pickups:
            item.life -= dt
            if math.hypot(item.x - p.x, item.z - p.z) >= 52 or p.h >= 60:
                continue
            if item.kind == "health":
                missing = self.hero.max_health - self.hero.health
            else:
                missing = self.hero.max_energy - self.hero.energy
            # Nothing to restore: the pickup stays for later.
            if missing <= 0.01:
                continue
            before = snapshot(self.hero)
            if item.kind == "health":
                self.hero.heal(18)
            else:
                self.hero.charge(18)
            self.pickup_notice = notice(
                ITEMS[item.kind].title, changes(before, snapshot(self.hero))
            )
            item.life = 0
            self.events.append("supply")
        self.pickups = [i for i in self.pickups if i.life > 0][-24:]

    # --- The step ---
    TIMERS = (
        "cooldown",
        "special_cooldown",
        "dash_cooldown",
        "invulnerable",
        "dash_time",
        "slow_time",
        "overclock",
        "boss_flash",
        "special_flash",
        "tell_time",
        "counter_time",
        "pulse_flash",
        "hurt_flash",
    )

    def step(
        self,
        dt: float,
        direction: int = 0,
        jump: bool = False,
        attack: bool = False,
        special: bool = False,
        dash: bool = False,
        vertical: int = 0,
    ) -> list[str]:
        """Run one step of dt seconds, and return the events that happened in it."""
        self.events = []
        self.shake = max(0.0, self.shake - dt * 30)
        # A heavy hit freezes the fight for a few hundredths of a second.
        if self.hitstop > 0:
            self.hitstop = max(0.0, self.hitstop - dt)
            self.jump_latch = jump
            return []
        self.time += dt
        for name in self.TIMERS:
            setattr(self, name, max(0.0, getattr(self, name) - dt))
        for fallen in self.fallen:
            fallen.life -= dt
        self.fallen = [f for f in self.fallen if f.life > 0][-12:]
        for effect in self.effects:
            effect.life -= dt
        self.effects = [e for e in self.effects if e.life > 0]
        if self.won:
            self.death_time += dt
            return []
        if self.hero.health <= 0:
            return []
        if self.intro:
            self.intro = max(0.0, self.intro - dt)
            self.jump_latch = jump
            return []
        self.hero.charge(dt * 3)
        self._move_player(dt, direction, jump, dash, vertical)
        if self.hero_action.tick(dt):
            if self.hero_action.kind == "attack":
                self._release_attack()
            else:
                self._release_special()
        if special:
            self._special()
        if attack and self.cooldown <= 0:
            self._attack()
        # Time veil slows the enemies, not the hero.
        edt = dt * (0.55 if self.slow_time else 1)
        self._warden_step(edt)
        self._hazards(edt)
        self._projectiles(dt)
        if self.poison:
            self.poison = max(0.0, self.poison - dt)
            burn = min(self.hp, 4 * dt * self.hero.damage_multiplier)
            self.hp -= burn
            self.damage_dealt += burn
        self._clear_fallen()
        self._pickups(dt)
        if self.hp <= 0 and self.hero.health > 0:
            self._fall()
        return self.events

    def _warden_step(self, edt: float) -> None:
        if self.boss_action.tick(edt) and self.boss_action.kind == "attack":
            b, p = self.boss, self.fighter
            self._shoot(
                (b.x, b.z, b.h + 45),
                (p.x, p.z, p.h + 32),
                10 + self.stage * 0.5,
                310 + self.stage * 3,
                self.spec.style,
                True,
            )
        self.basic_timer -= edt
        if self.basic_timer <= 0 and not self.boss_action.active:
            self.boss_action.start("attack", 0.48, 0.16)
            self.basic_timer = 3.8
        self._move_warden(edt)
        self._move_helpers(edt)
        phase = 3 if self.hp < self.max_hp * 0.35 else 2 if self.hp < self.max_hp * 0.7 else 1
        if phase > self.phase:
            self.phase = phase
            self._call_helpers(phase)
            self.events.append("enrage")
            self.tell = say("phase", phase=phase)
            self.tell_time = 1.8
            self.hitstop = max(self.hitstop, 0.12)
            self.shake = max(self.shake, 12)
            self._effect(self.boss.x, self.boss.z, 0, "shockwave", 1.0)
        self.reinforcements -= edt
        if self.reinforcements <= 0:
            self._call_helpers(2)
            self.reinforcements = max(8, 15 - self.stage * 0.5)
        if self.echo_timer:
            self.echo_timer = max(0.0, self.echo_timer - edt)
            if not self.echo_timer:
                self._pattern()
        self.attack_timer -= edt
        if self.attack_timer <= 0 and self.motion is None:
            self._boss_attack()
            self.attack_timer = max(1.15, 2.9 - self.phase * 0.35 - self.stage * 0.055)

    def _clear_fallen(self) -> None:
        for m in self.helpers:
            if m.hp <= 0:
                self.pickup_uid += 1
                kind = "health" if m.uid % 2 == 0 else "energy"
                self.pickups.append(Pickup(self.pickup_uid, kind, m.x, m.z))
                self.hero.charge(7)
                self.fallen.append(Fallen(m.x, m.z, m.h, m.kind, m.direction))
                self._effect(m.x, m.z, m.h + 30, "burst", 0.6, color=(255, 214, 140))
                self.events.append("helper_down")
        self.helpers = [m for m in self.helpers if m.hp > 0]

    def _fall(self) -> None:
        """The final blow: freeze, clear the arena, and let the warden fall."""
        self.won = True
        self.motion = None
        self.boss.h = 0
        self.echo_timer = 0
        self.shots.clear()
        self.hazards.clear()
        for m in self.helpers:
            self.fallen.append(Fallen(m.x, m.z, m.h, m.kind, m.direction, 1.2))
        self.helpers.clear()
        self.hitstop = 0.25
        self.shake = 18
        self._effect(self.boss.x, self.boss.z, self.boss.h + 80, "finale", DEATH_TIME)
        self.events.append("warden_down")

    @property
    def finished(self) -> bool:
        """Whether the warden's fall is over and the run can move on."""
        return self.won and self.death_time >= DEATH_TIME
