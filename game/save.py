"""Save and load persistent player progression to JSON."""

from __future__ import annotations

import json
from pathlib import Path

from game.state import GameState, PlayerState, RunHistory, RunStats, TimelineEvent

SAVE_DIR = Path(__file__).resolve().parent.parent
SAVE_FILE = SAVE_DIR / "save.json"  # legacy default
NUM_SLOTS = 3


def _slot_path(slot: int) -> Path:
    """Return the save file path for a given slot (1-based)."""
    return SAVE_DIR / f"save_slot{slot}.json"


def save_game(state: GameState, path: Path | None = None, *, slot: int = 0) -> None:
    """Write persistent progression fields to a JSON file."""

    if slot > 0:
        target = _slot_path(slot)
    else:
        target = path or SAVE_FILE
    data = {
        "version": 1,
        "player": {
            "name": state.player.name,
            "level": state.player.level,
        },
        "xp": state.xp,
        "gold": state.gold,
        "total_xp": state.total_xp,
        "total_gold_earned": state.total_gold_earned,
        "floor": state.floor,
        "current_world": state.current_world,
        "worlds_unlocked": state.worlds_unlocked,
        "perks": dict(state.perks),
        "skills": dict(state.skills),
        "relics": dict(state.relics),
        "shop_upgrades": dict(state.shop_upgrades),
        "reward_reroll_available": state.reward_reroll_available,
        "move_upgrades": dict(state.move_upgrades),
        "stats": {
            "floors_cleared": state.stats.floors_cleared,
            "enemies_defeated": state.stats.enemies_defeated,
            "total_damage_dealt": state.stats.total_damage_dealt,
            "words_typed": state.stats.words_typed,
            "total_characters_typed": state.stats.total_characters_typed,
            "total_typing_time": state.stats.total_typing_time,
            "highest_combo": state.stats.highest_combo,
            "crit_count": state.stats.crit_count,
        },
        "run_history": {
            "perks_collected": state.run_history.perks_collected,
            "move_upgrades_taken": state.run_history.move_upgrades_taken,
            "curses_taken": state.run_history.curses_taken,
            "enemies_defeated_by_key": state.run_history.enemies_defeated_by_key,
            "timeline": [{"floor": e.floor, "text": e.text} for e in state.run_history.timeline],
        },
    }
    target.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_game(path: Path | None = None, *, slot: int = 0) -> GameState | None:
    """Load a saved game. Returns None if no save file exists or it's corrupt."""

    if slot > 0:
        target = _slot_path(slot)
    else:
        target = path or SAVE_FILE
    if not target.exists():
        return None

    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None

    if not isinstance(data, dict) or data.get("version") != 1:
        return None

    player_data = data.get("player", {})
    level = player_data.get("level", 1)

    player = PlayerState(
        name=player_data.get("name", "HERO"),
        level=level,
    )
    player.apply_level()

    stats = RunStats()
    stats_data = data.get("stats", {})
    stats.floors_cleared = stats_data.get("floors_cleared", 0)
    stats.enemies_defeated = stats_data.get("enemies_defeated", 0)
    stats.total_damage_dealt = stats_data.get("total_damage_dealt", 0)
    stats.words_typed = stats_data.get("words_typed", 0)
    stats.total_characters_typed = stats_data.get("total_characters_typed", 0)
    stats.total_typing_time = stats_data.get("total_typing_time", 0.0)
    stats.highest_combo = stats_data.get("highest_combo", 0)
    stats.crit_count = stats_data.get("crit_count", 0)

    state = GameState(
        floor=data.get("floor", 1),
        player=player,
        xp=data.get("xp", 0),
        gold=data.get("gold", 0),
        total_xp=data.get("total_xp", 0),
        total_gold_earned=data.get("total_gold_earned", 0),
        current_world=data.get("current_world", 1),
        worlds_unlocked=data.get("worlds_unlocked", 1),
        perks=data.get("perks", {}),
        skills=data.get("skills", {}),
        relics=data.get("relics", {}),
        shop_upgrades=data.get("shop_upgrades", {}),
        reward_reroll_available=data.get("reward_reroll_available", False),
        move_upgrades=data.get("move_upgrades", {}),
        stats=stats,
    )
    # Restore run history
    rh_data = data.get("run_history", {})
    state.run_history.perks_collected = rh_data.get("perks_collected", [])
    state.run_history.move_upgrades_taken = rh_data.get("move_upgrades_taken", [])
    state.run_history.curses_taken = rh_data.get("curses_taken", [])
    state.run_history.enemies_defeated_by_key = rh_data.get("enemies_defeated_by_key", {})
    state.run_history.timeline = [
        TimelineEvent(e.get("floor", 1), e.get("text", ""))
        for e in rh_data.get("timeline", [])
        if isinstance(e, dict)
    ]

    # Recompute stats from level + perks (e.g. GLASS_CANNON HP reduction)
    state.recalculate_player_stats(preserve_hp_ratio=False)
    return state


def save_info(path: Path | None = None, *, slot: int = 0) -> dict | None:
    """Return basic save info for the menu screen, or None."""

    if slot > 0:
        target = _slot_path(slot)
    else:
        target = path or SAVE_FILE
    if not target.exists():
        return None

    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None

    if not isinstance(data, dict) or data.get("version") != 1:
        return None

    player_data = data.get("player", {})
    return {
        "level": player_data.get("level", 1),
        "floor": data.get("floor", 1),
        "gold": data.get("gold", 0),
    }


def has_save(path: Path | None = None, *, slot: int = 0) -> bool:
    """Check if a save file exists."""
    if slot > 0:
        target = _slot_path(slot)
    else:
        target = path or SAVE_FILE
    return target.exists()


def delete_save(path: Path | None = None, *, slot: int = 0) -> None:
    """Delete the save file if it exists."""
    if slot > 0:
        target = _slot_path(slot)
    else:
        target = path or SAVE_FILE
    if target.exists():
        target.unlink()


def all_slots_info() -> list[dict | None]:
    """Return save info for all 3 slots."""
    return [save_info(slot=i) for i in range(1, NUM_SLOTS + 1)]
