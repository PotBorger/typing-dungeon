"""Score calculation for end-of-run summary."""

from __future__ import annotations

from game.state import GameState


def calculate_score(state: GameState) -> int:
    """Compute a final score from the run stats.

    Formula weights:
      - floors_cleared × 500
      - enemies_defeated × 200
      - total_damage_dealt × 1
      - average WPM × 10
      - highest_combo × 150
      - crit_count × 100
      - perks collected × 250
    """

    stats = state.stats
    score = 0
    score += stats.floors_cleared * 500
    score += stats.enemies_defeated * 200
    score += stats.total_damage_dealt
    score += int(average_wpm(state) * 10)
    score += stats.highest_combo * 150
    score += stats.crit_count * 100
    score += len(state.perks) * 250
    score += stats.bonus_score
    return score


def average_wpm(state: GameState) -> float:
    """Compute average words-per-minute across the run."""

    stats = state.stats
    if stats.total_typing_time <= 0 or stats.total_characters_typed <= 0:
        return 0.0
    # Standard WPM: (characters / 5) / (minutes)
    minutes = stats.total_typing_time / 60.0
    return (stats.total_characters_typed / 5.0) / minutes
