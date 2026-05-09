"""Static perk definitions shared by future perk selection and battle code."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PerkDefinition:
    """Pure perk metadata with keys that match stored game-state values."""

    key: str
    name: str
    description: str


SWIFT_FINGERS = PerkDefinition(
    key="swift_fingers",
    name="SWIFT FINGERS",
    description="Increase the speed bonus threshold by 20%.",
)
IRON_WILL = PerkDefinition(
    key="iron_will",
    name="IRON WILL",
    description="Survive one fatal hit each floor and stay at 1 HP.",
)
VOCABULARY_PLUS = PerkDefinition(
    key="vocabulary_plus",
    name="VOCABULARY+",
    description="Unlock tier-3 words for stronger attacks.",
)
FOCUS = PerkDefinition(
    key="focus",
    name="FOCUS",
    description="Raise the minimum accuracy multiplier to 0.8.",
)
ADRENALINE = PerkDefinition(
    key="adrenaline",
    name="ADRENALINE",
    description="Double the first speed multiplier in each battle.",
)

RIPOSTE = PerkDefinition(
    key="riposte",
    name="RIPOSTE",
    description="SHIELD reflects 50% of blocked damage instead of 25%.",
)
COMBO_BANK = PerkDefinition(
    key="combo_bank",
    name="COMBO BANK",
    description="First combo drop each battle is forgiven.",
)
GLASS_CANNON = PerkDefinition(
    key="glass_cannon",
    name="GLASS CANNON",
    description="+40% damage dealt, but -20% max HP.",
)
BREAKER = PerkDefinition(
    key="breaker",
    name="BREAKER",
    description="Perfect+fast typing adds +1 extra poise damage.",
)
SECOND_WIND = PerkDefinition(
    key="second_wind",
    name="SECOND WIND",
    description="First heal or campfire each floor also removes a curse.",
)
BERSERKER = PerkDefinition(
    key="berserker",
    name="BERSERKER",
    description="Below 30% HP, speed bonus threshold increased.",
)

PERK_POOL: tuple[PerkDefinition, ...] = (
    SWIFT_FINGERS,
    IRON_WILL,
    VOCABULARY_PLUS,
    FOCUS,
    ADRENALINE,
    RIPOSTE,
    COMBO_BANK,
    GLASS_CANNON,
    BREAKER,
    SECOND_WIND,
    BERSERKER,
)
PERKS_BY_KEY: dict[str, PerkDefinition] = {perk.key: perk for perk in PERK_POOL}

# Rare perks — offered only as boss floor rewards
RARE_SWIFT_FINGERS = PerkDefinition(
    key="rare_swift_fingers",
    name="SWIFT FINGERS+",
    description="Increase the speed bonus threshold by 40%.",
)
RARE_IRON_WILL = PerkDefinition(
    key="rare_iron_will",
    name="IRON WILL+",
    description="Survive two fatal hits each floor at 1 HP.",
)
RARE_FOCUS = PerkDefinition(
    key="rare_focus",
    name="FOCUS+",
    description="Minimum accuracy multiplier raised to 0.9.",
)

RARE_PERK_POOL: tuple[PerkDefinition, ...] = (
    RARE_SWIFT_FINGERS,
    RARE_IRON_WILL,
    RARE_FOCUS,
)
RARE_PERKS_BY_KEY: dict[str, PerkDefinition] = {p.key: p for p in RARE_PERK_POOL}


@dataclass(frozen=True, slots=True)
class CurseDefinition:
    """Pure curse metadata with keys that match stored game-state values."""

    key: str
    name: str
    description: str


HARDER_FIRST_WORD = CurseDefinition(
    key="harder_first_word",
    name="HARDER FIRST WORD",
    description="The first word each battle is always tier 3.",
)
WEAKER_HEALS = CurseDefinition(
    key="weaker_heals",
    name="WEAKER HEALS",
    description="Healing effects are halved.",
)
FRAGILE_COMBO = CurseDefinition(
    key="fragile_combo",
    name="FRAGILE COMBO",
    description="Combo resets on anything less than perfect speed.",
)

CURSE_POOL: tuple[CurseDefinition, ...] = (
    HARDER_FIRST_WORD,
    WEAKER_HEALS,
    FRAGILE_COMBO,
)
CURSES_BY_KEY: dict[str, CurseDefinition] = {c.key: c for c in CURSE_POOL}


@dataclass(frozen=True, slots=True)
class MoveUpgrade:
    """Pure move-upgrade metadata with keys that match stored game-state values."""

    key: str
    name: str
    description: str


SLASH_UPGRADE = MoveUpgrade(
    key="slash_upgrade",
    name="SHARP BLADE",
    description="SLASH gains +2 power.",
)
FIREBALL_UPGRADE = MoveUpgrade(
    key="fireball_upgrade",
    name="INFERNO",
    description="FIREBALL gains +10% crit bonus.",
)
SHIELD_UPGRADE = MoveUpgrade(
    key="shield_upgrade",
    name="HOLY WARD",
    description="SHIELD reflects damage back.",
)

MOVE_UPGRADES: tuple[MoveUpgrade, ...] = (
    SLASH_UPGRADE,
    FIREBALL_UPGRADE,
    SHIELD_UPGRADE,
)
UPGRADES_BY_KEY: dict[str, MoveUpgrade] = {u.key: u for u in MOVE_UPGRADES}
