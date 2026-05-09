"""Pure battle state machine for typing-based encounters."""

from __future__ import annotations

from dataclasses import dataclass, field
from random import Random
from typing import Literal

from engine.input import KeyEvent, TypingBuffer
from engine.words import WordAssigner
from entities.enemies import EnemyDefinition, choose_enemy_move
from entities.moves import Move, PLAYER_MOVES
from game.damage import calculate_damage
from game.state import GameState
from game.tempo import (
    TempoBand,
    compute_word_wpm,
    update_recent_wpm,
    average_wpm,
    tempo_band,
    tempo_tier_bias,
    tempo_telegraph_multiplier,
)
import game.relics as _relics

# Move synergy ring: using move X primes move Y with a bonus
SYNERGY_RING: dict[str, tuple[str, str]] = {
    "SLASH": ("FIREBALL", "easy_words"),
    "FIREBALL": ("SHIELD", "telegraph_bonus"),
    "SHIELD": ("FEINT", "interrupt_bonus"),
    "FEINT": ("SLASH", "combo_stack"),
}

# Poise damage per player move
POISE_DAMAGE: dict[str, int] = {
    "SLASH": 2,
    "FIREBALL": 1,
    "SHIELD": 0,
    "FEINT": 3,
}

# Battle bounty definitions: key → (description, gold reward)
BOUNTY_POOL: tuple[tuple[str, str, int], ...] = (
    ("versatile", "Use 3 different moves", 15),
    ("perfect_block", "Land a SHIELD block", 10),
    ("breaker_bounty", "Stagger the enemy", 10),
    ("flawless", "Win without backspace", 20),
    ("combo_master", "Reach combo x3", 15),
    ("interceptor", "Cancel attack with FEINT", 10),
)

QUICKSTEP_MAX = 3

BattlePhase = Literal["move_select", "typing", "victory", "defeat"]


@dataclass(slots=True)
class EnemyBattleState:
    """Mutable enemy HP layered on top of a static enemy definition."""

    definition: EnemyDefinition
    hp: int = field(init=False)

    def __post_init__(self) -> None:
        self.hp = self.definition.max_hp

    @property
    def max_hp(self) -> int:
        return self.definition.max_hp

    @property
    def name(self) -> str:
        return self.definition.name

    @property
    def sprite(self) -> str:
        return self.definition.sprite

    @property
    def color(self) -> int:
        return self.definition.color


@dataclass(slots=True)
class BattleState:
    """Battle-only state kept separate from curses rendering code."""

    enemy: EnemyBattleState
    player_moves: tuple[Move, ...] = PLAYER_MOVES
    word_assigner: WordAssigner = field(default_factory=WordAssigner)
    player_word_tier_cap: int = 2
    phase: BattlePhase = "move_select"
    selected_move_index: int = 0
    active_move: Move | None = None
    active_word: str = ""
    typing_buffer: TypingBuffer | None = None
    status_lines: tuple[str, str] = ("", "")
    feedback_label: str = ""
    player_turns_taken: int = 0
    last_player_damage: int = 0
    last_enemy_damage: int = 0
    last_reflected_damage: int = 0
    last_time_taken: float = 0.0
    enemy_last_move: Move | None = None
    combo_count: int = 0
    floor_bonus: int = 0
    theme_pool: tuple[str, ...] | None = None
    last_announced_move: Move | None = None
    shield_blocked: bool = False
    shield_reflected: bool = False
    shield_telegraph_bonus: float = 0.0
    combo_bank_used: bool = False
    quickstep_count: int = 0
    quickstep_active: bool = False
    last_used_move_name: str = ""
    same_move_streak: int = 0
    primed_move: str | None = None
    primed_bonus: str | None = None
    pending_shake: bool = False
    pending_flash: bool = False
    pending_hero_lunge: bool = False
    pending_enemy_lunge: bool = False
    hero_anim_offset_x: int = 0
    hero_anim_offset_y: int = 0
    enemy_anim_offset_x: int = 0
    enemy_anim_offset_y: int = 0
    pending_audio_cues: list[str] = field(default_factory=list)
    enemy_charge_stacks: int = 0
    enemy_armor_absorbed: int = 0
    enemy_poise: int = 0
    enemy_max_poise: int = 0
    enemy_staggered: bool = False
    enemy_exposed_bonus: float = 0.0
    stagger_ignore_defense: bool = False
    feint_interrupt_bonus: float = 0.0
    bounty_key: str = ""
    bounty_desc: str = ""
    bounty_reward: int = 0
    bounty_completed: bool = False
    bounty_moves_used: set[str] = field(default_factory=set)
    bounty_backspace_used: bool = False
    phase_break_triggered: bool = False
    phase_break_hp_threshold: int = 0
    room_affix: str = ""
    enemy_stance: str = ""
    stagger_payoff: str = ""
    skeleton_armor_reduction: int = 0
    orc_charge_frozen_turns: int = 0
    wizard_sealed_turns: int = 0
    goblin_slow_turns: int = 0
    # Tempo system
    recent_wpm: list[float] = field(default_factory=list)
    tempo_band: str = "STEADY"
    # Relic bonus damage this turn
    relic_bonus_damage: int = 0
    # Enemy typing debuffs
    pending_word_debuff: str = ""
    active_word_debuff: str = ""
    fog_hidden_index: int | None = None
    extra_time_penalty: float = 0.0
    # Enemy stun from interrupt
    enemy_stunned_turns: int = 0
    # Boss rituals
    ritual_words: tuple[str, ...] = ()
    ritual_index: int = 0
    ritual_completed: int = 0
    ritual_time_taken: float = 0.0
    ritual_correct_letters: int = 0
    room_kind: str = ""

    @property
    def selected_move(self) -> Move:
        return self.player_moves[self.selected_move_index]


