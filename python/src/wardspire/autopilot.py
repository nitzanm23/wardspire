"""WardSpire: a bot that plays the game through the same inputs as a player.

It never edits health, positions, scores or the tower: it only presses left, right, jump,
attack, special and dash. The tests use it to show that every hero can beat every warden, that
the tower can be climbed for thousands of floors, and that whole runs work from start to end.
The desktop self-test and the screenshot tool use it too.

On the climb, it tries run-ups of several lengths and jumps toward each of the next floors on
copies of the climb, and plays the best landing it found. In a fight, it circles the warden at
range, attacks and specials whenever it can, steps out of warnings, jumps over rings and close
shots, and dashes when a hit is about to land.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass

from .climb import Climb, Player
from .config import ACCELERATION, AIR_ACCELERATION, PLAYER_WIDTH, STEP, WARDENS
from .expedition import Expedition

# One step's input: direction, jump, attack, special, dash and depth (W is -1, S is +1)
Controls = tuple[int, bool, bool, bool, bool, int]
ClimbInput = tuple[int, bool]
# Run-ups to try before a jump, in steps
RUN_UPS = (0, 3, 6, 10, 16, 22, 30, 42, 56)


def steer(player: Player, target: float) -> int:
    """Which way to press to come to rest over target, braking in time."""
    dx = target - (player.x + PLAYER_WIDTH / 2)
    if abs(dx) < 6 and abs(player.vx) < 35:
        return 0
    stopping = player.vx * abs(player.vx) / (2 * AIR_ACCELERATION)
    return 1 if dx > stopping else -1


def plan_jump(climb: Climb) -> list[ClimbInput] | None:
    """The inputs for the best next jump found, or None if no landing was found."""
    best: tuple[float, list[ClimbInput]] | None = None
    start = climb.player.last_floor
    targets = [p for p in climb.platforms if start < p.number <= start + 4]
    for run in (-1, 1):
        for run_steps in RUN_UPS:
            runup = deepcopy(climb)
            inputs: list[ClimbInput] = []
            for _ in range(run_steps):
                runup.step(STEP, run)
                inputs.append((run, False))
                if not runup.player.grounded or runup.dead:
                    break
            if not runup.player.grounded or runup.dead:
                continue
            for target in targets:
                result = _try_jump(runup, inputs, run if run_steps else 0, target.center, start)
                if result and (best is None or result[0] > best[0]):
                    best = result
    return None if best is None else best[1]


def _try_jump(
    runup: Climb, inputs: list[ClimbInput], direction: int, target: float, start: int
) -> tuple[float, list[ClimbInput]] | None:
    """Jump from runup toward target on a copy, and rate the landing."""
    clone = deepcopy(runup)
    tried = inputs.copy()
    first = direction or steer(clone.player, target)
    clone.step(STEP, first, True)
    tried.append((first, True))
    for _ in range(180):
        move = steer(clone.player, target)
        clone.step(STEP, move)
        tried.append((move, False))
        if clone.dead:
            return None
        if clone.player.grounded:
            gain = clone.player.last_floor - start
            if gain <= 0:
                return None
            # Prefer landings with room to brake: a long jump that ends at a far edge can be
            # legal but leave no way to line up the next one
            p = clone.player
            support = next(s for s in clone.platforms if s.number == p.last_floor)
            ahead = support.x + support.width - p.x
            margin = p.x + PLAYER_WIDTH - support.x if p.vx < 0 else ahead
            unsafe = margin < p.vx * p.vx / (2 * ACCELERATION) + 6
            rating = gain * 100 + clone.combo.floors * 2 - len(tried) * 0.04 - 350 * unsafe
            return rating, tried
    return None


def fight(run: Expedition) -> Controls:
    """One step's input in a warden fight."""
    a = run.arena
    assert a is not None
    p, b = a.fighter, a.boss
    dx, dz = p.x - b.x, p.z - b.z
    length = max(1.0, math.hypot(dx, dz))
    # Circle the warden at about 440 units
    radial = (440 - length) * 0.9
    vx = -dz / length * 230 - dx / length * radial
    vz = dx / length * 230 - dz / length * radial
    danger = jump = False
    for h in a.hazards:
        if h.style == "ring":
            if h.active and abs(math.hypot(p.x - h.x, p.z - h.z) - h.ring_radius) < 150:
                jump = True
        elif h.style != "volley" and h.delay < 0.65 and h.contains(p.x, p.z, 0):
            vx, vz = _escape(h.style, h.x, h.z, h.tx, h.tz, p.x, p.z)
            danger = h.delay < 0.2
    for s in a.shots:
        if s.hostile and math.hypot(s.x - p.x, s.z - p.z) < 110 and abs(s.h - p.h - 32) < 70:
            danger = jump = True
    vx = 340 if p.x < -620 else -340 if p.x > 620 else vx
    vz = 340 if p.z < 160 else -340 if p.z > 1140 else vz
    for item in a.pickups:
        if item.kind == "health" and run.hero.health < 65 and not danger:
            ix, iz = item.x - p.x, item.z - p.z
            ll = max(1.0, math.hypot(ix, iz))
            vx, vz = ix / ll * 340, iz / ll * 340
            break
    direction = 1 if vx > 65 else -1 if vx < -65 else 0
    vertical = -1 if vz > 65 else 1 if vz < -65 else 0
    return direction, jump, True, True, danger, vertical


