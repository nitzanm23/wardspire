"""WardSpire: settings and records tests. Defaults, damaged saves, key binding and results."""

from __future__ import annotations

import json
from pathlib import Path

from wardspire.records import (
    LAYOUTS,
    RECORDS_KEY,
    SETTINGS_KEY,
    FileStore,
    MemoryStore,
    Records,
    Settings,
    load_records,
    load_settings,
    save,
)


def test_nothing_saved_gives_the_defaults() -> None:
    store = MemoryStore()
    assert load_settings(store) == Settings()
    assert load_records(store) == Records()


def test_settings_and_records_come_back_as_saved() -> None:
    store = MemoryStore()
    settings = Settings(volume=0.3, muted=True, reduced_motion=True)
    settings.use_layout("arrows")
    records = Records(best_score=1234, best_floor=60, runs=3)
    records.defeated[4] = True
    save(store, SETTINGS_KEY, settings)
    save(store, RECORDS_KEY, records)
    assert load_settings(store) == settings
    assert load_records(store) == records


def test_a_damaged_save_keeps_every_field_that_is_still_good() -> None:
    store = MemoryStore()
    store.write(
        RECORDS_KEY,
        json.dumps({"best_score": 900, "best_floor": "high", "runs": -4, "defeated": [True]}),
    )
    records = load_records(store)
    assert records.best_score == 900
    assert records.best_floor == 0
    assert records.runs == 0
    assert records.defeated == [False] * 12
    store.write(SETTINGS_KEY, "{not json")
    assert load_settings(store) == Settings()
    store.write(SETTINGS_KEY, json.dumps(["a", "list"]))
    assert load_settings(store) == Settings()


def test_volumes_are_kept_in_range_and_broken_bindings_are_replaced() -> None:
    store = MemoryStore()
    keys = dict(LAYOUTS["keyboard"], attack=LAYOUTS["keyboard"]["jump"])
    store.write(SETTINGS_KEY, json.dumps({"volume": 7.5, "keys": keys}))
    settings = load_settings(store)
    assert settings.volume == 1.0
    assert settings.keys == LAYOUTS["keyboard"]


def test_binding_a_key_in_use_swaps_the_two_and_reserved_keys_are_refused() -> None:
    settings = Settings()
    jump, attack = settings.keys["jump"], settings.keys["attack"]
    assert settings.bind("attack", jump)
    assert settings.keys["attack"] == jump
    assert settings.keys["jump"] == attack
    assert settings.layout == "custom"
    assert not settings.bind("dash", 27)
    assert not settings.bind("fly", 120)
    assert len(set(settings.keys.values())) == len(settings.keys)


def test_a_run_reports_what_it_improved() -> None:
    records = Records()
    news = records.finish_run(hero=2, score=500, floor=30, realms=[0], summit=False)
    assert news == ["New best score", "New highest floor", "Warden 1 recorded"]
    assert records.reached[2] == 1
    assert records.finish_run(hero=2, score=100, floor=5, realms=[], summit=False) == []
    assert records.runs == 2
    assert records.reached[2] == 1


def test_only_a_faster_trial_counts_as_a_record() -> None:
    records = Records()
    assert records.finish_trial(3, 40.123)
    assert records.trial_times[3] == 40.12
    assert not records.finish_trial(3, 50)
    assert records.finish_trial(3, 30)
    assert records.defeated[3]


def test_file_store_writes_one_file_per_key(tmp_path: Path) -> None:
    store = FileStore(tmp_path / "saves")
    assert store.read(RECORDS_KEY) is None
    store.write(RECORDS_KEY, "{}")
    assert (tmp_path / "saves" / "wardspire-records-v1.json").read_text() == "{}"
    assert store.read(RECORDS_KEY) == "{}"


def test_file_store_never_raises(tmp_path: Path) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("in the way")
    store = FileStore(blocker / "saves")
    store.write(SETTINGS_KEY, "{}")
    assert store.read(SETTINGS_KEY) is None
