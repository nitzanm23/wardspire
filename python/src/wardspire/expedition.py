"""WardSpire: a whole run. Climb a realm, fight its warden, take a relic, climb the next.

The tower is built only up to the next warden's gate, so there is nothing to climb past a
warden still standing. Landing on the gate opens the arena. Defeating the warden restores some
health and energy and offers three relics to choose from, and the climb goes on from the gate.
The run ends at the top, after the twelfth warden, or with a fall.

A trial is one fight against a chosen warden at the first warden's strength, for practice.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from random import Random
from secrets import randbits
from typing import Literal

from .arena import Arena
from .catalog import REALMS, RELICS, Relic, relic
from .climb import Climb
from .config import FLOORS_PER_WARDEN, HEIGHT, PLAYER_HEIGHT, PLAYER_WIDTH, WARDENS, WIDTH
from .generation import Platform
from .hero import HeroState
from .items import ITEMS, cache_relic, changes, notice, snapshot
from .words import say, tr

Phase = Literal["climb", "arena", "reward", "victory"]


@dataclass
class FightRecord:
    """How one warden fight went, for the run's summary."""

    warden: int
    time: float
    damage_dealt: float
    damage_taken: float
    slips: int


@dataclass
class Expedition(Climb):
    """One run up the tower with a hero, from a realm, through every warden above it."""

    hero_index: int = 0
    first_realm: int = 0
    trial: int | None = None

    phase: Phase = field(init=False, default="climb")

    def __post_init__(self) -> None:
        self.run_seed = randbits(32) if self.seed is None else self.seed
        self.seed = self.run_seed
        self.wardens_cleared = 0
        self.hero = HeroState()
        self.arena: Arena | None = None
        self.reward_options: list[Relic] = []
        self.caches: set[int] = set()
        self.total_time = 0.0
        self.completed = False
        self.hint = ""
        self.hint_time = 0.0
        self.notice_text = ""
        self.notice_time = 0.0
        self.journal: list[str] = []
        self.fights: list[FightRecord] = []
        # A banner with the realm's name, shown as each realm begins
        self.banner_time = 3.0
        self.gate: Platform | None = None
        super().__post_init__()
        if self.trial is not None:
            self.hero.energy = 100
            self._open_arena(self.platforms[0])

    @property
    def boundary(self) -> int:
        """The next warden's gate. The tower is not built past it."""
        return (self.wardens_cleared + 1) * FLOORS_PER_WARDEN

    @property
    def realm_index(self) -> int:
        """The realm being climbed, or fought in."""
        if self.trial is not None:
            return self.trial
        return (self.wardens_cleared + self.first_realm) % WARDENS

    @property
    def stage(self) -> int:
        """How strong the next warden is: 0 for the first, 11 for the twelfth. Trials are 0."""
        return 0 if self.trial is not None else self.wardens_cleared

    def _open_arena(self, gate: Platform) -> None:
        self.phase = "arena"
        self.started = True
        self.combo.finish()
        self.gate = gate
        self.arena = Arena(
            self.player,
            self.hero,
            self.hero_index,
            self.realm_index,
            self.stage,
            self.run_seed + self.wardens_cleared * 7919,
        )
        self.events.append("arena_start")

    def choose_relic(self, index: int) -> bool:
        """Take one of the offered relics, and go back to the climb above the gate."""
        if self.phase != "reward" or not 0 <= index < len(self.reward_options):
            return False
        choice = self.reward_options[index]
        before = snapshot(self.hero)
        self.hero.upgrade(choice.key)
        self.notice(choice.name, changes(before, snapshot(self.hero)))
        self.phase = "climb"
        self.arena = None
        gate = self.gate
        assert gate is not None
        p = self.player
        p.x = WIDTH / 2 - PLAYER_WIDTH / 2
        p.y = gate.y - PLAYER_HEIGHT
        p.vx = p.vy = p.spin = 0
        p.last_floor = p.takeoff_floor = self.highest_floor
        p.jumped = False
        p.grounded = True
        self.camera = gate.y - (HEIGHT - 40)
        self.banner_time = 3.0
        self.generate()
        return True

    def notice(self, title: str, details: list[str]) -> None:
        """Show what a pickup or relic changed, and keep it in the run's journal."""
        self.notice_text = notice(title, details)
        self.notice_time = 3.0
        self.journal = [*self.journal, self.notice_text][-8:]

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
        """Run one step of the climb or the fight, and return its events."""
        if self.dead or self.phase in ("reward", "victory"):
            return []
        self.total_time += dt
        self.hint_time = max(0.0, self.hint_time - dt)
        self.notice_time = max(0.0, self.notice_time - dt)
        self.banner_time = max(0.0, self.banner_time - dt)
        if self.phase == "arena":
            return self._fight(dt, direction, jump, attack, special, dash, vertical)
        return self._climb(dt, direction, jump)

    def _fight(
        self,
        dt: float,
        direction: int,
        jump: bool,
        attack: bool,
        special: bool,
        dash: bool,
        vertical: int,
    ) -> list[str]:
        arena = self.arena
        assert arena is not None
        events = arena.step(dt, direction, jump, attack, special, dash, vertical)
        if "supply" in events:
            self.notice_text = arena.pickup_notice
            self.notice_time = 3.0
            self.journal = [*self.journal, self.notice_text][-8:]
        if self.hero.health <= 0:
            self.dead = True
            return [*events, "fall"]
        if arena.finished:
            self._cleared(arena)
            events = [*events, "victory"]
        return events

    def _cleared(self, arena: Arena) -> None:
        self.fights.append(
            FightRecord(
                arena.warden,
                arena.time,
                arena.damage_dealt,
                arena.damage_taken,
                arena.total_slips,
            )
        )
        self.style_score += 500 + self.wardens_cleared * 125
        self.wardens_cleared += 1
        self.hero.heal(20)
        self.hero.charge(20)
        if self.trial is not None or self.wardens_cleared == WARDENS:
            self.completed = True
            self.phase = "victory"
        else:
            self.phase = "reward"
            offers = Random(self.run_seed + self.wardens_cleared * 101)
            self.reward_options = offers.sample(list(RELICS), 3)

    def _climb(self, dt: float, direction: int, jump: bool) -> list[str]:
        before = self.shards
        events = super().step(dt, direction, jump)
        if self.shards > before:
            old_energy = self.hero.energy
            count = self.shards - before
            self.hero.charge(count * 8)
            gained = [say("points", count=count * 40)]
            if self.hero.energy > old_energy:
                gained.insert(0, say("energy_gain", count=f"{self.hero.energy - old_energy:.0f}"))
            self.notice(ITEMS["shard"].title, gained)
        if "combo" in events:
            self.hero.charge(5)
            self.hint = say("combo_hint", count=self.combo.floors)
            self.hint_time = 1.8
        elif "land" in events and self.combo.best == 0:
            self.hint = say("combo_tip")
            self.hint_time = 2.0
        if "goal" in events:
            self.journal = [*self.journal, say("run_goal", goal=self.message)][-8:]
        events += self._caches()
        if not self.dead and self.player.grounded and self.highest_floor >= self.boundary:
            gate = next(p for p in self.platforms if p.number == self.boundary)
            self._open_arena(gate)
        return events

    def _caches(self) -> list[str]:
        """Pick up the relic cache on every eighth floor."""
        p = self.player
        for platform in self.platforms:
            n = platform.number
            if not n or n % 8 or n in self.caches:
                continue
            near_x = abs(p.x + PLAYER_WIDTH / 2 - (platform.center - 30)) < 35
            near_y = abs(p.y + 24 - (platform.y - 48)) < 40
            if near_x and near_y:
                self.caches.add(n)
                key = cache_relic(n)
                before = snapshot(self.hero)
                self.hero.upgrade(key)
                self.notice(ITEMS[key].title, changes(before, snapshot(self.hero)))
                self.message = say("relic_found", name=tr(relic(key).name))
                self.message_time = 2.8
                return ["relic"]
        return []

    @property
    def realm_name(self) -> str:
        """The name of the realm being climbed, in the language in use."""
        return tr(REALMS[self.realm_index].name)
