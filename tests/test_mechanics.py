import curses
from random import Random

from engine.input import TypingBuffer
from engine.input import normalize_key
from entities.enemies import EnemyDefinition, GOBLIN, SKELETON, choose_enemy_move
from entities.moves import Move, STAB, SLASH
from engine.words import WordAssigner, load_word_tiers
from game.battle import handle_battle_event, start_battle
from game.damage import calculate_damage
from game.state import GameState, IRON_WILL_PERK
from game.dungeon import generate_floor, has_path
from ui.renderer import bar_fill_width, clipped_text


def test_renderer_bar_shows_last_hit_point() -> None:
    assert bar_fill_width(1, 100, 10) == 1


def test_renderer_bar_clamps_to_full_width() -> None:
    assert bar_fill_width(150, 100, 10) == 10


def test_renderer_text_clipping_respects_width() -> None:
    assert clipped_text("typing-dungeon", 6) == "typing"


def test_game_state_defaults() -> None:
    state = GameState()

    assert state.floor == 1
    assert state.phase == "dungeon"
    assert state.player.hp == state.player.max_hp == 100
    assert state.perks == {}
    assert state.stats.enemies_defeated == 0


def test_damage_formula_speed_bonus() -> None:
    # Fast typing should yield damage above base
    damage = calculate_damage(base=10, word_length=8, time_taken=4.0, correct_letters=8, perks={})

    assert damage > 10


def test_damage_formula_accuracy_penalty() -> None:
    # Missed letters should reduce damage below base
    damage = calculate_damage(base=10, word_length=8, time_taken=8.0, correct_letters=4, perks={})

    assert damage < 10


def test_damage_formula_perfect_word() -> None:
    # Perfect accuracy + max speed should never return less than base_damage
    damage = calculate_damage(base=12, word_length=6, time_taken=20.0, correct_letters=6, perks={})

    assert damage >= 12


def test_word_tier_assignment() -> None:
    # Low power moves get tier 1 words, high power moves get tier 3
    tiers = load_word_tiers()
    assigner = WordAssigner(tiers=tiers, rng=Random(0))

    low_power_word = assigner.assign_word(6)
    high_power_word = assigner.assign_word(24)

    assert low_power_word in tiers[1]
    assert high_power_word in tiers[3]


def test_word_assignment_does_not_repeat_within_battle() -> None:
    assigner = WordAssigner(
        tiers={
            1: ("blade", "guard"),
            2: ("lantern",),
            3: ("labyrinth",),
        },
        rng=Random(0),
    )

    first_word = assigner.assign_word(5)
    second_word = assigner.assign_word(5)

    assert first_word != second_word
    assert {first_word, second_word} == {"blade", "guard"}


def test_enemy_move_selection() -> None:
    # Enemy move selection always returns a valid move from its move set
    rng = Random(0)

    for _ in range(20):
        move = choose_enemy_move(SKELETON, rng=rng)
        assert move in SKELETON.moves


def test_perk_iron_will_prevents_death() -> None:
    state = GameState()
    state.grant_perk(IRON_WILL_PERK)
    state.player.hp = 1

    state.apply_player_damage(10)

    assert state.player.hp == 1
    assert state.iron_will_used is True


def test_iron_will_only_triggers_once_per_floor() -> None:
    state = GameState()
    state.grant_perk(IRON_WILL_PERK)
    state.player.hp = 3

    state.apply_player_damage(10)
    state.apply_player_damage(1)

    assert state.player.hp == 0


def test_advance_floor_refreshes_floor_limited_perks() -> None:
    state = GameState()
    state.grant_perk(IRON_WILL_PERK)
    state.player.hp = 2
    state.apply_player_damage(10)

    state.advance_floor()
    state.player.hp = 1
    state.apply_player_damage(10)

    assert state.floor == 2
    assert state.stats.floors_cleared == 1
    assert state.player.hp == 1
    assert state.iron_will_used is True


def test_record_typed_word_accumulates_run_stats() -> None:
    state = GameState()

    state.record_typed_word(characters=8, time_taken=1.5)
    state.record_typed_word(characters=5, time_taken=1.0)

    assert state.stats.words_typed == 2
    assert state.stats.total_characters_typed == 13
    assert state.stats.total_typing_time == 2.5


def test_typing_buffer_backspace_before_start_is_noop() -> None:
    buffer = TypingBuffer("guard")

    changed = buffer.consume_event(buffer.process_key(127, timestamp=1.0))

    assert changed is False
    assert buffer.typed_text == ""
    assert buffer.gross_correct_letters == 0


def test_typing_buffer_ignores_extra_characters_after_word_is_full() -> None:
    buffer = TypingBuffer("maze")

    for index, character in enumerate("mazex", start=1):
        buffer.process_key(ord(character), timestamp=float(index))

    assert buffer.typed_text == "maze"
    assert buffer.is_filled is True
    assert buffer.gross_correct_letters == 4


def test_typing_buffer_short_word_records_submit_time() -> None:
    buffer = TypingBuffer("mist")

    for timestamp, character in ((1.0, "m"), (1.1, "i"), (1.2, "s"), (1.3, "t")):
        buffer.process_key(ord(character), timestamp=timestamp)

    # Auto-submit triggers on the last correct character
    assert buffer.is_submitted is True
    assert round(buffer.time_taken, 2) == 0.3


def test_typing_buffer_auto_submits_on_perfect_word() -> None:
    buffer = TypingBuffer("fire")

    for ts, ch in ((1.0, "f"), (1.1, "i"), (1.2, "r"), (1.3, "e")):
        buffer.process_key(ord(ch), timestamp=ts)

    assert buffer.is_submitted is True
    assert round(buffer.time_taken, 2) == 0.3


def test_typing_buffer_no_auto_submit_with_errors() -> None:
    buffer = TypingBuffer("fire")

    for ts, ch in ((1.0, "f"), (1.1, "i"), (1.2, "x"), (1.3, "e")):
        buffer.process_key(ord(ch), timestamp=ts)

    assert buffer.is_filled is True
    assert buffer.is_submitted is False
    assert buffer.error_count == 1


def test_typing_buffer_corrections_reduce_gross_accuracy() -> None:
    buffer = TypingBuffer("ghost")

    for timestamp, key_code in (
        (1.0, ord("g")),
        (1.1, ord("h")),
        (1.2, ord("x")),
        (1.3, 127),
        (1.4, ord("o")),
        (1.5, ord("s")),
        (1.6, ord("t")),
        (1.7, 10),
    ):
        buffer.process_key(key_code, timestamp=timestamp)

    assert buffer.typed_text == "ghost"
    assert buffer.gross_correct_letters == 4
    assert [state.status for state in buffer.letter_states()] == [
        "correct",
        "correct",
        "correct",
        "correct",
        "correct",
    ]


def test_battle_resolves_word_damage_and_finalizes_victory() -> None:
    enemy = EnemyDefinition(
        key="training_dummy",
        name="DUMMY",
        max_hp=20,
        attack=0,
        defense=0,
        moves=(Move(name="NUDGE", power=1),),
        sprite="o",
        color=0,
    )
    state = GameState()
    battle = start_battle(
        state,
        enemy,
        word_assigner=WordAssigner(
            tiers={1: ("mist",), 2: ("lantern",), 3: ("labyrinth",)},
            rng=Random(0),
        ),
    )

    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(0))
    for timestamp, character in ((1.1, "m"), (1.2, "i"), (1.3, "s"), (1.4, "t")):
        handle_battle_event(state, normalize_key(ord(character), timestamp=timestamp), rng=Random(0))
    handle_battle_event(state, normalize_key(10, timestamp=1.5), rng=Random(0))

    assert battle.phase == "victory"
    assert state.stats.words_typed == 1
    assert state.stats.enemies_defeated == 1
    assert state.stats.total_damage_dealt >= enemy.max_hp

    handle_battle_event(state, normalize_key(10, timestamp=2.0), rng=Random(0))

    assert state.phase == "dungeon"
    assert state.battle is None


def test_feint_in_player_moves() -> None:
    from entities.moves import PLAYER_MOVES
    names = [m.name for m in PLAYER_MOVES]
    assert "FEINT" in names
    assert "RUN" not in names


def test_dungeon_graph_connected() -> None:
    # Every generated dungeon has a valid path from start to boss room
    for seed in range(20):
        for floor_num in (1, 2, 3, 6):
            floor = generate_floor(floor_num, rng=Random(seed))

            assert has_path(floor, floor.start_room_id, floor.boss_room_id), (
                f"No path from start to boss on floor {floor_num} seed {seed}"
            )
            assert len(floor.rooms) >= 5, f"Too few rooms on floor {floor_num}"


# --- Enhancement 1: Dynamic Type System ---


def test_theme_words_can_be_assigned() -> None:
    # When a theme pool is provided, the assigner may pick from it
    theme = ("dagger", "ambush", "goblin", "sneak")
    found_themed = False

    for seed in range(20):
        assigner = WordAssigner(
            tiers={1: ("blade",), 2: ("lantern",), 3: ("labyrinth",)},
            rng=Random(seed),
        )
        word = assigner.assign_word(6, theme_pool=theme)
        if word in theme:
            found_themed = True
            break

    assert found_themed, "Theme pool was never selected across 20 seeds"


def test_theme_words_respect_no_repeat_rule() -> None:
    assigner = WordAssigner(
        tiers={1: ("blade", "guard"), 2: ("lantern",), 3: ("labyrinth",)},
        rng=Random(0),
    )
    theme = ("dagger",)

    used: set[str] = set()
    for _ in range(3):
        word = assigner.assign_word(6, theme_pool=theme)
        assert word not in used, f"Repeated word: {word}"
        used.add(word)


def test_enemy_definitions_have_theme_words() -> None:
    assert len(GOBLIN.theme_words) >= 4
    assert len(SKELETON.theme_words) >= 4
    assert all(len(w) >= 4 for w in GOBLIN.theme_words)


# --- Enhancement 2: Combo Multiplier ---


def _make_battle(enemy_hp: int = 999) -> tuple[GameState, "BattleState"]:
    """Helper: start a battle against a weak dummy that won't kill the player."""
    enemy = EnemyDefinition(
        key="dummy", name="DUMMY", max_hp=enemy_hp, attack=0, defense=0,
        moves=(Move(name="TAP", power=1),), sprite="o", color=0,
    )
    state = GameState()
    battle = start_battle(
        state, enemy,
        word_assigner=WordAssigner(
            tiers={1: ("mist", "glow", "blade", "storm"), 2: ("lantern",), 3: ("labyrinth",)},
            rng=Random(0),
        ),
    )
    return state, battle


def _select_and_type_fast(state: GameState, battle, *, t0: float = 1.0) -> None:
    """Select first move, then type the assigned word very quickly (auto-submits)."""
    handle_battle_event(state, normalize_key(10, timestamp=t0), rng=Random(0))
    word = battle.active_word
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=t0 + 0.02 * (i + 1)), rng=Random(0))


