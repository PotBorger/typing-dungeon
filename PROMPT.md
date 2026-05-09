# PROMPT.md — Typing Dungeon Roguelike (CS 3960 Final Project)

## Project Goal

Build a terminal-based dungeon roguelike where combat is resolved through a
Pokémon-style turn-based battle system powered by typing speed. The player
navigates a procedurally generated dungeon floor by floor on a branching room
map. Entering an enemy room triggers a battle: the player picks a move, a word
appears, and they type it as fast and accurately as possible. Speed and accuracy
feed directly into the damage formula. The game features permadeath, perk
selection between floors, and a final score screen. The entire interface is
rendered in the terminal using Python `curses`.

---

## Tech Stack

- Language: Python 3.10+
- Rendering: `curses` (stdlib — no external dependencies)
- No game engine libraries — implement all game logic yourself
- Build: just run `python main.py`

---

## Repository Layout

```
final-project-uXXXXXXX/
├── PROMPT.md                      ← this file (do not modify)
├── README.md                      ← hand-written; proposal + weekly updates
├── PROGRESS.md                    ← running log: what works, what's broken, what's next
├── main.py                        ← entry point only; imports and launches the game
│
├── game/                          ← core game logic (no rendering, no I/O)
│   ├── __init__.py
│   ├── state.py                   ← GameState dataclass, player stats, floor number
│   ├── dungeon.py                 ← procedural room graph generation
│   ├── battle.py                  ← battle state machine and turn logic
│   ├── damage.py                  ← damage formula (pure function, no side effects)
│   └── score.py                   ← score calculation and permadeath logic
│
├── entities/                      ← data definitions for game objects
│   ├── __init__.py
│   ├── enemies.py                 ← enemy types, stats, move sets, ASCII sprites
│   ├── moves.py                   ← move definitions and base power values
│   └── perks.py                   ← perk definitions and effect application
│
├── engine/                        ← input handling and word system
│   ├── __init__.py
│   ├── input.py                   ← raw keypress loop, letter highlighting, timing
│   └── words.py                   ← word lists by tier + word assignment engine
│
├── ui/                            ← all curses rendering, zero game logic
│   ├── __init__.py
│   ├── renderer.py                ← base curses setup, color pairs, box drawing
│   ├── battle_view.py             ← renders the battle screen
│   ├── dungeon_view.py            ← renders the dungeon map
│   ├── perk_view.py               ← renders the perk selection screen
│   └── score_view.py              ← renders the game over / score screen
│
├── tests/
│   ├── __init__.py
│   └── test_mechanics.py          ← pytest unit tests
│
└── words/
    ├── tier1.txt
    ├── tier2.txt
    └── tier3.txt
```

### Modularity Rules

These rules are **strict**. The agent must follow them and must not violate them to save time:

- **`game/`** contains zero rendering or curses code. All logic is pure functions or methods on dataclasses. This makes it fully testable without a terminal.
- **`ui/`** contains zero game logic. Views only read from `GameState` and call render functions — they never mutate state directly.
- **`entities/`** contains only data definitions. No behavior that depends on `GameState` belongs here.
- **`engine/input.py`** handles raw keypresses and returns structured events (e.g. `KeyEvent`) — it does not interpret game meaning.
- **`game/damage.py`** is a single pure function: `calculate_damage(base, word_length, time_taken, correct_letters, perks) -> int`. No imports from `ui/` or `engine/`.
- **`main.py`** is the only file that wires everything together. It should be under 50 lines.

If the agent finds itself importing `ui/` from `game/`, or importing `game/` from `entities/`, that is an architectural violation — stop, refactor, then continue.

---

## Your Workflow

Each session, you must:

1. **Read `PROGRESS.md`** first to understand current state and what to do next.
2. **Pick ONE concrete task** — the most impactful failing test or broken system.
3. **Implement it, test it, verify it.**
4. **Update `PROGRESS.md`** with what you did, what passed, what's still broken.
5. **Commit with a meaningful message** describing what changed and why.
6. **When a full system is complete**, stop and prompt the human to do a play-test before continuing to the next system.
7. **If blocked**, write the blocker clearly in `PROGRESS.md` and move to the next task. Do not spend more than one session on a single bug without documenting it.

---

## Game Systems

### 1. Dungeon Map

- Each floor is a branching graph of 5–8 rooms
- Room types: `E` (enemy), `B` (boss, every 3rd floor), `?` (unknown — reveals on entry), `!` (item/perk)
- Player starts at the leftmost node and picks which connected room to enter next
- Already-cleared rooms are marked visited
- Display the map as an ASCII graph with the player's current position highlighted

