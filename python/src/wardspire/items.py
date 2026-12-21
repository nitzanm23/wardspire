"""WardSpire: what each pickup does, and the exact change it made.

A notice after a pickup always says what actually changed ("+12 health", not "+18" when the
hero was 12 short of full), so it compares the hero before and after.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from .catalog import Color
from .hero import HeroState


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
    labels = (
        ("health", "health"),
        ("max_health", "max health"),
        ("energy", "energy"),
        ("max_energy", "max energy"),
        ("shield", "shield"),
    )
    result = [
        f"+{after[key] - before[key]:.0f} {label}"
        for key, label in labels
        if after[key] > before[key] + 0.1
    ]
    if after["damage"] > before["damage"]:
        result.append(f"Damage {before['damage'] * 100:.0f}% to {after['damage'] * 100:.0f}%")
    if after["rate"] > before["rate"]:
        result.append(f"Attack rate {before['rate'] * 100:.0f}% to {after['rate'] * 100:.0f}%")
    if after["echo"] > before["echo"]:
        result.append(f"Echo star {before['echo'] * 9:.0f} to {after['echo'] * 9:.0f} damage")
    return result or ["Already at the limit"]


def preview(hero: HeroState, key: str) -> list[str]:
    """What a relic would change, without changing the hero."""
    future = deepcopy(hero)
    future.upgrade(key)
    return changes(snapshot(hero), snapshot(future))