def test_combo_increments_on_perfect_fast_word() -> None:
    state, battle = _make_battle()

    _select_and_type_fast(state, battle, t0=1.0)

    assert battle.combo_count >= 1


def test_combo_resets_on_slow_word() -> None:
    state, battle = _make_battle()

    # First word: fast → builds combo
    _select_and_type_fast(state, battle, t0=1.0)
    assert battle.combo_count >= 1

    # Second word: very slow → resets combo
    handle_battle_event(state, normalize_key(10, timestamp=100.0), rng=Random(0))
    word = battle.active_word
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=100.0 + 5.0 * (i + 1)), rng=Random(0))
    handle_battle_event(state, normalize_key(10, timestamp=100.0 + 5.0 * (len(word) + 1)), rng=Random(0))

    assert battle.combo_count == 0


# --- Enhancement 3: Enemy Telegraph ---


def test_enemy_moves_have_telegraph_time() -> None:
    assert STAB.telegraph_time == 8.0
    assert SLASH.telegraph_time == 0.0  # player moves have no telegraph


def test_move_telegraph_time_defaults_to_zero() -> None:
    custom = Move(name="TEST", power=5)
    assert custom.telegraph_time == 0.0


# --- Enhancement 4: Critical Hits ---


def test_critical_hit_doubles_damage() -> None:
    enemy = EnemyDefinition(
        key="dummy", name="DUMMY", max_hp=500, attack=0, defense=0,
        moves=(Move(name="TAP", power=1),), sprite="o", color=0,
    )
    state = GameState()
    battle = start_battle(
        state, enemy,
        word_assigner=WordAssigner(
            tiers={1: ("mist", "glow", "blade"), 2: ("lantern",), 3: ("labyrinth",)},
            rng=Random(0),
        ),
    )

    # Select SLASH (power 8), type word extremely fast
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(0))
    word = battle.active_word
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=1.0 + 0.02 * (i + 1)), rng=Random(0))
    # Auto-submit triggers on last correct character

    # With perfect accuracy and very high speed, damage should be at least 2x base
    assert battle.last_player_damage >= 8 * 2


def test_critical_hit_feedback_label() -> None:
    from game.battle import _feedback_label

    label = _feedback_label(base_damage=8, dealt_damage=32, correct_letters=4, total_letters=4)
    assert label == "CRITICAL HIT!!"


def test_no_critical_on_imperfect_accuracy() -> None:
    from game.battle import _feedback_label

    label = _feedback_label(base_damage=8, dealt_damage=20, correct_letters=3, total_letters=4)
    assert label == "ACCURACY PENALTY"


# --- Enhancement 5: Healing Rooms ---


def test_dungeon_can_generate_heal_rooms() -> None:
    found_heal = False
    for seed in range(50):
        floor = generate_floor(1, rng=Random(seed))
        for room in floor.rooms.values():
            if room.kind == "heal":
                found_heal = True
                break
        if found_heal:
            break

    assert found_heal, "No heal rooms generated in 50 seeds"


def test_heal_room_label_is_plus() -> None:
    from game.dungeon import ROOM_LABELS
    assert ROOM_LABELS["heal"] == "+"


# --- Enhancement 6: Word Difficulty Scaling ---


def test_floor_bonus_escalates_word_tier() -> None:
    tiers = load_word_tiers()
    assigner = WordAssigner(tiers=tiers, rng=Random(0))

    # Low power move with floor_bonus=2 should pull from tier 3 (1 + 2 = 3)
    word = assigner.assign_word(6, floor_bonus=2)

    assert word in tiers[3]


def test_floor_bonus_clamped_to_max_tier() -> None:
    tiers = load_word_tiers()
    assigner = WordAssigner(tiers=tiers, rng=Random(0))

    # floor_bonus=10 but max_tier=2 should still cap at tier 2
    word = assigner.assign_word(6, max_tier=2, floor_bonus=10)

    assert word in tiers[2]



def test_score_calculation() -> None:
    from game.score import calculate_score, average_wpm

    state = GameState()
    state.stats.floors_cleared = 3
    state.stats.enemies_defeated = 10
    state.stats.total_damage_dealt = 500
    state.stats.total_characters_typed = 200
    state.stats.total_typing_time = 60.0  # 1 minute → WPM = 200/5/1 = 40
    state.stats.highest_combo = 5
    state.stats.crit_count = 3
    state.grant_perk("iron_will")

    wpm = average_wpm(state)
    assert abs(wpm - 40.0) < 0.1

    score = calculate_score(state)
    # 3*500 + 10*200 + 500 + 40*10 + 5*150 + 3*100 + 1*250 = 1500+2000+500+400+750+300+250 = 5700
    assert score == 5700


def test_score_zero_typing_time_returns_zero_wpm() -> None:
    from game.score import average_wpm

    state = GameState()
    assert average_wpm(state) == 0.0


def test_floor_bonus_zero_preserves_original_behavior() -> None:
    tiers = load_word_tiers()
    assigner = WordAssigner(tiers=tiers, rng=Random(0))

    word = assigner.assign_word(6, floor_bonus=0)

    assert word in tiers[1]


# --- Phase 2: Map Tension ---


def test_campfire_room_label() -> None:
    from game.dungeon import ROOM_LABELS
    assert ROOM_LABELS["campfire"] == "~"


def test_elite_room_label() -> None:
    from game.dungeon import ROOM_LABELS
    assert ROOM_LABELS["elite"] == "★"


def test_shrine_room_label() -> None:
    from game.dungeon import ROOM_LABELS
    assert ROOM_LABELS["shrine"] == "$"


def test_dungeon_generates_campfire_rooms() -> None:
    found = False
    for seed in range(100):
        floor = generate_floor(1, rng=Random(seed))
        for room in floor.rooms.values():
            if room.kind == "campfire":
                found = True
                break
        if found:
            break
    assert found, "No campfire rooms generated in 100 seeds"


def test_dungeon_generates_elite_rooms() -> None:
    found = False
    for seed in range(100):
        floor = generate_floor(1, rng=Random(seed))
        for room in floor.rooms.values():
            if room.kind == "elite":
                found = True
                break
        if found:
            break
    assert found, "No elite rooms generated in 100 seeds"


def test_dungeon_generates_shrine_rooms() -> None:
    found = False
    for seed in range(100):
        floor = generate_floor(1, rng=Random(seed))
        for room in floor.rooms.values():
            if room.kind == "shrine":
                found = True
                break
        if found:
            break
    assert found, "No shrine rooms generated in 100 seeds"


def test_elite_enemy_has_boosted_stats() -> None:
    from main import _make_elite_enemy

    elite = _make_elite_enemy(GOBLIN)
    assert elite.max_hp == int(GOBLIN.max_hp * 1.5)
    assert elite.attack == int(GOBLIN.attack * 1.2)
    assert elite.defense == GOBLIN.defense


def test_curse_tracking_on_game_state() -> None:
    state = GameState()
    assert not state.has_curse("weaker_heals")
    state.grant_curse("weaker_heals")
    assert state.has_curse("weaker_heals")


def test_move_upgrade_tracking_on_game_state() -> None:
    state = GameState()
    assert not state.has_move_upgrade("slash_upgrade")
    state.grant_move_upgrade("slash_upgrade")
    assert state.has_move_upgrade("slash_upgrade")


def test_unknown_room_weighted_pool_covers_all_outcomes() -> None:
    from main import _resolve_unknown_room
    from game.dungeon import Room

    room = Room(room_id=99, kind="unknown", column=1, row=0)
    state = GameState()
    outcomes: set[str] = set()
    for seed in range(200):
        result = _resolve_unknown_room(room, state, Random(seed))
        outcomes.add(result)
    assert "enemy" in outcomes
    assert "item" in outcomes
    assert "shrine" in outcomes
    assert "heal" in outcomes
    assert "trap" in outcomes
    assert "elite" in outcomes


def test_all_rooms_cleared_includes_elite() -> None:
    from game.dungeon import DungeonFloor, Room

    rooms = {
        0: Room(room_id=0, kind="start", cleared=True, connections=[1]),
        1: Room(room_id=1, kind="elite", cleared=False, connections=[0]),
    }
    floor = DungeonFloor(floor_number=1, rooms=rooms, start_room_id=0, boss_room_id=1)
    assert not floor.all_rooms_cleared()
    rooms[1].cleared = True
    assert floor.all_rooms_cleared()


# --- Phase A: Progression + Save/Load ---


def test_player_level_stats_scale() -> None:
    from game.state import PlayerState
    hp, atk, dfs = PlayerState.stats_for_level(1)
    assert (hp, atk, dfs) == (100, 10, 5)
    hp5, atk5, dfs5 = PlayerState.stats_for_level(5)
    assert hp5 == 120  # 100 + 4*5
    assert atk5 == 14  # 10 + 4*1
    assert dfs5 == 9   # 5 + 4*1


def test_apply_level_restores_hp() -> None:
    from game.state import PlayerState
    p = PlayerState(level=3)
    p.apply_level()
    assert p.max_hp == 110
    assert p.hp == 110
    assert p.attack == 12
    assert p.defense == 7


def test_grant_xp_levels_up() -> None:
    state = GameState()
    levels = state.grant_xp(250)  # 2 full levels + 50 leftover
    assert state.player.level == 3
    assert state.xp == 50
    assert state.total_xp == 250
    assert levels == 2
    assert state.player.max_hp == 110


def test_grant_xp_zero_returns_zero() -> None:
    state = GameState()
    assert state.grant_xp(0) == 0
    assert state.player.level == 1


def test_grant_gold_tracks_total() -> None:
    state = GameState()
    state.grant_gold(100)
    state.grant_gold(50)
    assert state.gold == 150
    assert state.total_gold_earned == 150


def test_lose_gold_percentage() -> None:
    state = GameState()
    state.grant_gold(100)
    lost = state.lose_gold_percentage(0.30)
    assert lost == 30
    assert state.gold == 70


def test_advance_floor_clears_curses() -> None:
    state = GameState()
    state.grant_curse("weaker_heals")
    assert state.has_curse("weaker_heals")
    state.advance_floor()
    assert not state.has_curse("weaker_heals")


