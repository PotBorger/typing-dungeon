"""Pure damage calculation for typing-based attacks."""

from __future__ import annotations


def calculate_damage(
    base: int,
    word_length: int,
    time_taken: float,
    correct_letters: int,
    perks: dict[str, bool | int | float] | None,
) -> int:
    """Return battle damage from move power, speed, accuracy, and active perks."""

    if base <= 0 or word_length <= 0:
        return 0

    active_perks = perks or {}
    effective_time = time_taken if time_taken > 0 else float(word_length)

    speed_reference = float(word_length) * 0.8
    if active_perks.get("rare_swift_fingers"):
        speed_reference *= 1.4
    elif active_perks.get("swift_fingers"):
        speed_reference *= 1.2
    if active_perks.get("berserker"):
        speed_reference *= 1.2

    speed_multiplier = max(1.0, speed_reference / effective_time)
    speed_multiplier = min(1.8, speed_multiplier)
    if active_perks.get("adrenaline") or active_perks.get("adrenaline_active"):
        speed_multiplier *= 2.0
    if active_perks.get("empowered_first_move"):
        speed_multiplier *= 1.5

    letters_hit = max(0, min(correct_letters, word_length))
    accuracy_ratio = letters_hit / word_length
    accuracy_multiplier = accuracy_ratio ** 1.5
    if active_perks.get("rare_focus"):
        accuracy_multiplier = max(0.9, accuracy_multiplier)
    elif active_perks.get("focus"):
        accuracy_multiplier = max(0.8, accuracy_multiplier)

    # Time pressure: slow typing decays damage (deadline = 1s per letter)
    deadline = float(word_length)
    if effective_time > deadline:
        overtime = (effective_time - deadline) / deadline
        speed_multiplier *= max(0.3, 1.0 - overtime)

    final_damage = int(base * speed_multiplier * accuracy_multiplier)
    if active_perks.get("glass_cannon"):
        final_damage = int(final_damage * 1.4)
    if letters_hit == word_length:
        return max(base, final_damage)
    return max(0, final_damage)
