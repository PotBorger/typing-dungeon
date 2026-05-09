"""Relic definitions — passive auto-trigger items bought at shops."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RelicDefinition:
    """Pure relic metadata with keys that match stored game-state values."""

    key: str
    name: str
    description: str
    price: int


EMBER_ORB = RelicDefinition(
    key="ember_orb",
    name="EMBER ORB",
    description="Every 5 correct letters deals 3 fire damage.",
    price=80,
)
BONE_TURRET = RelicDefinition(
    key="bone_turret",
    name="BONE TURRET",
    description="On combo 3+, auto-hit enemy for 5 each turn.",
    price=100,
)
HOLY_LANTERN = RelicDefinition(
    key="holy_lantern",
    name="HOLY LANTERN",
    description="First mistake each battle doesn't break combo.",
    price=70,
)
CLOCKWORK_DAGGER = RelicDefinition(
    key="clockwork_dagger",
    name="CLOCKWORK DAGGER",
    description="Every perfect word fires a bonus 4 hit.",
    price=90,
)

RELIC_POOL: tuple[RelicDefinition, ...] = (
    EMBER_ORB,
    BONE_TURRET,
    HOLY_LANTERN,
    CLOCKWORK_DAGGER,
)
RELICS_BY_KEY: dict[str, RelicDefinition] = {r.key: r for r in RELIC_POOL}