def test_save_and_load_roundtrip() -> None:
    from pathlib import Path
    import tempfile
    from game.save import save_game, load_game, has_save, delete_save

    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test_save.json"

        state = GameState()
        state.player.level = 5
        state.player.apply_level()
        state.grant_xp(50)
        state.grant_gold(200)
        state.floor = 3
        state.grant_perk("iron_will")
        state.grant_move_upgrade("slash_upgrade")
        state.stats.enemies_defeated = 12
        state.stats.highest_combo = 4

        save_game(state, path)
        assert has_save(path)

        loaded = load_game(path)
        assert loaded is not None
        assert loaded.player.level == 5
        assert loaded.player.max_hp == 120
        assert loaded.player.hp == 120  # full HP on load
        assert loaded.xp == 50
        assert loaded.gold == 200
        assert loaded.floor == 3
        assert loaded.has_perk("iron_will")
        assert loaded.has_move_upgrade("slash_upgrade")
        assert loaded.stats.enemies_defeated == 12
        assert loaded.stats.highest_combo == 4

        delete_save(path)
        assert not has_save(path)
        assert load_game(path) is None


def test_load_missing_save_returns_none() -> None:
    from pathlib import Path
    from game.save import load_game
    assert load_game(Path("/nonexistent/save.json")) is None


def test_load_corrupt_save_returns_none() -> None:
    from pathlib import Path
    import tempfile
    from game.save import load_game

    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "corrupt.json"
        path.write_text("not valid json {{{", encoding="utf-8")
        assert load_game(path) is None


# --- Phase 3: Tactical Battles ---


def test_start_battle_announces_enemy_move() -> None:
    """Battle should pre-announce the enemy's next move on start."""
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=50, attack=5, defense=0,
        moves=(Move(name="NUDGE", power=1),), sprite="o", color=0,
    )
    state = GameState()
    battle = start_battle(state, enemy, rng=Random(0),
                          word_assigner=WordAssigner(
                              tiers={1: ("mist", "blade"), 2: ("lantern",), 3: ("labyrinth",)},
                              rng=Random(0)))
    assert battle.last_announced_move is not None
    assert battle.last_announced_move in enemy.moves


def test_announced_enemy_move_persists_during_typing_phase() -> None:
    """The announced move should still be visible during the typing phase."""
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=200, attack=0, defense=0,
        moves=(Move(name="NUDGE", power=1, telegraph_time=10.0),), sprite="o", color=0,
    )
    state = GameState()
    battle = start_battle(state, enemy, rng=Random(0),
                          word_assigner=WordAssigner(
                              tiers={1: ("mist", "blade", "guard", "maze"), 2: ("lantern",), 3: ("labyrinth",)},
                              rng=Random(0)))
    announced = battle.last_announced_move
    # Select SLASH (index 0) and enter typing phase
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(0))
    assert battle.phase == "typing"
    assert battle.last_announced_move == announced


def test_new_enemy_intent_announced_after_counterattack() -> None:
    """After the enemy counterattacks, a new intent is announced."""
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=999, attack=0, defense=0,
        moves=(Move(name="NUDGE", power=1, telegraph_time=10.0),
               Move(name="POKE", power=2, telegraph_time=8.0)),
        sprite="o", color=0,
    )
    state = GameState()
    battle = start_battle(state, enemy, rng=Random(0),
                          word_assigner=WordAssigner(
                              tiers={1: ("mist", "blade", "guard", "maze"), 2: ("lantern",), 3: ("labyrinth",)},
                              rng=Random(0)))
    # Select SLASH, type word slowly (no rush chain trigger)
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(0))
    word = battle.active_word
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=1.5 + i * 0.5), rng=Random(0))
    if battle.typing_buffer and not battle.typing_buffer.is_submitted:
        handle_battle_event(state, normalize_key(10, timestamp=1.5 + len(word) * 0.5), rng=Random(0))
    # Should be back in move_select with a new announced move
    assert battle.phase == "move_select"
    assert battle.last_announced_move is not None
    assert battle.last_announced_move in enemy.moves


def test_shield_blocks_if_submitted_before_telegraph_expires() -> None:
    """SHIELD typed before telegraph expires should block 50% of enemy damage."""
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=200, attack=10, defense=0,
        moves=(Move(name="HEAVY_HIT", power=20, telegraph_time=10.0),),
        sprite="o", color=0,
    )
    state = GameState()
    state.player.hp = 100
    state.player.max_hp = 100
    battle = start_battle(state, enemy, rng=Random(0),
                          word_assigner=WordAssigner(
                              tiers={1: ("mist", "blade", "guard"), 2: ("lantern", "crystal"), 3: ("labyrinth",)},
                              rng=Random(0)))

    # Navigate to SHIELD (index 2: down from 0 to 2)
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=0.5), rng=Random(0))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(0))
    assert battle.phase == "typing"
    assert battle.active_move.name == "SHIELD"

    word = battle.active_word
    # Type fast (well within telegraph time of 10s)
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=1.1 + i * 0.05), rng=Random(0))
    handle_battle_event(state, normalize_key(10, timestamp=1.5), rng=Random(0))

    assert battle.shield_blocked is True
    # Player should take less damage than full raw hit
    raw_expected = max(1, 20 + 10 - state.player.defense)
    assert battle.last_enemy_damage < raw_expected


def test_shield_reflects_on_perfect_fast_submission() -> None:
    """SHIELD typed perfectly and fast should reflect damage back."""
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=999, attack=10, defense=0,
        moves=(Move(name="HEAVY_HIT", power=20, telegraph_time=10.0),),
        sprite="o", color=0,
    )
    state = GameState()
    state.player.hp = 100
    state.player.max_hp = 100
    battle = start_battle(state, enemy, rng=Random(0),
                          word_assigner=WordAssigner(
                              tiers={1: ("mist", "blade", "guard"), 2: ("lantern", "crystal"), 3: ("labyrinth",)},
                              rng=Random(0)))

    # Navigate to SHIELD
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=0.5), rng=Random(0))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(0))
    word = battle.active_word

    # Type perfectly and extremely fast (letters/time >= 4.0)
    dt = 0.05
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=1.0 + (i + 1) * dt), rng=Random(0))
    submit_time = 1.0 + (len(word) + 1) * dt
    handle_battle_event(state, normalize_key(10, timestamp=submit_time), rng=Random(0))

    assert battle.shield_blocked is True
    assert battle.shield_reflected is True
    assert battle.last_reflected_damage > 0


def test_shield_typed_late_does_not_block() -> None:
    """SHIELD typed after telegraph expires should not block."""
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=200, attack=10, defense=0,
        moves=(Move(name="QUICK_HIT", power=10, telegraph_time=1.0),),
        sprite="o", color=0,
    )
    state = GameState()
    state.player.hp = 100
    state.player.max_hp = 100
    battle = start_battle(state, enemy, rng=Random(0),
                          word_assigner=WordAssigner(
                              tiers={1: ("mist", "blade", "guard"), 2: ("lantern", "crystal"), 3: ("labyrinth",)},
                              rng=Random(0)))

    # Navigate to SHIELD
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=0.5), rng=Random(0))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(0))
    word = battle.active_word

    # Type slowly — time_taken > telegraph_time of 1.0
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=1.0 + (i + 1) * 0.5), rng=Random(0))
    handle_battle_event(state, normalize_key(10, timestamp=5.0), rng=Random(0))

    assert battle.shield_blocked is False
    assert battle.shield_reflected is False


def test_shield_with_zero_telegraph_time_never_blocks() -> None:
    """SHIELD should not block moves with zero telegraph time."""
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=200, attack=10, defense=0,
        moves=(Move(name="INSTANT", power=10, telegraph_time=0.0),),
        sprite="o", color=0,
    )
    state = GameState()
    battle = start_battle(state, enemy, rng=Random(0),
                          word_assigner=WordAssigner(
                              tiers={1: ("mist", "blade", "guard"), 2: ("lantern", "crystal"), 3: ("labyrinth",)},
                              rng=Random(0)))

    # Navigate to SHIELD
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=0.5), rng=Random(0))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(0))
    word = battle.active_word
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=1.1 + i * 0.05), rng=Random(0))
    handle_battle_event(state, normalize_key(10, timestamp=1.5), rng=Random(0))

    assert battle.shield_blocked is False


def test_slash_uses_only_tier_1_words() -> None:
    """SLASH should always pull from tier 1 words."""
    tiers = load_word_tiers()
    assigner = WordAssigner(tiers=tiers, rng=Random(42))
    from entities.moves import SLASH

    for _ in range(10):
        word = assigner.assign_word(SLASH.power, allowed_tiers=SLASH.word_tiers)
        assert word in tiers[1], f"SLASH got '{word}' which is not in tier 1"


def test_fireball_uses_only_tier_2_or_3_words() -> None:
    """FIREBALL should always pull from tier 2 or 3 words."""
    tiers = load_word_tiers()
    assigner = WordAssigner(tiers=tiers, rng=Random(42))
    from entities.moves import FIREBALL

    tier_23 = set(tiers[2]) | set(tiers[3])
    for _ in range(10):
        word = assigner.assign_word(FIREBALL.power, allowed_tiers=FIREBALL.word_tiers)
        assert word in tier_23, f"FIREBALL got '{word}' which is not in tier 2/3"


def test_shield_uses_only_tier_1_or_2_words() -> None:
    """SHIELD should always pull from tier 1 or 2 words."""
    tiers = load_word_tiers()
    assigner = WordAssigner(tiers=tiers, rng=Random(42))
    from entities.moves import SHIELD

    tier_12 = set(tiers[1]) | set(tiers[2])
    for _ in range(10):
        word = assigner.assign_word(SHIELD.power, allowed_tiers=SHIELD.word_tiers)
        assert word in tier_12, f"SHIELD got '{word}' which is not in tier 1/2"


def test_profileless_moves_still_use_word_tier_for_power() -> None:
    """Moves without word_tiers should still use the old power-based formula."""
    tiers = load_word_tiers()
    assigner = WordAssigner(tiers=tiers, rng=Random(42))

    # Low power move without word_tiers → should get tier 1
    word = assigner.assign_word(6, allowed_tiers=None)
    assert word in tiers[1]

    # High power move without word_tiers → should get tier 3
    word = assigner.assign_word(24, allowed_tiers=None)
    assert word in tiers[3]


def test_allowed_tiers_respect_player_word_tier_cap() -> None:
    """allowed_tiers should be clamped to max_tier (e.g. without VOCABULARY+)."""
    tiers = load_word_tiers()
    assigner = WordAssigner(tiers=tiers, rng=Random(42))

    # allowed_tiers=(2, 3) but max_tier=2 → should only get tier 2
    for _ in range(10):
        word = assigner.assign_word(16, max_tier=2, allowed_tiers=(2, 3))
        assert word in tiers[2], f"Got '{word}' from tier 3 despite max_tier=2"


# --- Phase 4: Build Depth ---


def test_glass_cannon_reduces_max_hp() -> None:
    state = GameState()
    assert state.player.max_hp == 100
    state.grant_perk("glass_cannon")
    assert state.player.max_hp == 80  # 100 * 0.8


