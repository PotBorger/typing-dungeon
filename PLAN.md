# PLAN.md — Typing Dungeon Roguelike

> This is the single source of truth for what's done, what's next, and where we're headed.  
> Updated every session. The agent reads this file first.

---

## Status at a Glance

```
Tests: 172/172 passing
Game:  Dungeon → Battle → Dungeon loop working
Floor: Multi-floor progression working
Perks: Selection screen wired (after floor clear + item rooms)
Score: Death/quit screen with full stats + score formula + build recap
Map:   Campfire, Elite, Shrine rooms + better unknown pool + room affixes
Save:  JSON save/load + main menu + progression
Tact:  Enemy intent, SHIELD block/reflect, FEINT interrupt, move typing profiles
Arch:  Enemy archetypes (Goblin/Skeleton/Orc/Wizard unique behaviors)
Board: Leaderboard (top 10 local high scores)
Sound: Terminal bell on crit/combo/stagger/phase-break
Poise: Poise/Stagger system replaces type effectiveness
FEINT: 4th player move — cancel enemy attacks, set up exposed
Bounty: Per-battle optional objectives for bonus gold
Affix: Room affixes modify battle conditions
Phase: Elite/Boss phase breaks at 50% HP
Shop:  Gold shop room with relics, consumables, upgrades
Tempo: Adaptive tempo system (CALM/STEADY/FRENZY)
Debuf: Enemy typing debuffs (MIRROR/FOG/SNARE/HEX/FROST)
Inter: Enhanced SHIELD interrupt for interruptible moves
Ritl:  Boss multi-word ritual sequences
Trans: Transition screen centering fixed
```

| System | Status |
|--------|--------|
| Renderer + color pairs | ✅ Done |
| GameState + perks data | ✅ Done |
| Damage formula + type effectiveness | ✅ Done |
| Word engine (tiers, themes, floor scaling) | ✅ Done |
| Typing input (buffer, timing, accuracy) | ✅ Done |
| Enemy definitions (4 enemies, element types, 12-line sprites) | ✅ Done |
| Move definitions (element types, telegraph times) | ✅ Done |
| Battle system (type chart, combo, crits, centered UI) | ✅ Done |
| Dungeon map (ASCII art rooms, themed borders, dotted paths) | ✅ Done |
| Room transition (first-person corridor animation) | ✅ Done |
| Type guide screen (H key) | ✅ Done |
| Heal rooms (+25% HP) | ✅ Done |
| Perk selection screen | ✅ Done |
| Score / death screen | ✅ Done |
| Wire floor_bonus + theme_pool into battle | ✅ Done |
| Campfire rooms (Rest/Sharpen choice) | ✅ Done |
| Elite rooms (1.5× HP, guaranteed perk) | ✅ Done |
| Shrine rooms (Sacrifice/Dark Bargain/Leave) | ✅ Done |
| Better unknown rooms (weighted pool) | ✅ Done |
| Curse system (3 curses on GameState) | ✅ Done |
| Move upgrades (3 sharpening options) | ✅ Done |
| Save/Load + progression (XP, gold, level) | ✅ Done |
| Main menu (New Game / Continue / Quit) | ✅ Done |
| Death → restart floor (no permadeath) | ✅ Done |
| Enemy intent display (pre-announced moves) | ✅ Done |
| SHIELD as defensive timing tool (block/reflect) | ✅ Done |
| Move typing profiles (SLASH=T1, FIREBALL=T2-3, SHIELD=T1-2) | ✅ Done |
| 6 new perks (Riposte, Combo Bank, Glass Cannon, etc.) | ✅ Done |
| Boss floor rewards (rare perk OR full heal) | ✅ Done |
| Post-battle micro-rewards (35% chance) | ✅ Done |
| SECOND WIND curse removal on heal/campfire | ✅ Done |
| Enemy archetypes (Goblin/Skeleton/Orc/Wizard) | ✅ Done |
| Run summary with full build recap | ✅ Done |
| Leaderboard (top 10 local high scores) | ✅ Done |
| Sound cues (terminal bell) | ✅ Done |
| FEINT — 4th player move | ✅ Done |
| Poise/Stagger system (replaces type effectiveness) | ✅ Done |
| BREAKER perk (replaces ELEMENTAL_ATTUNE) | ✅ Done |
| Battle Bounties (per-fight objectives) | ✅ Done |
| Room Affixes (battle modifiers on map) | ✅ Done |
| Elite/Boss Phase Breaks (50% HP shift) | ✅ Done |
| Gold Shop + Relics (consumables, upgrades, 4 relics) | ✅ Done |
| Boss Multi-Word Rituals (multi-word sequences) | ✅ Done |
| Adaptive Tempo System (CALM/STEADY/FRENZY) | ✅ Done |
| Enemy Typing Debuffs (MIRROR/FOG/SNARE/HEX/FROST) | ✅ Done |
| Enhanced SHIELD Interrupts (interruptible moves) | ✅ Done |
| Room Transition Screen Fix (centering) | ✅ Done |

---

## Build Order (what to do next)

Work top to bottom. Don't skip ahead.

### Phase 1 — Complete the Core Loop ✅ DONE

#### 1.1 Perk Selection Screen ✅
- [x] Show 3 random perks, pick 1, after clearing a floor and on `!` rooms
- [x] No duplicate perks in a single draft
- [x] Show current perks on the dungeon map (small panel)
- [x] Wire the 5 existing perks into gameplay

#### 1.2 Score / Death Screen ✅
- [x] On death: show floors reached, enemies defeated, total damage, average WPM, highest combo, crit count, perks collected, cause of death
- [x] Score formula = weighted combination of above
- [x] `test_score_calculation` — mandatory test (43 total)
- [x] Replace the placeholder exit summary in `main.py`

