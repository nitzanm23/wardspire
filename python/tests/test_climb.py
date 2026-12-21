"""WardSpire: climb tests. The combo, landings, walls, pickups and the tower's reachability."""

from __future__ import annotations

import pytest

from wardspire.autopilot import plan_jump, steer
from wardspire.climb import Climb
from wardspire.combo import Combo
from wardspire.config import (
    BASE_Y,
    FLOORS_PER_WARDEN,
    GRAVITY,
    PLAYER_HEIGHT,
    PLAYER_WIDTH,
    RUN_SPEED,
    STEP,
    WIDTH,
)
from wardspire.generation import Platform, TowerGenerator, required_travel, rest_jump_reach


def test_a_combo_grows_with_each_jump_and_banks_on_a_short_one() -> None:
    combo = Combo()
    assert combo.land(2, True)
    assert combo.floors == 2
    combo.tick(2.9)
    assert combo.active
    combo.land(3, True)
    assert (combo.floors, combo.timer) == (5, 3)
    combo.land(2, True)
    assert combo.overdrive
    assert combo.best == 7
    assert not combo.land(1, True)
    assert not combo.active
    assert combo.best == 7
    assert combo.bonus > 0


def test_a_combo_runs_out_and_old_floors_never_count() -> None:
    combo = Combo()
    combo.land(3, True)
    score = combo.bonus
    assert combo.tick(3.01)
    assert not combo.active
    assert not combo.land(3, False)
    assert combo.bonus == score
    combo.land(2, True)
    assert combo.last_banked == 80


def test_standing_still_stays_put_and_a_jump_rises() -> None:
    climb = Climb(1)
    for _ in range(240):
        climb.step(STEP)
    assert climb.player.y == BASE_Y - PLAYER_HEIGHT
    assert climb.player.grounded
    assert "jump" in climb.step(STEP, jump=True)
    assert climb.player.vy < 0


def test_a_running_jump_climbs_three_floors_and_a_standing_one_does_not() -> None:
    heights = []
    for speed in (0.0, RUN_SPEED):
        climb = Climb(12)
        climb.platforms = [Platform(0, BASE_Y, WIDTH, 0)]
        climb.player.vx = speed
        start = climb.player.y
        climb.step(STEP, direction=1 if speed else 0, jump=True)
        peak = climb.player.y
        while climb.player.vy < 0:
            climb.step(STEP)
            peak = min(peak, climb.player.y)
        heights.append(start - peak)
    assert heights[1] > 300
    assert heights[0] < 130


def test_a_combo_landing_counts_once() -> None:
    climb = Climb(12)
    p = climb.player
    climb.platforms = [Platform(400, 430, 200, 3)]
    p.x, p.y, p.vy, p.grounded = 470, 330, 1000, False
    p.takeoff_floor, p.jumped = 0, True
    events = climb.step(0.06)
    assert "combo" in events
    assert climb.combo.floors == 3
    assert p.y == 430 - PLAYER_HEIGHT
    bonus = climb.combo.bonus
    for _ in range(20):
        climb.step(STEP)
    assert climb.combo.bonus == bonus


def test_a_wall_turns_the_climber_around_without_height_or_a_combo() -> None:
    climb = Climb(1)
    p = climb.player
    p.x, p.vx, p.vy, p.y, p.grounded = 0, -400, -400, 200, False
    events = climb.step(STEP, -1)
    assert "wall" in events
    assert "combo" not in events
    assert p.vx > 0
    assert p.vy == pytest.approx(-400 + GRAVITY * STEP)
    assert not climb.combo.active


def test_floors_hold_only_from_above() -> None:
    climb = Climb(1)
    p = climb.player
    climb.platforms = [Platform(400, 400, 200, 7)]
    p.x, p.y, p.vy, p.grounded = 470, 410, -740, False
    climb.step(STEP)
    assert p.vy < 0
    assert not p.grounded
    p.y, p.vy = 330, 1000
    climb.step(0.04)
    assert p.y == 400 - PLAYER_HEIGHT
    assert p.grounded
    assert climb.highest_floor == 7


def test_shards_and_perfect_landings_count_once() -> None:
    climb = Climb(1)
    climb.platforms = [Platform(400, 400, 200, 3, shard=True)]
    p = climb.player
    p.x, p.y, p.vy, p.jumped, p.grounded = 485, 330, 1000, True, False
    climb.step(0.04)
    assert (climb.perfects, climb.shards) == (1, 1)
    score = climb.score
    p.y, p.vy, p.jumped, p.takeoff_floor = 330, 1000, True, 0
    climb.step(0.04)
    assert climb.score == score
    assert climb.shards == 1
    assert not climb.combo.active


def test_the_view_speeds_up_and_a_fall_ends_the_climb() -> None:
    climb = Climb(1)
    low = climb.camera_speed
    climb.highest_floor = 200
    climb.elapsed = 150
    assert climb.camera_speed > low * 3
    climb.player.y = 900
    assert "fall" in climb.step(STEP)
    before = climb.elapsed
    assert climb.step(STEP) == []
    assert climb.elapsed == before