def start_battle(
    game_state: GameState,
    enemy: EnemyDefinition,
    *,
    rng: Random | None = None,
    word_assigner: WordAssigner | None = None,
    room_affix: str = "",
    room_kind: str = "",
) -> BattleState:
    """Create a new battle and attach it to the shared game state."""

    roller = rng or Random()
    assigner = word_assigner or WordAssigner.from_directory(rng=roller)
    assigner.reset_battle()
    battle = BattleState(
        enemy=EnemyBattleState(enemy),
        word_assigner=assigner,
        player_word_tier_cap=3 if game_state.has_perk("vocabulary_plus") else 2,
        status_lines=(f"A wild {enemy.name} appears!", "Choose your move."),
        floor_bonus=game_state.floor // 3,
        theme_pool=enemy.theme_words or None,
    )
    # Floor scaling: enemies get tougher on later floors
    depth = max(0, game_state.floor - 1)
    hp_scale = 1.0 + 0.10 * depth + 0.03 * max(0, depth - 4) + 0.02 * max(0, depth - 9)
    battle.enemy.hp = max(1, int(round(battle.enemy.hp * hp_scale)))
    battle.enemy_max_poise = enemy.max_poise

    # Phase break threshold for elites/bosses
    if enemy.is_boss or battle.enemy.hp > 80:
        battle.phase_break_hp_threshold = battle.enemy.hp // 2

    # Roll a bounty
    bounty = roller.choice(BOUNTY_POOL)
    battle.bounty_key, battle.bounty_desc, battle.bounty_reward = bounty

    # Room kind (for backdrop theming)
    battle.room_kind = room_kind

    # Apply room affix
    battle.room_affix = room_affix
    if room_affix == "Ambush":
        battle.enemy_poise = 1
    elif room_affix == "Calm Air":
        # Handled during combo logic — first combo drop forgiven like combo_bank
        pass
    elif room_affix == "Echo Chamber":
        pass  # quickstep max checked dynamically
    elif room_affix == "Blessed":
        pass  # first SHIELD guaranteed block handled in counterattack

    _relics.on_battle_start(game_state)
    _announce_enemy_intent(battle, rng=roller)
    game_state.phase = "battle"
    game_state.battle = battle
    return battle


def _announce_enemy_intent(battle: BattleState, *, rng: Random | None = None) -> None:
    """Pre-select the enemy's next move so the player can see it."""
    battle.last_announced_move = _archetype_choose_enemy_move(battle, rng=rng)
    _assign_enemy_stance(battle, rng=rng)


def _assign_enemy_stance(battle: BattleState, *, rng: Random | None = None) -> None:
    """Assign a per-turn combat stance based on enemy archetype."""
    roller = rng or Random()
    key = battle.enemy.definition.key
    if key == "goblin":
        battle.enemy_stance = "EVADE" if roller.random() < 0.4 else ""
    elif key == "skeleton":
        battle.enemy_stance = "BRACE" if roller.random() < 0.35 else ""
    elif key == "orc":
        battle.enemy_stance = "RECKLESS" if roller.random() < 0.3 else ""
    elif key == "dark_wizard":
        if roller.random() < 0.35:
            moves = ["SLASH", "FIREBALL", "SHIELD", "FEINT"]
            battle.enemy_stance = f"WARD:{roller.choice(moves)}"
        else:
            battle.enemy_stance = ""
    else:
        battle.enemy_stance = ""


def _effective_enemy_telegraph(battle: BattleState, move: Move | None = None) -> float:
    """Compute the effective telegraph time factoring all modifiers."""
    m = move or battle.last_announced_move
    if m is None or m.telegraph_time <= 0:
        return 0.0
    t = m.telegraph_time
    if battle.room_affix == "Cracked Ground" and t > 1.0:
        t -= 1.0
    if battle.phase_break_triggered and battle.enemy.definition.key == "dark_wizard":
        t = max(1.0, t - 1.0)
    t *= tempo_telegraph_multiplier(battle.tempo_band)  # type: ignore[arg-type]
    return max(0.5, t)


def handle_battle_event(
    game_state: GameState,
    event: KeyEvent,
    *,
    rng: Random | None = None,
) -> BattleState | None:
    """Apply one input event to the active battle, if any."""

    battle = game_state.battle
    if battle is None:
        return None

    if battle.phase == "move_select":
        _handle_move_selection(game_state, battle, event, rng=rng)
        return battle

    if battle.phase == "typing":
        _handle_typing_phase(game_state, battle, event, rng=rng)
        return battle

    if battle.phase in {"victory", "defeat"} and event.kind == "enter":
        finalize_battle(game_state)
        return game_state.battle

    return battle


