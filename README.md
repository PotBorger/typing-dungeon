# Typing Dungeon

A terminal-first dungeon crawler where your keyboard is your weapon.

Typing Dungeon is a Python `curses` game that blends a branching roguelike map with turn-based combat driven by typing speed and accuracy. You explore a floor-by-floor dungeon, choose routes through enemy and event rooms, and fight by selecting moves and typing words under pressure. Fast, accurate typing deals more damage, but the combat also asks for tactical decisions: when to block, when to interrupt, when to rotate moves for synergy, and when to push for harder words.

[Watch the gameplay video](https://youtu.be/QtAxXzygokw)

## Highlights

- Typing-based combat where damage depends on speed, accuracy, and move choice
- Tactical battle systems including enemy intent, poise/stagger, SHIELD blocks, FEINT interrupts, quickstep chains, move synergy, and enemy word debuffs
- Procedural dungeon routing with enemy, boss, shop, campfire, shrine, heal, loot, elite, and unknown rooms
- Run progression through perks, curses, move upgrades, relics, shop upgrades, XP, gold, and three save slots
- ASCII-art presentation with animated battle screens, dungeon transitions, score summaries, and a local leaderboard
- Lightweight implementation in Python with no pip dependencies required for the core game loop

## Combat Snapshot

Each turn, you choose one of four player moves:

- `SLASH` for reliable damage and poise pressure
- `FIREBALL` for harder words and burst damage
- `SHIELD` to block or reflect telegraphed enemy attacks
- `FEINT` to interrupt attacks and set up exposed damage windows

Battles are shaped by several layered systems:

- Enemy intent telegraphs show the next attack before you commit
- Poise and stagger reward pressure and create burst windows
- Quickstep grants bonus actions for perfect, fast typing
- Tempo bands adapt difficulty based on your rolling WPM
- Enemy attacks can apply word debuffs like `MIRROR`, `FOG`, `SNARE`, `HEX`, and `FROST`
- Boss moves can trigger multi-word ritual sequences
- Optional bounties give bonus gold for playing toward side objectives

## Progression Systems

- Three save slots with persistent XP, level, gold, relics, and upgrades
- Campfires that offer healing or move sharpening
- Shrines that trade HP or curses for power
- Shops with consumables, permanent run upgrades, and relics
- Boss rewards, post-battle micro-rewards, and a local top-10 leaderboard
- Death is a setback, not a full reset: you lose 30% of your gold and retry the floor

## Tech Stack

- Python 3.10+
- Standard-library `curses` for rendering
- JSON save files and leaderboard storage
- Optional audio playback via macOS `afplay`

The game still runs without audio if `afplay` is unavailable.

## Run Locally

Use a real terminal like Terminal.app or iTerm2 rather than an IDE output pane.

### Download and Run in the Terminal

No pip dependencies are required for the core game loop.

```bash
git clone https://github.com/PotBorger/typing-dungeon.git
cd typing-dungeon
python3 main.py
```

If your machine maps `python` to Python 3.10+, this also works:

```bash
python main.py
```

### Requirements

- Python 3.10 or newer
- Terminal size of at least `80x24`
- macOS if you want built-in music and sound effects

## Controls

| Screen | Controls |
| --- | --- |
| Main menu | `↑ ↓` select, `Enter` confirm, `D` delete save slot |
| Dungeon map | `↑ ↓ ← →` move cursor, `Enter` enter room, `H` combat guide, `Q` quit and save |
| Battle | `↑ ↓ ← →` select move, `Enter` confirm/submit, `A-Z` type, `Backspace` delete |
| Shop / Campfire / Shrine | `↑ ↓` navigate, `Enter` confirm |
| Reward screens | `← →` select reward, `Enter` confirm |

For a fuller system breakdown and playtest checklist, see [GAME-README.md](./GAME-README.md).

## Project Structure

The repo is organized around strict boundaries so the game logic stays testable:

```text
main.py        # entry point and game loop wiring
game/          # battle, dungeon, save, score, reward, and progression logic
ui/            # curses rendering only
engine/        # input normalization, typing buffer, and word assignment
entities/      # static data definitions for moves, enemies, perks, relics, and shop items
words/         # word lists by difficulty tier
tests/         # mechanics tests
assets/        # sprites and audio files
```

## Testing

Run the mechanics test suite with:

```bash
pytest tests/test_mechanics.py -v
```

Current status: `172` tests passing.

## What This Project Focused On

This project was less about raw content volume and more about feel. The biggest engineering goals were:

- keeping battle logic separate from rendering so combat rules could be tested directly
- making typing feel expressive instead of just binary correct/incorrect input
- giving a terminal game enough feedback, pacing, and progression to feel like a complete play session

## Notes

- Save files and leaderboard data are stored locally as JSON files in the repo root
- Audio is optional and currently implemented around macOS tooling
- The project is feature-rich, but the broader world/campaign layer was intentionally deferred in favor of polishing the core loop
