"""WardSpire: Hebrew tests. The words, the order pygame draws them in, and the mirrored menus."""

from __future__ import annotations

import os
import re
import string
from collections.abc import Iterator

import pygame
import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from wardspire.bidi import visual
from wardspire.catalog import HEROES, REALMS, RELICS, SIGNATURES
from wardspire.catalog_he import NAMES
from wardspire.climb import GOALS
from wardspire.config import WIDTH
from wardspire.expedition import Expedition
from wardspire.game.app import App
from wardspire.game.host import memory_host, system_language
from wardspire.items import ITEMS, preview
from wardspire.records import SETTINGS_KEY, MemoryStore, Records, load_settings, save
from wardspire.words import TEXT, Language, current, language, say, tr, use


@pytest.fixture(autouse=True)
def english_after() -> Iterator[None]:
    """Each test leaves the game in English, as the others expect."""
    yield
    use("en")


def shown_catalog() -> set[str]:
    """Every catalog text a screen shows."""
    texts = {goal.name for goal in GOALS}
    texts |= {ITEMS[key].title for key in ("shard", "health", "energy")}
    for hero in HEROES:
        texts |= {hero.name, hero.title, hero.weapon, hero.special, hero.summary}
    for realm in REALMS:
        warden = realm.warden
        texts |= {realm.name, realm.line, warden.name, warden.epithet, warden.tell}
    texts |= {signature.tell for signature in SIGNATURES}
    texts |= {item for relic in RELICS for item in (relic.name, relic.effect)}
    return texts


# --- The words ---


def test_every_catalog_text_on_screen_has_its_hebrew_and_none_is_left_over() -> None:
    assert set(NAMES) == shown_catalog()
    assert all(re.search("[א-ת]", hebrew) for hebrew in NAMES.values())


def test_both_languages_have_the_same_messages_with_the_same_values() -> None:
    fields = string.Formatter()
    assert set(TEXT["he"]) == set(TEXT["en"])
    for key, english in TEXT["en"].items():
        names = {name for _, name, _, _ in fields.parse(english) if name}
        hebrew = {name for _, name, _, _ in fields.parse(TEXT["he"][key]) if name}
        assert hebrew == names, key


def test_say_and_tr_follow_the_language_in_use() -> None:
    assert say("floor", number=7) == "Floor 7"
    assert tr("Frostworks") == "Frostworks"
    use("he")
    assert current() == "he"
    assert say("floor", number=7) == "קומה 7"
    assert tr("Frostworks") == "מפעלי הכפור"
    assert tr("Something new") == "Something new"


def test_languages_from_settings_and_browser_tags() -> None:
    assert language("he-IL") == "he"
    assert language("iw") == "he"
    assert language("en_US.UTF-8") == "en"
    assert language(None) == "en"


