"""Tiered word loading and per-battle assignment."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from random import Random

MIN_WORD_LENGTH = 4
DEFAULT_WORD_DIR = Path(__file__).resolve().parent.parent / "words"
TIER_FILES = {
    1: "tier1.txt",
    2: "tier2.txt",
    3: "tier3.txt",
}


def word_tier_for_power(move_power: int, *, max_tier: int = 3) -> int:
    """Map move power to a word tier, optionally capping the maximum tier."""

    capped_max_tier = max(1, min(3, max_tier))
    if move_power <= 10:
        return min(1, capped_max_tier)
    if move_power <= 18:
        return min(2, capped_max_tier)
    return min(3, capped_max_tier)


def load_word_tiers(word_dir: Path | str = DEFAULT_WORD_DIR) -> dict[int, tuple[str, ...]]:
    """Load all valid words from the bundled tier files."""

    base_path = Path(word_dir)
    return {
        tier: _load_word_file(base_path / filename)
        for tier, filename in TIER_FILES.items()
    }


def _load_word_file(path: Path) -> tuple[str, ...]:
    words: list[str] = []
    seen: set[str] = set()

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        word = raw_line.strip().lower()
        if len(word) < MIN_WORD_LENGTH or word in seen:
            continue
        words.append(word)
        seen.add(word)

    if not words:
        raise ValueError(f"No usable words found in {path}")

    return tuple(words)


@dataclass(slots=True)
class WordAssigner:
    """Assign move words without repeats during a single battle."""

    tiers: dict[int, tuple[str, ...]] = field(default_factory=load_word_tiers)
    rng: Random = field(default_factory=Random)
    used_words: set[str] = field(default_factory=set)
    recent_words: deque[str] = field(default_factory=lambda: deque(maxlen=25))
    max_tier: int = 3

    @classmethod
    def from_directory(
        cls,
        word_dir: Path | str = DEFAULT_WORD_DIR,
        *,
        rng: Random | None = None,
        max_tier: int = 3,
    ) -> "WordAssigner":
        return cls(tiers=load_word_tiers(word_dir), rng=rng or Random(), max_tier=max_tier)

    def reset_battle(self) -> None:
        self.used_words.clear()

    def assign_word(
        self,
        move_power: int,
        *,
        max_tier: int | None = None,
        floor_bonus: int = 0,
        theme_pool: tuple[str, ...] | None = None,
        allowed_tiers: tuple[int, ...] | None = None,
    ) -> str:
        effective_max = max_tier or self.max_tier

        if allowed_tiers is not None:
            # Move typing profiles: pick a random tier from the allowed set,
            # clamped to effective_max but ignoring floor_bonus so profiles
            # stay consistent.
            valid = [t for t in allowed_tiers if 1 <= t <= effective_max]
            if not valid:
                valid = [min(allowed_tiers)]
            tier = self.rng.choice(valid)
        else:
            base_tier = word_tier_for_power(move_power, max_tier=3)
            tier = min(base_tier + floor_bonus, effective_max)
            tier = max(1, tier)

        # 50/50 chance to pick from themed words when available
        if theme_pool and self.rng.random() < 0.5:
            themed = [
                w for w in theme_pool
                if len(w) >= MIN_WORD_LENGTH and w not in self.used_words and w not in self.recent_words
            ]
            if themed:
                word = self.rng.choice(themed)
                self.used_words.add(word)
                self.recent_words.append(word)
                return word

        candidates = [word for word in self.tiers[tier] if word not in self.used_words and word not in self.recent_words]
        if not candidates:
            # Fall back to ignoring recent_words cooldown
            candidates = [word for word in self.tiers[tier] if word not in self.used_words]
        if not candidates and allowed_tiers is not None:
            # Fall back to other allowed tiers
            for fallback_tier in sorted(valid):
                if fallback_tier == tier:
                    continue
                candidates = [word for word in self.tiers.get(fallback_tier, ()) if word not in self.used_words]
                if candidates:
                    break
        if not candidates:
            raise RuntimeError(f"No unused words remain in tier {tier}")

        word = self.rng.choice(candidates)
        self.used_words.add(word)
        self.recent_words.append(word)
        return word
