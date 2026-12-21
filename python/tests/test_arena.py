"""WardSpire: fight tests. Warnings, collisions in depth, Slips, specials, phases and fairness."""

from __future__ import annotations

import math

import pytest

from wardspire.arena import BOUNDS, DEATH_TIME, Arena, Hazard, Pickup, Shot
from wardspire.catalog import HEROES, REALMS, SIGNATURES
from wardspire.climb import Player
from wardspire.config import STEP
from wardspire.hero import HeroState


def arena(hero: int = 0, warden: int = 0, stage: int = 0) -> Arena:
    """An arena past its intro, where the warden won't attack or call helpers on its own."""
    a = Arena(Player(), HeroState(), hero, warden, stage, 42)
    a.intro = 0
    a.attack_timer = 999
    a.reinforcements = 999
    return a


def run(a: Arena, seconds: float, **inputs: int | bool) -> None:
    """Step the arena for a number of seconds with the same input."""
    for _ in range(round(seconds / STEP)):
        a.step(STEP, **inputs)  # type: ignore[arg-type]


def test_a_warning_hurts_only_once_it_lands() -> None:
    a = arena()
    p = a.fighter
    a.hazards = [Hazard(p.x, p.z, 100, "meteor", delay=0.5)]
    run(a, 50 * STEP)
    assert a.hero.health == 100
    run(a, 15 * STEP)
    assert a.hero.health == 85
    assert a.invulnerable > 0


def test_depth_and_jump_height_are_real_for_collisions() -> None:
    a = arena()
    p = a.fighter
    a.shots = [Shot(p.x, p.z + 200, 32, 0, 0, 0, 20, True)]
    a.step(STEP)
    assert a.hero.health == 100
    p.h = 140
    a.shots = [Shot(p.x, p.z, 32, 0, 0, 0, 20, True)]
    a.step(STEP)
    assert a.hero.health == 100
    p.h = 0
    a.shots = [Shot(p.x, p.z, 32, 0, 0, 0, 20, True)]
    a.step(STEP)
    assert a.hero.health == 80


def test_a_fast_shot_cannot_pass_through_the_hero() -> None:
    a = arena()
    p = a.fighter
    a.shots = [Shot(p.x - 100, p.z, 32, 24000, 0, 0, 20, True)]
    a.step(STEP)
    assert a.hero.health == 80


def test_a_hit_shows_a_number_shakes_the_camera_and_freezes_briefly() -> None:
    a = arena()
    a.shots = [Shot(a.fighter.x, a.fighter.z, 32, 0, 0, 0, 20, True)]
    a.step(STEP)
    numbers = [e for e in a.effects if e.kind == "number"]
    assert [n.value for n in numbers] == [20]
    assert a.shake > 0
    assert a.hitstop > 0
    time = a.time
    a.step(STEP)
    assert a.time == time


def test_a_slip_needs_a_real_hit_and_counts_once_a_dash() -> None:
    a = arena()
    a.step(STEP, dash=True)
    assert a.total_slips == 0
    a._damage_player(30)
    a._damage_player(30)
    assert a.total_slips == 1
    assert a.hero.health == 100
    assert a.counter_time == 3
    run(a, 0.4)
    a._damage_player(30)
    assert a.hero.health == 70
    assert a.dash_cooldown > 0


def test_three_slips_release_a_pulse_and_the_counter_is_spent_on_the_next_attack() -> None:
    a = arena()
    for _ in range(3):
        a.dash_cooldown = 0
        a.hitstop = 0
        a.step(STEP, dash=True)
        a._damage_player(10)
    assert a.slips == 0
    assert a.pulse_flash > 0
    a.hitstop = 0
    a._attack()
    run(a, 0.2)
    assert a.counter_time == 0


@pytest.mark.parametrize("hero", range(len(HEROES)))
def test_a_special_needs_energy_and_waits_for_its_cooldown(hero: int) -> None:
    kit = HEROES[hero]
    a = arena(hero)
    a.hero.energy = kit.cost - 1
    a._special()
    assert a.special_cooldown == 0
    a.hero.energy = 100
    a._special()
    assert a.hero.energy == 100 - kit.cost
    a._special()
    assert a.hero.energy == 100 - kit.cost


@pytest.mark.parametrize("hero", range(len(HEROES)))
def test_every_hero_deals_damage(hero: int) -> None:
    a = arena(hero)
    run(a, 3, attack=True)
    assert a.hp < a.max_hp
    assert a.damage_dealt == pytest.approx(a.max_hp - a.hp)


def test_moss_heals_and_orlo_slows_the_enemies() -> None:
    a = arena(4)
    a.hero.health = 50
    a._special()
    run(a, 0.25)
    assert a.hero.health == 74
    a = arena(3)
    a._special()
    run(a, 0.25)
    assert a.slow_time > 3.8


def test_phases_and_later_wardens_add_pressure() -> None:
    late, first = arena(stage=11), arena()
    assert late.max_hp > first.max_hp * 2
    late.hp = late.max_hp * 0.65
    late.step(STEP)
    assert late.phase == 2
    late.hitstop = 0
    late.hp = late.max_hp * 0.3
    late.step(STEP)
    assert late.phase == 3
    assert len(late.helpers) >= 5
    late._boss_attack()
    first._boss_attack()
    assert late.hazards[0].delay < first.hazards[0].delay


