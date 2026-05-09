"""Central dataclasses shared across game systems."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from game.battle import BattleState
    from game.dungeon import DungeonFloor

IRON_WILL_PERK = "iron_will"
LEVEL_HP_BONUS = 5
LEVEL_ATK_BONUS = 1
LEVEL_DEF_BONUS = 1
XP_PER_LEVEL = 100


@dataclass(slots=True)
class TimelineEvent:
    """A single event recorded during a run for the summary screen."""

    floor: int
    text: str


@dataclass(slots=True)
class RunHistory:
    """Ordered history of build choices for the run recap screen."""

    perks_collected: list[str] = field(default_factory=list)
    move_upgrades_taken: list[str] = field(default_factory=list)
    curses_taken: list[str] = field(default_factory=list)
    enemies_defeated_by_key: dict[str, int] = field(default_factory=dict)
    timeline: list[TimelineEvent] = field(default_factory=list)


@dataclass(slots=True)
class PlayerState:
    """Mutable player stats shared by battle, dungeon, and score systems."""

    name: str = "HERO"
    max_hp: int = 100
    hp: int = 100
    attack: int = 10
    defense: int = 5
    level: int = 1

    @staticmethod
    def stats_for_level(level: int) -> tuple[int, int, int]:
        """Return (max_hp, attack, defense) for a given level."""
        return (
            100 + (level - 1) * LEVEL_HP_BONUS,
            10 + (level - 1) * LEVEL_ATK_BONUS,
            5 + (level - 1) * LEVEL_DEF_BONUS,
        )

    def apply_level(self) -> None:
        """Recompute stats from current level."""
        self.max_hp, self.attack, self.defense = self.stats_for_level(self.level)
        self.hp = self.max_hp

    def restore_full_health(self) -> None:
        self.hp = self.max_hp


@dataclass(slots=True)
class RunStats:
    """Aggregate run metrics used by score and summary screens."""

    floors_cleared: int = 0
    enemies_defeated: int = 0
    total_damage_dealt: int = 0
    words_typed: int = 0
    total_characters_typed: int = 0
    total_typing_time: float = 0.0
    highest_combo: int = 0
    crit_count: int = 0
    cause_of_death: str = "quit"
    bonus_score: int = 0


@dataclass(slots=True)
class GameState:
    """Source of truth for the player's run.

    The state stays free of curses and I/O concerns so later systems can reuse it
    directly in tests.
    """

    floor: int = 1
    phase: str = "dungeon"
    player: PlayerState = field(default_factory=PlayerState)
    perks: dict[str, bool | int | float] = field(default_factory=dict)
    curses_active: dict[str, bool | int | float] = field(default_factory=dict)
    move_upgrades: dict[str, bool] = field(default_factory=dict)
    stats: RunStats = field(default_factory=RunStats)
    run_history: RunHistory = field(default_factory=RunHistory)
    iron_will_used: bool = False
    second_wind_used: bool = False
    next_battle_empowered: bool = False
    battle: BattleState | None = None
    dungeon: DungeonFloor | None = None
    dungeon_selection: int = 0
    cursor_room_id: int | None = None
    xp: int = 0
    gold: int = 0
    total_xp: int = 0
    total_gold_earned: int = 0
    worlds_unlocked: int = 1
    current_world: int = 1
    skills: dict[str, bool] = field(default_factory=dict)
    relics: dict[str, bool] = field(default_factory=dict)
    shop_upgrades: dict[str, bool | int | float] = field(default_factory=dict)
    reward_reroll_available: bool = False
    relic_correct_letters: int = 0
    holy_lantern_used: bool = False

    def has_perk(self, perk_name: str) -> bool:
        value = self.perks.get(perk_name, False)
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return value > 0
        return bool(value)

    def perk_value(self, perk_name: str, default: bool | int | float = 0) -> bool | int | float:
        return self.perks.get(perk_name, default)

    def grant_perk(self, perk_name: str, value: bool | int | float = True) -> None:
        self.perks[perk_name] = value
        self.run_history.perks_collected.append(perk_name)
        self.run_history.timeline.append(TimelineEvent(self.floor, f"Gained perk: {perk_name}"))
        if perk_name == "glass_cannon":
            self.recalculate_player_stats()

    def apply_player_damage(self, amount: int) -> int:
        """Apply incoming damage and honor once-per-floor survival perks."""

        if amount <= 0 or self.player.hp <= 0:
            return 0

        if amount >= self.player.hp and self.has_perk(IRON_WILL_PERK) and not self.iron_will_used:
            prevented = max(0, self.player.hp - 1)
            self.player.hp = 1
            self.iron_will_used = True
            return prevented

        applied = min(self.player.hp, amount)
        self.player.hp -= applied
        return applied

    def advance_floor(self) -> None:
        self.floor += 1
        self.stats.floors_cleared += 1
        self.iron_will_used = False
        self.second_wind_used = False
        self.curses_active.clear()

    def record_enemy_defeat(self, enemy_key: str = "") -> None:
        self.stats.enemies_defeated += 1
        if enemy_key:
            self.run_history.enemies_defeated_by_key[enemy_key] = (
                self.run_history.enemies_defeated_by_key.get(enemy_key, 0) + 1
            )

    def record_damage_dealt(self, amount: int) -> None:
        if amount > 0:
            self.stats.total_damage_dealt += amount

    def has_curse(self, curse_key: str) -> bool:
        return bool(self.curses_active.get(curse_key, False))

    def grant_curse(self, curse_key: str) -> None:
        self.curses_active[curse_key] = True
        self.run_history.curses_taken.append(curse_key)
        self.run_history.timeline.append(TimelineEvent(self.floor, f"Cursed: {curse_key}"))

    def has_move_upgrade(self, upgrade_key: str) -> bool:
        return bool(self.move_upgrades.get(upgrade_key, False))

    def grant_move_upgrade(self, upgrade_key: str) -> None:
        self.move_upgrades[upgrade_key] = True
        self.run_history.move_upgrades_taken.append(upgrade_key)
        self.run_history.timeline.append(TimelineEvent(self.floor, f"Upgrade: {upgrade_key}"))

    def record_typed_word(self, characters: int, time_taken: float) -> None:
        if characters <= 0 or time_taken <= 0:
            return

        self.stats.words_typed += 1
        self.stats.total_characters_typed += characters
        self.stats.total_typing_time += time_taken

    def recalculate_player_stats(self, *, preserve_hp_ratio: bool = True) -> None:
        """Derive max_hp/attack/defense from level + perks."""
        old_hp = self.player.hp
        old_max_hp = max(1, self.player.max_hp)
        hp_ratio = old_hp / old_max_hp

        max_hp, attack, defense = PlayerState.stats_for_level(self.player.level)
        if self.has_perk("glass_cannon"):
            max_hp = max(1, int(max_hp * 0.8))

        self.player.max_hp = max_hp
        self.player.attack = attack
        self.player.defense = defense

        if preserve_hp_ratio:
            if old_hp <= 0:
                self.player.hp = 0
            else:
                self.player.hp = max(1, min(max_hp, int(max_hp * hp_ratio)))
        else:
            self.player.hp = min(self.player.hp, self.player.max_hp)

    def remove_one_curse(self) -> str | None:
        """Remove and return one active curse, or None if no curses."""
        if not self.curses_active:
            return None
        key = next(iter(self.curses_active))
        del self.curses_active[key]
        return key

    def grant_xp(self, amount: int) -> int:
        """Add XP and return number of level-ups that occurred."""
        if amount <= 0:
            return 0
        self.xp += amount
        self.total_xp += amount
        levels_gained = 0
        while self.xp >= XP_PER_LEVEL:
            self.xp -= XP_PER_LEVEL
            self.player.level += 1
            levels_gained += 1
        if levels_gained > 0:
            self.recalculate_player_stats()
        return levels_gained

    def grant_gold(self, amount: int) -> None:
        if amount > 0:
            self.gold += amount
            self.total_gold_earned += amount

    def lose_gold_percentage(self, pct: float) -> int:
        """Remove a percentage of gold. Returns amount lost."""
        lost = int(self.gold * pct)
        self.gold = max(0, self.gold - lost)
        return lost

    def has_skill(self, skill_key: str) -> bool:
        return bool(self.skills.get(skill_key, False))

    def grant_skill(self, skill_key: str) -> None:
        self.skills[skill_key] = True

    def has_relic(self, relic_key: str) -> bool:
        return bool(self.relics.get(relic_key, False))

    def grant_relic(self, relic_key: str) -> None:
        self.relics[relic_key] = True
        self.run_history.timeline.append(TimelineEvent(self.floor, f"Bought relic: {relic_key}"))

    def has_shop_upgrade(self, key: str) -> bool:
        return bool(self.shop_upgrades.get(key, False))

    def grant_shop_upgrade(self, key: str, value: bool | int | float = True) -> None:
        self.shop_upgrades[key] = value
        self.run_history.timeline.append(TimelineEvent(self.floor, f"Bought upgrade: {key}"))

    def record_timeline(self, text: str) -> None:
        self.run_history.timeline.append(TimelineEvent(self.floor, text))
