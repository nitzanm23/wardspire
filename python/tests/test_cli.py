"""WardSpire: command line tests. The cast, towers, and the bot's fights and runs."""

from __future__ import annotations

import pytest

from wardspire.cli import hero_index, main, warden_index


def test_names_and_numbers_find_heroes_and_wardens() -> None:
    assert hero_index("Rook") == hero_index("3") == 2
    assert warden_index("rimeforge") == warden_index("1") == warden_index("Frostworks") == 0
    assert warden_index("volt") == 9


def test_an_unknown_name_is_refused_with_the_choices(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["trial", "bob", "1"])
    assert "choose pip, cinder" in capsys.readouterr().err


def test_cast_and_tower_print_what_the_game_holds(capsys: pytest.CaptureFixture[str]) -> None:
    main(["cast"])
    text = capsys.readouterr().out
    assert "Zephyr" in text
    assert "Gate 300" in text
    main(["tower", "--seed", "7", "--floors", "25"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[25].split()[0] == "25"
    assert lines[25].endswith("gate")


def test_the_bot_fights_and_climbs_from_the_terminal(capsys: pytest.CaptureFixture[str]) -> None:
    main(["trial", "rook", "rimeforge"])
    assert "Rook against Rimeforge Titan: won" in capsys.readouterr().out
    main(["run", "--wardens", "1"])
    text = capsys.readouterr().out
    assert "floor 25" in text
    assert "Wardens defeated: 1" in text