@pytest.mark.parametrize("seed", range(12))
def test_every_floor_is_in_reach_of_a_standing_jump_for_a_thousand_floors(seed: int) -> None:
    generator = TowerGenerator(seed)
    previous = generator.last
    widths = []
    for i in range(1, 1001):
        platform = generator.next()
        gap = previous.y - platform.y
        assert required_travel(previous, platform) <= rest_jump_reach(gap) + 0.001
        assert platform.x >= 0 and platform.x + platform.width <= WIDTH
        assert platform.width >= 100
        if i % FLOORS_PER_WARDEN == 0:
            assert platform.gate
            assert platform.width == WIDTH - 40
        if i < 20:
            widths.append(platform.width)
        if i > 200 and not platform.gate:
            assert platform.width < max(widths)
        previous = platform


def test_floors_reach_both_sides_of_the_tower() -> None:
    centers = [TowerGenerator(seed).next().center for seed in range(40)]
    generator = TowerGenerator(3)
    centers += [generator.next().center for _ in range(75)]
    assert min(centers) < 200
    assert max(centers) > WIDTH - 200


def test_only_floors_near_the_view_are_kept() -> None:
    climb = Climb(42)
    for height in range(0, 100_000, 300):
        climb.camera = -height
        climb.generate()
        assert len(climb.platforms) < 22


def test_the_same_seed_builds_the_same_tower() -> None:
    a, b = TowerGenerator(12), TowerGenerator(12)
    assert [a.next() for _ in range(100)] == [b.next() for _ in range(100)]


def test_a_standing_jump_reaches_floors_that_are_apart() -> None:
    checked = 0
    for seed in range(4):
        generator = TowerGenerator(seed)
        source = generator.last
        for number in range(1, 241):
            target = generator.next()
            if number % 7 == 0 and not target.gate and required_travel(source, target) > 25:
                climb = Climb(seed)
                climb.platforms = [source, target]
                climb.generator.last = target
                climb.highest_floor = source.number
                climb.camera = source.y - 500
                p = climb.player
                start = max(source.x + 25, min(source.x + source.width - 25, target.center))
                goal = max(target.x + 25, min(target.x + target.width - 25, start))
                p.x, p.y = start - PLAYER_WIDTH / 2, source.y - PLAYER_HEIGHT
                p.last_floor = source.number
                for tick in range(160):
                    climb.step(STEP, steer(p, goal), jump=tick == 0)
                    if tick > 4 and p.grounded:
                        break
                assert p.last_floor == target.number, (seed, number)
                checked += 1
            source = target
    assert checked > 10


@pytest.mark.parametrize("seed", [7, 42])
def test_real_inputs_climb_three_realms_with_combos(seed: int) -> None:
    climb = Climb(seed)
    combos = jumps = 0
    while climb.highest_floor < 75 and not climb.dead and jumps < 150:
        plan = plan_jump(climb)
        assert plan is not None, climb.highest_floor
        for direction, jump in plan:
            combos += climb.step(STEP, direction, jump).count("combo")
        jumps += 1
    assert climb.highest_floor >= 75
    assert combos > 3


def landing_at(x: float, bottom: float, vy: float, vx: float = 0) -> Climb:
    """A climber falling toward one floor at (200, 500), 110 wide."""
    climb = Climb(42)
    climb.platforms = [Platform(200, 500, 110, 1)]
    p = climb.player
    p.x, p.y, p.vy, p.vx = x, bottom - PLAYER_HEIGHT, vy, vx
    p.grounded, p.coyote, p.jumped = False, 0, True
    return climb


def test_a_landing_is_checked_where_the_feet_cross_not_where_they_end() -> None:
    climb = landing_at(309, 499.9, 100, 540)
    climb.step(STEP, direction=1)
    assert climb.player.x < 310
    assert climb.player.grounded
    assert climb.player.last_floor == 1


def test_coming_in_from_the_side_after_the_crossing_is_no_landing() -> None:
    climb = landing_at(162, 499.9, 100, 540)
    climb.step(STEP, direction=1)
    assert not climb.player.grounded


@pytest.mark.parametrize(("bottom", "vy"), [(499, -300), (501, 100)])
def test_rising_or_below_a_floor_never_snaps_onto_it(bottom: float, vy: float) -> None:
    climb = landing_at(230, bottom, vy)
    climb.step(STEP)
    assert not climb.player.grounded


def test_a_fast_fall_cannot_pass_through_a_floor() -> None:
    climb = landing_at(230, 493, 1200)
    climb.step(STEP)
    assert climb.player.grounded
    assert climb.player.y + PLAYER_HEIGHT == 500


def test_a_landing_on_an_edge_ends_on_the_floor() -> None:
    climb = landing_at(168.5, 499.9, 100, -23)
    climb.step(STEP, direction=-1)
    assert climb.player.grounded
    assert climb.player.x + PLAYER_WIDTH > 200
    climb.step(STEP, direction=1)
    assert climb.player.grounded
