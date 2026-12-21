"""WardSpire: the rules from a terminal, with no window and no pygame.

`wardspire-bot` shows the game's cast, draws a tower from a seed, and lets the bot fight a
warden or play a whole run, printing what happened. It is the quickest way to see the rules
at work, and to check a balance change before playing it:

    wardspire-bot cast                      the heroes, the realms and their wardens
    wardspire-bot tower --seed 42           the first floors of a tower
    wardspire-bot trial rook rimeforge      the bot as Rook against the Rimeforge Titan
    wardspire-bot trials zephyr             Zephyr against every warden
    wardspire-bot run --hero pip --wardens 3
"""

from __future__ import annotations

import argparse
import time

from . import __version__
from .autopilot import Outcome, campaign, trial
from .catalog import HEROES, REALMS, SIGNATURES
from .config import FLOORS_PER_WARDEN, WARDENS
from .generation import TowerGenerator


def hero_index(text: str) -> int:
    """A hero by name or by number from 1, for argparse."""
    for i, hero in enumerate(HEROES):
        if text.lower() == hero.name.lower() or text == str(i + 1):
            return i
    names = ", ".join(hero.name.lower() for hero in HEROES)
    raise argparse.ArgumentTypeError(f"no hero '{text}' (choose {names} or 1 to 6)")


def warden_index(text: str) -> int:
    """A warden by the first word of its name, its realm, or a number from 1, for argparse."""
    for i, realm in enumerate(REALMS):
        first = realm.warden.name.split()[0].lower()
        if text.lower() in (first, realm.warden.name.lower(), realm.name.lower(), str(i + 1)):
            return i
    raise argparse.ArgumentTypeError(f"no warden '{text}' (see wardspire-bot cast)")


def outcome_line(outcome: Outcome, climbed: bool = False) -> str:
    """One line about how a bot run went. A climb adds its floor and score."""
    result = "won" if outcome.won else f"lost ({outcome.reason or 'fell'})"
    line = f"{result} in {outcome.seconds:.1f} s, {outcome.health:.0f} health left"
    return f"{line}, floor {outcome.floor}, score {outcome.score:,}" if climbed else line


def cast() -> None:
    """Print the heroes and the wardens."""
    print("Heroes")
    for i, h in enumerate(HEROES):
        print(
            f"  {i + 1}. {h.name:<7} {h.title:<28} {h.weapon} / {h.special} ({h.cost:.0f} energy)"
        )
    print("\nWardens, from the first gate up")
    for i, realm in enumerate(REALMS):
        gate = FLOORS_PER_WARDEN * (i + 1)
        move = SIGNATURES[i].name
        print(f"  {i + 1:>2}. Gate {gate:<3} {realm.warden.name:<22} {realm.name:<18} {move}")


def tower(seed: int, floors: int) -> None:
    """Print the first floors of the tower a seed makes."""
    generator = TowerGenerator(seed)
    print(f"Tower {seed}: floor, left edge, width, height above the last floor")
    for _ in range(floors):
        last = generator.last
        floor = generator.next()
        kind = "  gate" if floor.gate else "  shard" if floor.shard else ""
        print(
            f"  {floor.number:>4} {floor.x:6.0f} {floor.width:5.0f} {last.y - floor.y:5.0f}{kind}"
        )


def main(argv: list[str] | None = None) -> None:
    """Run one command."""
    parser = argparse.ArgumentParser(prog="wardspire-bot", description=__doc__.splitlines()[0])
    parser.add_argument("--version", action="version", version=f"WardSpire {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("cast", help="the heroes, the realms and their wardens")
    tower_parser = commands.add_parser("tower", help="the floors a seed makes")
    tower_parser.add_argument("--seed", type=int, default=42)
    tower_parser.add_argument("--floors", type=int, default=FLOORS_PER_WARDEN)
    one = commands.add_parser("trial", help="the bot fights one warden")
    one.add_argument("hero", type=hero_index)
    one.add_argument("warden", type=warden_index)
    one.add_argument("--seed", type=int, default=42)
    every = commands.add_parser("trials", help="the bot fights every warden with one hero")
    every.add_argument("hero", type=hero_index)
    whole = commands.add_parser("run", help="the bot plays a run")
    whole.add_argument("--hero", type=hero_index, default=5)
    whole.add_argument("--seed", type=int, default=42)
    whole.add_argument("--wardens", type=int, default=2, choices=range(1, WARDENS + 1))
    args = parser.parse_args(argv)

    started = time.perf_counter()
    if args.command == "cast":
        cast()
    elif args.command == "tower":
        tower(args.seed, args.floors)
    elif args.command == "trial":
        warden = REALMS[args.warden].warden.name
        print(f"{HEROES[args.hero].name} against {warden}: ", end="", flush=True)
        print(outcome_line(trial(args.hero, args.warden, seed=args.seed)))
    elif args.command == "trials":
        wins = 0
        for i, realm in enumerate(REALMS):
            outcome = trial(args.hero, i)
            wins += outcome.won
            print(f"  {i + 1:>2}. {realm.warden.name:<22} {outcome_line(outcome)}")
        print(f"{HEROES[args.hero].name} won {wins} of {WARDENS}")
    else:
        name = HEROES[args.hero].name
        goal = f"{args.wardens} warden{'s' if args.wardens > 1 else ''}"
        print(f"{name} climbs tower {args.seed} for {goal}: ", end="", flush=True)
        outcome = campaign(args.seed, args.hero, args.wardens)
        print(outcome_line(outcome, climbed=True))
        print(f"Wardens defeated: {outcome.wardens}")
    print(f"({time.perf_counter() - started:.1f} s of computing)")


if __name__ == "__main__":
    main()