```

```

### 2. Battle System

Battle is turn-based. Each turn:

1. Player selects a move using arrow keys + Enter
2. A word is assigned to the move (tier based on move power)
3. Player types the word — letters highlight as typed, backspace works
4. On completion, damage is calculated and applied
5. Enemy selects a move from its move set and attacks
6. Repeat until one side reaches 0 HP

**Player wins** → loot or perk choice, return to map
**Player loses** → permadeath, go to score screen


```

### 3. Damage Formula

```python
base_damage = move.power
speed_multiplier = max(1.0, word_length / time_taken)
accuracy_multiplier = correct_letters / total_letters
final_damage = int(base_damage * speed_multiplier * accuracy_multiplier)
```

- `time_taken` is in seconds, measured from when the word appears to Enter
- `correct_letters` counts letters typed without backspacing (gross accuracy)
- A perfectly typed word under the speed threshold always deals at least `base_damage`
- Display speed bonus or accuracy penalty as a label in the battle log

### 4. Word Engine

- Maintain three word lists: `words/tier1.txt` (short, common), `tier2.txt` (medium), `tier3.txt` (long/technical)
- Assign word tier based on move power: low power → tier 1, high power → tier 3
- Never assign the same word twice in a single battle
- Words must be at least 4 characters long

### 5. Hero Sprite

The player's character is a knight. Use this exact sprite (credit: Joan G. Stark / jgs, via asciiart.eu):

```                                    
              ##                                         
            #####                                        
            ## ###     ############                      
            ## ###    ###         ###   #####            
            ## ###   ###    -++++   ####...+#            
            ## ###   ### ##       .-##+-..##             
            ## ###   ### ########## ##+++##              
         ########### ###      ##    ##                   
         ################     ##  .#######               
           ##.  .#. #  ############++++++++++#           
           #     ###   ##      ####.........+#           
           #############  +-++  ###.+++++++.+#           
             #####   ####       ###.+++++++.+#           
                     ##############+.+++++.-+#           
                   ##      ##### ###-.-.-..+##           
                  ##############   ###+..####            
                 ###    ####   ############              
               ###########      ###  ###                 
              ##########        #####.  ##               
            ###########################+-###                     
```

**Curses color assignments** — define these as named color pairs in `ui/renderer.py`:

| Sprite part | Characters | Curses color |
|---|---|---|
| Helmet plume | `!` | `curses.COLOR_YELLOW` (bold) |
| Visor / face | `.-.` and `` (_/`-`\_) `` | `curses.COLOR_WHITE` |
| Shield emblem | `=` in `__|=|__` | `curses.COLOR_CYAN` (bold) |
| Armor body | `//\___/\\`, `<>/ \<>`, `\|_._|/` | `curses.COLOR_WHITE` |
| Legs / base | `<_I_>`, `|||`, `/_|_\` | `curses.COLOR_WHITE` |

Render the sprite in `ui/battle_view.py`

---

### 6. Enemy System

Each enemy has:
- Name, ASCII sprite (8–10 lines tall to match hero height)
- `max_hp`, `attack`, `defense`
- A move set (2–3 moves) with names and base power values
- An AI that selects moves randomly, weighted by power
- A dominant curses color for its sprite (see below)

Define at minimum:

| Enemy | Color | Notes |
|---|---|---|
| `GOBLIN` | `curses.COLOR_GREEN` | weak, fast words |
| `SKELETON` | `curses.COLOR_WHITE` | medium, balanced |
| `ORC` | `curses.COLOR_RED` | tanky, high power words |
| `DARK_WIZARD` *(boss)* | `curses.COLOR_MAGENTA` (bold) | high HP, mix of all tiers |

Enemy sprites are defined as multiline strings on each enemy dataclass in `entities/enemies.py`. The agent should write simple ASCII sprites for each — they do not need to be sourced from asciiart.eu, but must be 8–10 lines tall and visually distinct.

### 6. Perk System

Between floors (or on `!` rooms), player picks 1 of 3 randomly drawn perks.

Implement at minimum:

| Perk | Effect |
|---|---|
| `SWIFT FINGERS` | Speed bonus threshold increased by 20% |
| `IRON WILL` | Survive one fatal hit per floor |
| `VOCABULARY+` | Unlock tier 3 words for higher damage ceiling |
| `FOCUS` | Accuracy multiplier minimum raised to 0.8 |
| `ADRENALINE` | First word each battle has 2× speed multiplier |

Store active perks as a dict on `GameState` and check them in the relevant systems.

### 7. Score and Permadeath

On death, show a score screen:
- Floors reached
- Enemies defeated
- Total damage dealt
- Average typing speed (WPM)
- Final score = weighted combination of the above

No continues. On death the game resets.

---

## Input Handling

- Arrow keys + Enter for move selection
- Character keys for typing — highlight each correct letter as typed
- Backspace removes the last character
- `Q` at the map screen quits to score/main menu
- Do **not** allow skipping a battle once started

Edge cases the agent must handle and test:
- Backspacing past the start of the word (no-op)
- Typing after the word is already complete (ignore)
- Very short words (4 chars) — ensure timer still works
- Very long words (15+ chars) — ensure layout doesn't overflow

---

## Testing

Maintain `tests/test_mechanics.py` using **pytest**. All tests use standard `assert` statements — do not use print-based pass/fail.

Install pytest if needed: `pip install pytest`
Run with: `pytest tests/test_mechanics.py -v`

**Mandatory tests:**

```python
def test_damage_formula_speed_bonus():
    # Fast typing should yield damage above base
    ...