def finalize_battle(game_state: GameState) -> None:
    """Collapse a finished battle back into the run-level phase."""

    battle = game_state.battle
    if battle is None or battle.phase not in {"victory", "defeat"}:
        return

    # Award bounty gold on victory
    if battle.phase == "victory" and battle.bounty_completed and battle.bounty_reward > 0:
        game_state.grant_gold(battle.bounty_reward)

    game_state.phase = "dungeon" if battle.phase == "victory" else "score"
    game_state.battle = None


def _escalate_tiers(
    base_tiers: tuple[int, ...] | None, streak: int,
) -> tuple[int, ...] | None:
    """Shift word tiers up based on same-move streak."""
    if base_tiers is None or streak < 2:
        return base_tiers
    if streak == 2:
        highest = max(base_tiers)
        extra = min(highest + 1, 3)
        return tuple(sorted(set(base_tiers) | {extra}))
    # streak >= 3: shift everything up by 1
    return tuple(sorted({min(t + 1, 3) for t in base_tiers}))


def _handle_move_selection(
    game_state: GameState,
    battle: BattleState,
    event: KeyEvent,
    *,
    rng: Random | None = None,
) -> None:
    if event.kind == "arrow_left" and battle.selected_move_index % 2 == 1:
        battle.selected_move_index -= 1
        return

    if event.kind == "arrow_right" and battle.selected_move_index % 2 == 0:
        if battle.selected_move_index + 1 < len(battle.player_moves):
            battle.selected_move_index += 1
        return

    if event.kind == "arrow_up" and battle.selected_move_index >= 2:
        battle.selected_move_index -= 2
        return

    if event.kind == "arrow_down" and battle.selected_move_index + 2 < len(battle.player_moves):
        battle.selected_move_index += 2
        return

    if event.kind != "enter":
        return

    move = battle.selected_move
    if move.power <= 0:
        battle.status_lines = ("You cannot run from a locked battle.", "Choose a damaging move.")
        return

    # --- Track same-move streak ---
    if move.name == battle.last_used_move_name:
        battle.same_move_streak += 1
    else:
        battle.same_move_streak = 0

    # --- Quickstep break: same move ends the chain ---
    chain_broken = False
    if battle.quickstep_active and move.name == battle.last_used_move_name:
        battle.quickstep_active = False
        battle.quickstep_count = 0
        chain_broken = True
        _resolve_enemy_counterattack(game_state, battle, rng=rng)
        if battle.phase in {"victory", "defeat"}:
            return

    battle.quickstep_active = False  # consumed for this turn

    # --- Check synergy prime ---
    consumed_bonus: str | None = None
    if battle.primed_move == move.name and battle.primed_bonus is not None:
        consumed_bonus = battle.primed_bonus
    battle.primed_move = None
    battle.primed_bonus = None

    # --- Apply synergy: combo_stack ---
    if consumed_bonus == "combo_stack":
        battle.combo_count += 1

    # --- Apply synergy: telegraph_bonus / interrupt_bonus ---
    battle.shield_telegraph_bonus = 0.0
    battle.feint_interrupt_bonus = 0.0
    if consumed_bonus == "telegraph_bonus":
        battle.shield_telegraph_bonus = 3.0
    elif consumed_bonus == "interrupt_bonus":
        battle.feint_interrupt_bonus = 2.0

    # --- Compute effective word tiers ---
    effective_tiers = move.word_tiers
    if consumed_bonus == "easy_words":
        effective_tiers = (1, 2)
    effective_tiers = _escalate_tiers(effective_tiers, battle.same_move_streak)

    # --- Tempo tier bias: expand allowed tiers instead of replacing ---
    bias = tempo_tier_bias(battle.tempo_band)  # type: ignore[arg-type]
    if bias != 0 and effective_tiers is not None:
        expanded = set(effective_tiers)
        for t in effective_tiers:
            shifted = max(1, min(3, t + bias))
            expanded.add(shifted)
        effective_tiers = tuple(sorted(expanded))

    # --- Bounty tracking: moves used ---
    battle.bounty_moves_used.add(move.name)

    # --- Assign word and enter typing ---
    battle.active_move = move
    battle.last_used_move_name = move.name
    battle.active_word = battle.word_assigner.assign_word(
        move.power,
        max_tier=battle.player_word_tier_cap,
        floor_bonus=battle.floor_bonus,
        theme_pool=battle.theme_pool,
        allowed_tiers=effective_tiers,
    )

    # --- Apply pending debuff to the word ---
    battle.active_word_debuff = ""
    battle.fog_hidden_index = None
    battle.extra_time_penalty = 0.0
    if battle.pending_word_debuff:
        battle.active_word_debuff = battle.pending_word_debuff
        battle.pending_word_debuff = ""
        if battle.active_word_debuff == "MIRROR":
            battle.active_word = battle.active_word[::-1]
        elif battle.active_word_debuff == "FOG":
            roller = rng or Random()
            visible = min(len(battle.active_word) - 1, max(1, len(battle.active_word) // 2))
            battle.fog_hidden_index = roller.randint(visible, len(battle.active_word) - 1)

    # --- Boss ritual: multi-word sequence for ritualed enemy moves ---
    battle.ritual_words = ()
    battle.ritual_index = 0
    battle.ritual_completed = 0
    battle.ritual_time_taken = 0.0
    battle.ritual_correct_letters = 0
    if (
        battle.last_announced_move is not None
        and battle.last_announced_move.ritual_words
        and move.name in ("SHIELD", "FEINT")
    ):
        battle.ritual_words = battle.last_announced_move.ritual_words
        battle.active_word = battle.ritual_words[0]

    battle.typing_buffer = TypingBuffer(battle.active_word)
    battle.phase = "typing"
    battle.feedback_label = ""

    # --- Status line with hints ---
    hint = ""
    if consumed_bonus == "easy_words":
        hint = " PRIMED: easier words!"
    elif consumed_bonus == "telegraph_bonus":
        hint = " PRIMED: +3s block window!"
    elif consumed_bonus == "interrupt_bonus":
        hint = " PRIMED: +2s interrupt window!"
    elif consumed_bonus == "combo_stack":
        hint = " PRIMED: +1 combo!"
    if battle.same_move_streak >= 3:
        hint += " (3rd repeat — hardest words, no quickstep)"
    elif battle.same_move_streak >= 2:
        hint += " (repeat — harder words)"

    line1 = f"Type the word for {move.name}.{hint}"
    if chain_broken:
        line1 = f"Chain broken! {line1}"

    if battle.player_turns_taken == 0 and game_state.stats.words_typed == 0:
        battle.status_lines = (
            "Tip: Rotate moves for bonus turns and easier words!",
            line1,
        )
    else:
        battle.status_lines = (
            line1,
            "Backspace works before you submit.",
        )


def _archetype_choose_enemy_move(battle: BattleState, *, rng: Random | None = None) -> Move:
    """Battle-aware enemy move selection for archetype behaviors."""
    enemy = battle.enemy.definition
    roller = rng or Random()

    if enemy.key == "dark_wizard" and len(enemy.moves) >= 2:
        step = battle.player_turns_taken
        idx = 0 if step % 2 == 0 else 1
        return enemy.moves[idx]

    return choose_enemy_move(enemy, rng=roller)


def _archetype_modify_player_damage(battle: BattleState, player_damage: int) -> int:
    """Apply archetype-specific modifiers to damage dealt TO the enemy."""
    enemy = battle.enemy.definition
    battle.enemy_armor_absorbed = 0

    if enemy.key == "skeleton":
        armor = 8 if battle.phase_break_triggered else 5
        absorbed = min(armor, player_damage - 1) if player_damage > 1 else 0
        battle.enemy_armor_absorbed = absorbed
        player_damage -= absorbed

    return max(1, player_damage)


def _archetype_modify_enemy_damage(
    battle: BattleState, raw_damage: int, typing_time: float, word_length: int,
) -> int:
    """Apply archetype-specific modifiers to damage dealt BY the enemy."""
    enemy = battle.enemy.definition

    if enemy.key == "goblin" and word_length > 0 and typing_time > float(word_length):
        mult = 1.6 if battle.phase_break_triggered else 1.3
        raw_damage = int(raw_damage * mult)

    if enemy.key == "orc":
        charge_per_turn = 2 if battle.phase_break_triggered else 1
        raw_damage += battle.enemy_charge_stacks * charge_per_turn * 2

    if enemy.key == "dark_wizard" and battle.phase_break_triggered:
        raw_damage += 3

    return max(1, raw_damage)


def _is_perfect_fast(word: str, buffer: TypingBuffer) -> bool:
    """Check if a word was typed with 100% accuracy and high speed."""
    return (
        buffer.gross_correct_letters == len(word)
        and buffer.time_taken > 0
        and len(word) / buffer.time_taken >= 6.0
    )


def _handle_typing_phase(
    game_state: GameState,
    battle: BattleState,
    event: KeyEvent,
    *,
    rng: Random | None = None,
) -> None:
    buffer = battle.typing_buffer
    if buffer is None:
        battle.phase = "move_select"
        return

    # Track cursor before input to detect mistype
    prev_cursor = buffer.cursor
    battle.pending_shake = False
    battle.pending_flash = False

    buffer.consume_event(event)

    # Bounty tracking: backspace usage
    if event.kind == "backspace":
        battle.bounty_backspace_used = True
        # SNARE debuff: backspace adds time penalty
        if battle.active_word_debuff == "SNARE":
            battle.extra_time_penalty += 0.3

    # Shake on mistype: cursor advanced but letter is wrong
    if event.kind == "character" and buffer.cursor > prev_cursor:
        idx = buffer.cursor - 1
        if idx < len(buffer.target_word) and buffer.typed_chars[idx].lower() != buffer.target_word[idx]:
            battle.pending_shake = True

    if not buffer.is_submitted:
        return

    # --- Boss ritual: advance to next segment ---
    if battle.ritual_words and battle.ritual_index < len(battle.ritual_words) - 1:
        battle.ritual_time_taken += buffer.time_taken
        battle.ritual_correct_letters += buffer.gross_correct_letters
        battle.ritual_completed += 1
        battle.ritual_index += 1
        next_word = battle.ritual_words[battle.ritual_index]
        battle.active_word = next_word
        battle.typing_buffer = TypingBuffer(next_word)
        battle.status_lines = (
            f"RITUAL {battle.ritual_index}/{len(battle.ritual_words)}",
            f"Type: {next_word}",
        )
        return

    move = battle.active_move
    if move is None:
        battle.phase = "move_select"
        return

    perks = dict(game_state.perks)
    if game_state.has_perk("adrenaline") and battle.player_turns_taken == 0:
        perks["adrenaline_active"] = True
    if game_state.next_battle_empowered and battle.player_turns_taken == 0:
        perks["empowered_first_move"] = True
    if game_state.has_perk("berserker") and game_state.player.hp <= game_state.player.max_hp * 0.3:
        perks["berserker"] = True

    effective_time = buffer.time_taken + battle.extra_time_penalty
    battle.last_time_taken = effective_time

    # Shop upgrade: SLASH power bonus
    effective_power = move.power
    if move.name == "SLASH" and game_state.has_shop_upgrade("shop_slash_power"):
        effective_power += 2

    battle.last_player_damage = calculate_damage(
        base=effective_power,
        word_length=len(battle.active_word),
        time_taken=effective_time,
        correct_letters=buffer.gross_correct_letters,
        perks=perks,
    )

    # FROST debuff: stricter crit/perfect-fast threshold
    crit_threshold = 6.0
    if battle.active_word_debuff == "FROST":
        crit_threshold = 9.0

    perfect_fast = (
        buffer.gross_correct_letters == len(battle.active_word)
        and buffer.time_taken > 0
        and len(battle.active_word) / buffer.time_taken >= crit_threshold
    )
    if perfect_fast:
        battle.last_player_damage = int(battle.last_player_damage * 1.5)

    # Apply exposed bonus from previous FEINT or stagger
    battle.pending_audio_cues = []
    if battle.enemy_exposed_bonus > 0:
        battle.last_player_damage = int(battle.last_player_damage * (1 + battle.enemy_exposed_bonus))
        battle.enemy_exposed_bonus = 0.0

    # Apply enemy stance modifiers
    stance = battle.enemy_stance
    if stance == "EVADE" and not perfect_fast and move.name != "FEINT":
        battle.last_player_damage = int(battle.last_player_damage * 0.7)
    elif stance == "RECKLESS":
        battle.last_player_damage = int(battle.last_player_damage * 1.25)
    elif stance.startswith("WARD:"):
        warded_move = stance[5:]
        if move.name == warded_move:
            battle.last_player_damage = int(battle.last_player_damage * 0.6)

    perfect_accuracy = buffer.gross_correct_letters == len(battle.active_word)
    speed_bonus = battle.last_player_damage > move.power
    combo_success = perfect_accuracy and speed_bonus
    # HEX debuff: combo breaks unless word is perfect
    if battle.active_word_debuff == "HEX" and not perfect_accuracy:
        combo_success = False
    prev_combo = battle.combo_count
    if combo_success:
        battle.combo_count += 1
    else:
        combo_saved = False
        if (
            game_state.has_perk("combo_bank")
            and not battle.combo_bank_used
            and battle.combo_count > 0
        ):
            battle.combo_bank_used = True
            combo_saved = True
        if (
            not combo_saved
            and battle.room_affix == "Calm Air"
            and not battle.combo_bank_used
            and battle.combo_count > 0
        ):
            battle.combo_bank_used = True
            combo_saved = True
        # HOLY LANTERN relic: first mistake doesn't break combo
        if not combo_saved and _relics.should_save_combo(game_state) and battle.combo_count > 0:
            combo_saved = True
        if not combo_saved:
            battle.combo_count = 0
    combo_multiplier = 1.0 + min(3, battle.combo_count) * 0.10
    battle.last_player_damage = int(battle.last_player_damage * combo_multiplier)

    # Audio cue on combo threshold crossings (x2, x3)
    if battle.combo_count >= 2 and prev_combo < battle.combo_count:
        battle.pending_audio_cues.append("combo_threshold")

    # Track run-level stats
    if battle.combo_count > game_state.stats.highest_combo:
        game_state.stats.highest_combo = battle.combo_count
    crit_damage_threshold = move.power * 2
    is_crit = perfect_accuracy and battle.last_player_damage >= crit_damage_threshold
    if is_crit:
        game_state.stats.crit_count += 1
        battle.pending_flash = True
        battle.pending_audio_cues.append("crit")

    # Skeleton archetype: bone armor (skip if stagger_ignore_defense)
    if not battle.stagger_ignore_defense:
        battle.last_player_damage = _archetype_modify_player_damage(battle, battle.last_player_damage)

    # Subtract enemy defense (skip if stagger_ignore_defense)
    if battle.stagger_ignore_defense:
        battle.stagger_ignore_defense = False
    else:
        battle.last_player_damage = max(1, battle.last_player_damage - battle.enemy.definition.defense)

    # --- Relic triggers on word submit ---
    relic_bonus = _relics.on_word_submitted(
        game_state,
        correct_letters=buffer.gross_correct_letters,
        total_letters=len(battle.active_word),
        perfect=perfect_accuracy,
    )
    relic_bonus += _relics.on_turn_end(game_state, battle.combo_count)
    battle.relic_bonus_damage = relic_bonus

    # Shop upgrade: FIREBALL burn chance
    roller = rng or Random()
    if move.name == "FIREBALL" and game_state.has_shop_upgrade("shop_fireball_burn"):
        if roller.random() < 0.3:
            battle.last_player_damage += 3

    battle.feedback_label = _feedback_label(
        base_damage=move.power,
        dealt_damage=battle.last_player_damage,
        correct_letters=buffer.gross_correct_letters,
        total_letters=len(battle.active_word),
    )
    total_damage = battle.last_player_damage + relic_bonus
    battle.enemy.hp = max(0, battle.enemy.hp - total_damage)
    if total_damage > 0:
        battle.pending_hero_lunge = True
    battle.player_turns_taken += 1
    if game_state.next_battle_empowered and battle.player_turns_taken == 1:
        game_state.next_battle_empowered = False
    game_state.record_typed_word(characters=len(battle.active_word), time_taken=buffer.time_taken)
    game_state.record_damage_dealt(total_damage)

    # --- Update tempo ---
    word_wpm = compute_word_wpm(len(battle.active_word), effective_time)
    update_recent_wpm(battle.recent_wpm, word_wpm)
    battle.tempo_band = tempo_band(average_wpm(battle.recent_wpm))

    # --- Consume stagger payoff from previous stagger ---
    if battle.stagger_payoff:
        payoff = battle.stagger_payoff
        if payoff == "PINNED" and move.name == "SLASH":
            battle.goblin_slow_turns = 2
        elif payoff == "SHATTERED" and move.name == "FIREBALL":
            battle.skeleton_armor_reduction += 2
        elif payoff == "WINDED" and move.name in ("SHIELD", "FEINT"):
            battle.orc_charge_frozen_turns = 2
        elif payoff == "SILENCED" and move.name == "FEINT":
            battle.wizard_sealed_turns = 2
        battle.stagger_payoff = ""

    # --- Poise damage ---
    poise_dmg = POISE_DAMAGE.get(move.name, 0)
    if move.name == "SHIELD" and battle.shield_blocked:
        poise_dmg = 1
    # BRACE stance: SLASH/FEINT poise halved, FIREBALL poise doubled
    if battle.enemy_stance == "BRACE":
        if move.name in ("SLASH", "FEINT"):
            poise_dmg = max(0, poise_dmg // 2)
        elif move.name == "FIREBALL":
            poise_dmg *= 2
    if perfect_fast:
        poise_dmg += 1
    if game_state.has_perk("breaker") and perfect_fast:
        poise_dmg += 1
    # Goblin archetype: recover 1 poise if player types slowly
    if (
        battle.enemy.definition.key == "goblin"
        and len(battle.active_word) > 0
        and buffer.time_taken > float(len(battle.active_word))
    ):
        battle.enemy_poise = max(0, battle.enemy_poise - 1)
    battle.enemy_poise += poise_dmg

    # --- Check stagger ---
    stagger_triggered = False
    if battle.enemy_max_poise > 0 and battle.enemy_poise >= battle.enemy_max_poise:
        battle.enemy_staggered = True
        battle.enemy_exposed_bonus = 0.30
        battle.stagger_ignore_defense = True
        battle.enemy_poise = 0
        battle.pending_audio_cues.append("stagger")
        # Orc: stagger clears charge stacks
        if battle.enemy.definition.key == "orc":
            battle.enemy_charge_stacks = 0
        # Set stagger payoff based on enemy archetype
        key = battle.enemy.definition.key
        if key == "goblin":
            battle.stagger_payoff = "PINNED"
        elif key == "skeleton":
            battle.stagger_payoff = "SHATTERED"
        elif key == "orc":
            battle.stagger_payoff = "WINDED"
        elif key == "dark_wizard":
            battle.stagger_payoff = "SILENCED"
        stagger_triggered = True

    # --- Phase break at 50% HP for elites/bosses ---
    if (
        not battle.phase_break_triggered
        and battle.phase_break_hp_threshold > 0
        and battle.enemy.hp > 0
        and battle.enemy.hp <= battle.phase_break_hp_threshold
    ):
        battle.phase_break_triggered = True
        _apply_phase_break(battle)
        battle.pending_flash = True
        battle.pending_audio_cues.append("phase_break")

    _check_bounty(battle)

    if battle.enemy.hp == 0:
        game_state.record_enemy_defeat(battle.enemy.definition.key)
        battle.phase = "victory"
        battle.last_announced_move = None
        battle.pending_flash = True
        battle.quickstep_count = 0
        battle.quickstep_active = False
        battle.status_lines = (
            f"{move.name} dealt {battle.last_player_damage} damage.",
            f"{battle.enemy.name} is defeated. Press Enter.",
        )
        battle.typing_buffer = None
        battle.active_word = ""
        return

    # --- FEINT interrupt: cancel enemy counterattack if typed before telegraph ---
    feint_interrupted = False
    if move.name == "FEINT" and battle.last_announced_move is not None:
        enemy_move = battle.last_announced_move
        eff_feint_telegraph = _effective_enemy_telegraph(battle, enemy_move)
        if eff_feint_telegraph > 0:
            telegraph_threshold = eff_feint_telegraph + battle.feint_interrupt_bonus
            if buffer.time_taken <= telegraph_threshold:
                feint_interrupted = True
                if perfect_fast:
                    battle.enemy_exposed_bonus = 0.25
                battle.pending_audio_cues.append("feint_interrupt")
                if battle.bounty_key == "interceptor":
                    battle.bounty_completed = True
    battle.feint_interrupt_bonus = 0.0

    # --- Stagger or FEINT interrupt: skip enemy counterattack ---
    if stagger_triggered or feint_interrupted:
        _announce_enemy_intent(battle, rng=rng)
        synergy = SYNERGY_RING.get(move.name)
        if synergy:
            battle.primed_move, battle.primed_bonus = synergy
        battle.phase = "move_select"
        battle.typing_buffer = None
        battle.active_word = ""
        stagger_msg = "STAGGERED!" if stagger_triggered else "INTERRUPTED!"
        payoff_hint = f" [{battle.stagger_payoff}]" if battle.stagger_payoff else ""
        battle.status_lines = (
            f"{move.name} dealt {battle.last_player_damage} damage. {stagger_msg}{payoff_hint}",
            "Enemy attack cancelled! Choose your next move.",
        )
        battle.quickstep_active = False
        battle.quickstep_count = 0
        return

    # --- Quickstep: perfect+fast returns to move_select without enemy attack ---
    qs_max = QUICKSTEP_MAX + (1 if battle.room_affix == "Echo Chamber" else 0)
    if (
        perfect_fast
        and battle.quickstep_count < qs_max
        and move.name not in ("SHIELD", "FEINT")
        and battle.same_move_streak < 3
    ):
        battle.quickstep_count += 1
        battle.quickstep_active = True
        battle.pending_audio_cues.append("rush_chain")
        # Set up synergy prime (only when switching moves)
        synergy = SYNERGY_RING.get(move.name)
        if synergy:
            battle.primed_move, battle.primed_bonus = synergy
        battle.phase = "move_select"
        battle.typing_buffer = None
        battle.active_word = ""
        battle.status_lines = (
            f"{move.name} dealt {battle.last_player_damage} damage.",
            f"QUICKSTEP x{battle.quickstep_count}! Switch moves for bonus action!",
        )
        return

    # --- No quickstep: reset and proceed to enemy counterattack ---
    battle.quickstep_active = False
    battle.quickstep_count = 0
    # Set synergy prime for next turn (only when switching moves)
    synergy = SYNERGY_RING.get(move.name)
    if synergy:
        battle.primed_move, battle.primed_bonus = synergy

    _resolve_enemy_counterattack(
        game_state, battle,
        move=move, buffer=buffer, perfect_fast=perfect_fast, rng=rng,
    )


def _resolve_enemy_counterattack(
    game_state: GameState,
    battle: BattleState,
    *,
    move: Move | None = None,
    buffer: TypingBuffer | None = None,
    perfect_fast: bool = False,
    rng: Random | None = None,
) -> None:
    """Run the enemy's counterattack phase after the player's turn."""
    active_move = move or battle.active_move
    typing_time = buffer.time_taken if buffer else 0.0
    word_length = len(battle.active_word) if buffer else 0

    # --- Enemy stun: skip counterattack ---
    if battle.enemy_stunned_turns > 0:
        battle.enemy_stunned_turns -= 1
        _announce_enemy_intent(battle, rng=rng)
        battle.phase = "move_select"
        battle.typing_buffer = None
        battle.active_word = ""
        battle.last_enemy_damage = 0
        battle.status_lines = (
            f"{active_move.name if active_move else 'Attack'} dealt {battle.last_player_damage} damage.",
            "Enemy is STUNNED! Choose your next move.",
        )
        return

    enemy_move = battle.last_announced_move or _archetype_choose_enemy_move(battle, rng=rng)
    battle.enemy_last_move = enemy_move
    raw_damage = _enemy_damage(enemy_move, battle.enemy.definition, game_state)
    raw_damage = _archetype_modify_enemy_damage(
        battle, raw_damage, typing_time, word_length,
    )

    # SHIELD defensive timing: block/reflect if typed before telegraph expires
    battle.shield_blocked = False
    battle.shield_reflected = False
    battle.last_reflected_damage = 0
    eff_telegraph = _effective_enemy_telegraph(battle, enemy_move)
    if (
        buffer is not None
        and active_move is not None
        and active_move.name == "SHIELD"
        and eff_telegraph > 0
    ):
        telegraph_threshold = eff_telegraph + battle.shield_telegraph_bonus
        # Blessed affix: first SHIELD gets guaranteed block
        blessed_block = (
            battle.room_affix == "Blessed"
            and battle.player_turns_taken <= 1
        )
        if buffer.time_taken <= telegraph_threshold or blessed_block:
            # Enhanced interrupt for interruptible moves (6.12)
            if enemy_move.interruptible:
                blocked = int(raw_damage * 0.75)
                applied = raw_damage - blocked
                battle.shield_blocked = True
                # Cancel pending debuff
                battle.pending_word_debuff = ""
                if perfect_fast:
                    battle.shield_reflected = True
                    battle.enemy_stunned_turns = 1
                    reflect_ratio = 0.5 if game_state.has_perk("riposte") else 0.25
                    battle.last_reflected_damage = int(blocked * reflect_ratio)
                    battle.enemy.hp = max(0, battle.enemy.hp - battle.last_reflected_damage)
                    game_state.record_damage_dealt(battle.last_reflected_damage)
                battle.last_enemy_damage = game_state.apply_player_damage(applied)
            else:
                blocked = (raw_damage + 1) // 2
                applied = raw_damage - blocked
                battle.shield_blocked = True
                if perfect_fast:
                    battle.shield_reflected = True
                    reflect_ratio = 0.5 if game_state.has_perk("riposte") else 0.25
                    battle.last_reflected_damage = int(blocked * reflect_ratio)
                    battle.enemy.hp = max(0, battle.enemy.hp - battle.last_reflected_damage)
                    game_state.record_damage_dealt(battle.last_reflected_damage)
                battle.last_enemy_damage = game_state.apply_player_damage(applied)
            # Shop upgrade: SHIELD block tier bonus
            if game_state.has_shop_upgrade("shop_shield_block"):
                battle.last_enemy_damage = max(0, battle.last_enemy_damage - 2)
        else:
            battle.last_enemy_damage = game_state.apply_player_damage(raw_damage)
    else:
        battle.last_enemy_damage = game_state.apply_player_damage(raw_damage)

    # --- Apply enemy debuff for next word ---
    if enemy_move.next_word_debuff and not battle.shield_blocked:
        battle.pending_word_debuff = enemy_move.next_word_debuff

    battle.shield_telegraph_bonus = 0.0

    # Orc archetype: charge stacks increase each turn (2 per turn in Phase 2)
    if battle.enemy.definition.key == "orc":
        battle.enemy_charge_stacks += 2 if battle.phase_break_triggered else 1

    # Shake + enemy lunge when taking enemy damage
    if battle.last_enemy_damage > 0:
        battle.pending_shake = True
        battle.pending_enemy_lunge = True

    move_name = active_move.name if active_move else "Attack"

    if game_state.player.hp == 0:
        battle.phase = "defeat"
        game_state.stats.cause_of_death = f"Slain by {battle.enemy.name}"
        battle.status_lines = (
            f"{move_name} dealt {battle.last_player_damage} damage.",
            f"{enemy_move.name} dealt {battle.last_enemy_damage}. Press Enter.",
        )
    elif battle.enemy.hp == 0:
        game_state.record_enemy_defeat(battle.enemy.definition.key)
        battle.phase = "victory"
        battle.last_announced_move = None
        battle.status_lines = (
            f"SHIELD reflected {battle.last_reflected_damage} damage!",
            f"{battle.enemy.name} is defeated. Press Enter.",
        )
    else:
        _announce_enemy_intent(battle, rng=rng)
        battle.phase = "move_select"
        shield_msg = ""
        if battle.shield_blocked:
            shield_msg = " BLOCKED!"
            if battle.shield_reflected:
                shield_msg = f" BLOCKED! Reflected {battle.last_reflected_damage}!"
        battle.status_lines = (
            f"{move_name} dealt {battle.last_player_damage} damage.",
            f"{enemy_move.name} hit back for {battle.last_enemy_damage}.{shield_msg}",
        )

    battle.typing_buffer = None
    battle.active_word = ""


def _enemy_damage(move: Move, enemy: EnemyDefinition, game_state: GameState) -> int:
    depth = max(0, game_state.floor - 1)
    attack_bonus = depth // 2 + max(0, depth - 8) // 4
    return max(1, move.power + enemy.attack + attack_bonus - game_state.player.defense)


def _apply_phase_break(battle: BattleState) -> None:
    """Apply Phase 2 behavior shift when elite/boss hits 50% HP."""
    key = battle.enemy.definition.key
    if key == "goblin":
        # Double slow-typing punishment — handled by checking phase_break_triggered
        pass
    elif key == "skeleton":
        # Bone armor increases to 8 — handled in _archetype_modify_player_damage
        pass
    elif key == "orc":
        # Charge stacks increase by 2 per turn instead of 1
        pass
    elif key == "dark_wizard":
        # All moves gain +3 power, telegraph times -1s — handled in damage/telegraph
        pass
    battle.status_lines = (
        f"{battle.enemy.name} enters Phase 2!",
        "The enemy grows more dangerous!",
    )


def _check_bounty(battle: BattleState) -> None:
    """Check if the bounty objective is completed."""
    if battle.bounty_completed or not battle.bounty_key:
        return
    key = battle.bounty_key
    if key == "versatile" and len(battle.bounty_moves_used) >= 3:
        battle.bounty_completed = True
    elif key == "perfect_block" and battle.shield_blocked:
        battle.bounty_completed = True
    elif key == "breaker_bounty" and battle.enemy_staggered:
        battle.bounty_completed = True
    elif key == "flawless" and not battle.bounty_backspace_used:
        battle.bounty_completed = True
    elif key == "combo_master" and battle.combo_count >= 3:
        battle.bounty_completed = True
    elif key == "interceptor":
        pass  # checked inline when feint interrupts


def _feedback_label(
    *,
    base_damage: int,
    dealt_damage: int,
    correct_letters: int,
    total_letters: int,
) -> str:
    if correct_letters < total_letters:
        return "ACCURACY PENALTY"
    if correct_letters == total_letters and dealt_damage >= base_damage * 2:
        return "CRITICAL HIT!!"
    if dealt_damage > base_damage:
        return "SPEED BONUS!"
    return "STEADY HIT"
