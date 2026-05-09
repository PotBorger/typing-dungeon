# AGENTS.md — Typing Dungeon Roguelike

## Purpose

This file gives coding agents instructions for working in this repository safely.

For the full game design and feature requirements, see `PROMPT.md`.  
For the active plan, status tracker, and build order, see `PLAN.md`.

## Project Rules

### Architecture boundaries

These rules are strict:

- `game/` contains game logic only. No `curses`, rendering, or terminal I/O.
- `ui/` contains rendering only. No game rules or state mutation logic.
- `entities/` contains data definitions only.
- `engine/` contains input handling and word-related systems.
- `main.py` wires the project together and should stay small.

If a change would require importing `ui` into `game`, or `game` into `entities`, refactor instead.

## Coding Guidelines

- Prefer small, testable functions.
- Keep logic separate from rendering.
- Avoid unnecessary abstractions.
- Follow the existing repository structure.
- Do not rewrite large sections unless needed for the requested task.

## Implementation notes
- Prompt human to playtest a system
- Prompt human for UI test when done with a UI-related test
- Create and use a GAME-README.md to guide me to play/test the game
- Don't modify the lines of code that I manually changed, unless they create bugs
- Write to PLAN.md every change you made
## Human verification

## Testing

Use pytest for mechanics tests:

```bash
pytest tests/test_mechanics.py -v

