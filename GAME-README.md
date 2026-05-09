# GAME-README

## How To Play

```bash
python main.py
```

The terminal will auto-resize to 42×120. Use a real terminal (Terminal.app, iTerm2), not an IDE output pane.

## Controls

| Screen | Key | Action |
|--------|-----|--------|
| Dungeon map | ← → ↑ ↓ | Move cursor between connected rooms |
| Dungeon map | Enter | Move to cursor room / advance floor |
| Dungeon map | H | Open combat guide |
| Dungeon map | Q | Quit to exit summary |
| Main menu | ↑ ↓ | Navigate menu options |
| Main menu | Enter | Select menu option (New/Continue/Leaderboard/Quit) |
| Battle | ↑ ↓ ← → | Navigate move menu |
| Battle | Enter | Confirm move / submit typed word |
| Battle | A-Z | Type letters for the current word |
| Battle | Backspace | Delete last typed letter |
| Shop / Campfire | ↑ ↓ | Select an option |
| Shop / Campfire | Enter | Buy, leave, or confirm |
| Victory rewards | ← → | Select a reward card |
| Victory rewards | Enter | Confirm selected reward |
| Floor results | Any key | Return to menu / continue |

## Game Systems

### Dungeon Map
- Use **arrow keys** to move a cursor between connected rooms on the map.
- The cursor room is highlighted with a **reverse-video box** and shows info at the bottom.
- Press **Enter** to move your character to the cursor room (must be adjacent).
- A **first-person corridor animation** plays when entering a room.
- Room types:
  - `[@]` YOU — your current position
  - `[>]` Cursor — the room you're targeting
  - `[E]` Enemy — triggers a battle (shows enemy name below)
  - `[B]` Boss — appears every 3rd floor (harder enemy, red)
  - `[?]` Unknown — reveals from a weighted pool (enemy, loot, shrine, heal, trap, elite)
  - `[!]` Loot — grants a perk choice
  - `[+]` Heal — restores 25% of max HP (green)
  - `[~]` Campfire — choose: **Rest** (heal 30%) or **Sharpen** (upgrade a move)
  - `[★]` Elite — harder enemy (1.5× HP, 1.2× attack), guaranteed perk on victory
  - `[$]` Shrine — choose: **Sacrifice** (lose 20% HP for a perk), **Dark Bargain** (take a curse for a perk), or **Leave**
  - `[.]` Cleared — already visited
- Clear all enemies + elites to advance to the next floor (press Enter anywhere).
- **Perk draft** appears after clearing a floor and when entering `!` (loot) rooms — pick 1 of 3.
- Current perks are shown in the top-right of the dungeon map.

### Battle System
1. **Enemy intent** — the enemy's next move is shown before your turn: `"Enemy is charging GRAVE CHILL [ICE] (HEAVY)..."`. Use this to decide your move!
2. **Select a move** — each move has a power level, **element type**, and **word difficulty**:
   - `SLASH [PHYS]` — Physical, power 8 — **short tier-1 words** (combo builder, 2 poise)
   - `FIREBALL [FIRE]` — Fire, power 12 — **long tier 2-3 words** (high risk/reward, 1 poise)
   - `SHIELD [HOLY]` — Holy, power 6 — **medium tier 1-2 words** (defensive timing, 0 poise / 1 on block)
   - `FEINT [PHYS]` — Physical, power 7 — **medium tier-2 words** (interrupt enemy, 3 poise)
3. **Type the word** — a word appears centered on screen. Type it accurately and fast.
4. **Damage is calculated** from your typing speed and accuracy, modified by:
   - **Critical hit** — perfect accuracy + very fast typing = 1.5× damage
   - **Combo bonus** — consecutive clean words stack +10% per combo (max 3)
   - **Exposed** — after stagger or FEINT, next hit deals +25-30% bonus damage
5. **Poise/Stagger** — every enemy has a Poise meter. Dealing poise damage fills it. When full, the enemy is **STAGGERED**: skip counterattack, next hit gets +30% bonus + ignores defense.
6. **Bounty** — each battle has an optional objective (e.g., "Use 3 different moves") for bonus gold.
7. **Enemy counterattacks** using the telegraphed move — then you pick your next move.
8. **Win** = return to map. **Lose** = game over (permadeath).

### SHIELD Defensive Timing
SHIELD is more than just a weak attack — it's a **defensive timing tool**:
- **Type before the enemy telegraph expires** → block 50% of incoming damage
- **Type perfectly AND fast** → also reflect 25% of blocked damage back at the enemy
- **Type too slowly** → no block, just deals normal holy damage
- Moves with no telegraph time (0s) cannot be blocked

### FEINT Interrupt
FEINT is the 4th move — a **proactive control tool**:
- **Type before the enemy telegraph expires** → cancel the enemy's counterattack entirely
- **Type perfectly AND fast** → also apply **Exposed** to the enemy (next hit deals +25% damage)
- Use FEINT to prevent dangerous attacks and set up big follow-up hits

### Enemy Archetypes & Poise
Press **H** on the dungeon map for the full combat guide.

