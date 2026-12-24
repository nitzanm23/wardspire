"""WardSpire: what each pickup does, and the exact change it made.

A notice after a pickup always says what actually changed ("+12 health", not "+18" when the
hero was 12 short of full), so it compares the hero before and after. The words come in the
language in use (words.py).
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from .catalog import Color
from .hero import HeroState
from .words import say, tr


@dataclass(frozen=True)
class Item:
    """A pickup's name, what it does, and its color."""

    title: str
    effect: str
    color: Color


ITEMS: dict[str, Item] = {
    "shard": Item("Skyshard", "8 energy and 40 points", (255, 211, 127)),
    "health": Item("Lifebloom", "Up to 18 health", (107, 237, 163)),
    "energy": Item("Star mote", "Up to 18 energy", (170, 155, 255)),
    "power": Item("Prism edge", "12% more damage for this run", (255, 145, 117)),
    "vitality": Item("Living heart", "15 more maximum health, 25 health back", (107, 237, 163)),
    "haste": Item("Clockwork grip", "Attacks come 8% faster, up to a limit", (241, 210, 127)),
    "reservoir": Item("Star reservoir", "15 more maximum energy, 40 energy back", (170, 155, 255)),
    "ward": Item("Aurora aegis", "A 25-point shield, 15 health back", (107, 228, 237)),
    "echo": Item("Echo prism", "Every fifth attack fires an extra star", (208, 165, 255)),
}

Snapshot = dict[str, float]


def cache_relic(floor: int) -> str:
    """The relic in the cache on a floor that is a multiple of 8."""
    return ("power", "ward", "reservoir")[(floor // 8 - 1) % 3]


def snapshot(hero: HeroState) -> Snapshot:
    """The hero's stats, to compare after a change."""
    return {
        "health": hero.health,
        "max_health": hero.max_health,
        "energy": hero.energy,
        "max_energy": hero.max_energy,
        "shield": hero.shield,
        "damage": hero.damage_multiplier,
        "rate": 1 / hero.cooldown_multiplier,
        "echo": hero.echo,
    }


def changes(before: Snapshot, after: Snapshot) -> list[str]:
    """What changed between two snapshots, in words."""
    stats = ("health", "max_health", "energy", "max_energy", "shield")
    result = [
        say("gain", count=f"{after[key] - before[key]:.0f}", stat=say(f"stat_{key}"))
        for key in stats
        if after[key] > before[key] + 0.1
    ]
    for key, words, scale in (
        ("damage", "damage_change", 100),
        ("rate", "rate_change", 100),
        ("echo", "echo_change", 9),
    ):
        if after[key] > before[key]:
            result.append(
                say(words, before=f"{before[key] * scale:.0f}", after=f"{after[key] * scale:.0f}")
            )
    return result or [say("at_limit")]


def notice(title: str, details: list[str]) -> str:
    """A pickup's notice: its name, in the language in use, and what it changed."""
    return say("notice", title=tr(title), details=say("and").join(details))


def preview(hero: HeroState, key: str) -> list[str]:
    """What a relic would change, without changing the hero."""
    future = deepcopy(hero)
    future.upgrade(key)
    return changes(snapshot(hero), snapshot(future))
