"""Static game data definitions package."""

from entities.enemies import BOSSES, ENEMIES_BY_KEY, STANDARD_ENEMIES, EnemyDefinition, choose_enemy_move
from entities.moves import MOVE_CATALOG, PLAYER_MOVES, Move
from entities.perks import PERK_POOL, PERKS_BY_KEY, PerkDefinition

__all__ = [
    "BOSSES",
    "ENEMIES_BY_KEY",
    "MOVE_CATALOG",
    "PERK_POOL",
    "PERKS_BY_KEY",
    "PLAYER_MOVES",
    "STANDARD_ENEMIES",
    "EnemyDefinition",
    "Move",
    "PerkDefinition",
    "choose_enemy_move",
]