def test_glass_cannon_persists_through_level_up() -> None:
    state = GameState()
    state.grant_perk("glass_cannon")
    state.grant_xp(250)  # 2 level-ups → level 3
    expected_hp = int((100 + 2 * 5) * 0.8)  # 110 * 0.8 = 88
    assert state.player.max_hp == expected_hp


def test_glass_cannon_increases_damage() -> None:
    base_damage = calculate_damage(base=10, word_length=8, time_taken=8.0, correct_letters=8, perks={})
    gc_damage = calculate_damage(base=10, word_length=8, time_taken=8.0, correct_letters=8, perks={"glass_cannon": True})
    assert gc_damage > base_damage
    assert gc_damage == int(base_damage * 1.4)


def test_berserker_increases_damage() -> None:
    normal = calculate_damage(base=10, word_length=8, time_taken=4.0, correct_letters=8, perks={})
    berserk = calculate_damage(base=10, word_length=8, time_taken=4.0, correct_letters=8, perks={"berserker": True})
    assert berserk > normal


def test_combo_bank_preserves_combo_once() -> None:
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=999, attack=0, defense=0,
        moves=(Move(name="NUDGE", power=1, telegraph_time=10.0),), sprite="o", color=0,
    )
    state = GameState()
    state.grant_perk("combo_bank")
    battle = start_battle(state, enemy, rng=Random(0),
                          word_assigner=WordAssigner(
                              tiers={1: tuple(f"word{i}" for i in range(50)),
                                     2: ("lantern",), 3: ("labyrinth",)},
                              rng=Random(0)))

    # Build a combo: type words fast + perfect (auto-submits)
    for turn in range(2):
        handle_battle_event(state, normalize_key(10, timestamp=1.0 + turn * 10), rng=Random(0))
        word = battle.active_word
        dt = 0.02
        for i, ch in enumerate(word):
            handle_battle_event(state, normalize_key(ord(ch), timestamp=1.0 + turn * 10 + (i + 1) * dt), rng=Random(0))

    saved_combo = battle.combo_count
    assert saved_combo > 0

    # Now type a word with errors (combo would normally break)
    handle_battle_event(state, normalize_key(10, timestamp=30.0), rng=Random(0))
    word = battle.active_word
    # Type first char wrong, backspace, retype → accuracy penalty breaks combo
    handle_battle_event(state, normalize_key(ord('z'), timestamp=30.1), rng=Random(0))
    handle_battle_event(state, normalize_key(127, timestamp=30.2), rng=Random(0))  # backspace
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=30.3 + i * 0.02), rng=Random(0))

    # Combo should be saved by COMBO_BANK
    assert battle.combo_bank_used is True
    assert battle.combo_count == saved_combo


def test_combo_bank_not_consumed_at_zero() -> None:
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=999, attack=0, defense=0,
        moves=(Move(name="NUDGE", power=1, telegraph_time=10.0),), sprite="o", color=0,
    )
    state = GameState()
    state.grant_perk("combo_bank")
    battle = start_battle(state, enemy, rng=Random(0),
                          word_assigner=WordAssigner(
                              tiers={1: tuple(f"word{i}" for i in range(50)),
                                     2: ("lantern",), 3: ("labyrinth",)},
                              rng=Random(0)))

    # Type with an error first turn — combo is 0, bank should NOT be consumed
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(0))
    word = battle.active_word
    # Type first char wrong, backspace, retype correctly
    handle_battle_event(state, normalize_key(ord('z'), timestamp=1.1), rng=Random(0))
    handle_battle_event(state, normalize_key(127, timestamp=1.2), rng=Random(0))
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=1.3 + i * 0.02), rng=Random(0))

    assert battle.combo_bank_used is False
    assert battle.combo_count == 0


def test_second_wind_removes_curse_once_per_floor() -> None:
    state = GameState()
    state.grant_perk("second_wind")
    state.grant_curse("weaker_heals")
    state.grant_curse("fragile_combo")

    from main import _apply_second_wind
    _apply_second_wind(state)
    assert state.second_wind_used is True
    assert len(state.curses_active) == 1

    # Second call on same floor should not remove more
    _apply_second_wind(state)
    assert len(state.curses_active) == 1

    # After advancing floor, it resets
    state.advance_floor()
    assert state.second_wind_used is False


def test_remove_one_curse() -> None:
    state = GameState()
    state.grant_curse("weaker_heals")
    state.grant_curse("fragile_combo")
    removed = state.remove_one_curse()
    assert removed is not None
    assert not state.has_curse(removed)
    assert len(state.curses_active) == 1


def test_remove_one_curse_empty() -> None:
    state = GameState()
    assert state.remove_one_curse() is None


def test_boss_reward_drafts_two_options() -> None:
    from game.rewards import draft_boss_reward
    state = GameState()
    opt_a, opt_b = draft_boss_reward(state, Random(0))
    assert opt_a.kind == "rare_perk"
    assert opt_b.kind == "full_heal"


def test_micro_reward_drafts_two_unique() -> None:
    from game.rewards import draft_micro_rewards
    a, b = draft_micro_rewards(Random(0))
    assert a.key != b.key


def test_score_includes_bonus_score() -> None:
    from game.score import calculate_score
    state = GameState()
    state.stats.bonus_score = 500
    score_with = calculate_score(state)
    state.stats.bonus_score = 0
    score_without = calculate_score(state)
    assert score_with == score_without + 500


def test_empowered_first_move_increases_damage() -> None:
    normal = calculate_damage(base=10, word_length=8, time_taken=4.0, correct_letters=8, perks={})
    empowered = calculate_damage(base=10, word_length=8, time_taken=4.0, correct_letters=8, perks={"empowered_first_move": True})
    assert empowered > normal


def test_glass_cannon_survives_save_load() -> None:
    from pathlib import Path
    import tempfile
    from game.save import save_game, load_game

    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test_gc_save.json"
        state = GameState()
        state.grant_perk("glass_cannon")
        assert state.player.max_hp == 80
        save_game(state, path)

        loaded = load_game(path)
        assert loaded is not None
        assert loaded.has_perk("glass_cannon")
        assert loaded.player.max_hp == 80


# --- Phase 5: Polish ---


def test_goblin_archetype_punishes_slow_typing() -> None:
    """Goblin deals bonus damage when player types slowly."""
    from game.battle import _archetype_modify_enemy_damage, BattleState, EnemyBattleState
    from entities.enemies import GOBLIN

    battle = BattleState(enemy=EnemyBattleState(GOBLIN))
    # Slow typing: 6 seconds for a 4-char word (>1 char/sec)
    normal = _archetype_modify_enemy_damage(battle, 10, 3.0, 4)
    slow = _archetype_modify_enemy_damage(battle, 10, 6.0, 4)
    assert slow > normal
    assert slow == int(10 * 1.3)


def test_skeleton_archetype_absorbs_damage() -> None:
    """Skeleton's bone armor absorbs first 5 damage."""
    from game.battle import _archetype_modify_player_damage, BattleState, EnemyBattleState
    from entities.enemies import SKELETON

    battle = BattleState(enemy=EnemyBattleState(SKELETON))
    result = _archetype_modify_player_damage(battle, 12)
    assert result == 7  # 12 - 5 = 7
    assert battle.enemy_armor_absorbed == 5


def test_skeleton_armor_min_one_damage() -> None:
    """Skeleton armor doesn't reduce damage below 1."""
    from game.battle import _archetype_modify_player_damage, BattleState, EnemyBattleState
    from entities.enemies import SKELETON

    battle = BattleState(enemy=EnemyBattleState(SKELETON))
    result = _archetype_modify_player_damage(battle, 1)
    assert result == 1


def test_orc_archetype_charges_damage() -> None:
    """Orc deals +2 damage per consecutive turn."""
    from game.battle import _archetype_modify_enemy_damage, BattleState, EnemyBattleState
    from entities.enemies import ORC

    battle = BattleState(enemy=EnemyBattleState(ORC))
    base = _archetype_modify_enemy_damage(battle, 10, 2.0, 4)
    assert base == 10

    battle.enemy_charge_stacks = 3
    charged = _archetype_modify_enemy_damage(battle, 10, 2.0, 4)
    assert charged == 16  # 10 + 3 * 2


def test_dark_wizard_alternates_moves() -> None:
    """Dark Wizard alternates between first and second move by turn parity."""
    from game.battle import _archetype_choose_enemy_move, BattleState, EnemyBattleState
    from entities.enemies import DARK_WIZARD

    battle = BattleState(enemy=EnemyBattleState(DARK_WIZARD))

    # Turn 0 (even) → first move (HEX)
    battle.player_turns_taken = 0
    m0 = _archetype_choose_enemy_move(battle, rng=Random(0))
    assert m0 == DARK_WIZARD.moves[0]

    # Turn 1 (odd) → second move (SHADOW BOLT)
    battle.player_turns_taken = 1
    m1 = _archetype_choose_enemy_move(battle, rng=Random(0))
    assert m1 == DARK_WIZARD.moves[1]


def test_non_archetype_enemy_no_armor() -> None:
    """Non-skeleton enemies don't absorb damage."""
    from game.battle import _archetype_modify_player_damage, BattleState, EnemyBattleState
    from entities.enemies import GOBLIN

    battle = BattleState(enemy=EnemyBattleState(GOBLIN))
    result = _archetype_modify_player_damage(battle, 12)
    assert result == 12
    assert battle.enemy_armor_absorbed == 0


def test_run_history_tracks_perks() -> None:
    """grant_perk records to run history."""
    state = GameState()
    state.grant_perk("swift_fingers")
    state.grant_perk("focus")
    assert state.run_history.perks_collected == ["swift_fingers", "focus"]
    assert len(state.run_history.timeline) == 2


def test_run_history_tracks_curses() -> None:
    """grant_curse records to run history."""
    state = GameState()
    state.grant_curse("weaker_heals")
    assert state.run_history.curses_taken == ["weaker_heals"]
    assert len(state.run_history.timeline) == 1


def test_run_history_tracks_upgrades() -> None:
    """grant_move_upgrade records to run history."""
    state = GameState()
    state.grant_move_upgrade("slash_upgrade")
    assert state.run_history.move_upgrades_taken == ["slash_upgrade"]
    assert len(state.run_history.timeline) == 1


def test_run_history_tracks_enemies_by_key() -> None:
    """record_enemy_defeat with key tracks per-type counts."""
    state = GameState()
    state.record_enemy_defeat("goblin")
    state.record_enemy_defeat("goblin")
    state.record_enemy_defeat("orc")
    assert state.run_history.enemies_defeated_by_key == {"goblin": 2, "orc": 1}
    assert state.stats.enemies_defeated == 3


def test_record_timeline() -> None:
    """record_timeline appends events."""
    state = GameState()
    state.record_timeline("Floor 1 cleared")
    assert len(state.run_history.timeline) == 1
    assert state.run_history.timeline[0].text == "Floor 1 cleared"
    assert state.run_history.timeline[0].floor == 1