#### 1.3 Wire Remaining Mechanics ✅
- [x] Pass `floor_bonus` (floor // 3) from `battle.py` → `WordAssigner.assign_word`
- [x] Pass `theme_pool` (enemy's theme_words) from battle → word assigner
- [x] Show current perks in dungeon UI
- [x] Track highest_combo, crit_count, cause_of_death in RunStats

---

### Phase 2 — Map Tension (route decisions matter) ✅ DONE

These make the dungeon feel like a real roguelike, not just a corridor.

#### 2.1 Campfire Rooms (replace plain heal) ✅
- [x] Add `"campfire"` room kind with label `~`
- [x] On entry, player chooses: **Rest** (heal 30%) OR **Sharpen** (upgrade a move for the run)
- [x] Move upgrades: SLASH +2 power, FIREBALL +crit bonus, SHIELD reflects damage
- [x] Makes HP a resource, not a free refill

#### 2.2 Elite Rooms ✅
- [x] Add `"elite"` room kind with label `★`
- [x] Harder enemy variant (1.5× HP, 1.2× attack)
- [x] Guaranteed perk draft on victory (better perks than normal)
- [x] ~10% chance in `_pick_room_kind`

#### 2.3 Shrine / Curse Rooms ✅
- [x] Add `"shrine"` room kind with label `$`
- [x] Offer a trade: lose 20% HP for a perk, OR take a curse for a rare perk, OR skip
- [x] Curses: harder first word, weaker heals, combo resets easier
- [x] Store curses on `GameState` like perks (`curses_active` dict)

#### 2.4 Better Unknown Rooms ✅
- [x] `?` rooms draw from a weighted pool instead of just enemy/item:
  - 40% enemy, 20% treasure/perk, 15% shrine, 10% heal, 10% trap (take damage), 5% elite

### Phase A — Save/Load + Persistent Player ✅ DONE

#### A.1 Save System ✅
- [x] `game/save.py` — save/load GameState to `save.json`
- [x] Auto-save after every floor clear
- [x] Save on quit, save on death
- [x] `has_save()`, `delete_save()`, `save_info()` helpers

#### A.2 Persistent Progression ✅
- [x] `PlayerState.level` with stat scaling (+5 HP, +1 ATK, +1 DEF per level)
- [x] XP system: 100 XP per level, `grant_xp()` with auto level-up
- [x] Gold system: earned from battles, 30% lost on death
- [x] `GameState.xp`, `gold`, `total_xp`, `total_gold_earned`, `worlds_unlocked`, `current_world`, `skills`

#### A.3 Main Menu ✅
- [x] `ui/menu_view.py` — New Game / Continue / Quit
- [x] Continue loads from `save.json`, New Game deletes save
- [x] Menu loop wraps game loop — returns to menu after quit

#### A.4 No Permadeath ✅
- [x] Death → lose 30% gold, keep XP, restart current floor
- [x] Score screen shows XP earned, gold earned/lost, level
- [x] "DEFEATED" + "You can try this floor again" instead of "YOU HAVE FALLEN"
- [x] Curses clear each floor (temporary, not permanent)

---

### Phase 3 — Tactical Battles (every turn is a decision) ✅ DONE

#### 3.1 Enemy Intent Display ✅
- [x] Each turn, show the enemy's next move name + type + whether it's heavy/fast
- [x] Add `last_announced_move` to `BattleState`, picked at start of player's turn
- [x] Display in battle UI: `"Enemy is charging GRAVE CHILL [ICE] (HEAVY)..."`

#### 3.2 SHIELD as a Defensive Timing Tool ✅
- [x] If SHIELD word is typed before the enemy telegraph expires: block/reduce incoming damage by 50%
- [x] If typed perfectly + fast: reflect 25% of blocked damage back
- [x] If typed late: just deals its normal low holy damage
- [x] This makes SHIELD a real choice vs always picking FIREBALL

#### 3.3 Move Typing Profiles ✅
- [x] SLASH: always pulls tier 1 (short easy words) — reliable combo builder
- [x] FIREBALL: always pulls tier 2-3 (long hard words) — high risk high reward
- [x] SHIELD: always pulls tier 1-2 (medium) — defensive timing window
- [x] `Move.word_tiers` field + `allowed_tiers` param in `WordAssigner.assign_word`

---

### Phase 4 — Build Depth (runs feel different) ✅ DONE

#### 4.1 New Build-Defining Perks (add 6) ✅
- [x] **RIPOSTE** — SHIELD reflects 50% if finished before telegraph
- [x] **COMBO BANK** — first combo drop each battle is forgiven
- [x] **GLASS CANNON** — +40% damage, -20% max HP (derived from level+perks)
- [x] **ELEMENTAL ATTUNE** — super-effective hits gain lower crit threshold
- [x] **SECOND WIND** — first heal/campfire each floor also removes a curse
- [x] **BERSERKER** — below 30% HP, speed bonus threshold increased

#### 4.2 Boss Floor Rewards ✅
- [x] After boss kill: offer a rare perk OR full heal (not both)
- [x] 3 rare perks: SWIFT FINGERS+ (1.4×), IRON WILL+ (2 saves), FOCUS+ (0.9 min)
- [x] `game/rewards.py` + `ui/reward_view.py` for reward choice screen

#### 4.3 Post-Battle Micro-Rewards ✅
- [x] 35% chance after regular (non-boss, non-elite) victories
- [x] Pick 1 of 2: Quick Heal (10%) / Empower next first move (1.5×) / Score Bonus (+200)

---

### Phase 5 — Polish ✅ DONE

#### 5.1 Enemy Archetypes ✅
- [x] Goblin punishes slow typing (+30% enemy damage when player types >1 char/sec)
- [x] Skeleton has bone armor (absorbs first 5 damage per turn)
- [x] Orc charges (+2 enemy damage per consecutive turn)
- [x] Dark Wizard alternates between dark and fire moves

#### 5.2 Run Summary ✅
- [x] RunHistory dataclass tracks perks collected, move upgrades, curses taken, enemies by type, timeline events
- [x] Score/death screen shows full build recap: enemies slain by type, perks, upgrades, curses
- [x] History persists through save/load

#### 5.3 Leaderboard ✅
- [x] `game/leaderboard.py` with JSON save/load, top 10 entries
- [x] Each entry: score, floor, level, cause_of_death, date
- [x] `ui/leaderboard_view.py` — table view accessible from main menu
- [x] Scores recorded on death and quit

#### 5.4 Sound Cues ✅
- [x] `pending_audio_cues` list on BattleState for semantic sound events
- [x] `curses.beep()` on crit hits, combo thresholds (x2+), super-effective hits
- [x] Cues consumed in main.py after battle event handling

---

### Phase 6 — Typing Feel + Deeper Loop

> **Goal**: Make typing feel like MonkeyType-smooth flow, then add mechanics that make runs replayable and gold meaningful.

#### 6.1 Battle Tick (non-blocking input) ✅
- [x] During battle, set `stdscr.timeout(50)` so the UI can animate without waiting for input
- [x] `read_key()` returns `unknown` on `-1` (timeout); battle handler ignores it
- [x] Reset to blocking mode outside battle/menu
- [x] This enables: telegraph bar animation, cursor pulse, auto-submit grace timer, crit pace pulse

#### 6.2 MonkeyType-style Word Rendering ✅
- [x] Replace spaced-out letters with a single contiguous word (`blade`)
- [x] Remove decorative brackets `[ ]` around the word
- [x] Consistent spacing = 1 regardless of word length
- [x] Per-letter coloring: correct=yellow, incorrect=red bold, current=reverse, pending=dim
- [x] Cursor: pulsing caret below current character (alternates ^ and _)
- [x] Drop the separate progress bar — the colored word IS the progress indicator
- [x] Move WPM/accuracy to one compact line above the word: `SLASH  ·  74 WPM  ·  96%  ·  x2`

#### 6.3 Telegraph Timer Bar ✅
- [x] Show enemy's telegraphed move as a draining bar during typing phase
- [x] `METEOR [FIRE]  [########------] 1.8s`
- [x] Color shifts: safe=green/cyan → warning=yellow → danger=red (final 25%)
- [x] Bar drains based on elapsed time vs `telegraph_time`
- [x] Makes SHIELD timing mechanic visually legible

#### 6.4 Auto-Submit with Repair Grace ✅
- [x] When word is fully typed (even with errors), start a 300ms grace timer via `filled_at`
- [x] If no Backspace during grace window → auto-submit
- [x] Backspace during grace → cancel timer (clears `filled_at`), allow repair
- [x] Enter still submits immediately
- [x] Eliminates the "FIX ERRORS + Enter" friction for imperfect words

#### 6.5 Keystroke Feedback Polish ✅
- [x] Just-typed correct character: bold+underline
- [x] Cursor character: pulsing caret (alternates every 200ms via battle tick)
- [x] "CRIT PACE" becomes a pulsing green label (toggles bold on tick)
- [x] Clean, minimal typing panel: only word + stats + telegraph bar

#### 6.6 Expand Word Bank ✅
- [x] Tier 1: expanded from 39 → 158 words (4-6 chars, dungeon/fantasy themed)
- [x] Tier 2: expanded from 46 → 160 words (6-8 chars)
- [x] Tier 3: expanded from 40 → 135 words (9-14 chars, includes longer challenging words)
- [x] Added cross-battle cooldown: `recent_words` deque of last 25 words avoids repeats

#### 6.7 Rush Chains → Quickstep Rush (rework) ✅ → ⚔️ REWORK PENDING
- [x] ~~Original: same-move chain up to 3 words~~ (implemented, will be reworked in 7.1)
- [x] Rush chain fields on BattleState, audio cue, UI indicator
- **Rework planned in Phase 7** — rush will return to move_select instead of auto-assigning same move

#### 6.8 Gold Shop + Relics (give gold a purpose) ✅
- [x] Add `"shop"` room type with label `S`, 1 per floor guaranteed
- [x] 3 items per shop: 1 consumable, 1 upgrade, 1 relic
- [x] **Consumables**: Heal 25% (30g), Remove curse (50g), Reroll next reward (20g)
- [x] **Permanent run upgrades**: +2 SLASH power (60g), +1 SHIELD block (60g), FIREBALL burn chance (75g)
- [x] **Passive relics**:
  - EMBER ORB (80g) — every 5 correct letters deals 3 fire damage passively
  - BONE TURRET (100g) — on combo 3+, auto-hit enemy for 5 each turn
  - HOLY LANTERN (70g) — first mistake each battle doesn't break combo
  - CLOCKWORK DAGGER (90g) — every perfect word fires a bonus 4 physical hit
- [x] `entities/relics.py`, `entities/shop.py`, `game/relics.py`, `game/shop.py`, `ui/shop_view.py`

#### 6.9 Boss Multi-Word Rituals ✅
- [x] Boss turns can require a 2-3 word sequence instead of one word
- [x] SHIELD/FEINT on ritualed moves triggers multi-word typing
- [x] Ritual segments advance one at a time, same TypingBuffer lifecycle
- [x] METEOR requires `ashen` → `sigil`
- [x] Render: shows RITUAL progress in typing panel stats

#### 6.10 Adaptive Tempo System ✅
- [x] Track rolling average WPM over last 5 words
- [x] 3 visible tempo bands:
  - **CALM** (WPM < 30): expand word tier down, +15% enemy telegraph time
  - **STEADY** (WPM 30-60): neutral
  - **FRENZY** (WPM > 60): expand word tier up, -15% telegraph time, +15% gold
- [x] Display tempo band in battle UI command panel
- [x] Shared `_effective_enemy_telegraph()` helper for all telegraph timing

#### 6.11 Enemy Typing Debuffs (deterministic, fair) ✅
- [x] Enemy moves inflict debuffs on the NEXT word via `next_word_debuff` field:
  - **MIRROR** — word is displayed reversed
  - **FOG** — one letter hidden until cursor reaches it
  - **SNARE** — each backspace adds +0.3s time penalty
  - **HEX** — combo breaks unless word is perfect
  - **FROST** — crit threshold raised from 6.0 to 9.0
- [x] Debuffs telegraphed in enemy intent display and command panel
- [x] SHIELD block cancels pending debuff
- [x] One debuff per word, max 1 active at a time

#### 6.12 Interrupt Turns (expanded defense) ✅
- [x] Enemy moves marked `interruptible=True` on Move dataclass
- [x] If SHIELD completes before telegraph on interruptible move:
  - Cancel pending debuff
  - Reduce damage by 75% (instead of 50%)
  - Perfect+fast → stun enemy for 1 turn
- [x] Enemy stun: skip next counterattack, decrement counter

---

### Phase 7 — Move Variety (stop single-move spam)

> **Goal**: Make every move feel like the right choice on certain turns. The player should *want* to rotate moves, not be forced. Three interlocking systems, built in order.

#### 7.1 Quickstep Rush (rework 6.7) ✅
Rework rush chains so speed rewards **sequencing**, not spamming.
- [x] Perfect+fast word → skip enemy counterattack, but **return to move_select** (not auto-assign same move)
- [x] Repeating the same move during a quickstep **ends the quickstep immediately** (enemy counterattacks)
- [x] Picking a **different** move keeps the quickstep going (up to 3 actions)
- [x] Rename `rush_chain_count` → `quickstep_count`, add `last_used_move_name: str` to BattleState
- [x] UI: show `QUICKSTEP! Pick a different move for bonus action` in command panel (bold green)
- [x] Audio cue: reuse `rush_chain` cue
- [x] Chain break shows `"Chain broken!"` in status line

**Player guidance (in-game):**
- Command panel shows bold green `"QUICKSTEP x{n} ▶▶ — Switch moves for bonus action!"` when quickstep active
- If player picks the same move: `"Chain broken! Type the word for SLASH."`
- First battle of a run: status line hint `"Tip: Rotate moves for bonus turns and easier words!"`

#### 7.2 Move Synergy Ring ✅
Each move **primes** the next different move with a visible bonus.
- [x] SLASH → primes FIREBALL: `"PRIMED: easier words!"` — override `word_tiers` to `(1, 2)`
- [x] FIREBALL → primes SHIELD: `"PRIMED: +3s block window!"` — `shield_telegraph_bonus = 3.0`
- [x] SHIELD → primes SLASH: `"PRIMED: +1 combo!"` — auto-increment combo before damage
- [x] Add `primed_move: str | None` and `primed_bonus: str | None` to BattleState
- [x] Primed bonus is consumed on use, cleared if a non-matching move is picked
- [x] Synergy ring always sets prime after each move (for the next different move target)

**Player guidance (in-game):**
- Move select grid shows primed move with `*PRIMED` suffix and `ColorPair.HP_FILL` (green)
- Status line on consumption: `"PRIMED: easier words!"` / `"+3s block window!"` / `"+1 combo!"`
- Non-matching move clears prime silently
- Guide screen (H key): "MOVE SYNERGY" section explaining SLASH→FIREBALL→SHIELD→SLASH ring

#### 7.3 Repetition Escalation (safety net) ✅
Consecutive same-move uses make words harder. Visible before committing.
- [x] Track `same_move_streak: int` and `last_used_move_name: str` on BattleState
- [x] 1st use: normal word tiers
- [x] 2nd consecutive: expand allowed tiers upward by 1 (SLASH `(1,)` → `(1, 2)`)
- [x] 3rd consecutive: expand again (SLASH → `(2,)`) + **no quickstep allowed**
- [x] Switching moves resets streak to 0
- [x] Word tier escalation shown in status line and move grid labels

**Player guidance (in-game):**
- Move grid: `~RPT` (yellow) on 2nd use, `!HARD` (red) on 3rd+
- Status line: `"(repeat — harder words)"` / `"(3rd repeat — hardest words, no quickstep)"`

#### 7.4 In-Game Guidance Summary ✅
All three systems should be obvious without reading docs:
- [x] **First battle hint**: `"Tip: Rotate moves for bonus turns and easier words!"` shown when player_turns_taken==0 and words_typed==0
- [x] **Primed highlight**: `*PRIMED` label on buffed move in 2×2 grid, colored `HP_FILL`
- [x] **Repeat warning**: `~RPT` (2nd use) / `!HARD` (3rd+) on repeated moves, colored `WARNING`
- [x] **Quickstep prompt**: `"QUICKSTEP x{n} — Switch moves!"` in typing panel
- [x] **Guide screen**: Added "MOVE SYNERGY" section explaining SLASH→FIREBALL→SHIELD→SLASH ring
- [x] Status lines show synergy bonus consumed and repeat warnings

---

### Phase 8 — Combat Overhaul (4th move, poise system, battle variety) ✅ DONE

> **Goal**: Replace the generic elemental type chart with skill-based mechanics. Add a 4th player move. Make each battle feel distinct.

#### 8.1 FEINT — 4th Player Move ✅
Replace the disabled RUN with a proactive control move.
- [ ] `FEINT = Move(name="FEINT", power=7, element="physical", word_tiers=(2,))` — medium difficulty, precision move
- [ ] **Interrupt mechanic**: If typed before enemy telegraph expires, **cancel the enemy's counterattack entirely**
- [ ] On **perfect+fast**: also apply **Exposed** to enemy — next hit deals +25% damage
- [ ] **No Quickstep on FEINT** — prevents double turn-skip stacking
- [ ] FEINT excluded from rush/quickstep (like SHIELD), but for different reason: it's the control option, not a chain extender
- [ ] Add to `PLAYER_MOVES`: `(SLASH, FIREBALL, SHIELD, FEINT)` — replaces RUN in the 2×2 grid

**Synergy ring becomes 4-move loop:**
- SLASH → primes FIREBALL (easier words)
- FIREBALL → primes SHIELD (+3s block window)
- SHIELD → primes FEINT (+2s interrupt window)
- FEINT → primes SLASH (+1 combo)

**Move decision matrix:**
| Situation | Best Move |
|-----------|-----------|
| Safe damage, build combo | SLASH |
| Cash in stagger / burst | FIREBALL |
| Enemy charging heavy hit | SHIELD (block/reflect) |
| Cancel enemy attack, setup | FEINT (interrupt) |

#### 8.2 Poise / Stagger System (replaces type effectiveness) ✅
Every enemy has a visible **Poise meter**. Moves build poise damage; when poise breaks, the enemy is **Staggered**.
- [ ] Add `poise: int` and `max_poise: int` to `EnemyBattleState`
- [ ] Poise damage per move: SLASH=2, FIREBALL=1, SHIELD=0 (1 on successful block), FEINT=3
- [ ] Perfect+fast typing: +1 bonus poise on any move
- [ ] When `poise >= max_poise`: enemy becomes **Staggered**
  - Skip next counterattack
  - Enemy gains **Exposed**: next hit deals +30% damage (and ignores defense/bone armor once)
  - Reset poise to 0 after stagger resolves
- [ ] Display poise bar in arena (below enemy HP bar): `POISE [####------] 4/10`

**Remove type effectiveness:**
- [ ] Delete `type_effectiveness()` calls from `_handle_typing_phase`
- [ ] Delete `type_effectiveness_label` display logic
- [ ] Keep `element` field on moves/enemies as **flavor labels only** (shown in UI, no gameplay effect)
- [ ] Repurpose ELEMENTAL_ATTUNE perk → **BREAKER**: perfect+fast adds +1 extra poise

**Enemy-specific poise tuning (uses existing archetypes):**
- GOBLIN: `max_poise=6` — low, breaks fast, but recovers 1 poise per turn if player types slowly
- SKELETON: `max_poise=10` — high, but stagger removes bone armor for entire staggered turn
- ORC: `max_poise=8` — stagger clears all charge stacks
- DARK_WIZARD: `max_poise=12` — stagger interrupts channeling / cancels dangerous intent

#### 8.3 Battle Bounties (optional per-fight objectives) ✅
Each battle gets a visible optional objective for bonus rewards.
- [ ] Generate 1 bounty per battle from a filtered pool
- [ ] Display in command panel: `"BOUNTY: Use 3 different moves (+15g)"`
- [ ] Bounty pool:
  - **"Versatile"** — use 3 different moves → +15 gold
  - **"Perfect Block"** — land a SHIELD block → +10 gold
  - **"Breaker"** — stagger the enemy at least once → +10 gold
  - **"Flawless"** — win without using backspace → +20 gold
  - **"Combo Master"** — reach combo x3 → +15 gold
  - **"Interceptor"** — cancel an attack with FEINT → +10 gold
- [ ] Reward applied on victory if bounty completed
- [ ] Track bounty state on `BattleState`: `bounty_key`, `bounty_completed`, `bounty_reward`

#### 8.4 Room Affixes (preview modifiers on dungeon map) ✅
Enemy rooms show a modifier before entering, adding run-level variety.
- [ ] Add `affix: str | None` to room data
- [ ] ~40% of enemy/elite rooms get an affix (rolled during floor generation)
- [ ] Display affix on dungeon map next to room label
- [ ] Affix pool:
  - **"Ambush"** — enemy starts with 1 extra charge/poise, +25% gold reward
  - **"Calm Air"** — first typo each battle doesn't break combo
  - **"Cracked Ground"** — telegraphs -1s shorter, +25% gold reward
  - **"Echo Chamber"** — quickstep max +1 (4 instead of 3)
  - **"Blessed"** — first SHIELD gets guaranteed full block
- [ ] Apply affix effects at battle start / during combat
- [ ] Show affix in battle UI: `"Room Affix: CALM AIR"`

#### 8.5 Elite/Boss Phase Break ✅
Longer fights get a mid-battle shift at 50% HP.
- [ ] Elites and bosses change behavior at 50% HP
- [ ] Visible text: `"DARK WIZARD begins CHANNELING!"` / `"ORC enters RAGE!"`
- [ ] Phase 2 changes (per archetype):
  - GOBLIN elite: double slow-typing punishment
  - SKELETON elite: bone armor increases to 8
  - ORC elite: charge stacks increase by 2 per turn instead of 1
  - DARK_WIZARD boss: all moves gain +3 power, telegraph times -1s
- [ ] Flash effect on phase transition

#### 8.6 Room Transition Screen Fix ✅
- [x] Corridor centering uses screen center (cols // 2) as source of truth
- [x] Perspective lines use matching half-width computation
- [x] All transition screens now centered symmetrically


---

**Suggested build order:**
1. 6.1–6.6: Typing feel (done)
2. 6.7–7.4: Move variety (done)
3. **8.1 FEINT move** → **8.2 Poise/Stagger** → **8.3 Bounties** → **8.4 Affixes** → **8.5 Phase breaks**
4. 6.8 Gold shop + relics (economy)
5. 6.9–6.12: Boss rituals, tempo, debuffs, interrupts (depth)

---

## Completed Work (compact log)

### 2026-04-05

1. **Foundation**: Package scaffold, `ui/renderer.py` (curses setup, colors, boxes, meters), `game/state.py` (GameState, PlayerState, RunStats, Iron Will), `game/damage.py` (speed/accuracy formula + perk modifiers)
2. **Engine**: `engine/words.py` (tiered word lists, no-repeat), `engine/input.py` (KeyEvent, TypingBuffer with timing + accuracy)
3. **Entities**: `entities/moves.py` (player + enemy moves), `entities/enemies.py` (4 enemies + weighted AI), `entities/perks.py` (5 perk definitions)
4. **Battle system**: `game/battle.py` (state machine: move select → type → damage → enemy counter → victory/defeat), `ui/battle_view.py` (knight sprite, enemy sprite, HP bars, move grid, typing panel)
5. **Tests**: 20 pytest checks covering damage, words, input, enemies, perks, battle flow

### 2026-04-06

6. **Dungeon**: `game/dungeon.py` (procedural branching graphs, 5-8 rooms, connectivity BFS), `ui/dungeon_view.py` (centered map, room names/IDs, color-coded types)
7. **Game loop**: `main.py` wired as dungeon → battle → dungeon with floor advancement
8. **Type system**: 6 element types (Physical/Fire/Ice/Dark/Earth/Holy), effectiveness chart (1.5×/0.5×), types on moves + enemies, "super effective!" messages
9. **Type guide**: `ui/guide_view.py` — H key shows full matchup chart
10. **Battle enhancements**: Combo multiplier (+15%/stack), critical hits (2× on fast perfect words), centered typing UI (wide spacing, reverse-video cursor, progress bar)
11. **Dungeon enhancements**: Heal rooms (+25% HP), arrow-cursor navigation, large map layout, first-person corridor transition animation
12. **Word enhancements**: Theme word pools per enemy, floor_bonus parameter for difficulty scaling
13. **Sprites**: 20-line hero knight, 12-line enemies (Goblin/Skeleton/Orc/Dark Wizard)
14. **Move UI**: Centered 2×2 grid, type labels, bold selector, 8-row panel
15. **Bug fixes**: Q-to-quit event kind, floor advancement logic, transition door sizing
16. **Tests**: 41 total (type effectiveness, combo, crits, heal rooms, floor scaling, theme words, telegraph)

### 2026-04-06 (Phase 1)

17. **Custom room transitions**: Rewrote `ui/transition_view.py` — each room type now has a unique themed corridor animation (enemy: flickering torches on stone, boss: shake effect with warning symbols, unknown: drifting fog particles, item: glittering sparkles, heal: warm glow with '+' markers, start: simple entrance text). Shared `_draw_corridor` base with per-room accent callbacks and final ASCII art frames.
18. **Perk selection**: `ui/perk_view.py` (centered card UI with UP/DOWN + ENTER), `_draft_perks` + `_run_perk_selection` in `main.py`, offered after floor clear + item/loot rooms, no duplicates, perk panel on dungeon map
18. **Score screen**: `game/score.py` (weighted formula: floors×500 + enemies×200 + damage×1 + WPM×10 + combo×150 + crits×100 + perks×250), `ui/score_view.py` (full run summary with cause of death, perks, final score), replaced placeholder exit
19. **Run tracking**: Added `highest_combo`, `crit_count`, `cause_of_death` to `RunStats`, tracked in `battle.py` during combat
20. **Word wiring**: `floor_bonus` (floor // 3) and `theme_pool` (enemy theme_words) now passed through `BattleState` → `WordAssigner.assign_word`
21. **Tests**: 43 total (+test_score_calculation, +test_score_zero_typing_time_returns_zero_wpm)
22. **Word list expansion**: Expanded tier1.txt (6→39 words, 4-6 chars), tier2.txt (6→46 words, 6-8 chars), tier3.txt (6→40 words, 9-12 chars). All dungeon/fantasy-themed, no duplicates across files, all ≥4 chars.

### 2026-04-06 (Phase 2)

23. **Campfire rooms**: `"campfire"` room kind with `~` label. Player chooses Rest (heal 30%) or Sharpen (pick a move upgrade). `ui/campfire_view.py` with two-stage selection UI. Three move upgrades: SHARP BLADE (SLASH +2 power), INFERNO (FIREBALL crit bonus), HOLY WARD (SHIELD reflects).
24. **Elite rooms**: `"elite"` room kind with `★` label. `_make_elite_enemy()` creates 1.5× HP / 1.2× attack variants. Guaranteed perk draft on victory. ~10% spawn rate.
25. **Shrine / Curse rooms**: `"shrine"` room kind with `$` label. `ui/shrine_view.py` with three choices: Sacrifice (lose 20% HP → perk), Dark Bargain (take curse → perk), Leave. Three curses: harder first word, weaker heals, fragile combo. Curses stored on `GameState.curses_active`.
26. **Better unknown rooms**: `_resolve_unknown_room()` weighted pool: 40% enemy, 20% item, 15% shrine, 10% heal, 10% trap (10% max HP damage), 5% elite.
27. **Data layer**: `CurseDefinition` and `MoveUpgrade` dataclasses in `entities/perks.py`. Room icons + transition art in `entities/art.py`. `GameState.curses_active` and `move_upgrades` dicts with has/grant methods.
28. **Tests**: 54 total (+11 Phase 2: room labels, generation, elite stats, curse/upgrade tracking, unknown pool coverage, all_rooms_cleared includes elite).

### 2026-04-12 (Phase A)

29. **Save system**: `game/save.py` with `save_game()`, `load_game()`, `has_save()`, `delete_save()`, `save_info()`. JSON format with version field, saves player level/XP/gold/perks/skills/stats.
30. **Persistent progression**: `PlayerState.level` with `stats_for_level()` and `apply_level()`. XP (100/level, auto level-up with stat scaling). Gold (earned from battles, 30% lost on death).
31. **Main menu**: `ui/menu_view.py` with New Game / Continue / Quit. Continue loads save, New Game deletes save. Menu loop wraps the game loop.
32. **No permadeath**: Death restarts current floor, loses 30% gold, keeps all XP/levels. Score screen shows rewards. Curses clear each floor.
33. **Reward constants**: GOLD_PER_ENEMY=15, GOLD_ELITE_BONUS=25, GOLD_BOSS_BONUS=50, XP_PER_ENEMY=20, XP_ELITE_BONUS=30, XP_FLOOR_CLEAR=50.
34. **Tests**: 64 total (+10 Phase A: level scaling, apply_level, grant_xp, grant_gold, lose_gold, curses_clear, save/load roundtrip, missing save, corrupt save).

### 2026-04-14 (Phase 3)

35. **Enemy intent display**: `last_announced_move` on `BattleState`, pre-selected via `_announce_enemy_intent()` at battle start and after each counterattack. UI shows `"Enemy is charging MOVE [TYPE] (HEAVY/FAST)..."` in the command panel with `ColorPair.WARNING`.
36. **SHIELD as defensive timing tool**: If SHIELD word is typed before the enemy's `telegraph_time` expires, 50% of incoming damage is blocked. If also typed perfectly and fast (letters/time ≥ 4.0), 25% of blocked damage is reflected back at the enemy. Late SHIELD just deals normal holy damage. Extracted `_is_perfect_fast()` helper shared with crit logic.
37. **Move typing profiles**: Added `word_tiers` field to `Move` dataclass. SLASH=(1,), FIREBALL=(2,3), SHIELD=(1,2). Added `allowed_tiers` parameter to `WordAssigner.assign_word()` — when provided, overrides the old `word_tier_for_power()` formula. Enemy moves default to `None` (unchanged behavior). Profiles respect `max_tier` cap (VOCABULARY+ perk).
38. **Tests**: 76 total (+12 Phase 3: intent announced at start/during typing/after counterattack, SHIELD blocks before telegraph, SHIELD reflects on perfect+fast, SHIELD no block when late/zero telegraph, SLASH tier 1 only, FIREBALL tier 2-3 only, SHIELD tier 1-2 only, profileless moves unchanged, allowed_tiers respects cap).

### 2026-04-14 (Difficulty Tuning)

39. **Burst damage nerfs**: Speed multiplier capped at 1.8× (was unbounded). Crit threshold raised from 4.0→6.0 chars/sec. Crit multiplier reduced from 2.0×→1.5×. Combo bonus reduced from +15%→+10% per stack, capped at 3 stacks.
40. **FIREBALL nerf**: Power reduced from 16→12. Still uses tier 2-3 words.
41. **Enemy defense matters**: Player damage now reduced by enemy defense (min 1). Goblin DEF 3, Skeleton DEF 6, Orc DEF 9 now meaningfully reduce incoming damage.
42. **Floor scaling**: Enemy HP scales +8% per floor after floor 1. Enemy damage gets +1 every 3 floors.
43. **Healing nerfs**: Heal rooms 25%→15%. Campfire rest 30%→20%. Between-floor heal changed from full HP→50% HP restore. Death still gives full heal.
44. **Combat density**: Enemy room chance increased 35%→45%. Reduced campfire/heal/item chances. More encounters per floor.

### 2026-04-15 (Phase 4)

45. **6 new perks**: RIPOSTE (SHIELD reflects 50% instead of 25%), COMBO BANK (first combo drop per battle forgiven), GLASS CANNON (+40% damage, -20% max HP via derived stats), ELEMENTAL ATTUNE (lower crit threshold on super-effective), SECOND WIND (first heal/campfire each floor removes a curse), BERSERKER (below 30% HP, speed threshold increased).
46. **GLASS_CANNON safety**: Added `recalculate_player_stats()` to derive max_hp from level+perks. Called on grant_perk, grant_xp level-ups, and load_game. Prevents double-application.
47. **Boss floor rewards**: `game/rewards.py` with `draft_boss_reward()` offering a rare perk OR full heal. 3 rare perks: SWIFT FINGERS+ (1.4×), IRON WILL+ (2 saves), FOCUS+ (0.9 min accuracy). `ui/reward_view.py` with 2-card LEFT/RIGHT selection screen. Boss reward replaces normal floor-clear perk on boss floors.
48. **Post-battle micro-rewards**: 35% chance after regular victories. `draft_micro_rewards()` picks 2 of 3: Quick Heal (10%), Empower (1.5× speed on next first move), Score Bonus (+200). `next_battle_empowered` flag on GameState consumed on first move.
49. **SECOND WIND**: `_apply_second_wind()` in main.py wired into heal rooms and campfire rest. `remove_one_curse()` on GameState. `second_wind_used` resets on `advance_floor()`.
50. **Damage formula updates**: BERSERKER stacks with SWIFT_FINGERS (1.2× each). GLASS_CANNON applies 1.4× after base damage. Empowered first move applies 1.5× speed. Rare perks override normal versions (SWIFT FINGERS+ 1.4× instead of 1.2×, FOCUS+ 0.9 instead of 0.8).
51. **Tests**: 90 total (+14 Phase 4: glass cannon HP/level/damage/save, berserker damage, combo bank preserve/zero, second wind curse removal, remove_one_curse, boss reward drafting, micro reward drafting, bonus score, empowered damage).

### 2026-04-17 (Phase 5)

52. **Enemy archetypes**: Goblin punishes slow typing (+30% enemy damage when typing >1 char/sec). Skeleton has bone armor (absorbs first 5 damage per turn). Orc charges (+2 enemy damage per consecutive turn via `enemy_charge_stacks`). Dark Wizard alternates between dark and fire element moves via `player_turns_taken` parity. All archetype logic in `game/battle.py` helpers keyed by `enemy.key`.
53. **Run summary**: `RunHistory` dataclass in `game/state.py` with `TimelineEvent`. Tracks perks_collected, move_upgrades_taken, curses_taken, enemies_defeated_by_key, timeline. Recorded through existing `grant_perk()`, `grant_curse()`, `grant_move_upgrade()`, `record_enemy_defeat()`. Score screen enhanced to show enemies slain by type, perks, upgrades, curses.
54. **Leaderboard**: `game/leaderboard.py` with `LeaderboardEntry`, `load_leaderboard()`, `record_entry()`, `qualifies_for_leaderboard()`. Top 10 entries saved to `leaderboard.json`. `ui/leaderboard_view.py` with table rendering. Accessible from main menu. Scores recorded on death and quit.
55. **Sound cues**: `pending_audio_cues: list[str]` on `BattleState`. Queues "crit", "combo_threshold", "super_effective" events in `_handle_typing_phase()`. Consumed by `main.py` with `curses.beep()`.
56. **Run history persistence**: `save.py` updated to serialize/deserialize `RunHistory`.
57. **Tests**: 110 total (+18 Phase 5: goblin slow penalty, skeleton armor/min, orc charge, wizard alternation, non-archetype no armor, run history perks/curses/upgrades/enemies/timeline, history save/load, leaderboard save/load/truncate/qualifies/corrupt, audio cues crit/super-effective).

### 2026-04-18 (Phase 6.7)

58. **Rush Chains** (superseded by Phase 7): Original same-move rush chains implemented then reworked.

### 2026-04-18 (Phase 7)

59. **Quickstep Rush (7.1)**: Reworked rush chains. Perfect+fast word now returns to move_select (not auto-assign same move). Picking a different move keeps the quickstep chain (up to 3 actions without enemy counterattack). Picking the same move breaks the chain and triggers enemy counterattack immediately. `quickstep_count`, `quickstep_active`, `last_used_move_name` on BattleState.
60. **Move Synergy Ring (7.2)**: SLASH→primes FIREBALL (easier words, tier 1-2), FIREBALL→primes SHIELD (+3s telegraph window via `shield_telegraph_bonus`), SHIELD→primes SLASH (+1 free combo stack). `SYNERGY_RING` constant, `primed_move`/`primed_bonus` fields on BattleState. Prime consumed on use, cleared if different move picked.
61. **Repetition Escalation (7.3)**: `same_move_streak` tracks consecutive same-move uses. 2nd use expands word tiers up by 1 (SLASH (1,)→(1,2)). 3rd+ use shifts all tiers up (SLASH→(2,)) and blocks quickstep. `_escalate_tiers()` helper. Switching moves resets streak.
62. **In-Game Guidance (7.4)**: First-battle hint ("Tip: Rotate moves..."), `*PRIMED` label on buffed move in grid (green), `~RPT`/`!HARD` warnings on repeated moves (yellow), `QUICKSTEP x{n} — Switch moves!` prompt. Guide screen (H key) updated with MOVE SYNERGY section.
63. **Enemy counterattack refactor**: Extracted `_resolve_enemy_counterattack()` from `_handle_typing_phase` for reuse in quickstep-break path. SHIELD telegraph check now uses `shield_telegraph_bonus` for synergy.
64. **Tests**: 133 total (+18 Phase 7: quickstep trigger/break-same/continue-different/break-slow/audio/full-3-move-cycle/break-message, synergy slash-primes-fireball/combo-stack/fireball-primes-shield/easy-words-tier/cleared-on-wrong-move/persists-through-same/synergy-chain, repetition tier-escalation/blocks-quickstep/actual-harder-word, first-battle-hint). Replaced 5 old rush chain tests.
65. **Phase 7 polish**: Chain-break message preserved through move assignment. Quickstep prompt shown in command panel (bold green). Move grid offset adjusted for quickstep row.

### 2026-04-18 (Phase 8)

66. **FEINT move (8.1)**: Added `FEINT = Move(name="FEINT", power=7, element="physical", word_tiers=(2,))` replacing RUN in PLAYER_MOVES. Interrupt mechanic: if typed before enemy telegraph expires, cancel counterattack. Perfect+fast also sets Exposed (+25% next hit). No quickstep on FEINT. Extended synergy ring to 4 moves: SLASH→FIREBALL, FIREBALL→SHIELD, SHIELD→FEINT (+2s interrupt window), FEINT→SLASH (+1 combo).
67. **Poise/Stagger system (8.2)**: Added `max_poise` to `EnemyDefinition` (Goblin=6, Skeleton=10, Orc=8, Dark Wizard=12). `enemy_poise`, `enemy_max_poise`, `enemy_staggered`, `enemy_exposed_bonus`, `stagger_ignore_defense` on BattleState. Poise damage per move: SLASH=2, FIREBALL=1, SHIELD=0 (1 on block), FEINT=3. Perfect+fast=+1. Stagger: skip counterattack, exposed +30%, ignore defense. Removed `type_effectiveness()` calls from battle damage. Repurposed ELEMENTAL_ATTUNE→BREAKER (perfect+fast +1 extra poise). Goblin recovers 1 poise on slow typing. Orc stagger clears charge stacks.
68. **Battle Bounties (8.3)**: `BOUNTY_POOL` with 6 objectives (versatile, perfect_block, breaker, flawless, combo_master, interceptor). Random bounty per battle. Gold rewarded on victory if completed. Tracked via `bounty_key`, `bounty_completed`, `bounty_reward`, `bounty_moves_used`, `bounty_backspace_used` on BattleState. UI shows bounty in command panel with ✓/○ status.
69. **Room Affixes (8.4)**: `ROOM_AFFIXES` tuple with 5 modifiers (Ambush, Calm Air, Cracked Ground, Echo Chamber, Blessed). `affix: str | None` on Room dataclass. ~40% of enemy/elite rooms get an affix during floor generation. Affix passed to `start_battle()` and applied: Ambush=+1 starting poise, Calm Air=first combo drop forgiven, Cracked Ground=-1s telegraph, Echo Chamber=+1 quickstep max, Blessed=first SHIELD guaranteed block. Shown on dungeon map next to room name and in battle command panel.
70. **Phase Breaks (8.5)**: `phase_break_triggered`, `phase_break_hp_threshold` on BattleState. Elites/bosses (HP>80) trigger at 50% HP. Archetype-specific Phase 2 effects: Goblin 1.3→1.6× slow penalty, Skeleton 5→8 bone armor, Orc 1→2 charge stacks per turn, Dark Wizard +3 damage. Flash + audio cue on trigger. UI shows "P2!" on enemy label.
71. **Guide screen overhaul**: Replaced type effectiveness chart with poise/stagger guide, move roles, 4-move synergy ring, enemy poise values.
72. **Tests**: 157 total (+24 Phase 8: FEINT in moves, synergy ring 4 moves, poise damage values, enemy poise values, poise accumulation SLASH/FEINT, poise perfect_fast bonus, stagger on break/skips counterattack/exposes enemy, breaker perk extra poise, FEINT cancels/exposed/no quickstep, orc stagger clears charge, SHIELD→FEINT interrupt bonus, bounty assigned/versatile/combo_master/gold awarded, room affix assigned/ambush, phase break trigger/skeleton armor/goblin punishment).

### 2026-04-19 (Phases 6.8–6.12 + 8.6)

73. **Gold Shop + Relics (6.8)**: `entities/relics.py` (4 relics: EMBER ORB, BONE TURRET, HOLY LANTERN, CLOCKWORK DAGGER), `entities/shop.py` (3 consumables, 3 upgrades). `game/shop.py` (inventory drafting, purchase logic), `game/relics.py` (on_battle_start, on_word_submitted, on_turn_end, should_save_combo). `ui/shop_view.py` (shop screen with buy/leave). Shop room type added to dungeon gen (1 per floor guaranteed). Shop upgrades: WHETSTONE (+2 SLASH power), IRON BUCKLER (SHIELD block bonus), FIRESTARTER (30% FIREBALL burn). Save/load persistence for relics, shop_upgrades, reward_reroll.
74. **Boss Multi-Word Rituals (6.9)**: `ritual_words` field on Move dataclass. METEOR gets `("ashen", "sigil")`. When SHIELD/FEINT used against ritualed enemy move, player types multi-word sequence. Ritual segments advance one at a time, each with its own TypingBuffer. Progress shown in typing panel.
75. **Adaptive Tempo System (6.10)**: `game/tempo.py` with compute_word_wpm, update_recent_wpm, tempo_band, tempo_tier_bias, tempo_telegraph_multiplier. Rolling 5-word WPM average. CALM (<30): expand tiers down, +15% telegraph. FRENZY (>60): expand tiers up, -15% telegraph, +15% gold on victory. Shared `_effective_enemy_telegraph()` helper consolidates all telegraph modifiers.
76. **Enemy Typing Debuffs (6.11)**: `next_word_debuff` field on Move. MIRROR (reverse word), FOG (hide one letter), SNARE (+0.3s per backspace), HEX (combo breaks unless perfect), FROST (crit threshold 9.0). Debuff telegraphed in intent display. SHIELD block cancels pending debuff.
77. **Enhanced SHIELD Interrupts (6.12)**: `interruptible` flag on Move. Interruptible moves: RATTLE, AXE_CLEAVE, HEX, SHADOW_BOLT, METEOR. SHIELD block on interruptible = 75% damage reduction + debuff cancel. Perfect+fast = enemy stunned 1 turn. Enemy stun skips counterattack.
78. **Transition Screen Fix (8.6)**: Corridor centering rewritten to use screen center (cols // 2) as source of truth. Perspective lines use matching half-width computation. Added shop transition with gold sparkle accents.
79. **Word assigner fallback**: Tier exhaustion now falls back to other allowed tiers instead of crashing.
80. **Tests**: 177 total (+20: shop room generation, shop purchase/heal/upgrade/relic, ember orb/clockwork dagger/bone turret/holy lantern triggers, shop save/load, tempo band calm/frenzy/steady/modifier/battle update, debuff mirror/snare, interruptible flag, ritual words, debuff fields).

### 2026-04-20 (UI polish)

81. **Vertical centering pass**: Added `centered_block_top()` to `ui/renderer.py`. Shop item cards + leave option, campfire Rest/Sharpen + upgrade choices, post-battle reward cards, and floor/death results summary now calculate a centered content block instead of using fixed top offsets.
82. **Playtest docs**: Updated `GAME-README.md` controls and UI playtest checklist for shop, campfire, victory reward, and floor results screens.
83. **Verification**: `pytest tests/test_mechanics.py -v` passed with 172 tests. `python -m py_compile ui/renderer.py ui/shop_view.py ui/campfire_view.py ui/reward_view.py ui/score_view.py` passed.
84. **README Week 14**: Added a Week 14 reflection to `README.md` comparing the final product against the original Week 12 proposal and Week 13 plan. Notes that the core terminal typing roguelike was delivered, while strict permadeath and five themed worlds were replaced/postponed in favor of progression, shops, relics, and deeper combat systems.

### 2026-05-09 (Documentation)

85. **Portfolio README rewrite**: Replaced the class-style weekly update in `README.md` with a public-facing project README. The new version explains the current game loop, combat systems, progression features, controls, architecture boundaries, run instructions, testing command, and video link.
86. **Verification**: Re-ran `pytest tests/test_mechanics.py -q` while updating docs; the suite passed with 172 tests.
87. **Terminal setup docs**: Expanded `README.md` so new players can download and launch the project directly from a terminal using `git clone`, `cd typing-dungeon`, and `python3 main.py`, with a fallback note for environments where `python` already points to Python 3.
