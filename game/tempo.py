"""Adaptive tempo system — rolling WPM tracking with difficulty bands."""

from __future__ import annotations

from typing import Literal

TempoBand = Literal["CALM", "STEADY", "FRENZY"]

TEMPO_WINDOW = 5  # number of recent words to average


def compute_word_wpm(word_length: int, time_taken: float) -> float:
    """Compute WPM for a single word."""
    if time_taken <= 0 or word_length <= 0:
        return 0.0
    return (word_length / 5.0) / (time_taken / 60.0)


def update_recent_wpm(recent: list[float], new_wpm: float) -> list[float]:
    """Add a WPM entry and trim to window size."""
    recent.append(new_wpm)
    if len(recent) > TEMPO_WINDOW:
        recent.pop(0)
    return recent


def average_wpm(recent: list[float]) -> float:
    if not recent:
        return 0.0
    return sum(recent) / len(recent)


def tempo_band(avg_wpm: float) -> TempoBand:
    if avg_wpm < 30:
        return "CALM"
    if avg_wpm > 60:
        return "FRENZY"
    return "STEADY"


def tempo_tier_bias(band: TempoBand) -> int:
    """Return tier adjustment: -1 for CALM (easier), +1 for FRENZY (harder)."""
    if band == "CALM":
        return -1
    if band == "FRENZY":
        return 1
    return 0


def tempo_telegraph_multiplier(band: TempoBand) -> float:
    """Multiplier applied to enemy telegraph times."""
    if band == "CALM":
        return 1.15
    if band == "FRENZY":
        return 0.85
    return 1.0