- GOBLIN — Poise 6 — *Punishes slow typing* (+30% damage if you type slower than 1 char/sec)
- SKELETON — Poise 10 — *Bone armor* (absorbs first 5 damage each turn)
- ORC — Poise 8 — *Charges up* (+2 damage each consecutive turn)
- DARK_WIZARD — Poise 12 — *Alternates elements* (switches between dark and fire moves)

**Phase Breaks**: Elites and bosses shift behavior at 50% HP (increased armor, damage, or penalties).

### Room Affixes
~40% of enemy rooms have a modifier shown on the map:
- **Ambush** — enemy starts with +1 poise
- **Calm Air** — first typo won't break combo
- **Cracked Ground** — telegraphs are 1s shorter, +25% gold
- **Echo Chamber** — quickstep max increased by 1
- **Blessed** — first SHIELD gets guaranteed block

### Typing Mechanics
- Letters are displayed centered with wide spacing
- Current letter has a highlighted reverse-video cursor
- Typed letters turn yellow (correct) or red (incorrect)
- Progress bar and live timer show below the word
- Backspace works; extra letters after the word is full are ignored

### Perks
11 perks are available (pick 1 of 3 when offered):
- **SWIFT FINGERS** — speed bonus threshold +20%
- **IRON WILL** — survive one fatal hit per floor at 1 HP
- **VOCABULARY+** — unlock tier-3 words for stronger attacks
- **FOCUS** — minimum accuracy multiplier raised to 0.8
- **ADRENALINE** — double the first speed multiplier each battle
- **RIPOSTE** — SHIELD reflects 50% of blocked damage (instead of 25%)
- **COMBO BANK** — first combo drop each battle is forgiven
- **GLASS CANNON** — +40% damage dealt, but -20% max HP
- **BREAKER** — perfect+fast typing adds +1 extra poise damage
- **SECOND WIND** — first heal or campfire each floor also removes a curse
- **BERSERKER** — below 30% HP, speed bonus threshold increased

### Boss Rewards
After defeating a boss (every 3rd floor), choose one:
- **Rare Perk** — stronger version of a normal perk (SWIFT FINGERS+, IRON WILL+, FOCUS+)
- **Full Heal** — restore HP to maximum

### Post-Battle Rewards
After ~35% of regular victories, pick 1 of 2 quick rewards:
- **Quick Heal** — restore 10% HP
- **Empower** — next battle's first move gets 1.5× speed bonus
- **Score Bonus** — +200 bonus score

### Campfire Upgrades
At campfire rooms, choosing **Sharpen** lets you pick one:
- **SHARP BLADE** — SLASH gains +2 power
- **INFERNO** — FIREBALL gains +10% crit bonus
- **HOLY WARD** — SHIELD reflects damage back

### Curses
Acquired from shrine **Dark Bargain**:
- **HARDER FIRST WORD** — first word each battle is tier 3
- **WEAKER HEALS** — healing effects halved
- **FRAGILE COMBO** — combo resets unless perfect speed

### Score Screen
On death or quit, a full run summary shows:
- Cause of death, floor reached, enemies defeated, total damage
- Average WPM, highest combo, crit count, words typed
- Enemies slain by type, perks collected, move upgrades, curses taken
- Final score (weighted formula)

### Leaderboard
- Top 10 high scores saved locally to `leaderboard.json`
- Each entry shows: score, floor, level, cause of death, date
- Access from the main menu via the **LEADERBOARD** option

### UI Playtest Checklist
- Visit a shop room and confirm the item cards plus **LEAVE SHOP** sit near the vertical center of the terminal.
- Visit a campfire room and confirm both the Rest/Sharpen cards and the Sharpen upgrade cards are vertically centered below the fire art.
- Win a regular battle that offers **VICTORY BONUS** and confirm the reward title, cards, and controls are centered as one group.
- Clear a floor or die and confirm the floor results summary is vertically centered instead of pinned near the top.

### Sound Cues
- Terminal bell (`curses.beep()`) plays on:
  - **Critical hits** — perfect accuracy + fast typing
  - **Combo thresholds** — reaching combo x2 or x3
  - **Stagger** — breaking an enemy's poise meter
  - **Phase break** — elite/boss entering Phase 2

### Progression System
- **No permadeath** — death loses 30% of your gold but keeps all XP and levels
- **Between floors** — you heal 50% of max HP (not full!). Routing for heal/campfire rooms matters
- **On death** — full HP restore so retries are fair
- **XP & Levels** — earn XP from battles (20 per enemy, 30 for elites, 50 for floor clear). Every 100 XP = level up (+5 HP, +1 ATK, +1 DEF)
- **Gold** — earn gold from battles (15 per enemy, +25 elite, +50 boss). Spent at future shops
- **Floor scaling** — enemies get +8% HP and +1 damage per 3 floors
- **Enemy defense** — tougher enemies absorb some of your damage
- **Save/Load** — progress auto-saves after every floor. Use Continue from the main menu to resume
- **Main Menu** — New Game starts fresh (deletes save), Continue loads your progress, Quit exits

## Current Limits

- Skill tree not yet implemented (coming in Phase D)
