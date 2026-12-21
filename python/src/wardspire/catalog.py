"""WardSpire: who is in the game. Heroes, realms with their wardens, helpers and relics.

This module is only data, frozen so nothing can change it during a run. The simulation reads
the numbers (damage, cooldowns, attack patterns) and the screens read the names and colors.
The order of each tuple is also the order of the art: hero 0 is the first hero sheet.
"""

from __future__ import annotations

from dataclasses import dataclass

Color = tuple[int, int, int]


@dataclass(frozen=True)
class Hero:
    """A playable hero: who they are, and how they fight."""

    name: str
    title: str
    color: Color
    weapon: str
    special: str
    summary: str
    damage: float
    cooldown: float
    cost: float
    style: str


HEROES: tuple[Hero, ...] = (
    Hero(
        "Pip",
        "Axolotl engineer",
        (91, 229, 225),
        "Pulse gauntlet",
        "Overclock",
        "Rapid pulses. Overclock doubles the fire rate for four seconds.",
        12,
        0.30,
        30,
        "pulse",
    ),
    Hero(
        "Cinder",
        "Ember dragon",
        (255, 159, 96),
        "Ember breath",
        "Phoenix burst",
        "Three fire sparks a breath. Phoenix burst fans nine flames that burn.",
        5,
        0.38,
        35,
        "fire",
    ),
    Hero(
        "Rook",
        "Fennec sky pirate",
        (255, 177, 105),
        "Sky daggers",
        "Razor recall",
        "Fast blades that pierce. Razor recall throws three that come back.",
        14,
        0.34,
        30,
        "blade",
    ),
    Hero(
        "Orlo",
        "Clockwork astronomer",
        (246, 216, 130),
        "Star scepter",
        "Time veil",
        "Stars that seek their target. Time veil slows every foe for four seconds.",
        17,
        0.46,
        35,
        "star",
    ),
    Hero(
        "Moss",
        "Mushroom knight",
        (172, 237, 121),
        "Spore seeds",
        "Bloom sanctuary",
        "Seeds that poison. Bloom sanctuary heals and scatters spores.",
        11,
        0.40,
        35,
        "spore",
    ),
    Hero(
        "Zephyr",
        "Storm knight",
        (143, 207, 255),
        "Storm lance",
        "Thunderclap",
        "A lance of lightning that pierces. Thunderclap strikes every foe nearby.",
        16,
        0.40,
        40,
        "bolt",
    ),
)


@dataclass(frozen=True)
class Warden:
    """A warden: the boss at the top of a realm, with its attack pattern and its warning."""

    name: str
    epithet: str
    pattern: str
    tell: str
    style: str


@dataclass(frozen=True)
class Realm:
    """A realm of 25 floors: its name, color, line and the warden at its gate."""

    name: str
    color: Color
    line: str
    warden: Warden


REALMS: tuple[Realm, ...] = (
    Realm(
        "Frostworks",
        (95, 225, 244),
        "Awaken the frozen engines",
        Warden(
            "Rimeforge Titan",
            "Heart of the frozen engine",
            "stomp",
            "Frost pulse: jump over the ring",
            "frost",
        ),
    ),
    Realm(
        "Brass Engine",
        (230, 187, 96),
        "Where the tower finds its heartbeat",
        Warden("Brassjaw Colossus", "The engine never sleeps", "volley", "Gear salvo", "gear"),
    ),
    Realm(
        "Amethyst Vault",
        (192, 133, 255),
        "A thousand crystals catch your light",
        Warden(
            "Prism Warden",
            "Keeper of the fractured light",
            "lattice",
            "Prism cross: leave the marks",
            "prism",
        ),
    ),
    Realm(
        "Ember Foundry",
        (255, 139, 85),
        "Rise above the sleeping fire",
        Warden(
            "Cindermaw",
            "The mountain has a heartbeat",
            "sweep",
            "Ember sweep: leave the line",
            "ember",
        ),
    ),
    Realm(
        "Jade Sanctuary",
        (108, 233, 170),
        "Ancient roots, new heights",
        Warden(
            "Rootbound Sovereign",
            "An oath older than the tower",
            "roots",
            "Root snare: move, then jump",
            "thorn",
        ),
    ),
    Realm(
        "Astral Crown",
        (157, 172, 255),
        "The sky is only the beginning",
        Warden(
            "Astral Seraph",
            "The orbit of a fallen star",
            "orbit",
            "Star ring: find the gap",
            "star",
        ),
    ),
    Realm(
        "Abyssal Archive",
        (92, 222, 255),
        "Secrets beneath a sea of stars",
        Warden(
            "Abyssal Archivist",
            "A memory beneath the tide",
            "tide",
            "Rising tide: jump over the wave",
            "tide",
        ),
    ),
    Realm(
        "Sporelight Grove",
        (197, 239, 124),
        "Follow the fireflies home",
        Warden(
            "Mycelial Oracle",
            "The forest dreams in spores",
            "spores",
            "Spore rain: leave the marks",
            "spore",
        ),
    ),
    Realm(
        "Sunspire Ruins",
        (255, 198, 116),
        "Chase the last light of an empire",
        Warden(
            "Sunscar Regent",
            "The last light of an empire",
            "lances",
            "Sun lance: leave the line",
            "solar",
        ),
    ),
    Realm(
        "Neon Tempest",
        (251, 116, 221),
        "Become the spark in the machine",
        Warden(
            "Volt Hydra",
            "Three voices in the storm",
            "storm",
            "Thunder marks: move between them",
            "spark",
        ),
    ),
    Realm(
        "Chrono Observatory",
        (242, 204, 127),
        "One leap ahead of time",
        Warden(
            "Hourglass Keeper",
            "One second before eternity",
            "clock",
            "Clockwork ring: watch the spokes",
            "clock",
        ),
    ),
    Realm(
        "Aurora Summit",
        (152, 249, 221),
        "Meet the dawn above the clouds",
        Warden(
            "Aurora Leviathan",
            "The dawn beyond the final seal",
            "aurora",
            "Aurora cross: jump and move",
            "aurora",
        ),
    ),
)