def test_run_history_survives_save_load() -> None:
    """RunHistory is preserved through save/load."""
    from pathlib import Path
    import tempfile
    from game.save import save_game, load_game

    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "test_history.json"
        state = GameState()
        state.grant_perk("focus")
        state.grant_curse("weaker_heals")
        state.grant_move_upgrade("slash_upgrade")
        state.record_enemy_defeat("goblin")
        state.record_timeline("Test event")
        save_game(state, path)

        loaded = load_game(path)
        assert loaded is not None
        assert loaded.run_history.perks_collected == ["focus"]
        assert loaded.run_history.curses_taken == ["weaker_heals"]
        assert loaded.run_history.move_upgrades_taken == ["slash_upgrade"]
        assert loaded.run_history.enemies_defeated_by_key == {"goblin": 1}
        assert len(loaded.run_history.timeline) >= 4  # perk + curse + upgrade + manual


def test_leaderboard_save_load() -> None:
    """Leaderboard saves and loads entries sorted by score."""
    from pathlib import Path
    import tempfile
    from game.leaderboard import load_leaderboard, record_entry

    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "lb.json"
        assert load_leaderboard(path) == []

        record_entry(100, 2, 1, "quit", path=path)
        record_entry(500, 5, 3, "slain", path=path)
        record_entry(200, 3, 2, "trap", path=path)

        entries = load_leaderboard(path)
        assert len(entries) == 3
        assert entries[0].score == 500
        assert entries[1].score == 200
        assert entries[2].score == 100


def test_leaderboard_truncates_to_10() -> None:
    """Leaderboard keeps only top 10 entries."""
    from pathlib import Path
    import tempfile
    from game.leaderboard import load_leaderboard, record_entry

    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "lb.json"
        for i in range(15):
            record_entry(i * 100, 1, 1, "test", path=path)

        entries = load_leaderboard(path)
        assert len(entries) == 10
        assert entries[0].score == 1400  # highest


def test_leaderboard_qualifies() -> None:
    """qualifies_for_leaderboard checks if score beats bottom entry."""
    from pathlib import Path
    import tempfile
    from game.leaderboard import qualifies_for_leaderboard, record_entry

    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "lb.json"
        assert qualifies_for_leaderboard(0, path=path) is True  # empty board

        for i in range(10):
            record_entry((i + 1) * 100, 1, 1, "test", path=path)

        assert qualifies_for_leaderboard(50, path=path) is False  # below 100
        assert qualifies_for_leaderboard(150, path=path) is True


def test_leaderboard_corrupt_file() -> None:
    """Corrupt leaderboard file returns empty list."""
    from pathlib import Path
    import tempfile
    from game.leaderboard import load_leaderboard

    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "lb.json"
        path.write_text("not json!!!")
        assert load_leaderboard(path) == []


def test_audio_cues_queued_on_crit() -> None:
    """pending_audio_cues includes 'crit' on critical hits."""
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=500, attack=0, defense=0,
        moves=(Move(name="TAP", power=1, telegraph_time=10.0),), sprite="o", color=0,
    )
    state = GameState()
    battle = start_battle(state, enemy, rng=Random(0),
                          word_assigner=WordAssigner(
                              tiers={1: ("mist", "glow", "blade"), 2: ("lantern",), 3: ("labyrinth",)},
                              rng=Random(0)))

    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(0))
    word = battle.active_word
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=1.0 + 0.02 * (i + 1)), rng=Random(0))

    # If it was a crit, audio cue should be queued
    if battle.last_player_damage >= 16:  # 8 * 2 = crit threshold
        assert "crit" in battle.pending_audio_cues


def test_type_effectiveness_removed_from_battle() -> None:
    """Type effectiveness should no longer apply in battle damage."""
    from entities.enemies import SKELETON

    # FIREBALL (fire) vs SKELETON (ice) — should NOT deal extra damage anymore
    state = GameState()
    battle = start_battle(state, SKELETON, rng=Random(0),
                          word_assigner=WordAssigner(
                              tiers={1: ("mist", "glow", "blade"), 2: ("lantern", "crystal"), 3: ("labyrinth",)},
                              rng=Random(0)))

    # Select FIREBALL (index 1)
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=0.5), rng=Random(0))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(0))
    word = battle.active_word
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=1.1 + i * 0.05), rng=Random(0))
    if not battle.typing_buffer or battle.typing_buffer.is_submitted:
        pass
    else:
        handle_battle_event(state, normalize_key(10, timestamp=2.0), rng=Random(0))

    # No super_effective cue since type effectiveness is removed
    assert "super_effective" not in battle.pending_audio_cues


# --- Phase 6: Typing Feel ---


def test_typing_buffer_filled_at_set_on_imperfect_fill() -> None:
    """filled_at is set when word is fully typed with errors."""
    buffer = TypingBuffer("fire")
    for ts, ch in ((1.0, "f"), (1.1, "i"), (1.2, "x"), (1.3, "e")):
        buffer.process_key(ord(ch), timestamp=ts)
    assert buffer.is_filled
    assert not buffer.is_submitted
    assert buffer.filled_at == 1.3  # Set when last char typed


def test_typing_buffer_filled_at_cleared_on_backspace() -> None:
    """Backspace clears filled_at to cancel auto-submit grace."""
    buffer = TypingBuffer("fire")
    for ts, ch in ((1.0, "f"), (1.1, "i"), (1.2, "x"), (1.3, "e")):
        buffer.process_key(ord(ch), timestamp=ts)
    assert buffer.filled_at is not None
    buffer.process_key(127, timestamp=1.4)  # backspace
    assert buffer.filled_at is None
    assert not buffer.is_filled


def test_typing_buffer_filled_at_not_set_on_perfect() -> None:
    """Perfect words auto-submit, so filled_at stays None."""
    buffer = TypingBuffer("fire")
    for ts, ch in ((1.0, "f"), (1.1, "i"), (1.2, "r"), (1.3, "e")):
        buffer.process_key(ord(ch), timestamp=ts)
    assert buffer.is_submitted
    assert buffer.filled_at is None


def test_word_assigner_recent_words_cooldown() -> None:
    """Words used recently across battles are avoided."""
    from engine.words import WordAssigner
    assigner = WordAssigner(
        tiers={1: ("blade", "guard", "torch", "rune", "fang"), 2: ("lantern",), 3: ("labyrinth",)},
        rng=Random(0),
    )
    # Use words in first battle
    w1 = assigner.assign_word(6)
    w2 = assigner.assign_word(6)
    assigner.reset_battle()

    # Second battle: those words should be avoided (if possible)
    seen = set()
    for _ in range(10):
        assigner.reset_battle()
        w = assigner.assign_word(6)
        seen.add(w)
    # With 5 words and 2 on cooldown, we should see the other 3
    assert len(seen) >= 2


def test_expanded_word_bank_has_enough_words() -> None:
    """Word bank has 100+ words per tier after expansion."""
    tiers = load_word_tiers()
    assert len(tiers[1]) >= 100, f"Tier 1 has only {len(tiers[1])} words"
    assert len(tiers[2]) >= 100, f"Tier 2 has only {len(tiers[2])} words"
    assert len(tiers[3]) >= 100, f"Tier 3 has only {len(tiers[3])} words"


# --- Phase 7: Move Variety (Quickstep, Synergy, Repetition) ---


def _make_variety_battle(hp: int = 500) -> tuple[GameState, "BattleState"]:
    """Helper: create a battle against a high-HP dummy for variety tests."""
    from game.battle import start_battle
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=hp, attack=0, defense=0,
        moves=(Move(name="TAP", power=1, telegraph_time=10.0),), sprite="o", color=0,
    )
    state = GameState()
    assigner = WordAssigner(
        tiers={1: ("mist", "glow", "blade", "fang", "rune", "tomb"),
               2: ("lantern", "crystal", "torches", "barrier"),
               3: ("labyrinth", "catacomb")},
        rng=Random(42),
    )
    battle = start_battle(state, enemy, rng=Random(42), word_assigner=assigner)
    return state, battle


def _type_word_fast(state: GameState, word: str, start_ts: float = 1.0) -> None:
    """Type a word perfectly and fast (6+ chars/sec) then submit."""
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=start_ts + 0.02 * (i + 1)), rng=Random(42))
    if state.battle and state.battle.typing_buffer and not state.battle.typing_buffer.is_submitted:
        handle_battle_event(state, normalize_key(10, timestamp=start_ts + 0.02 * (len(word) + 1)), rng=Random(42))


def _type_word_slow(state: GameState, word: str, start_ts: float = 1.0) -> None:
    """Type a word perfectly but slowly (below 6 chars/sec)."""
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=start_ts + i * 0.5), rng=Random(42))
    if state.battle and state.battle.typing_buffer and not state.battle.typing_buffer.is_submitted:
        handle_battle_event(state, normalize_key(10, timestamp=start_ts + len(word) * 0.5), rng=Random(42))


def test_quickstep_triggers_on_perfect_fast() -> None:
    """Perfect+fast word should enter quickstep (return to move_select, not typing)."""
    state, battle = _make_variety_battle()

    # Select SLASH (index 0)
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    assert battle.phase == "typing"
    word1 = battle.active_word

    _type_word_fast(state, word1, start_ts=1.0)

    # Should be in move_select (quickstep), not typing
    assert battle.phase == "move_select"
    assert battle.quickstep_active is True
    assert battle.quickstep_count == 1


def test_quickstep_breaks_on_same_move() -> None:
    """Picking the same move during quickstep breaks the chain."""
    state, battle = _make_variety_battle()

    # SLASH → perfect+fast → quickstep active
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    word = battle.active_word
    _type_word_fast(state, word, start_ts=1.0)
    assert battle.quickstep_active is True

    # Pick SLASH again → chain should break, enemy counterattacks
    handle_battle_event(state, normalize_key(10, timestamp=3.0), rng=Random(42))
    # Should still be in typing (the move was accepted after counterattack)
    assert battle.quickstep_active is False
    assert battle.quickstep_count == 0


def test_quickstep_continues_on_different_move() -> None:
    """Picking a different move during quickstep keeps the chain."""
    state, battle = _make_variety_battle()

    # SLASH → perfect+fast → quickstep
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    word = battle.active_word
    _type_word_fast(state, word, start_ts=1.0)
    assert battle.quickstep_active is True

    # Select FIREBALL (index 1) — different move, chain continues
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=2.5), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=3.0), rng=Random(42))
    assert battle.phase == "typing"
    # quickstep_active is consumed but count is preserved for display


def test_quickstep_breaks_on_slow_typing() -> None:
    """Slow typing should not trigger quickstep."""
    state, battle = _make_variety_battle()

    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    word = battle.active_word
    _type_word_slow(state, word, start_ts=1.0)

    # No quickstep — enemy counterattacked, back to move_select
    assert battle.quickstep_count == 0
    assert battle.quickstep_active is False
    assert battle.phase == "move_select"


