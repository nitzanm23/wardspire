"""WardSpire: the climb, step by step, with no screen attached.

The climber runs, jumps and lands on floors while the view rises on its own, faster as the
climb goes on. Falling below the view ends the run. Speed matters: a running jump goes higher,
and landing two or more floors up in a row builds the combo.

Landing is checked where the feet cross a floor's surface during the step, not where they end
up, so a fast climber can't pass through the edge of a floor between two steps. A landing a
little past an edge is moved onto the floor. Standing on a floor doesn't count as landing
again, so it can't repeat points or sounds.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .combo import Combo
from .config import (
    ACCELERATION,
    AIR_ACCELERATION,
    BASE_Y,
    FLOORS_PER_WARDEN,
    GRAVITY,
    HEIGHT,
    JUMP_SPEED,
    MOMENTUM_JUMP_BONUS,
    PLAYER_HEIGHT,
    PLAYER_WIDTH,
    RUN_SPEED,
    WIDTH,
)
from .generation import Platform, TowerGenerator
from .words import say, tr


@dataclass
class Player:
    """The climber. Its x and y are the top left of its body."""

    x: float = WIDTH / 2 - PLAYER_WIDTH / 2
    y: float = BASE_Y - PLAYER_HEIGHT
    vx: float = 0
    vy: float = 0
    grounded: bool = True
    facing: int = 1
    spin: float = 0
    animation_time: float = 0
    coyote: float = 0.09
    jump_buffer: float = 0
    last_floor: int = 0
    takeoff_floor: int = 0
    jumped: bool = False
    landing: float = 0


@dataclass(frozen=True)
class Goal:
    """A one-time goal of the run, with its reward in points."""

    name: str
    reward: int


GOALS = (
    Goal("First gate", 150),
    Goal("Ten-floor combo", 200),
    Goal("Eight skyshards", 200),
)


@dataclass
class Climb:
    """One climb up the tower: the floors, the climber, the combo and the score."""

    seed: int | None = None
    events: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.generator = TowerGenerator(self.seed)
        self.player = Player()
        self.platforms: list[Platform] = [self.generator.last]
        self.combo = Combo()
        self.highest_floor = 0
        self.camera = 0.0
        self.elapsed = 0.0
        self.dead = False
        self.started = False
        self.shards = 0
        self.style_score = 0
        self.perfects = 0
        self.message = ""
        self.message_time = 0.0
        self.goals_reached: set[str] = set()
        self.generate()

    @property
    def score(self) -> int:
        """Ten points a floor, plus combo and style points."""
        return self.highest_floor * 10 + self.combo.bonus + self.style_score

    @property
    def camera_speed(self) -> float:
        """How fast the view rises: more for every floor and every 30 seconds, up to 100."""
        return min(100, 18 + self.highest_floor * 0.23 + int(self.elapsed // 30) * 5)

    @property
    def boundary(self) -> int:
        """The highest floor that may exist now. The plain climb has none."""
        return 10**9

    def generate(self) -> None:
        """Add floors above the view up to the boundary, and drop the ones far below it."""
        while self.generator.last.y > self.camera - 500 and self.generator.last.number < (
            self.boundary
        ):
            self.platforms.append(self.generator.next())
        self.platforms = [p for p in self.platforms if p.y < self.camera + HEIGHT + 140]

    def _land(self, platform: Platform) -> None:
        p = self.player
        fresh = platform.number > self.highest_floor
        climbed = platform.number - p.takeoff_floor if p.jumped else 0
        if not p.jumped and self.combo.active and platform.number < p.last_floor:
            self.combo.finish()
        p.y = platform.y - PLAYER_HEIGHT
        p.vy = 0
        p.grounded = True
        p.last_floor = platform.number
        p.landing = 0.15
        if p.jumped:
            self.events.append("combo" if self.combo.land(climbed, fresh) else "land")
            # A first landing near the middle of a floor rewards control, once per floor
            if fresh and abs(p.x + PLAYER_WIDTH / 2 - platform.center) < 22:
                self.perfects += 1
                self.style_score += 25
                self.events.append("perfect")
        p.jumped = False
        self.highest_floor = max(self.highest_floor, platform.number)
        self._goals()

    def _goals(self) -> None:
        done = (
            self.highest_floor >= FLOORS_PER_WARDEN,
            self.combo.best >= 10,
            self.shards >= 8,
        )
        for goal, reached in zip(GOALS, done, strict=True):
            if reached and goal.name not in self.goals_reached:
                self.goals_reached.add(goal.name)
                self.style_score += goal.reward
                self.message = say("goal_reward", goal=tr(goal.name), reward=goal.reward)
                self.message_time = 2.8
                self.events.append("goal")

    def step(self, dt: float, direction: int = 0, jump: bool = False) -> list[str]:
        """Run one step of dt seconds, and return the events that happened in it."""
        if self.dead:
            return []
        self.events = []
        p = self.player
        self.elapsed += dt
        self.message_time = max(0.0, self.message_time - dt)
        p.animation_time += dt
        p.spin = max(0.0, p.spin - dt)
        p.landing = max(0.0, p.landing - dt)
        if self.combo.tick(dt):
            self.events.append("bank")
        # A jump pressed a moment early, or a moment after leaving a floor, still counts
        p.jump_buffer = 0.13 if jump else max(0.0, p.jump_buffer - dt)
        p.coyote = 0.10 if p.grounded else max(0.0, p.coyote - dt)
        self._run(dt, max(-1, min(1, direction)))
        if p.jump_buffer and p.coyote:
            self._jump()
        old_x, old_bottom = p.x, p.y + PLAYER_HEIGHT
        p.x += p.vx * dt
        p.vy = min(1250, p.vy + GRAVITY * dt)
        p.y += p.vy * dt
        self._walls()
        p.grounded = False
        if p.vy >= 0:
            self._landing(old_x, old_bottom)
        self._shards()
        if self.started and self.highest_floor >= 2:
            self.camera -= self.camera_speed * dt
        self.camera = min(self.camera, p.y - HEIGHT * 0.43)
        self.generate()
        if p.y > self.camera + HEIGHT:
            self.dead = True
            self.combo.finish()
            self.events.append("fall")
        return self.events

    def _run(self, dt: float, direction: int) -> None:
        p = self.player
        if direction:
            acceleration = ACCELERATION if p.grounded else AIR_ACCELERATION
            p.vx = max(-RUN_SPEED, min(RUN_SPEED, p.vx + acceleration * dt * direction))
            p.facing = direction
        else:
            drag = 1550 if p.grounded else 110
            p.vx = math.copysign(max(0.0, abs(p.vx) - drag * dt), p.vx)

    def _jump(self) -> None:
        p = self.player
        speed_ratio = min(1.0, abs(p.vx) / RUN_SPEED)
        p.vy = -(JUMP_SPEED + MOMENTUM_JUMP_BONUS * speed_ratio**1.35)
        p.takeoff_floor = p.last_floor
        p.jumped = True
        p.jump_buffer = p.coyote = 0
        p.grounded = False
        p.spin = 0.65 if speed_ratio > 0.55 or self.combo.active else 0
        self.started = True
        self.events.append("jump")

    def _walls(self) -> None:
        """Bounce off the tower's sides, turning the climber around without adding height."""
        p = self.player
        if p.x < 0 or p.x + PLAYER_WIDTH > WIDTH:
            p.x = max(0.0, min(WIDTH - PLAYER_WIDTH, p.x))
            p.vx = abs(p.vx) * (1 if p.x == 0 else -1) * 0.90
            p.facing = 1 if p.x == 0 else -1
            if abs(p.vx) > 200:
                self.events.append("wall")

    def _landing(self, old_x: float, old_bottom: float) -> None:
        p = self.player
        bottom = p.y + PLAYER_HEIGHT
        candidates = []
        for surface in self.platforms:
            if old_bottom <= surface.y <= bottom:
                fraction = (surface.y - old_bottom) / max(1e-9, bottom - old_bottom)
                contact_x = old_x + (p.x - old_x) * fraction
                if (
                    surface.x - 2 < contact_x + PLAYER_WIDTH
                    and contact_x < surface.x + surface.width + 2
                ):
                    candidates.append(surface)
        if not candidates:
            return
        platform = min(candidates, key=lambda s: s.y)
        standing = (
            p.last_floor == platform.number and not p.jumped and abs(old_bottom - platform.y) < 1
        )
        if standing:
            p.y, p.vy, p.grounded = platform.y - PLAYER_HEIGHT, 0, True
            return
        # A landing caught on an edge is moved onto the floor and loses its speed, so the
        # climber doesn't stand in the air or walk straight off in the next step
        resolved = max(platform.x - PLAYER_WIDTH + 1, min(platform.x + platform.width - 1, p.x))
        if resolved != p.x:
            p.vx = 0
        p.x = resolved
        self._land(platform)

    def _shards(self) -> None:
        p = self.player
        for platform in self.platforms:
            if (
                platform.shard
                and not platform.collected
                and abs(p.x + PLAYER_WIDTH / 2 - platform.center) < 27
                and abs(p.y + 24 - (platform.y - 46)) < 35
            ):
                platform.collected = True
                self.shards += 1
                self.style_score += 40
                self.events.append("collect")
                self._goals()