@dataclass(frozen=True)
class Signature:
    """A warden's own move from its second phase on, and the warning shown before it."""

    kind: str
    name: str
    tell: str


# One signature move per warden, in realm order. Leaps and charges move the warden itself.
SIGNATURES: tuple[Signature, ...] = (
    Signature("leap", "Glacier drop", "Glacier drop: it leaps at your mark"),
    Signature("charge", "Engine rush", "Engine rush: get off its lane"),
    Signature("cross", "Prism cross", "Prism cross: leave the crossing"),
    Signature("charge", "Magma charge", "Magma charge: get off its lane"),
    Signature("field", "Root field", "Root field: jump the roots or find clear ground"),
    Signature("leap", "Falling star", "Falling star: it dives at your mark"),
    Signature("double", "Twin tide", "Twin tide: two rings, jump twice"),
    Signature("field", "Spore bloom", "Spore bloom: find clear ground"),
    Signature("cross", "Solar cross", "Solar cross: leave the crossing"),
    Signature("charge", "Thunder rush", "Thunder rush: get off its lane"),
    Signature("double", "Rewind", "Rewind: the same attack strikes twice"),
    Signature("leap", "Polar dive", "Polar dive: it dives at your mark"),
)


@dataclass(frozen=True)
class Helper:
    """A warden's helper: its attacks, and how it moves around the arena."""

    name: str
    weapon: str
    special: str
    role: str
    style: str
    # Shots per attack, shots per special (every third attack), and shot speed
    shots: int
    burst: int
    speed: float


HELPERS: tuple[Helper, ...] = (
    Helper("Spark Skipper", "Antenna bolt", "Twin spark burst", "flanker", "spark", 1, 2, 330),
    Helper("Gear Gnawer", "Cog shot", "Three-cog salvo", "hunter", "gear", 1, 3, 290),
    Helper("Prism Wisp", "Needle fan", "Five-shard fan", "ranger", "prism", 3, 5, 310),
    Helper("Ember Imp", "Ember spit", "Five-ember flare", "flanker", "ember", 1, 5, 260),
    Helper("Thorn Sprig", "Three-thorn fan", "Seven-seed bloom", "ranger", "thorn", 3, 7, 230),
    Helper("Tide Ray", "Twin water pearls", "Four-wave crest", "hunter", "tide", 2, 4, 285),
)

# Which two helper species each warden calls, by warden
SUMMONS: tuple[tuple[int, int], ...] = (
    (0, 2),
    (1, 0),
    (2, 5),
    (3, 1),
    (4, 0),
    (5, 2),
    (5, 2),
    (4, 3),
    (1, 3),
    (0, 2),
    (1, 2),
    (5, 0),
)
# The helpers that charge at the player with their special
CHARGERS = frozenset({0, 1, 5})


@dataclass(frozen=True)
class Relic:
    """A relic: a lasting upgrade for the rest of the run."""

    key: str
    name: str
    effect: str


RELICS: tuple[Relic, ...] = (
    Relic("power", "Prism edge", "All attacks deal 12% more damage."),
    Relic("vitality", "Living heart", "15 more maximum health, and 25 health back."),
    Relic("haste", "Clockwork grip", "Attacks come 8% faster, up to a limit."),
    Relic("reservoir", "Star reservoir", "15 more maximum energy, and 40 energy back."),
    Relic("ward", "Aurora aegis", "A 25-point shield, and 15 health back."),
    Relic("echo", "Echo prism", "Every fifth attack fires an extra star."),
)
RELIC_KEYS = frozenset(relic.key for relic in RELICS)


def relic(key: str) -> Relic:
    """The relic with this key."""
    return next(item for item in RELICS if item.key == key)
