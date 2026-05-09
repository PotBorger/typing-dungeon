"""Pure key-event normalization and typing buffer state."""

from __future__ import annotations

import curses
from dataclasses import dataclass, field
from time import monotonic
from typing import Literal, Protocol

KeyKind = Literal[
    "character",
    "backspace",
    "enter",
    "arrow_up",
    "arrow_down",
    "arrow_left",
    "arrow_right",
    "escape",
    "unknown",
]
LetterStatus = Literal["correct", "incorrect", "current", "pending"]

BACKSPACE_KEYS = {8, 127, curses.KEY_BACKSPACE}
ENTER_KEYS = {10, 13, curses.KEY_ENTER}
ARROW_KEYS = {
    curses.KEY_UP: "arrow_up",
    curses.KEY_DOWN: "arrow_down",
    curses.KEY_LEFT: "arrow_left",
    curses.KEY_RIGHT: "arrow_right",
}


class KeyReader(Protocol):
    def getch(self) -> int:
        """Return a raw curses key code."""


@dataclass(frozen=True, slots=True)
class KeyEvent:
    """Structured version of a single raw keypress."""

    key_code: int
    kind: KeyKind
    text: str = ""
    timestamp: float | None = None


@dataclass(frozen=True, slots=True)
class LetterState:
    """Per-character status for UI highlighting."""

    character: str
    status: LetterStatus


def normalize_key(key_code: int, *, timestamp: float | None = None) -> KeyEvent:
    """Normalize raw curses key codes into structured events."""

    if key_code in BACKSPACE_KEYS:
        return KeyEvent(key_code=key_code, kind="backspace", timestamp=timestamp)
    if key_code in ENTER_KEYS:
        return KeyEvent(key_code=key_code, kind="enter", timestamp=timestamp)

    arrow_kind = ARROW_KEYS.get(key_code)
    if arrow_kind is not None:
        return KeyEvent(key_code=key_code, kind=arrow_kind, timestamp=timestamp)

    if key_code == 27:
        return KeyEvent(key_code=key_code, kind="escape", timestamp=timestamp)

    if 32 <= key_code <= 126:
        return KeyEvent(
            key_code=key_code,
            kind="character",
            text=chr(key_code),
            timestamp=timestamp,
        )

    return KeyEvent(key_code=key_code, kind="unknown", timestamp=timestamp)


def read_key(window: KeyReader, *, clock: callable = monotonic) -> KeyEvent:
    """Read a single key from curses and timestamp it immediately."""

    return normalize_key(window.getch(), timestamp=clock())


@dataclass(slots=True)
class TypingBuffer:
    """Track a single prompted word without embedding battle logic."""

    target_word: str
    typed_chars: list[str] = field(default_factory=list)
    invalidated_positions: set[int] = field(default_factory=set)
    started_at: float | None = None
    submitted_at: float | None = None
    filled_at: float | None = None
    total_keystrokes: int = 0

    def __post_init__(self) -> None:
        normalized_target = self.target_word.strip().lower()
        if not normalized_target:
            raise ValueError("target_word must not be empty")
        self.target_word = normalized_target

    @property
    def typed_text(self) -> str:
        return "".join(self.typed_chars)

    @property
    def cursor(self) -> int:
        return len(self.typed_chars)

    @property
    def is_filled(self) -> bool:
        return self.cursor >= len(self.target_word)

    @property
    def is_submitted(self) -> bool:
        return self.submitted_at is not None

    @property
    def gross_correct_letters(self) -> int:
        correct_letters = 0
        for index, character in enumerate(self.typed_chars):
            if index in self.invalidated_positions:
                continue
            if character.lower() == self.target_word[index]:
                correct_letters += 1
        return correct_letters

    @property
    def time_taken(self) -> float:
        if self.started_at is None or self.submitted_at is None:
            return 0.0
        return max(0.0, self.submitted_at - self.started_at)

    def process_key(self, key_code: int, *, timestamp: float | None = None) -> KeyEvent:
        event = normalize_key(key_code, timestamp=timestamp)
        self.consume_event(event)
        return event

    def consume_event(self, event: KeyEvent) -> bool:
        if event.kind == "character":
            return self._append_character(event.text, event.timestamp)
        if event.kind == "backspace":
            return self._backspace()
        if event.kind == "enter":
            return self._submit(event.timestamp)
        return False

    def letter_states(self) -> tuple[LetterState, ...]:
        states: list[LetterState] = []
        for index, character in enumerate(self.target_word):
            if index < self.cursor:
                typed_character = self.typed_chars[index]
                status: LetterStatus = "correct" if typed_character.lower() == character else "incorrect"
            elif index == self.cursor and not self.is_submitted:
                status = "current"
            else:
                status = "pending"

            states.append(LetterState(character=character, status=status))
        return tuple(states)

    def reset(self, target_word: str | None = None) -> None:
        if target_word is not None:
            normalized_target = target_word.strip().lower()
            if not normalized_target:
                raise ValueError("target_word must not be empty")
            self.target_word = normalized_target

        self.typed_chars.clear()
        self.invalidated_positions.clear()
        self.started_at = None
        self.submitted_at = None
        self.filled_at = None
        self.total_keystrokes = 0

    @property
    def is_all_correct(self) -> bool:
        """True when the word is fully typed with no errors."""
        if not self.is_filled:
            return False
        return all(
            self.typed_chars[i].lower() == self.target_word[i]
            for i in range(len(self.target_word))
        )

    @property
    def error_count(self) -> int:
        """Number of currently wrong letters in the typed buffer."""
        count = 0
        for i in range(min(len(self.typed_chars), len(self.target_word))):
            if self.typed_chars[i].lower() != self.target_word[i]:
                count += 1
        return count

    def _append_character(self, character: str, timestamp: float | None) -> bool:
        if not character or self.is_submitted or self.is_filled:
            return False

        if self.started_at is None:
            self.started_at = timestamp

        position = self.cursor
        self.typed_chars.append(character)
        self.total_keystrokes += 1

        if character.lower() != self.target_word[position]:
            self.invalidated_positions.add(position)

        # Auto-submit when the word is fully typed with no errors
        if self.is_filled and self.is_all_correct:
            self._submit(timestamp)
        elif self.is_filled and self.filled_at is None:
            self.filled_at = timestamp

        return True

    def _backspace(self) -> bool:
        if self.is_submitted or not self.typed_chars:
            return False

        self.invalidated_positions.add(self.cursor - 1)
        self.typed_chars.pop()
        self.filled_at = None
        return True

    def _submit(self, timestamp: float | None) -> bool:
        if self.is_submitted or not self.is_filled:
            return False

        self.submitted_at = timestamp if timestamp is not None else self.started_at
        return True