def test_the_final_blow_clears_the_arena_and_the_warden_falls_for_a_while() -> None:
    a = arena()
    a.hp = 0.01
    a.poison = 1
    events = a.step(STEP)
    assert a.won
    assert "warden_down" in events
    assert not a.hazards
    assert not a.shots
    assert any(e.kind == "finale" for e in a.effects)
    run(a, 1.0)
    assert not a.finished
    assert a.hero.health == 100
    run(a, DEATH_TIME)
    assert a.finished


def test_the_air_jump_needs_the_key_released_and_comes_once() -> None:
    a = arena()
    a.step(STEP, jump=True)
    first = a.fighter.vh
    a.step(STEP, jump=True)
    assert a.fighter.vh < first
    a.step(STEP, jump=False)
    a.step(STEP, jump=True)
    assert a.air_jumps == 1
    a.step(STEP, jump=False)
    before = a.fighter.vh
    a.step(STEP, jump=True)
    assert a.fighter.vh < before


@pytest.mark.parametrize("warden", range(len(REALMS)))
def test_every_warden_warns_before_it_attacks(warden: int) -> None:
    a = arena(warden=warden)
    a._boss_attack()
    assert a.hazards
    assert all(h.delay >= 0.85 for h in a.hazards)
    assert a.hero.health == 100


def test_every_warden_has_its_own_pattern() -> None:
    assert len({realm.warden.pattern for realm in REALMS}) == len(REALMS)


def test_a_hero_who_stands_still_loses_to_the_last_warden() -> None:
    a = arena(warden=9, stage=11)
    a.attack_timer = 0
    a.reinforcements = 0
    run(a, 70)
    assert a.hero.health <= 0


def test_the_same_inputs_give_the_same_fight_and_every_list_has_a_limit() -> None:
    a, b = arena(warden=10, stage=11), arena(warden=10, stage=11)
    for fight in (a, b):
        fight.attack_timer = 0
        fight.reinforcements = 0
        for i in range(120 * 15):
            fight.step(STEP, direction=(i // 100) % 3 - 1, vertical=(i // 150) % 3 - 1, attack=True)
    assert a.fighter == b.fighter
    assert a.hp == b.hp
    assert a.helpers == b.helpers
    assert len(a.shots) <= 180
    assert len(a.hazards) <= 24
    assert len(a.helpers) <= 7
    assert len(a.effects) <= 96


def test_moving_diagonally_is_no_faster_and_the_edges_hold() -> None:
    a, b = arena(), arena()
    run(a, 0.5, direction=1)
    run(b, 0.5, direction=1, vertical=-1)
    assert b.fighter.z > 260
    assert a.fighter.x == pytest.approx(math.hypot(b.fighter.x, b.fighter.z - 260), abs=1e-3)
    run(b, 7.5, direction=1, vertical=-1)
    assert b.fighter.x <= BOUNDS[1] - 23
    assert b.fighter.z <= BOUNDS[3] - 23


def test_pillars_block_movement() -> None:
    a = arena()
    a.fighter.x, a.fighter.z = -440, 430
    a.step(STEP)
    assert math.hypot(a.fighter.x + 440, a.fighter.z - 430) >= 85 - 0.001


def test_pickups_wait_while_full_and_report_what_they_gave() -> None:
    a = arena()
    p = a.fighter
    a.hero.energy = 100
    a.pickups = [Pickup(10, "energy", p.x, p.z)]
    a._pickups(STEP)
    assert len(a.pickups) == 1
    a.hero.energy = 95
    a._pickups(STEP)
    assert a.hero.energy == 100
    assert "+5 energy" in a.pickup_notice
    assert not a.pickups


@pytest.mark.parametrize("warden", range(len(REALMS)))
def test_every_signature_move_warns_first(warden: int) -> None:
    a = arena(warden=warden)
    a.phase = 2
    a._signature()
    assert a.hazards
    assert all(h.delay >= 0.85 for h in a.hazards)
    assert a.tell == SIGNATURES[warden].tell
    assert a.hero.health == 100


def test_a_leap_lands_where_the_warning_was_and_a_charge_runs_its_lane() -> None:
    a = arena(warden=0)
    a.fighter.x, a.fighter.z = 300, 300
    a._signature()
    mark = a.hazards[0]
    a.fighter.x, a.fighter.z = -600, 1100
    while a.motion is not None:
        a.step(STEP)
    assert (a.boss.x, a.boss.z) == pytest.approx((mark.x, mark.z))
    assert a.boss.h == 0
    assert a.motion is None
    a = arena(warden=1)
    start = (a.boss.x, a.boss.z)
    a._signature()
    lane = a.hazards[0]
    while a.motion is not None:
        a.step(STEP)
    assert (lane.x, lane.z) == pytest.approx(start)
    assert (a.boss.x, a.boss.z) == pytest.approx((lane.tx, lane.tz), abs=60)


def test_signatures_come_from_the_second_phase_on() -> None:
    a = arena(warden=0)
    for _ in range(6):
        a._boss_attack()
    assert a.motion is None
    a.hazards.clear()
    a.phase = 3
    a._boss_attack()
    a._boss_attack()
    assert a.motion is not None