def _escape(
    style: str, x: float, z: float, tx: float, tz: float, px: float, pz: float
) -> tuple[float, float]:
    """A velocity out of a warning: across a beam, or straight away from a mark."""
    if style == "beam":
        hx, hz = tx - x, tz - z
        side = 1 if (px - x) * (-hz) + (pz - z) * hx >= 0 else -1
        ll = max(1.0, math.hypot(hx, hz))
        return -hz / ll * 340 * side, hx / ll * 340 * side
    hx, hz = px - x, pz - z
    ll = math.hypot(hx, hz)
    return (hx / ll * 340, hz / ll * 340) if ll > 1 else (340.0, 0.0)


# Relics the bot prefers, when healthy and when hurt
STRONG = ("power", "haste", "echo", "vitality", "ward", "reservoir")
SAFE = ("vitality", "ward", "power", "haste", "echo", "reservoir")

Watcher = Callable[[Expedition, list[str]], None]


@dataclass
class Outcome:
    """How a bot run ended."""

    won: bool
    wardens: int
    floor: int
    health: float
    seconds: float
    score: int
    reason: str = ""


def trial(hero: int, warden: int, watch: Watcher | None = None, seed: int = 42) -> Outcome:
    """Fight one warden as a trial with one hero, for up to 110 seconds."""
    run = Expedition(seed=seed, hero_index=hero, trial=warden)
    for _ in range(round(110 / STEP)):
        events = run.step(STEP, *fight(run))
        if watch:
            watch(run, events)
        if run.dead or run.completed:
            break
    return _outcome(run, "" if run.completed else "out of time" if not run.dead else "fell")


def campaign(
    seed: int = 42,
    hero: int = 5,
    wardens: int = WARDENS,
    first_realm: int = 0,
    watch: Watcher | None = None,
) -> Outcome:
    """Play a whole run until wardens are cleared, the run ends, or 20 minutes pass."""
    run = Expedition(seed=seed, hero_index=hero, first_realm=first_realm)
    steps = 0
    while not run.dead and not run.completed and run.wardens_cleared < wardens:
        if steps > 20 * 60 / STEP:
            return _outcome(run, "out of time")
        if run.phase == "reward":
            order = SAFE if run.hero.health < 65 else STRONG
            run.choose_relic(min(range(3), key=lambda i: order.index(run.reward_options[i].key)))
            continue
        if run.phase == "climb":
            plan = plan_jump(run)
            if plan is None:
                return _outcome(run, "no jump found")
            controls: list[Controls] = [(d, j, False, False, False, 0) for d, j in plan]
        else:
            controls = [fight(run)]
        for control in controls:
            events = run.step(STEP, *control)
            steps += 1
            if watch:
                watch(run, events)
            if run.dead or run.completed or (run.phase != "climb" and len(controls) > 1):
                break
    return _outcome(run, "fell" if run.dead else "")


def _outcome(run: Expedition, reason: str) -> Outcome:
    return Outcome(
        run.completed or (run.trial is None and not run.dead and not reason),
        run.wardens_cleared,
        run.highest_floor,
        round(run.hero.health, 1),
        round(run.total_time, 2),
        run.score,
        reason,
    )


class Pilot:
    """Plays a live run one step at a time, for the desktop self-test and the screenshot tool."""

    def __init__(self) -> None:
        self.queue: list[Controls] = []

    def next(self, run: Expedition) -> Controls:
        """The input for the run's next step. In a relic choice it chooses, and returns no input."""
        if run.phase == "reward":
            order = SAFE if run.hero.health < 65 else STRONG
            run.choose_relic(min(range(3), key=lambda i: order.index(run.reward_options[i].key)))
            self.queue.clear()
            return (0, False, False, False, False, 0)
        if run.phase == "arena":
            self.queue.clear()
            return fight(run)
        if not self.queue:
            plan = plan_jump(run) or [(0, False)]
            self.queue = [(d, j, False, False, False, 0) for d, j in plan]
        return self.queue.pop(0)
