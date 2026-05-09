"""Reward drafting and application for boss floors and post-battle micro-rewards."""

from __future__ import annotations

from dataclasses import dataclass
from random import Random
from typing import Literal

from entities.perks import RARE_PERK_POOL, PerkDefinition
from game.state import GameState

RewardKind = Literal["rare_perk", "full_heal", "heal_10", "empower", "score_bonus"]


@dataclass(frozen=True, slots=True)
class RewardOption:
    """A single reward the player can pick."""

    key: str
    title: str
    description: str
    kind: RewardKind
    perk: PerkDefinition | None = None


# --- Boss rewards ---


def draft_boss_reward(state: GameState, rng: Random) -> tuple[RewardOption, RewardOption]:
    """Return (rare_perk_option, full_heal_option) for a boss floor reward."""

    available = [p for p in RARE_PERK_POOL if p.key not in state.perks]
    if available:
        perk = rng.choice(available)
        perk_option = RewardOption(
            key=perk.key,
            title=perk.name,
            description=perk.description,
            kind="rare_perk",
            perk=perk,
        )
    else:
        perk_option = RewardOption(
            key="score_bonus_500",
            title="SCORE BONUS",
            description="+500 bonus score (no rare perks left).",
            kind="score_bonus",
        )

    heal_option = RewardOption(
        key="full_heal",
        title="FULL HEAL",
        description="Restore HP to maximum.",
        kind="full_heal",
    )
    return perk_option, heal_option


def apply_boss_reward(state: GameState, option: RewardOption) -> None:
    """Apply the chosen boss reward to the game state."""

    if option.kind == "rare_perk" and option.perk is not None:
        state.grant_perk(option.perk.key)
    elif option.kind == "full_heal":
        state.player.restore_full_health()
    elif option.kind == "score_bonus":
        state.stats.bonus_score += 500


# --- Micro-rewards ---

_MICRO_OPTIONS = [
    RewardOption(
        key="heal_10",
        title="QUICK HEAL",
        description="Restore 10% of max HP.",
        kind="heal_10",
    ),
    RewardOption(
        key="empower",
        title="EMPOWER",
        description="Next battle's first move gets a 1.5x speed bonus.",
        kind="empower",
    ),
    RewardOption(
        key="score_bonus_200",
        title="SCORE BONUS",
        description="+200 bonus score.",
        kind="score_bonus",
    ),
]


def should_offer_micro_reward(rng: Random) -> bool:
    """35% chance to offer a micro-reward after a regular victory."""
    return rng.random() < 0.35


def draft_micro_rewards(rng: Random) -> tuple[RewardOption, RewardOption]:
    """Pick 2 of 3 micro-reward options."""
    pool = list(_MICRO_OPTIONS)
    rng.shuffle(pool)
    return pool[0], pool[1]


def apply_micro_reward(state: GameState, option: RewardOption) -> None:
    """Apply the chosen micro-reward to the game state."""

    if option.kind == "heal_10":
        heal = int(state.player.max_hp * 0.10)
        if state.has_curse("weaker_heals"):
            heal //= 2
        state.player.hp = min(state.player.max_hp, state.player.hp + heal)
    elif option.kind == "empower":
        state.next_battle_empowered = True
    elif option.kind == "score_bonus":
        state.stats.bonus_score += 200