def test_the_system_language_comes_from_the_locale(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.platform", "linux")
    for name in ("LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LANG", "he_IL.UTF-8")
    assert system_language() == "he"
    monkeypatch.setenv("LC_ALL", "C.UTF-8")
    assert system_language() == "en"


def test_the_simulation_writes_in_the_language_in_use() -> None:
    use("he")
    news = Records().finish_run(0, 500, 12, [0], False)
    assert news == ["שיא ניקוד חדש", "שיא קומה חדש", "שומר 1 נרשם"]


# --- The order pygame draws in ---


@pytest.mark.parametrize(
    ("text", "drawn"),
    [
        ("שלום", "םולש"),
        ("Plain English (as it is)", "Plain English (as it is)"),
        ("התרחקות (בזירה)", "(הריזב) תוקחרתה"),
        ("מוזיקה  70%", "70%  הקיזומ"),
        ("עם Pip, Rook ועוד", "דועו Pip, Rook םע"),
        ("קומה 131  ·  7 מתוך 12", "12 ךותמ 7  ·  131 המוק"),
        ("גרסה 1.0.0", "1.0.0 הסרג"),
        ("\u2066+40\u2069 נקודות", "תודוקנ +40"),
        ("רצים עם A ו־D.", ".D־ו A םע םיצר"),
    ],
)
def test_hebrew_is_reordered_as_a_browser_shows_it(text: str, drawn: str) -> None:
    assert visual(text) == drawn


# --- The game in Hebrew ---


@pytest.fixture
def hebrew_app() -> Iterator[App]:
    game = App(memory_host("he"))
    yield game
    pygame.quit()


def test_the_game_opens_in_the_hosts_language_while_the_setting_is_auto(
    hebrew_app: App,
) -> None:
    assert hebrew_app.settings.language == "auto"
    assert current() == "he"


def test_a_saved_language_wins_over_the_host() -> None:
    host = memory_host("he")
    settings = load_settings(host.store)
    settings.language = "en"
    save(host.store, SETTINGS_KEY, settings)
    App(host)
    assert current() == "en"
    pygame.quit()


def test_a_damaged_language_setting_falls_back_to_auto() -> None:
    store = MemoryStore()
    store.write(SETTINGS_KEY, '{"language": "klingon"}')
    assert load_settings(store).language == "auto"


def test_every_menu_draws_in_hebrew_mirrored_with_its_buttons_on_the_right(
    hebrew_app: App,
) -> None:
    for state in ("title", "heroes", "trials", "records", "settings", "guide"):
        hebrew_app.state = state
        hebrew_app.draw()
        buttons = hebrew_app.paint.buttons
        assert buttons, state
        assert not hebrew_app.paint.mirror
    hebrew_app.state = "title"
    hebrew_app.draw()
    climb = next(b for b in hebrew_app.paint.buttons if b.action == "climb")
    assert climb.rect.left > WIDTH / 2


def test_a_click_finds_a_mirrored_button(hebrew_app: App) -> None:
    hebrew_app.state = "title"
    hebrew_app.draw()
    trials = next(b for b in hebrew_app.paint.buttons if b.action == "trials")
    hebrew_app.click(trials.rect.center, 1)
    assert hebrew_app.state == "trials"


def test_settings_switch_the_language_at_once_and_save_it(hebrew_app: App) -> None:
    hebrew_app.state = "settings"
    hebrew_app.act("adjust:language")
    assert current() == "en"
    assert hebrew_app.settings.language == "en"
    assert '"language":"en"' in (hebrew_app.host.store.read(SETTINGS_KEY) or "")
    hebrew_app.draw()
    language = next(b for b in hebrew_app.paint.buttons if b.action == "adjust:language")
    assert language.rect.right < WIDTH / 2


def test_right_moves_along_the_mirrored_row_of_heroes(hebrew_app: App) -> None:
    hebrew_app.state = "heroes"
    hebrew_app.focus = "begin"
    hebrew_app.hero = 2
    hebrew_app.key(pygame.K_RIGHT)
    assert hebrew_app.hero == 1


def test_a_climb_and_a_fight_draw_in_hebrew(hebrew_app: App) -> None:
    hebrew_app.start()
    for _ in range(120):
        hebrew_app.update(1 / 60)
        hebrew_app.draw()
    hebrew_app.start(trial=0)
    for _ in range(240):
        hebrew_app.update(1 / 60)
        hebrew_app.draw()
    assert hebrew_app.run.realm_name == "מפעלי הכפור"


@pytest.mark.parametrize("lang", ["en", "he"])
def test_every_relic_card_fits_above_its_number(lang: Language) -> None:
    # Two lines of effect and two of preview are all a card holds above its keycap
    game = App(memory_host(lang))
    try:
        for hero in range(len(HEROES)):
            run = Expedition(seed=1, hero_index=hero)
            for relic in RELICS:
                lines = game.paint.wrap(tr(relic.effect), 18, 204)
                assert len(lines) + len(preview(run.hero, relic.key)) <= 4, tr(relic.effect)
    finally:
        pygame.quit()
