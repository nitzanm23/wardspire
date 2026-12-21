"""WardSpire: run tests. Gates, relics, items, and whole fights and runs played by the bot."""

from __future__ import annotations

from copy import deepcopy

import pytest

from wardspire.autopilot import campaign, trial
from wardspire.catalog import HEROES, REALMS
from wardspire.config import FLOORS_PER_WARDEN
from wardspire.expedition import Expedition
from wardspire.hero import HeroState
from wardspire.items import changes, preview, snapshot


def test_the_tower_stops_at_the_gate_and_no_relic_comes_before_the_fight() -> None:
    run = Expedition(seed=42)
    run.camera = -10_000
    run.generate()
    assert run.generator.last.number == FLOORS_PER_WARDEN
    assert not run.choose_relic(0)


def test_relics_have_limits() -> None:
    hero = HeroState()
    for _ in range(100):
        for key in ("power", "haste", "vitality", "reservoir", "ward", "echo"):
            hero.upgrade(key)
    assert hero.power == 10
    assert hero.max_health <= 250
    assert hero.max_energy <= 200
    assert hero.shield <= 75
    assert hero.cooldown_multiplier >= 0.55
    with pytest.raises(ValueError, match="no relic"):
        hero.upgrade("crown")


def test_a_preview_changes_nothing_and_says_when_a_limit_is_reached() -> None:
    hero = HeroState()
    before = deepcopy(hero)
    assert "Damage 100% to 112%" in preview(hero, "power")
    assert hero == before
    hero.power = 10
    assert preview(hero, "power") == ["Already at the limit"]
    old = snapshot(hero)
    hero.energy = hero.max_energy
    assert "+40 energy" in changes(old, snapshot(hero))


def test_a_trial_starts_in_the_arena_at_the_first_wardens_strength() -> None:
    run = Expedition(seed=1, hero_index=2, trial=7)
    assert run.phase == "arena"
    assert run.arena is not None
    assert run.arena.warden == 7
    assert run.arena.stage == 0


@pytest.mark.parametrize("hero", range(len(HEROES)))
def test_every_hero_beats_the_first_warden_through_real_inputs(hero: int) -> None:
    outcome = trial(hero, 0)
    assert outcome.won, outcome


@pytest.mark.parametrize("warden", range(len(REALMS)))
def test_every_warden_can_be_beaten_through_real_inputs(warden: int) -> None:
    outcome = trial(2, warden)
    assert outcome.won, outcome


def test_a_run_goes_through_two_wardens_with_a_relic_between_them() -> None:
    seen: list[str] = []
    outcome = campaign(seed=42, hero=5, wardens=2, watch=lambda run, events: seen.extend(events))
    assert outcome.won, outcome
    assert outcome.wardens == 2
    assert outcome.floor == 2 * FLOORS_PER_WARDEN
    assert seen.count("arena_start") == 2
    assert seen.count("victory") == 2