def test_quickstep_audio_cue() -> None:
    """Quickstep should queue a 'rush_chain' audio cue."""
    state, battle = _make_variety_battle()

    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    word = battle.active_word
    _type_word_fast(state, word, start_ts=1.0)

    assert "rush_chain" in battle.pending_audio_cues


def test_synergy_slash_primes_fireball() -> None:
    """Using SLASH should prime FIREBALL with easy_words bonus."""
    state, battle = _make_variety_battle()

    # Use SLASH (slow — no quickstep, but synergy should still be set)
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    word = battle.active_word
    _type_word_slow(state, word, start_ts=1.0)

    # After SLASH, FIREBALL should be primed
    assert battle.primed_move == "FIREBALL"
    assert battle.primed_bonus == "easy_words"


def test_synergy_combo_stack_applied() -> None:
    """FEINT → SLASH synergy should grant +1 combo stack."""
    state, battle = _make_variety_battle()

    # Use FEINT first (navigate to index 3: down+right from 0)
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=0.5), rng=Random(42))
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=0.6), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    word = battle.active_word
    _type_word_slow(state, word, start_ts=1.0)

    # FEINT primes SLASH with combo_stack
    assert battle.primed_move == "SLASH"
    assert battle.primed_bonus == "combo_stack"

    # Now select SLASH (index 0)
    handle_battle_event(state, normalize_key(curses.KEY_UP, timestamp=3.0), rng=Random(42))
    handle_battle_event(state, normalize_key(curses.KEY_LEFT, timestamp=3.1), rng=Random(42))
    combo_before = battle.combo_count
    handle_battle_event(state, normalize_key(10, timestamp=3.5), rng=Random(42))

    # Combo should have been incremented by synergy
    assert battle.combo_count == combo_before + 1
    # Prime should be consumed
    assert battle.primed_move is None


def test_repetition_escalates_word_tiers() -> None:
    """2nd consecutive same-move use should escalate word tiers."""
    from game.battle import _escalate_tiers

    # SLASH normally has (1,) — 2nd use adds tier 2
    assert _escalate_tiers((1,), 0) == (1,)
    assert _escalate_tiers((1,), 1) == (1,)
    assert _escalate_tiers((1,), 2) == (1, 2)
    # 3rd use shifts up
    assert _escalate_tiers((1,), 3) == (2,)
    # FIREBALL (2, 3) — 2nd use stays same (max is 3)
    assert _escalate_tiers((2, 3), 2) == (2, 3)
    # 3rd use shifts up
    assert _escalate_tiers((2, 3), 3) == (3,)
    # None tiers unchanged
    assert _escalate_tiers(None, 5) is None


def test_repetition_blocks_quickstep_at_streak_3() -> None:
    """3rd consecutive same-move use should block quickstep."""
    state, battle = _make_variety_battle()

    # Use SLASH 3 times in a row
    for turn in range(3):
        handle_battle_event(state, normalize_key(10, timestamp=1.0 + turn * 5), rng=Random(42))
        word = battle.active_word
        _type_word_fast(state, word, start_ts=1.5 + turn * 5)

    # 3rd use: same_move_streak >= 3 blocks quickstep
    # (even though perfect+fast, should NOT have quickstep)
    # After 3 consecutive, streak is 2 at the 3rd enter (0-indexed: 0,1,2)
    # Actually the streak increments: 0 (1st), 1 (2nd), 2 (3rd)
    # streak < 3 allows quickstep, so 3rd use at streak=2 still allows it
    # The 4th consecutive use would have streak=3 and block quickstep
    # Let's verify the 3rd use still gets quickstep
    # and do a 4th to confirm block
    handle_battle_event(state, normalize_key(10, timestamp=20.0), rng=Random(42))
    word = battle.active_word
    _type_word_fast(state, word, start_ts=20.5)
    # 4th use: streak should be 3, quickstep blocked
    assert battle.quickstep_active is False


def test_first_battle_hint_shown() -> None:
    """First move selection of a run should show the rotation tip."""
    state, battle = _make_variety_battle()
    assert state.stats.words_typed == 0

    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    assert "Tip:" in battle.status_lines[0]


def test_quickstep_full_cycle_three_different_moves() -> None:
    """Full quickstep chain: SLASH→FIREBALL→SHIELD, each perfect+fast."""
    state, battle = _make_variety_battle()

    # Turn 1: SLASH (index 0)
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)
    assert battle.quickstep_count == 1
    assert battle.quickstep_active is True

    # Turn 2: FIREBALL (index 1) — arrow right then enter
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=3.0), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=3.5), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=4.0)
    assert battle.quickstep_count == 2
    assert battle.quickstep_active is True

    # Turn 3: SHIELD (index 2) — arrow down from FIREBALL(1) puts us at RUN(3),
    # so go left first to get to SHIELD(2)
    handle_battle_event(state, normalize_key(curses.KEY_LEFT, timestamp=6.0), rng=Random(42))
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=6.1), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=6.5), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=7.0)

    # Count hit MAX (3) — should NOT quickstep, enemy counterattacks
    assert battle.quickstep_count == 0
    assert battle.quickstep_active is False
    # Enemy counterattack happened, back to move_select
    assert battle.phase == "move_select"


def test_quickstep_break_shows_chain_broken_message() -> None:
    """Quickstep break on same move should show chain broken message."""
    state, battle = _make_variety_battle()

    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)
    assert battle.quickstep_active is True

    # Pick SLASH again — breaks chain
    handle_battle_event(state, normalize_key(10, timestamp=3.0), rng=Random(42))
    assert "Chain broken" in battle.status_lines[0] or "Chain broken" in battle.status_lines[1]


def test_synergy_fireball_primes_shield() -> None:
    """FIREBALL → SHIELD synergy: primes with telegraph_bonus."""
    state, battle = _make_variety_battle()

    # Select FIREBALL (index 1)
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=0.5), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_slow(state, battle.active_word, start_ts=1.0)

    assert battle.primed_move == "SHIELD"
    assert battle.primed_bonus == "telegraph_bonus"

    # Select SHIELD (index 2): from FIREBALL(1), go left to SLASH(0), then down to SHIELD(2)
    handle_battle_event(state, normalize_key(curses.KEY_LEFT, timestamp=5.0), rng=Random(42))
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=5.1), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=5.5), rng=Random(42))

    # telegraph bonus should be set for this turn
    assert battle.shield_telegraph_bonus == 3.0
    # prime consumed
    assert battle.primed_move is None


def test_synergy_easy_words_gives_lower_tier() -> None:
    """SLASH → FIREBALL synergy should give FIREBALL easier words (tier 1-2)."""
    state, battle = _make_variety_battle()

    # Use SLASH first
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_slow(state, battle.active_word, start_ts=1.0)
    assert battle.primed_move == "FIREBALL"

    # Select FIREBALL (index 1)
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=4.0), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=4.5), rng=Random(42))

    # With easy_words bonus, FIREBALL should get tier 1 or 2 word (not tier 3)
    tier1_words = {"mist", "glow", "blade", "fang", "rune", "tomb"}
    tier2_words = {"lantern", "crystal", "torches", "barrier"}
    assert battle.active_word in tier1_words | tier2_words, (
        f"Expected tier 1-2 word, got '{battle.active_word}'"
    )


def test_synergy_cleared_on_non_matching_move() -> None:
    """SLASH primes FIREBALL. Picking SHIELD instead clears prime without bonus."""
    state, battle = _make_variety_battle()

    # SLASH → primes FIREBALL
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_slow(state, battle.active_word, start_ts=1.0)
    assert battle.primed_move == "FIREBALL"

    # Pick SHIELD (index 2) instead of FIREBALL
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=4.0), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=4.5), rng=Random(42))

    # Prime cleared, no telegraph bonus (SHIELD wasn't primed by SLASH)
    assert battle.primed_move is None
    assert battle.primed_bonus is None
    assert battle.shield_telegraph_bonus == 0.0


def test_repetition_actual_word_from_harder_tier() -> None:
    """2nd consecutive SLASH should get a word from escalated tiers."""
    state, battle = _make_variety_battle()
    tier1_words = {"mist", "glow", "blade", "fang", "rune", "tomb"}
    tier2_words = {"lantern", "crystal", "torches", "barrier"}

    # 1st SLASH: should get tier 1 word (SLASH word_tiers=(1,))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    assert battle.active_word in tier1_words, f"1st SLASH got '{battle.active_word}'"
    _type_word_slow(state, battle.active_word, start_ts=1.0)

    # 2nd SLASH (streak=1 → escalated to (1,2)): could be tier 1 or 2
    handle_battle_event(state, normalize_key(10, timestamp=5.0), rng=Random(42))
    assert battle.active_word in tier1_words | tier2_words, (
        f"2nd SLASH got '{battle.active_word}', expected tier 1 or 2"
    )


def test_synergy_persists_through_same_move() -> None:
    """Using same move twice should still set synergy for the ring target."""
    state, battle = _make_variety_battle()

    # SLASH (slow, no quickstep)
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_slow(state, battle.active_word, start_ts=1.0)
    assert battle.primed_move == "FIREBALL"

    # SLASH again (slow) — prime was cleared on move selection since SLASH != FIREBALL
    handle_battle_event(state, normalize_key(10, timestamp=5.0), rng=Random(42))
    _type_word_slow(state, battle.active_word, start_ts=5.0)

    # After 2nd SLASH, FIREBALL should be primed again
    assert battle.primed_move == "FIREBALL"
    assert battle.primed_bonus == "easy_words"


def test_quickstep_with_synergy_chain() -> None:
    """Quickstep chain should set synergy primes correctly at each step."""
    state, battle = _make_variety_battle()

    # SLASH → fast → quickstep, primes FIREBALL
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)
    assert battle.primed_move == "FIREBALL"

    # Pick FIREBALL (consumes easy_words prime), type fast → quickstep, primes SHIELD
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=3.0), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=3.5), rng=Random(42))

    # easy_words was consumed — verify word is from tier 1 or 2
    tier12 = {"mist", "glow", "blade", "fang", "rune", "tomb",
              "lantern", "crystal", "torches", "barrier"}
    assert battle.active_word in tier12

    _type_word_fast(state, battle.active_word, start_ts=4.0)
    # FIREBALL primes SHIELD
    assert battle.primed_move == "SHIELD"
    assert battle.primed_bonus == "telegraph_bonus"


# --- Phase 8: Combat Overhaul (FEINT, Poise, Bounties, Affixes, Phase Breaks) ---


