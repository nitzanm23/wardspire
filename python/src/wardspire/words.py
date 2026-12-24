"""WardSpire: the game's words, in English and Hebrew.

Everything the game writes on screen comes from here. `say(key, **values)` fills a template in
the language in use, and `tr(text)` gives a name from the catalog (a hero, a realm, a warden, a
relic) in that language. The catalog itself stays in English (catalog.py), and its Hebrew is in
catalog_he.py, keyed by the English text, so the numbers and the names never drift apart.

The language is set once for the whole game with `use()`, by the app as it starts and when the
player picks another one in Settings. Text already made, such as a line in a run's journal,
keeps the language it was made in. The simulation never reads the language for anything but
words, so a run plays the same in both.
"""

from __future__ import annotations

from typing import Literal

from .catalog_he import NAMES

Language = Literal["en", "he"]
LANGUAGES: tuple[Language, ...] = ("en", "he")
# Each language named in itself, for the Settings button, so it can be found by someone who
# can't read the other
NATIVE: dict[Language, str] = {"en": "English", "he": "עברית"}

_current: list[Language] = ["en"]


def language(value: object) -> Language:
    """A language from a setting or a browser's tag: "he" (or the old "iw") for Hebrew."""
    text = str(value or "").lower()
    return "he" if text.startswith(("he", "iw")) else "en"


def use(lang: Language) -> None:
    """Write everything from now on in this language."""
    _current[0] = lang


def current() -> Language:
    """The language in use."""
    return _current[0]


def say(key: str, **values: object) -> str:
    """A message in the language in use, with its values filled in."""
    return TEXT[_current[0]][key].format(**values)


def tr(text: str) -> str:
    """A name or a line from the catalog in the language in use."""
    return NAMES.get(text, text) if _current[0] == "he" else text


def counted(count: int, one: str, many: str) -> str:
    """A count with its noun, where Hebrew writes "one" after the noun for a single thing."""
    return say(one) if count == 1 else say(many, count=count)