def test_damage_formula_accuracy_penalty():
    # Missed letters should reduce damage below base
    ...

def test_damage_formula_perfect_word():
    # Perfect accuracy + max speed should never return less than base_damage
    ...

def test_word_tier_assignment():
    # Low power moves get tier 1 words, high power moves get tier 3
    ...

def test_perk_iron_will_prevents_death():
    # Player at 1 HP with iron_will perk survives a lethal hit and ends at 1 HP
    ...

def test_enemy_move_selection():
    # Enemy move selection always returns a valid move from its move set
    ...

def test_dungeon_graph_connected():
    # Every generated dungeon has a valid path from start to boss room
    ...

def test_score_calculation():
    # Score is deterministic given the same inputs
    ...
```

**All tests must pass after each session.** If a test is failing, that is the top priority. Do not end session with known failing tests unless the reason is documented in `PROGRESS.md`.

Do **not** try to run `main.py` to verify visual output — that requires a real terminal. Prompt the human to do visual/play testing and wait for feedback before continuing.

---

## Progress Tracking

Keep a summary table at the top of `PROGRESS.md`:

```
| Module                       | System                  | Status           |
|------------------------------|-------------------------|------------------|
| ui/renderer.py               | Curses setup            | ❌ not started   |
| game/damage.py               | Damage formula          | ❌ not started   |
| game/state.py                | GameState               | ❌ not started   |
| engine/words.py              | Word engine             | ❌ not started   |
| engine/input.py              | Typing input            | ❌ not started   |
| entities/enemies.py          | Enemy definitions       | ❌ not started   |
| entities/moves.py            | Move definitions        | ❌ not started   |
| entities/perks.py            | Perk definitions        | ❌ not started   |
| game/battle.py + ui/         | Battle system           | ❌ not started   |
| game/dungeon.py + ui/        | Dungeon map             | ❌ not started   |
| game/score.py + ui/          | Score / permadeath      | ❌ not started   |
| —                            | All tests passing       | ❌ 0/8 pytest    |
```

Update this table every session.



## Build Order

Build systems in this order. Do not start the next system until the current one
is working and tests pass.

1. **`ui/renderer.py`** — get curses drawing boxes, text, and color on screen
2. **`game/state.py`** — define the central GameState dataclass all systems share
3. **`game/damage.py`** — pure damage function, fully testable with no rendering
4. **`engine/words.py`** — load word lists, assign by tier, no repeats per battle
5. **`engine/input.py`** — raw keypress loop, letter highlighting, timing, returns KeyEvents
6. **`entities/`** — define enemies, moves, and perks as data (no behavior yet)
7. **`game/battle.py` + `ui/battle_view.py`** — wire state machine + input + damage + words + renderer
8. **`game/dungeon.py` + `ui/dungeon_view.py`** — room graph generation and map navigation
9. **`entities/perks.py` + `ui/perk_view.py`** — perk selection screen and effects on GameState
10. **`game/score.py` + `ui/score_view.py`** — game over screen and score calculation
11. **`main.py`** — wire all modules together; must stay under 50 lines

---

## Definition of Done

The project is complete when:

- [ ] All 8 tests pass
- [ ] Player can navigate a dungeon map across at least 3 floors
- [ ] Battle system works end-to-end with damage formula and word assignment
- [ ] At least 4 enemy types including one boss
- [ ] Perk selection works between floors (at least 5 perks implemented)
- [ ] Permadeath and score screen work correctly
- [ ] Typing input handles all edge cases (backspace, short words, long words)
- [ ] Game runs without errors in a standard terminal at 80×24 or larger
- [ ] `PROGRESS.md` is up to date
- [ ] `README.md` contains the full proposal and weekly updates

Keep iterating until all boxes are checked.

---

## Game Feel Enhancements

These systems layer on top of the core loop to make the typing-combat game more engaging. Implement them after the base Definition of Done checklist is complete.

### 1. Dynamic Type System

Instead of pulling random dictionary words, use **thematic word pools** that match the current encounter context. Each enemy type has a bonus pool of flavor words drawn from its theme (e.g., `SKELETON` → "ribcage", "tombstone", "crypt"; `ORC` → "warhammer", "rampage", "siege"). Move names also contribute: `FIREBALL` might pull from a fire pool ("inferno", "ember", "ignite").

**Implementation:**
- Add a `theme_words` field to `EnemyDefinition` — a tuple of themed strings (4+ chars each).
- In `WordAssigner.assign_word`, accept an optional `theme_pool` and blend it with the tier pool (50/50 chance of themed vs. generic).
- Theme words still respect the no-repeat-per-battle rule and the tier length requirements.

### 2. Combo Multiplier

Track consecutive "clean" words (100% accuracy, typed under the speed threshold) in a single battle. Each successive clean word increases a **combo counter** that adds a stacking damage bonus.

**Implementation:**
- Add `combo_count: int` to `BattleState`, reset to 0 on battle start.
- After each word resolves: if accuracy is perfect and speed bonus triggered, increment combo; otherwise reset to 0.
- Damage formula gains a combo term: `combo_bonus = 1.0 + combo_count * 0.15` (so combo 3 = +45% damage).
- Display the combo counter in the typing panel when combo ≥ 1 (e.g., `COMBO x3!`).

### 3. Enemy Telegraph / Timer Pressure

Give each enemy move a **telegraph duration** (in seconds). When the typing phase starts, a visible countdown timer ticks down. If the player finishes before the timer expires, the enemy's counterattack is weakened. If they finish after, the enemy gets a damage boost.

**Implementation:**
- Add `telegraph_time: float` to `Move` (default 0 = no pressure, boss moves might be 4–6s, regular enemies 6–10s).
- Show a countdown bar in the typing panel alongside the word (draining meter, changes color from green → yellow → red).
- After the word is submitted: if `time_taken < telegraph_time`, enemy damage is reduced by 25%; if `time_taken > telegraph_time * 1.5`, enemy damage is increased by 25%.
- The telegraph bar only appears for moves that define a nonzero `telegraph_time`.

### 4. Critical Hits on Perfect Words

When a word is typed with 100% accuracy AND the speed multiplier exceeds a threshold (e.g., `speed_multiplier >= 2.0`), trigger a **critical hit** that doubles the final damage.

**Implementation:**
- After `calculate_damage`, check if accuracy is perfect and speed multiplier ≥ 2.0.
- If both conditions are met, multiply `final_damage` by 2 and set `feedback_label = "CRITICAL HIT!!"`.
- In `ui/battle_view.py`, render the critical label with a bold yellow flash (use `ColorPair.HIGHLIGHT` with `curses.A_BOLD | curses.A_REVERSE`).
- The crit threshold should respect `SWIFT FINGERS` perk (the perk already widens the speed bonus window, so crits become more achievable with the perk).

### 5. Healing Rooms

Add a `heal` room type (`+`) to the dungeon map. Entering a heal room restores a percentage of max HP and marks the room cleared.

**Implementation:**
- Add `"heal"` to the `RoomKind` literal and `ROOM_LABELS` dict with label `+`.
- In `_pick_room_kind`, give heal rooms a ~10% chance (adjust the roll thresholds).
- In `main.py`'s room-enter logic: if `room.kind == "heal"`, restore `25%` of `player.max_hp` (clamped to `max_hp`), mark cleared, and show a status message.
- This creates a strategic map-routing decision: fight for progression vs. detour for healing.

### 6. Word Difficulty Scaling

As the player progresses deeper, the effective word tier for each move increases, so even weak moves start pulling harder words on later floors.

**Implementation:**
- In `WordAssigner.assign_word`, accept a `floor_bonus: int` parameter.
- Compute effective tier as `base_tier + floor_bonus` where `floor_bonus = floor_number // 3` (so floors 1-2 = +0, floors 3-5 = +1, floors 6+ = +2), clamped to max tier 3.
- Pass `game_state.floor` into the word assignment call from `battle.py`.
- This means late-game `SLASH` (low power) might pull tier 2 words instead of tier 1, keeping pressure high.