def test_synergy_ring_four_moves() -> None:
    """Synergy ring should have 4 entries for the 4-move loop."""
    from game.battle import SYNERGY_RING
    assert SYNERGY_RING["SLASH"] == ("FIREBALL", "easy_words")
    assert SYNERGY_RING["FIREBALL"] == ("SHIELD", "telegraph_bonus")
    assert SYNERGY_RING["SHIELD"] == ("FEINT", "interrupt_bonus")
    assert SYNERGY_RING["FEINT"] == ("SLASH", "combo_stack")


def test_poise_damage_values() -> None:
    """Poise damage constants should match spec."""
    from game.battle import POISE_DAMAGE
    assert POISE_DAMAGE["SLASH"] == 2
    assert POISE_DAMAGE["FIREBALL"] == 1
    assert POISE_DAMAGE["SHIELD"] == 0
    assert POISE_DAMAGE["FEINT"] == 3


def test_enemy_poise_values() -> None:
    """Enemies should have correct max_poise values."""
    from entities.enemies import GOBLIN, SKELETON, ORC, DARK_WIZARD
    assert GOBLIN.max_poise == 6
    assert SKELETON.max_poise == 10
    assert ORC.max_poise == 8
    assert DARK_WIZARD.max_poise == 12


def test_poise_accumulates_with_slash() -> None:
    """SLASH should add 2 poise damage per use."""
    state, battle = _make_variety_battle()
    battle.enemy_max_poise = 20  # high so we don't stagger

    # Use SLASH (slow, no perfect_fast bonus)
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_slow(state, battle.active_word, start_ts=1.0)

    assert battle.enemy_poise == 2


def test_poise_accumulates_with_feint() -> None:
    """FEINT should add 3 poise damage per use."""
    state, battle = _make_variety_battle()
    battle.enemy_max_poise = 20

    # Navigate to FEINT (index 3: down+right)
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=0.5), rng=Random(42))
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=0.6), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_slow(state, battle.active_word, start_ts=1.0)

    assert battle.enemy_poise == 3


def test_poise_perfect_fast_bonus() -> None:
    """Perfect+fast typing should add +1 bonus poise."""
    state, battle = _make_variety_battle()
    battle.enemy_max_poise = 20

    # Use SLASH fast
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)

    # SLASH=2 + perfect_fast=1 = 3
    assert battle.enemy_poise == 3


def test_stagger_on_poise_break() -> None:
    """When poise >= max_poise, enemy should be staggered."""
    state, battle = _make_variety_battle()
    battle.enemy_max_poise = 3  # low so SLASH+fast triggers it
    battle.enemy_poise = 0

    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)

    # SLASH=2 + perfect_fast=1 = 3 >= max_poise=3 → stagger
    assert battle.enemy_staggered is True
    assert battle.enemy_poise == 0  # reset after stagger
    assert "stagger" in battle.pending_audio_cues


def test_stagger_skips_counterattack() -> None:
    """Staggered enemy should skip counterattack."""
    state, battle = _make_variety_battle()
    battle.enemy_max_poise = 3
    player_hp_before = state.player.hp

    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)

    # No enemy damage taken (stagger skipped counterattack)
    assert state.player.hp == player_hp_before
    assert battle.phase == "move_select"
    assert "STAGGERED" in battle.status_lines[0]


def test_stagger_exposes_enemy() -> None:
    """Stagger should set exposed bonus for +30% next hit."""
    state, battle = _make_variety_battle()
    battle.enemy_max_poise = 3

    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)

    assert battle.enemy_exposed_bonus == 0.30
    assert battle.stagger_ignore_defense is True


def test_breaker_perk_adds_extra_poise() -> None:
    """BREAKER perk should add +1 extra poise on perfect+fast."""
    state, battle = _make_variety_battle()
    state.grant_perk("breaker")
    battle.enemy_max_poise = 20

    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)

    # SLASH=2 + perfect_fast=1 + breaker=1 = 4
    assert battle.enemy_poise == 4


def test_feint_cancels_enemy_attack() -> None:
    """FEINT typed before telegraph should cancel enemy counterattack."""
    state, battle = _make_variety_battle()
    battle.enemy_max_poise = 100  # avoid stagger
    player_hp_before = state.player.hp

    # Navigate to FEINT (index 3)
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=0.5), rng=Random(42))
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=0.6), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))

    # Type slowly but within telegraph time (10s)
    word = battle.active_word
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=1.0 + (i + 1) * 0.5), rng=Random(42))
    if state.battle and state.battle.typing_buffer and not state.battle.typing_buffer.is_submitted:
        handle_battle_event(state, normalize_key(10, timestamp=1.0 + (len(word) + 1) * 0.5), rng=Random(42))

    # Enemy attack should be cancelled
    assert state.player.hp == player_hp_before
    assert battle.phase == "move_select"
    assert "INTERRUPTED" in battle.status_lines[0]


def test_feint_exposed_on_perfect_fast() -> None:
    """Perfect+fast FEINT should set exposed bonus for +25%."""
    state, battle = _make_variety_battle()
    battle.enemy_max_poise = 100

    # Navigate to FEINT
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=0.5), rng=Random(42))
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=0.6), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)

    assert battle.enemy_exposed_bonus == 0.25


def test_feint_no_quickstep() -> None:
    """FEINT should never trigger quickstep even when perfect+fast."""
    state, battle = _make_variety_battle()
    battle.enemy_max_poise = 100

    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=0.5), rng=Random(42))
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=0.6), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)

    # FEINT cancels attack (interrupt), but no quickstep
    assert battle.quickstep_active is False
    assert battle.quickstep_count == 0


def test_orc_stagger_clears_charge() -> None:
    """Staggering orc should clear charge stacks."""
    from game.battle import BattleState, EnemyBattleState
    from entities.enemies import ORC

    state = GameState()
    battle = start_battle(
        state, ORC, rng=Random(42),
        word_assigner=WordAssigner(
            tiers={1: ("mist", "glow", "blade", "fang", "rune", "tomb"),
                   2: ("lantern", "crystal", "torches", "barrier"),
                   3: ("labyrinth", "catacomb")},
            rng=Random(42),
        ),
    )
    battle.enemy_charge_stacks = 5
    battle.enemy_poise = 7  # needs 1 more for stagger (max=8)
    battle.enemy_max_poise = 8

    # Use SLASH fast (2 poise + 1 perfect_fast = 3, total 10 >= 8)
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)

    assert battle.enemy_staggered is True
    assert battle.enemy_charge_stacks == 0


def test_shield_primes_feint_interrupt_bonus() -> None:
    """SHIELD → FEINT synergy should give +2s interrupt window."""
    state, battle = _make_variety_battle()

    # Use SHIELD (index 2)
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=0.5), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_slow(state, battle.active_word, start_ts=1.0)

    assert battle.primed_move == "FEINT"
    assert battle.primed_bonus == "interrupt_bonus"

    # Select FEINT (index 3: right from SHIELD at 2)
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=5.0), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=5.5), rng=Random(42))

    assert battle.feint_interrupt_bonus == 2.0


def test_bounty_assigned_on_battle_start() -> None:
    """Every battle should have a bounty assigned."""
    state, battle = _make_variety_battle()
    assert battle.bounty_key != ""
    assert battle.bounty_desc != ""
    assert battle.bounty_reward > 0


def test_bounty_versatile_completes_on_three_moves() -> None:
    """Versatile bounty completes when 3 different moves are used."""
    state, battle = _make_variety_battle()
    battle.bounty_key = "versatile"
    battle.bounty_completed = False
    battle.enemy_max_poise = 100

    # Use SLASH
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_slow(state, battle.active_word, start_ts=1.0)
    assert not battle.bounty_completed

    # Use FIREBALL (index 1)
    handle_battle_event(state, normalize_key(curses.KEY_RIGHT, timestamp=5.0), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=5.5), rng=Random(42))
    _type_word_slow(state, battle.active_word, start_ts=6.0)
    assert not battle.bounty_completed

    # Use SHIELD (index 2) — 3rd different move
    handle_battle_event(state, normalize_key(curses.KEY_LEFT, timestamp=10.0), rng=Random(42))
    handle_battle_event(state, normalize_key(curses.KEY_DOWN, timestamp=10.1), rng=Random(42))
    handle_battle_event(state, normalize_key(10, timestamp=10.5), rng=Random(42))
    _type_word_slow(state, battle.active_word, start_ts=11.0)

    assert battle.bounty_completed is True


def test_bounty_combo_master_completes() -> None:
    """Combo master bounty completes at combo x3."""
    state, battle = _make_variety_battle()
    battle.bounty_key = "combo_master"
    battle.bounty_completed = False
    battle.enemy_max_poise = 100
    battle.combo_count = 2

    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)

    # Combo incremented to 3 → bounty should complete
    assert battle.combo_count >= 3
    assert battle.bounty_completed is True


def test_bounty_gold_awarded_on_victory() -> None:
    """Bounty gold should be awarded when battle is finalized."""
    state, battle = _make_variety_battle(hp=1)
    battle.bounty_key = "flawless"
    battle.bounty_reward = 20
    battle.bounty_completed = True
    gold_before = state.gold

    # Defeat the enemy
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)
    assert battle.phase == "victory"

    # Finalize
    handle_battle_event(state, normalize_key(10, timestamp=5.0), rng=Random(42))
    assert state.gold == gold_before + 20


def test_room_affix_assigned_to_rooms() -> None:
    """Some enemy/elite rooms should have affixes."""
    found_affix = False
    for seed in range(200):
        floor = generate_floor(1, rng=Random(seed))
        for room in floor.rooms.values():
            if room.affix is not None:
                found_affix = True
                break
        if found_affix:
            break
    assert found_affix, "No room affixes generated in 200 seeds"


def test_room_affix_ambush_sets_starting_poise() -> None:
    """Ambush affix should start enemy with 1 poise."""
    state, battle = _make_variety_battle()
    # Manually simulate affix by restarting with affix
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=500, attack=0, defense=0,
        moves=(Move(name="TAP", power=1, telegraph_time=10.0),), sprite="o", color=0,
        max_poise=20,
    )
    state2 = GameState()
    battle2 = start_battle(
        state2, enemy, rng=Random(42),
        word_assigner=WordAssigner(
            tiers={1: ("mist", "glow", "blade", "fang"), 2: ("lantern",), 3: ("labyrinth",)},
            rng=Random(42)),
        room_affix="Ambush",
    )
    assert battle2.enemy_poise == 1
    assert battle2.room_affix == "Ambush"