# In the Hebrew, \u2066 and \u2069 keep a number with its sign or its unit left to right
TEXT: dict[Language, dict[str, str]] = {
    "en": {
        # --- Title ---
        "tagline": "Climb the spire. Break the twelve wards.",
        "climb": "Climb",
        "trials": "Trials",
        "records": "Records",
        "settings": "Settings",
        "guide": "How to play",
        "quit": "Quit",
        "title_best": "Best {score}  ·  Floor {floor}  ·  {cleared} of 12 wardens",
        "credit": "Version {version}  ·  A portfolio game by ",
        # --- Key hints ---
        "key_updown": "Up/Down",
        "key_leftright": "Left/Right",
        "key_arrows": "Arrows",
        "choose": "Choose",
        "open": "Open",
        "hero_key": "Hero",
        "begin_key": "Begin",
        "back": "Back",
        "fight_key": "Fight",
        "compare": "Compare",
        "take": "Take",
        # --- Hero choice ---
        "heroes_title": "Choose your climber",
        "heroes_line": "Each hero fights the wardens in their own way.",
        "weapon": "Weapon",
        "special": "Special",
        "weapon_detail": "{damage} damage every {cooldown} s",
        "special_detail": "{cost} energy",
        "best_run_one": "Best run: 1 warden defeated",
        "best_run": "Best run: {count} wardens defeated",
        "start_realm": "Start: realm {number}, {name}",
        "begin": "Begin the climb",
        # --- Trials ---
        "trials_line": "Fight one warden for practice. Your fastest win is kept.",
        "trial_hero": "Hero: {name}",
        "trial_best": "Best {time} s",
        # --- Relics ---
        "fallen": "{name} has fallen",
        "choose_relic": "Choose a relic",
        "relic_lasts": "It lasts for the rest of the run.",
        # --- Results ---
        "trial_won": "Trial won",
        "trial_lost": "Trial lost",
        "summit": "Summit reached",
        "summit_line": "All twelve wards are broken.",
        "climb_ends": "The climb ends",
        "fell_in": "{hero} fell in {realm}",
        "time": "Time",
        "seconds": "{time} s",
        "dealt": "Damage dealt",
        "taken": "Damage taken",
        "perfect_slips": "Perfect slips",
        "score": "Score",
        "highest_floor": "Highest floor",
        "wardens": "Wardens",
        "of": "{count} of {total}",
        "best_combo": "Best combo",
        "floors": "{count} floors",
        "skyshards": "Skyshards",
        "fight_again": "Fight again",
        "climb_again": "Climb again",
        "another_hero": "Choose another hero",
        "another_warden": "Choose another warden",
        "title": "Title",
        # --- Pause ---
        "paused": "Paused",
        "resume": "Resume",
        "restart": "Restart",
        "leave": "Leave the run",
        "this_run": "This run",
        # --- Settings ---
        "settings_line": "Saved as you change them.",
        "music": "Music  {value}%",
        "effects": "Effects  {value}%",
        "sound_on": "Sound  on",
        "sound_off": "Sound  off",
        "motion_on": "Reduced motion  on",
        "motion_off": "Reduced motion  off",
        "keys": "Keys  {layout}",
        "layout_keyboard": "Keyboard",
        "layout_arrows": "Arrows",
        "layout_custom": "Custom",
        "language": "Language  {name}",
        "bindings": "Key bindings",
        "press_key": "Press a key",
        "press_new": "Press the new key. Escape cancels.",
        "settings_note": "M mutes at any time. F11 switches full screen on the desktop.",
        "swapped": "Saved. A key that was in use swapped places.",
        "reserved": "That key is kept for menus and sound. Choose another.",
        "action_left": "Move left",
        "action_right": "Move right",
        "action_up": "Move away (arena)",
        "action_down": "Move closer (arena)",
        "action_jump": "Jump",
        "action_attack": "Attack",
        "action_special": "Special",
        "action_dash": "Dash",
        # --- Guide ---
        "the_climb": "The climb",
        "guide_run": "Run with {left} and {right}, jump with {jump}.",
        "guide_speed": "Speed lifts you higher, so run before you jump.",
        "guide_combo": (
            "Land two or more floors up in a row for a combo. Long combos score far more."
        ),
        "guide_view": "The view rises faster and faster. Falling below it ends the run.",
        "guide_shards": "Skyshards give energy. Every eighth floor holds a relic.",
        "guide_gate": "Every {floors} floors a gate leads to a warden.",
        "the_fights": "The fights",
        "guide_move": "Move anywhere with the four move keys. {jump} jumps, twice in the air.",
        "guide_attack": "{attack} or the left mouse button attacks.",
        "guide_special": "{special} or the right mouse button is your special.",
        "guide_marks": "Gold marks where an attack will land. Red is the attack itself.",
        "guide_rings": "Rings travel along the floor: jump over them.",
        "guide_slip": "Dash with {dash} through an attack as it lands: a Perfect slip.",
        "guide_pulse": "Three slips release a pulse. Wardens grow stronger at 70% and 35%.",
        # --- Records ---
        "records_line": "Kept on this device.",
        "best_score": "Best score",
        "runs": "Runs",
        "summits": "Summits",
        "record_trial": "Trial {time} s",
        "defeated": "Defeated",
        "not_yet": "Not yet",
        "new_best": "New best score",
        "new_floor": "New highest floor",
        "new_warden": "Warden {number} recorded",
        "new_fastest": "New fastest win",
        # --- Loading ---
        "gate_opens": "The gate opens",
        "bringing": "Bringing {name} into the arena",
        # --- The climb ---
        "points": "+{count} points",
        "energy_gain": "+{count} energy",
        "combo_hint": "{count}-floor combo, +5 energy",
        "combo_tip": "For a combo, run first, then jump two floors or more",
        "run_goal": "Run goal: {goal}",
        "relic_found": "Relic found: {name}",
        "goal_reward": "{goal}  +{reward}",
        "notice": "{title}: {details}",
        "and": ", ",
        "clean_landing": "Clean landing",
        "gate": "Gate {number}",
        "land_here": "Land here to face the warden",
        "best": "Best {score}",
        "floor": "Floor {number}",
        "overdrive": "Overdrive",
        "combo": "Combo",
        "best_combo_count": "Best combo {count}",
        "realm": "Realm {number}",
        "climb_tip": "Run to build speed, then jump. A running jump goes higher.",
        "shield": "Shield {value}",
        # --- What a pickup or relic changed ---
        "gain": "+{count} {stat}",
        "stat_health": "health",
        "stat_max_health": "max health",
        "stat_energy": "energy",
        "stat_max_energy": "max energy",
        "stat_shield": "shield",
        "damage_change": "Damage {before}% to {after}%",
        "rate_change": "Attack rate {before}% to {after}%",
        "echo_change": "Echo star {before} to {after} damage",
        "at_limit": "Already at the limit",
        # --- The fights ---
        "phase": "Phase {phase}: the warden grows stronger",
        "slip": "Perfect slip",
        "counter": "Counter",
        "counter_ready": "Counter ready  {time}s",
        "ward_broken": "Ward broken",
        "falls": "{name} falls",
        "realm_line": "Realm {number}  ·  {name}",
        "dash": "Dash",
        "slips": "Slips",
    },
    "he": {
        # --- Title ---
        "tagline": "טפסו על הצריח. שברו את שנים־עשר החותמות.",
        "climb": "טיפוס",
        "trials": "קרבות אימון",
        "records": "שיאים",
        "settings": "הגדרות",
        "guide": "איך משחקים",
        "quit": "יציאה",
        "title_best": "שיא {score}  ·  קומה {floor}  ·  {cleared} מתוך 12 שומרים",
        "credit": "גרסה {version}  ·  משחק לתיק עבודות מאת ",
        # --- Key hints ---
        "key_updown": "למעלה/למטה",
        "key_leftright": "ימינה/שמאלה",
        "key_arrows": "חצים",
        "choose": "בחירה",
        "open": "פתיחה",
        "hero_key": "דמות",
        "begin_key": "יציאה לדרך",
        "back": "חזרה",
        "fight_key": "קרב",
        "compare": "השוואה",
        "take": "לקחת",
        # --- Hero choice ---
        "heroes_title": "בחרו דמות",
        "heroes_line": "כל דמות נלחמת בשומרים בדרך משלה.",
        "weapon": "נשק",
        "special": "מיוחד",
        "weapon_detail": "נזק {damage} כל {cooldown} שניות",
        "special_detail": "{cost} אנרגיה",
        "best_run_one": "הטיפוס הטוב ביותר: שומר אחד הובס",
        "best_run": "הטיפוס הטוב ביותר: {count} שומרים הובסו",
        "start_realm": "התחלה: ממלכה {number}, {name}",
        "begin": "יוצאים לטיפוס",
        # --- Trials ---
        "trials_line": "נלחמים בשומר אחד לאימון. הניצחון המהיר ביותר נשמר.",
        "trial_hero": "דמות: {name}",
        "trial_best": "שיא: {time} שניות",
        # --- Relics ---
        "fallen": "ניצחתם את {name}",
        "choose_relic": "בחרו קמע",
        "relic_lasts": "הוא נשאר איתכם עד סוף הטיפוס.",
        # --- Results ---
        "trial_won": "ניצחון באימון",
        "trial_lost": "הפסד באימון",
        "summit": "הגעתם לפסגה",
        "summit_line": "כל שנים־עשר החותמות נשברו.",
        "climb_ends": "הטיפוס נגמר",
        "fell_in": "הטיפוס של {hero} נגמר ב{realm}",
        "time": "זמן",
        "seconds": "{time} שניות",
        "dealt": "נזק שגרמתם",
        "taken": "נזק שספגתם",
        "perfect_slips": "חמיקות מושלמות",
        "score": "ניקוד",
        "highest_floor": "הקומה הגבוהה ביותר",
        "wardens": "שומרים",
        "of": "{count} מתוך {total}",
        "best_combo": "הקומבו הטוב ביותר",
        "floors": "{count} קומות",
        "skyshards": "רסיסי שמיים",
        "fight_again": "להילחם שוב",
        "climb_again": "לטפס שוב",
        "another_hero": "לבחור דמות אחרת",
        "another_warden": "לבחור שומר אחר",
        "title": "מסך הפתיחה",
        # --- Pause ---
        "paused": "המשחק מושהה",
        "resume": "המשך",
        "restart": "התחלה מחדש",
        "leave": "לעזוב את הטיפוס",
        "this_run": "בטיפוס הזה",
        # --- Settings ---
        "settings_line": "ההגדרות נשמרות ברגע שמשנים אותן.",
        "music": "מוזיקה  {value}%",
        "effects": "אפקטים  {value}%",
        "sound_on": "צליל  פועל",
        "sound_off": "צליל  כבוי",
        "motion_on": "תנועה מופחתת  פועלת",
        "motion_off": "תנועה מופחתת  כבויה",
        "keys": "מקשים  {layout}",
        "layout_keyboard": "מקלדת",
        "layout_arrows": "חצים",
        "layout_custom": "מותאמים אישית",
        "language": "שפה  {name}",
        "bindings": "שיוך מקשים",
        "press_key": "הקישו על מקש",
        "press_new": "הקישו על המקש החדש. Escape מבטל.",
        "settings_note": "M משתיק בכל רגע. F11 עובר למסך מלא במחשב.",
        "swapped": "נשמר. מקש שכבר היה בשימוש החליף מקום.",
        "reserved": "המקש הזה שמור לתפריטים ולצליל. בחרו מקש אחר.",
        "action_left": "תנועה שמאלה",
        "action_right": "תנועה ימינה",
        "action_up": "התרחקות (בזירה)",
        "action_down": "התקרבות (בזירה)",
        "action_jump": "קפיצה",
        "action_attack": "התקפה",
        "action_special": "מיוחד",
        "action_dash": "זינוק",
        # --- Guide ---
        "the_climb": "הטיפוס",
        "guide_run": "רצים עם {left} ו־{right}, קופצים עם {jump}.",
        "guide_speed": "מהירות מרימה אתכם גבוה יותר, אז רוצו לפני שאתם קופצים.",
        "guide_combo": "נחיתה שתי קומות או יותר למעלה ברצף היא קומבו. קומבו ארוך שווה הרבה יותר.",
        "guide_view": "המסך עולה מהר יותר ויותר. נפילה מתחתיו מסיימת את הטיפוס.",
        "guide_shards": "רסיסי שמיים נותנים אנרגיה. בכל קומה שמינית מחכה קמע.",
        "guide_gate": "כל {floors} קומות שער מוביל לשומר.",
        "the_fights": "הקרבות",
        "guide_move": "זזים לכל כיוון עם ארבעת מקשי התנועה. {jump} קופץ, ואפשר לקפוץ שוב באוויר.",
        "guide_attack": "{attack} או הכפתור השמאלי של העכבר תוקף.",
        "guide_special": "{special} או הכפתור הימני של העכבר מפעיל את המיוחד שלכם.",
        "guide_marks": "זהב מסמן איפה התקפה תנחת. אדום הוא ההתקפה עצמה.",
        "guide_rings": "טבעות נעות לאורך הרצפה: קפצו מעליהן.",
        "guide_slip": "זנקו עם {dash} דרך התקפה ברגע שהיא נוחתת: חמיקה מושלמת.",
        "guide_pulse": (
            "שלוש חמיקות משחררות גל הדף. שומר מתחזק כשהבריאות שלו יורדת "
            "ל־\u206670%\u2069 ול־\u206635%\u2069."
        ),
        # --- Records ---
        "records_line": "השיאים נשמרים במכשיר הזה.",
        "best_score": "הניקוד הטוב ביותר",
        "runs": "טיפוסים",
        "summits": "פסגות",
        "record_trial": "אימון: {time} שניות",
        "defeated": "הובס",
        "not_yet": "עוד לא",
        "new_best": "שיא ניקוד חדש",
        "new_floor": "שיא קומה חדש",
        "new_warden": "שומר {number} נרשם",
        "new_fastest": "ניצחון מהיר חדש",
        # --- Loading ---
        "gate_opens": "השער נפתח",
        "bringing": "בדרך לזירה: {name}",
        # --- The climb ---
        "points": "\u2066+{count}\u2069 נקודות",
        "energy_gain": "\u2066+{count}\u2069 אנרגיה",
        "combo_hint": "קומבו של {count} קומות, \u2066+5\u2069 אנרגיה",
        "combo_tip": "לקומבו, רוצו קודם, ואז קפצו שתי קומות או יותר",
        "run_goal": "יעד הטיפוס: {goal}",
        "relic_found": "נמצא קמע: {name}",
        "goal_reward": "{goal}  \u2066+{reward}\u2069",
        "notice": "{title}: {details}",
        "and": ", ",
        "clean_landing": "נחיתה נקייה",
        "gate": "שער {number}",
        "land_here": "נחתו כאן כדי לפגוש את השומר",
        "best": "שיא {score}",
        "floor": "קומה {number}",
        "overdrive": "הילוך על",
        "combo": "קומבו",
        "best_combo_count": "הקומבו הטוב ביותר: {count}",
        "realm": "ממלכה {number}",
        "climb_tip": "רוצו כדי לצבור מהירות, ואז קפצו. קפיצה בריצה מגיעה גבוה יותר.",
        "shield": "מגן {value}",
        # --- What a pickup or relic changed ---
        "gain": "\u2066+{count}\u2069 {stat}",
        "stat_health": "בריאות",
        "stat_max_health": "בריאות מרבית",
        "stat_energy": "אנרגיה",
        "stat_max_energy": "אנרגיה מרבית",
        "stat_shield": "מגן",
        "damage_change": "נזק מ־\u2066{before}%\u2069 ל־\u2066{after}%\u2069",
        "rate_change": "קצב התקפה מ־\u2066{before}%\u2069 ל־\u2066{after}%\u2069",
        "echo_change": "כוכב הד: נזק מ־{before} ל־{after}",
        "at_limit": "כבר בגבול העליון",
        # --- The fights ---
        "phase": "שלב {phase}: השומר מתחזק",
        "slip": "חמיקה מושלמת",
        "counter": "מכת נגד",
        "counter_ready": "מכת נגד מוכנה  {time} שניות",
        "ward_broken": "החותם נשבר",
        "falls": "ניצחון על {name}",
        "realm_line": "ממלכה {number}  ·  {name}",
        "dash": "זינוק",
        "slips": "חמיקות",
    },
}
