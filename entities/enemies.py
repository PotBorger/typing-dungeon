"""Enemy definitions and move-selection helpers."""

from __future__ import annotations

import curses
from dataclasses import dataclass
from random import Random

from entities.art import ENEMY_SPRITES
from entities.moves import (
    AXE_CLEAVE,
    BONE_CLUB,
    CRUSH,
    DIRT_TOSS,
    GRAVE_CHILL,
    HEX,
    METEOR,
    Move,
    RATTLE,
    SCAMPER,
    SHADOW_BOLT,
    STAB,
    WAR_CRY,
)


@dataclass(frozen=True, slots=True)
class EnemyDefinition:
    """Pure enemy data with no dependency on battle state."""

    key: str
    name: str
    max_hp: int
    attack: int
    defense: int
    moves: tuple[Move, ...]
    sprite: str
    color: int
    theme_words: tuple[str, ...] = ()
    is_boss: bool = False
    max_poise: int = 0

    def choose_move(self, *, rng: Random | None = None) -> Move:
        return choose_enemy_move(self, rng=rng)


def choose_enemy_move(enemy: EnemyDefinition, *, rng: Random | None = None) -> Move:
    """Pick one of an enemy's moves, weighting stronger moves more heavily."""

    if not enemy.moves:
        raise ValueError(f"Enemy {enemy.name} has no moves")

    roller = rng or Random()
    weights = [max(1, move.power) for move in enemy.moves]
    return roller.choices(enemy.moves, weights=weights, k=1)[0]


GOBLIN = EnemyDefinition(
    key="goblin",
    name="GOBLIN",
    max_hp=48,
    attack=7,
    defense=3,
    moves=(STAB, DIRT_TOSS, SCAMPER),
    sprite=ENEMY_SPRITES["goblin"],
    color=curses.COLOR_GREEN,
    theme_words=("dagger", "ambush", "goblin", "sneak", "thief", "greed", "swamp", "lurk"),
    max_poise=6,
)

SKELETON = EnemyDefinition(
    key="skeleton",
    name="SKELETON",
    max_hp=72,
    attack=10,
    defense=6,
    moves=(BONE_CLUB, GRAVE_CHILL, RATTLE),
    sprite=ENEMY_SPRITES["skeleton"],
    color=curses.COLOR_WHITE,
    theme_words=("ribcage", "tombstone", "crypt", "skull", "bones", "grave", "undead", "rattle"),
    max_poise=10,
)

ORC = EnemyDefinition(
    key="orc",
    name="EVIL ROBOT",
    max_hp=96,
    attack=14,
    defense=9,
    moves=(CRUSH, AXE_CLEAVE, WAR_CRY),
    sprite=ENEMY_SPRITES["orc"],
    color=curses.COLOR_RED,
    theme_words=("warhammer", "rampage", "siege", "brute", "fortress", "crush", "armor", "horde"),
    max_poise=8,
)

DARK_WIZARD = EnemyDefinition(
    key="dark_wizard",
    name="DARK_WIZARD",
    max_hp=140,
    attack=18,
    defense=8,
    moves=(HEX, SHADOW_BOLT, METEOR),
    sprite=ENEMY_SPRITES["dark_wizard"],
    color=curses.COLOR_MAGENTA,
    theme_words=("sorcery", "darkness", "arcane", "ritual", "shadow", "curse", "alchemy", "grimoire"),
    is_boss=True,
    max_poise=12,
)

STANDARD_ENEMIES: tuple[EnemyDefinition, ...] = (GOBLIN, SKELETON, ORC)
BOSSES: tuple[EnemyDefinition, ...] = (DARK_WIZARD,)
ENEMIES_BY_KEY: dict[str, EnemyDefinition] = {
    enemy.key: enemy for enemy in (*STANDARD_ENEMIES, *BOSSES)
}
