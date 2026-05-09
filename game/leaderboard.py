"""Local high-score leaderboard saved to JSON."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

LEADERBOARD_FILE = Path(__file__).resolve().parent.parent / "leaderboard.json"
MAX_ENTRIES = 10


@dataclass(slots=True)
class LeaderboardEntry:
    """A single high-score entry."""

    score: int
    floor: int
    level: int
    cause_of_death: str
    date_str: str


def load_leaderboard(path: Path | None = None) -> list[LeaderboardEntry]:
    """Load leaderboard entries from JSON, sorted by score descending."""

    target = path or LEADERBOARD_FILE
    if not target.exists():
        return []

    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []

    if not isinstance(data, list):
        return []

    entries: list[LeaderboardEntry] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        entries.append(LeaderboardEntry(
            score=item.get("score", 0),
            floor=item.get("floor", 1),
            level=item.get("level", 1),
            cause_of_death=item.get("cause_of_death", "unknown"),
            date_str=item.get("date", ""),
        ))
    entries.sort(key=lambda e: e.score, reverse=True)
    return entries[:MAX_ENTRIES]


def record_entry(
    score: int,
    floor: int,
    level: int,
    cause_of_death: str,
    path: Path | None = None,
) -> list[LeaderboardEntry]:
    """Add a new entry to the leaderboard. Returns the updated top 10."""

    target = path or LEADERBOARD_FILE
    entries = load_leaderboard(target)
    entries.append(LeaderboardEntry(
        score=score,
        floor=floor,
        level=level,
        cause_of_death=cause_of_death,
        date_str=date.today().isoformat(),
    ))
    entries.sort(key=lambda e: e.score, reverse=True)
    entries = entries[:MAX_ENTRIES]

    data = [
        {
            "score": e.score,
            "floor": e.floor,
            "level": e.level,
            "cause_of_death": e.cause_of_death,
            "date": e.date_str,
        }
        for e in entries
    ]
    target.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return entries


def qualifies_for_leaderboard(score: int, path: Path | None = None) -> bool:
    """Check if a score would make the top 10."""

    entries = load_leaderboard(path)
    if len(entries) < MAX_ENTRIES:
        return True
    return score > entries[-1].score
