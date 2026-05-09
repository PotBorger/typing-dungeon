"""Relic trigger logic — pure functions, no rendering."""

from __future__ import annotations

from game.state import GameState


def on_battle_start(state: GameState) -> None:
    """Reset per-battle relic state."""
    state.relic_correct_letters = 0
    state.holy_lantern_used = False


def on_word_submitted(
    state: GameState,
    correct_letters: int,
    total_letters: int,
    perfect: bool,
) -> int:
    """Process relic triggers after a word is typed. Returns bonus damage."""

    bonus = 0

    # EMBER ORB: every 5 correct letters deals 3 fire damage
    if state.has_relic("ember_orb"):
        state.relic_correct_letters += correct_letters
        procs = state.relic_correct_letters // 5
        if procs > 0:
            bonus += procs * 3
            state.relic_correct_letters %= 5

    # CLOCKWORK DAGGER: perfect word fires bonus 4 hit
    if state.has_relic("clockwork_dagger") and perfect:
        bonus += 4

    return bonus


def on_turn_end(state: GameState, combo_count: int) -> int:
    """Process relic triggers at end of turn. Returns bonus damage."""

    bonus = 0

    # BONE TURRET: combo 3+ auto-hits for 5
    if state.has_relic("bone_turret") and combo_count >= 3:
        bonus += 5

    return bonus


def should_save_combo(state: GameState) -> bool:
    """HOLY LANTERN: first combo-breaking mistake is forgiven."""

    if state.has_relic("holy_lantern") and not state.holy_lantern_used:
        state.holy_lantern_used = True
        return True
    return False
