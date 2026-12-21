"""WardSpire: the hero's health, energy and relics for one run.

Every stat has a cap, so a long run can't grow without limit.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .catalog import RELIC_KEYS


@dataclass
class HeroState:
    """Health, energy, shield and the relics found so far."""

    health: float = 100
    max_health: float = 100
    energy: float = 60
    max_energy: float = 100
    shield: float = 0
    power: int = 0
    haste: int = 0
    echo: int = 0
    relics: dict[str, int] = field(default_factory=dict)

    @property
    def damage_multiplier(self) -> float:
        """12% more damage for each Prism edge."""
        return 1 + 0.12 * self.power

    @property
    def cooldown_multiplier(self) -> float:
        """8% shorter attack delay for each Clockwork grip, down to 55%."""
        return max(0.55, 0.92**self.haste)

    def heal(self, amount: float) -> None:
        """Restore health, up to the maximum."""
        self.health = min(self.max_health, self.health + amount)

    def charge(self, amount: float) -> None:
        """Restore energy, up to the maximum."""
        self.energy = min(self.max_energy, self.energy + amount)

    def hurt(self, amount: float) -> None:
        """Take damage, the shield first."""
        absorbed = min(self.shield, amount)
        self.shield -= absorbed
        self.health = max(0.0, self.health - (amount - absorbed))

    def upgrade(self, key: str) -> None:
        """Apply a relic."""
        if key not in RELIC_KEYS:
            raise ValueError(f"There is no relic named {key}.")
        if key == "power":
            self.power = min(10, self.power + 1)
        elif key == "vitality":
            self.max_health = min(250, self.max_health + 15)
            self.heal(25)
        elif key == "haste":
            self.haste = min(8, self.haste + 1)
        elif key == "reservoir":
            self.max_energy = min(200, self.max_energy + 15)
            self.charge(40)
        elif key == "ward":
            self.shield = min(75, self.shield + 25)
            self.heal(15)
        else:
            self.echo = min(3, self.echo + 1)
        self.relics[key] = self.relics.get(key, 0) + 1