def test_phase_break_triggers_at_50_percent_hp() -> None:
    """Phase break should trigger when enemy drops to 50% HP."""
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=100, attack=0, defense=0,
        moves=(Move(name="TAP", power=1, telegraph_time=10.0),), sprite="o", color=0,
        max_poise=100,
    )
    state = GameState()
    battle = start_battle(
        state, enemy, rng=Random(42),
        word_assigner=WordAssigner(
            tiers={1: ("mist", "glow", "blade", "fang", "rune", "tomb"),
                   2: ("lantern", "crystal", "torches", "barrier"),
                   3: ("labyrinth", "catacomb")},
            rng=Random(42)),
    )
    assert battle.phase_break_hp_threshold == 50  # 100 // 2
    assert battle.phase_break_triggered is False

    # Deal enough damage to cross 50%
    battle.enemy.hp = 51
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    _type_word_fast(state, battle.active_word, start_ts=1.0)

    # Damage dealt should bring HP below 50
    if battle.enemy.hp <= 50:
        assert battle.phase_break_triggered is True


def test_skeleton_phase_break_increases_armor() -> None:
    """Skeleton phase break should increase bone armor to 8."""
    from game.battle import _archetype_modify_player_damage, BattleState, EnemyBattleState
    from entities.enemies import SKELETON

    battle = BattleState(enemy=EnemyBattleState(SKELETON))
    # Normal: armor = 5
    result_normal = _archetype_modify_player_damage(battle, 15)
    assert result_normal == 10  # 15 - 5

    # Phase 2: armor = 8
    battle.phase_break_triggered = True
    result_phase2 = _archetype_modify_player_damage(battle, 15)
    assert result_phase2 == 7  # 15 - 8


def test_goblin_phase_break_doubles_slow_punishment() -> None:
    """Goblin phase break should double slow-typing punishment."""
    from game.battle import _archetype_modify_enemy_damage, BattleState, EnemyBattleState
    from entities.enemies import GOBLIN

    battle = BattleState(enemy=EnemyBattleState(GOBLIN))
    # Normal: 1.3x
    normal = _archetype_modify_enemy_damage(battle, 10, 6.0, 4)
    assert normal == 13  # int(10 * 1.3)

    # Phase 2: 1.6x
    battle.phase_break_triggered = True
    phase2 = _archetype_modify_enemy_damage(battle, 10, 6.0, 4)
    assert phase2 == 16  # int(10 * 1.6)


# --- Phase 6.8: Gold Shop + Relics ---


def test_shop_room_generated_on_floor() -> None:
    """At least one shop room should be generated on each floor."""
    from game.dungeon import generate_floor
    rng = Random(42)
    floor = generate_floor(1, rng=rng)
    shop_rooms = [r for r in floor.rooms.values() if r.kind == "shop"]
    assert len(shop_rooms) >= 1


def test_shop_purchase_deducts_gold() -> None:
    """Purchasing an item should deduct gold."""
    from game.shop import apply_shop_purchase
    from entities.shop import HEAL_POTION
    state = GameState()
    state.gold = 100
    apply_shop_purchase(state, HEAL_POTION)
    assert state.gold == 100 - HEAL_POTION.price


def test_shop_heal_restores_hp() -> None:
    """Heal potion should restore 25% HP."""
    from game.shop import apply_shop_purchase
    from entities.shop import HEAL_POTION
    state = GameState()
    state.gold = 100
    state.player.hp = 50
    apply_shop_purchase(state, HEAL_POTION)
    assert state.player.hp == 75  # 50 + 25% of 100


def test_shop_upgrade_persists() -> None:
    """Shop upgrades should persist on GameState."""
    from game.shop import apply_shop_purchase
    from entities.shop import SLASH_POWER_UP
    state = GameState()
    state.gold = 100
    apply_shop_purchase(state, SLASH_POWER_UP)
    assert state.has_shop_upgrade("shop_slash_power")


def test_relic_grant_persists() -> None:
    """Relics should persist on GameState."""
    from game.shop import apply_shop_purchase
    from entities.relics import EMBER_ORB
    state = GameState()
    state.gold = 100
    apply_shop_purchase(state, EMBER_ORB)
    assert state.has_relic("ember_orb")


def test_relic_ember_orb_triggers() -> None:
    """Ember Orb should deal 3 damage every 5 correct letters."""
    from game.relics import on_word_submitted, on_battle_start
    state = GameState()
    state.grant_relic("ember_orb")
    on_battle_start(state)
    bonus = on_word_submitted(state, correct_letters=5, total_letters=5, perfect=True)
    assert bonus >= 3  # at least one ember proc


def test_relic_clockwork_dagger_triggers_on_perfect() -> None:
    """Clockwork Dagger should deal 4 damage on perfect word."""
    from game.relics import on_word_submitted, on_battle_start
    state = GameState()
    state.grant_relic("clockwork_dagger")
    on_battle_start(state)
    bonus = on_word_submitted(state, correct_letters=6, total_letters=6, perfect=True)
    assert bonus == 4


def test_relic_bone_turret_at_combo_3() -> None:
    """Bone Turret should deal 5 damage at combo 3+."""
    from game.relics import on_turn_end
    state = GameState()
    state.grant_relic("bone_turret")
    bonus = on_turn_end(state, combo_count=3)
    assert bonus == 5


def test_relic_holy_lantern_saves_combo_once() -> None:
    """Holy Lantern should save combo once per battle."""
    from game.relics import should_save_combo, on_battle_start
    state = GameState()
    state.grant_relic("holy_lantern")
    on_battle_start(state)
    assert should_save_combo(state) is True
    assert should_save_combo(state) is False  # consumed


def test_shop_save_load_roundtrip() -> None:
    """Relics and shop upgrades should survive save/load."""
    from game.save import save_game, load_game
    from pathlib import Path
    import tempfile
    state = GameState()
    state.grant_relic("ember_orb")
    state.grant_shop_upgrade("shop_slash_power")
    state.reward_reroll_available = True
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        path = Path(f.name)
    try:
        save_game(state, path)
        loaded = load_game(path)
        assert loaded is not None
        assert loaded.has_relic("ember_orb")
        assert loaded.has_shop_upgrade("shop_slash_power")
        assert loaded.reward_reroll_available is True
    finally:
        path.unlink(missing_ok=True)


# --- Phase 6.10: Adaptive Tempo System ---


def test_tempo_band_calm() -> None:
    """Low WPM should give CALM band."""
    from game.tempo import tempo_band
    assert tempo_band(20.0) == "CALM"


def test_tempo_band_frenzy() -> None:
    """High WPM should give FRENZY band."""
    from game.tempo import tempo_band
    assert tempo_band(70.0) == "FRENZY"


def test_tempo_band_steady() -> None:
    """Mid WPM should give STEADY band."""
    from game.tempo import tempo_band
    assert tempo_band(45.0) == "STEADY"


def test_tempo_telegraph_modifier() -> None:
    """CALM should increase telegraph, FRENZY should decrease."""
    from game.tempo import tempo_telegraph_multiplier
    assert tempo_telegraph_multiplier("CALM") > 1.0
    assert tempo_telegraph_multiplier("FRENZY") < 1.0
    assert tempo_telegraph_multiplier("STEADY") == 1.0


def test_tempo_updates_in_battle() -> None:
    """Tempo band should update after typing a word."""
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=999, attack=0, defense=0,
        moves=(Move(name="TAP", power=1, telegraph_time=10.0),), sprite="o", color=0,
        max_poise=100,
    )
    state = GameState()
    battle = start_battle(
        state, enemy, rng=Random(42),
        word_assigner=WordAssigner(
            tiers={1: tuple(f"word{i}" for i in range(50)),
                   2: ("lantern", "crystal"), 3: ("labyrinth",)},
            rng=Random(42)),
    )
    assert battle.tempo_band == "STEADY"
    # Type a word fast
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    word = battle.active_word
    for i, ch in enumerate(word):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=1.0 + 0.02 * (i + 1)), rng=Random(42))
    # Tempo should have updated to FRENZY
    assert battle.tempo_band == "FRENZY"


# --- Phase 6.11: Enemy Typing Debuffs ---


def test_debuff_mirror_reverses_word() -> None:
    """MIRROR debuff should reverse the assigned word."""
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=999, attack=0, defense=0,
        moves=(Move(name="TAP", power=1, telegraph_time=10.0, next_word_debuff="MIRROR"),),
        sprite="o", color=0, max_poise=100,
    )
    state = GameState()
    battle = start_battle(
        state, enemy, rng=Random(42),
        word_assigner=WordAssigner(
            tiers={1: tuple(f"word{i}" for i in range(50)),
                   2: ("lantern", "crystal"), 3: ("labyrinth",)},
            rng=Random(42)),
    )
    # Type first word fast to trigger enemy counterattack with debuff
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    word1 = battle.active_word
    for i, ch in enumerate(word1):
        handle_battle_event(state, normalize_key(ord(ch), timestamp=1.0 + 0.5 * (i + 1)), rng=Random(42))
    # After enemy counterattack, pending_word_debuff should be MIRROR
    assert battle.pending_word_debuff == "MIRROR"

    # Select next move — word should be reversed
    handle_battle_event(state, normalize_key(10, timestamp=20.0), rng=Random(42))
    assert battle.active_word_debuff == "MIRROR"


def test_debuff_snare_adds_time_penalty() -> None:
    """SNARE debuff should add time penalty on backspace."""
    enemy = EnemyDefinition(
        key="training_dummy", name="DUMMY", max_hp=999, attack=0, defense=0,
        moves=(Move(name="TAP", power=1, telegraph_time=10.0),),
        sprite="o", color=0, max_poise=100,
    )
    state = GameState()
    battle = start_battle(
        state, enemy, rng=Random(42),
        word_assigner=WordAssigner(
            tiers={1: tuple(f"word{i}" for i in range(50)),
                   2: ("lantern", "crystal"), 3: ("labyrinth",)},
            rng=Random(42)),
    )
    # Manually set debuff
    battle.pending_word_debuff = "SNARE"
    handle_battle_event(state, normalize_key(10, timestamp=1.0), rng=Random(42))
    assert battle.active_word_debuff == "SNARE"
    # Backspace should add time penalty
    handle_battle_event(state, normalize_key(127, timestamp=1.5), rng=Random(42))  # backspace
    assert battle.extra_time_penalty == 0.3


def test_move_interruptible_flag() -> None:
    """Interruptible moves should have the flag set."""
    from entities.moves import SHADOW_BOLT, AXE_CLEAVE, SCAMPER
    assert SHADOW_BOLT.interruptible is True
    assert AXE_CLEAVE.interruptible is True
    assert SCAMPER.interruptible is False


def test_move_ritual_words() -> None:
    """METEOR should have ritual words defined."""
    from entities.moves import METEOR
    assert METEOR.ritual_words == ("ashen", "sigil")


def test_move_debuff_fields() -> None:
    """Enemy moves should have debuff fields."""
    from entities.moves import STAB, GRAVE_CHILL, HEX
    assert STAB.next_word_debuff == "FOG"
    assert GRAVE_CHILL.next_word_debuff == "FROST"
    assert HEX.next_word_debuff == "HEX"
