"""WardSpire: the catalog's names and lines in Hebrew.

Keyed by the English text in catalog.py, items.py and climb.py, so the catalog keeps one list
of heroes, realms, wardens and relics with their numbers. A test checks that every name and line
the screens show has its Hebrew here, and that nothing here is left over.

The heroes' names are written out in Hebrew letters. The wardens, realms and relics are
translated, so a Hebrew player reads what they are.
"""

from __future__ import annotations

NAMES: dict[str, str] = {
    # --- Heroes: name, title, weapon, special, summary ---
    "Pip": "פיפ",
    "Axolotl engineer": "מהנדסת אקסולוטל",
    "Pulse gauntlet": "כפפת פעימות",
    "Overclock": "האצת יתר",
    "Rapid pulses. Overclock doubles the fire rate for four seconds.": (
        "פעימות מהירות. האצת יתר מכפילה את קצב הירי לארבע שניות."
    ),
    "Cinder": "סינדר",
    "Ember dragon": "דרקון גחלים",
    "Ember breath": "נשימת גחלים",
    "Phoenix burst": "פרץ עוף החול",
    "Three fire sparks a breath. Phoenix burst fans nine flames that burn.": (
        "שלושה ניצוצות אש בכל נשימה. פרץ עוף החול פורש תשע להבות שורפות."
    ),
    "Rook": "רוק",
    "Fennec sky pirate": "שועל פנק, פיראט שמיים",
    "Sky daggers": "פגיונות שמיים",
    "Razor recall": "חזרת התער",
    "Fast blades that pierce. Razor recall throws three that come back.": (
        "להבים מהירים שחודרים. חזרת התער זורקת שלושה שחוזרים."
    ),
    "Orlo": "אורלו",
    "Clockwork astronomer": "אסטרונום מכני",
    "Star scepter": "שרביט כוכבים",
    "Time veil": "צעיף הזמן",
    "Stars that seek their target. Time veil slows every foe for four seconds.": (
        "כוכבים שמחפשים את המטרה. צעיף הזמן מאט כל אויב לארבע שניות."
    ),
    "Moss": "מוס",
    "Mushroom knight": "אביר פטריות",
    "Spore seeds": "זרעי נבגים",
    "Bloom sanctuary": "מקדש הפריחה",
    "Seeds that poison. Bloom sanctuary heals and scatters spores.": (
        "זרעים מרעילים. מקדש הפריחה מרפא ומפזר נבגים."
    ),
    "Zephyr": "זפיר",
    "Storm knight": "אביר הסערה",
    "Storm lance": "רומח סערה",
    "Thunderclap": "מכת רעם",
    "A lance of lightning that pierces. Thunderclap strikes every foe nearby.": (
        "רומח ברק שחודר. מכת רעם פוגעת בכל אויב קרוב."
    ),
    # --- Realms: name and line ---
    "Frostworks": "מפעלי הכפור",
    "Awaken the frozen engines": "העירו את המנועים הקפואים",
    "Brass Engine": "מנוע הפליז",
    "Where the tower finds its heartbeat": "כאן המגדל מוצא את הדופק שלו",
    "Amethyst Vault": "כספת האמטיסט",
    "A thousand crystals catch your light": "אלף גבישים לוכדים את האור שלכם",
    "Ember Foundry": "בית יציקת הגחלים",
    "Rise above the sleeping fire": "התרוממו מעל האש הישנה",
    "Jade Sanctuary": "מקדש הירקן",
    "Ancient roots, new heights": "שורשים עתיקים, גבהים חדשים",
    "Astral Crown": "כתר הכוכבים",
    "The sky is only the beginning": "השמיים הם רק ההתחלה",
    "Abyssal Archive": "ארכיון התהום",
    "Secrets beneath a sea of stars": "סודות מתחת לים של כוכבים",
    "Sporelight Grove": "חורשת אור הנבגים",
    "Follow the fireflies home": "לכו אחרי הגחליליות הביתה",
    "Sunspire Ruins": "חורבות צריח השמש",
    "Chase the last light of an empire": "רדפו אחרי האור האחרון של אימפריה",
    "Neon Tempest": "סערת הניאון",
    "Become the spark in the machine": "היו הניצוץ שבמכונה",
    "Chrono Observatory": "מצפה הזמן",
    "One leap ahead of time": "קפיצה אחת לפני הזמן",
    "Aurora Summit": "פסגת הזוהר",
    "Meet the dawn above the clouds": "פגשו את השחר מעל העננים",
    # --- Wardens: name, epithet and the warning before their attack ---
    "Rimeforge Titan": "טיטאן כור הכפור",
    "Heart of the frozen engine": "לבו של המנוע הקפוא",
    "Frost pulse: jump over the ring": "פעימת כפור: קפצו מעל הטבעת",
    "Brassjaw Colossus": "ענק לסת הפליז",
    "The engine never sleeps": "המנוע לעולם לא ישן",
    "Gear salvo": "מטח גלגלי שיניים",
    "Prism Warden": "שומר המנסרה",
    "Keeper of the fractured light": "שומר האור השבור",
    "Prism cross: leave the marks": "צלב מנסרה: צאו מהסימונים",
    "Cindermaw": "לוע הגחלים",
    "The mountain has a heartbeat": "להר יש דופק",
    "Ember sweep: leave the line": "סחף גחלים: צאו מהקו",
    "Rootbound Sovereign": "שליט השורשים",
    "An oath older than the tower": "שבועה עתיקה יותר מהמגדל",
    "Root snare: move, then jump": "מלכודת שורשים: זוזו, ואז קפצו",
    "Astral Seraph": "שרף הכוכבים",
    "The orbit of a fallen star": "מסלולו של כוכב שנפל",
    "Star ring: find the gap": "טבעת כוכבים: מצאו את הפרצה",
    "Abyssal Archivist": "ארכיונאי התהום",
    "A memory beneath the tide": "זיכרון מתחת לגאות",
    "Rising tide: jump over the wave": "גאות עולה: קפצו מעל הגל",
    "Mycelial Oracle": "אורקל התפטיר",
    "The forest dreams in spores": "היער חולם בנבגים",
    "Spore rain: leave the marks": "גשם נבגים: צאו מהסימונים",
    "Sunscar Regent": "עוצר צלקת השמש",
    "The last light of an empire": "האור האחרון של אימפריה",
    "Sun lance: leave the line": "רומח שמש: צאו מהקו",
    "Volt Hydra": "הידרת החשמל",
    "Three voices in the storm": "שלושה קולות בסערה",
    "Thunder marks: move between them": "סימני רעם: זוזו ביניהם",
    "Hourglass Keeper": "שומר שעון החול",
    "One second before eternity": "שנייה אחת לפני הנצח",
    "Clockwork ring: watch the spokes": "טבעת השעון: שימו לב לחישורים",
    "Aurora Leviathan": "לוויתן הזוהר",
    "The dawn beyond the final seal": "השחר שמעבר לחותם האחרון",
    "Aurora cross: jump and move": "צלב זוהר: קפצו וזוזו",
    # --- The wardens' own moves, from their second phase on: the warning ---
    "Glacier drop: it leaps at your mark": "נפילת קרחון: הוא מזנק אל הסימון שלכם",
    "Engine rush: get off its lane": "דהרת מנוע: צאו מהמסלול שלו",
    "Prism cross: leave the crossing": "צלב מנסרה: צאו מההצטלבות",
    "Magma charge: get off its lane": "הסתערות מאגמה: צאו מהמסלול שלו",
    "Root field: jump the roots or find clear ground": (
        "שדה שורשים: קפצו מעל השורשים או מצאו קרקע פנויה"
    ),
    "Falling star: it dives at your mark": "כוכב נופל: הוא צולל אל הסימון שלכם",
    "Twin tide: two rings, jump twice": "גאות כפולה: שתי טבעות, קפצו פעמיים",
    "Spore bloom: find clear ground": "פריחת נבגים: מצאו קרקע פנויה",
    "Solar cross: leave the crossing": "צלב שמש: צאו מההצטלבות",
    "Thunder rush: get off its lane": "דהרת רעם: צאו מהמסלול שלו",
    "Rewind: the same attack strikes twice": "הרצה לאחור: אותה התקפה מכה פעמיים",
    "Polar dive: it dives at your mark": "צלילה קוטבית: הוא צולל אל הסימון שלכם",
    # --- Relics: name and effect ---
    "Prism edge": "להב המנסרה",
    "All attacks deal 12% more damage.": "כל ההתקפות גורמות \u206612%\u2069 יותר נזק.",
    "Living heart": "לב חי",
    "15 more maximum health, and 25 health back.": "הבריאות המרבית עולה ב־15, והבריאות ב־25.",
    "Clockwork grip": "אחיזה מכנית",
    "Attacks come 8% faster, up to a limit.": (
        "ההתקפות מהירות יותר ב־\u20668%\u2069, עד גבול מסוים."
    ),
    "Star reservoir": "מאגר כוכבים",
    "15 more maximum energy, and 40 energy back.": "האנרגיה המרבית עולה ב־15, והאנרגיה ב־40.",
    "Aurora aegis": "מגן הזוהר",
    "A 25-point shield, and 15 health back.": "מגן של 25 נקודות, והבריאות עולה ב־15.",
    "Echo prism": "מנסרת ההד",
    "Every fifth attack fires an extra star.": "כל התקפה חמישית יורה כוכב נוסף.",
    # --- Pickups: the name a notice starts with ---
    "Skyshard": "רסיס שמיים",
    "Lifebloom": "פריחת חיים",
    "Star mote": "גרגר כוכב",
    # --- The run's goals ---
    "First gate": "השער הראשון",
    "Ten-floor combo": "קומבו של עשר קומות",
    "Eight skyshards": "שמונה רסיסי שמיים",
}
