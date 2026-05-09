import curses
import sys
from random import Random

GAME_ROWS = 67
GAME_COLS = 251

from engine.audio import cleanup as audio_cleanup, play_music, play_sfx, restart_music_if_stopped, stop_music
from engine.input import read_key
from entities.enemies import STANDARD_ENEMIES, EnemyDefinition
from entities.perks import (
    CURSE_POOL,
    MOVE_UPGRADES,
    PERK_POOL,
    MoveUpgrade,
    PerkDefinition,
)
from game.battle import handle_battle_event, start_battle
from game.dungeon import generate_floor
from game.shop import apply_shop_purchase, can_afford, draft_shop_inventory
from game.rewards import (
    apply_boss_reward,
    apply_micro_reward,
    draft_boss_reward,
    draft_micro_rewards,
    should_offer_micro_reward,
)
from game.leaderboard import load_leaderboard, record_entry
from game.save import all_slots_info, delete_save, has_save, load_game, save_game, save_info
from game.score import calculate_score
from game.state import GameState, RunHistory, RunStats
from ui.battle_view import render_battle_screen
from ui.campfire_view import render_campfire_screen
from ui.dungeon_view import render_dungeon_screen
from ui.guide_view import render_guide_screen
from ui.leaderboard_view import render_leaderboard_screen
from ui.menu_view import render_menu_screen
from ui.perk_view import render_perk_screen
from ui.renderer import MIN_SCREEN_COLS, MIN_SCREEN_ROWS, ColorPair, Renderer
from ui.reward_view import render_reward_screen
from ui.score_view import render_score_screen
from ui.shop_view import render_shop_screen
from ui.shrine_view import render_shrine_screen
from ui.transition_view import play_transition
from ui.tutorial_view import render_tutorial_screen, tutorial_page_count

# --- Gold / XP reward constants ---
GOLD_PER_ENEMY = 15
GOLD_ELITE_BONUS = 25
GOLD_BOSS_BONUS = 50
XP_PER_ENEMY = 20
XP_ELITE_BONUS = 30
XP_FLOOR_CLEAR = 50
DEATH_GOLD_LOSS_PCT = 0.30


def _draft_perks(
    state: GameState,
    rng: Random,
) -> list[PerkDefinition]:
    """Pick up to 3 perks the player hasn't collected yet."""

    available = [p for p in PERK_POOL if p.key not in state.perks]
    rng.shuffle(available)
    return available[:3]


def _run_perk_selection(
    stdscr: curses.window,
    renderer: Renderer,
    state: GameState,
    rng: Random,
) -> None:
    """Show the perk selection screen and wait for the player to choose."""

    choices = _draft_perks(state, rng)
    if not choices:
        return

    selected = 0
    while True:
        if not render_perk_screen(renderer, choices, selected):
            read_key(stdscr)
            continue

        event = read_key(stdscr)
        if event.kind == "arrow_up" and selected > 0:
            selected -= 1
        elif event.kind == "arrow_down" and selected < len(choices) - 1:
            selected += 1
        elif event.kind == "enter":
            state.grant_perk(choices[selected].key)
            return


def _run_campfire(
    stdscr: curses.window,
    renderer: Renderer,
    state: GameState,
    rng: Random,
) -> None:
    """Show the campfire choice screen: Rest (heal 30%) or Sharpen (upgrade a move)."""

    available_upgrades = [u for u in MOVE_UPGRADES if not state.has_move_upgrade(u.key)]
    selected = 0
    show_upgrades = False
    sub_selected = 0

    while True:
        if not render_campfire_screen(renderer, selected, available_upgrades, sub_selected, show_upgrades):
            read_key(stdscr)
            continue

        event = read_key(stdscr)

        if not show_upgrades:
            if event.kind == "arrow_up" and selected > 0:
                selected -= 1
            elif event.kind == "arrow_down" and selected < 1:
                selected += 1
            elif event.kind == "enter":
                if selected == 0:
                    heal_amount = int(state.player.max_hp * 0.20)
                    if state.has_curse("weaker_heals"):
                        heal_amount //= 2
                    state.player.hp = min(state.player.max_hp, state.player.hp + heal_amount)
                    _apply_second_wind(state)
                    return
                else:
                    if not available_upgrades:
                        return
                    show_upgrades = True
                    sub_selected = 0
        else:
            if event.kind == "arrow_up" and sub_selected > 0:
                sub_selected -= 1
            elif event.kind == "arrow_down" and sub_selected < len(available_upgrades) - 1:
                sub_selected += 1
            elif event.kind == "enter":
                state.grant_move_upgrade(available_upgrades[sub_selected].key)
                return


def _run_shrine(
    stdscr: curses.window,
    renderer: Renderer,
    state: GameState,
    rng: Random,
) -> None:
    """Show the shrine choice screen: Sacrifice, Dark Bargain, or Leave."""

    selected = 0
    while True:
        if not render_shrine_screen(renderer, selected, state.player.hp, state.player.max_hp):
            read_key(stdscr)
            continue

        event = read_key(stdscr)
        if event.kind == "arrow_up" and selected > 0:
            selected -= 1
        elif event.kind == "arrow_down" and selected < 2:
            selected += 1
        elif event.kind == "enter":
            if selected == 0:
                hp_cost = state.player.max_hp // 5
                state.player.hp = max(1, state.player.hp - hp_cost)
                _run_perk_selection(stdscr, renderer, state, rng)
                return
            elif selected == 1:
                available_curses = [c for c in CURSE_POOL if not state.has_curse(c.key)]
                if available_curses:
                    curse = rng.choice(available_curses)
                    state.grant_curse(curse.key)
                _run_perk_selection(stdscr, renderer, state, rng)
                return
            else:
                return


def _run_shop(
    stdscr: curses.window,
    renderer: Renderer,
    state: GameState,
    rng: Random,
) -> None:
    """Show the shop screen and let the player buy items."""

    from entities.relics import RelicDefinition

    items = draft_shop_inventory(state, rng)
    purchased: set[int] = set()
    selected = 0
    status_msg = ""
    max_sel = len(items)  # includes "Leave" at index len(items)

    while True:
        if not render_shop_screen(renderer, items, purchased, selected, state.gold, status_msg):
            read_key(stdscr)
            continue

        event = read_key(stdscr)
        if event.kind == "arrow_up" and selected > 0:
            selected -= 1
        elif event.kind == "arrow_down" and selected < max_sel:
            selected += 1
        elif event.kind == "enter":
            if selected == len(items):
                return  # Leave shop
            if selected in purchased:
                status_msg = "Already purchased."
            elif not can_afford(state, items[selected]):
                status_msg = "Not enough gold!"
            else:
                status_msg = apply_shop_purchase(state, items[selected])
                purchased.add(selected)


def _run_boss_reward(
    stdscr: curses.window,
    renderer: Renderer,
    state: GameState,
    rng: Random,
) -> None:
    """Show the boss reward choice: rare perk OR full heal."""

    choices = draft_boss_reward(state, rng)
    selected = 0
    while True:
        if not render_reward_screen(renderer, "BOSS DEFEATED!", "Choose your reward.", choices, selected):
            read_key(stdscr)
            continue
        event = read_key(stdscr)
        if event.kind == "arrow_left" and selected > 0:
            selected -= 1
        elif event.kind == "arrow_right" and selected < 1:
            selected += 1
        elif event.kind == "enter":
            apply_boss_reward(state, choices[selected])
            return


def _run_micro_reward(
    stdscr: curses.window,
    renderer: Renderer,
    state: GameState,
    rng: Random,
) -> None:
    """Show a quick 2-choice micro-reward screen."""

    choices = draft_micro_rewards(rng)
    selected = 0
    while True:
        if not render_reward_screen(renderer, "VICTORY BONUS!", "Pick a quick reward.", choices, selected):
            read_key(stdscr)
            continue
        event = read_key(stdscr)
        if event.kind == "arrow_left" and selected > 0:
            selected -= 1
        elif event.kind == "arrow_right" and selected < 1:
            selected += 1
        elif event.kind == "enter":
            apply_micro_reward(state, choices[selected])
            return


def _apply_second_wind(state: GameState) -> None:
    """If player has SECOND_WIND and hasn't used it this floor, remove a curse."""
    if state.has_perk("second_wind") and not state.second_wind_used:
        removed = state.remove_one_curse()
        if removed is not None:
            state.second_wind_used = True


def _play_lunge(renderer: Renderer, state: GameState, *, hero: bool) -> None:
    """Animate a sprite lunging toward the opponent and returning."""

    battle = state.battle
    if battle is None:
        return

    # Hero lunges right+up toward enemy; enemy lunges left+down toward hero
    if hero:
        keyframes = [
            (6, -1),    # lunge forward
            (12, -2),   # peak
            (6, -1),    # returning
            (0, 0),     # back to start
        ]
    else:
        keyframes = [
            (-6, 1),    # lunge forward
            (-12, 2),   # peak
            (-6, 1),    # returning
            (0, 0),     # back to start
        ]

    for dx, dy in keyframes:
        if hero:
            battle.hero_anim_offset_x = dx
            battle.hero_anim_offset_y = dy
        else:
            battle.enemy_anim_offset_x = dx
            battle.enemy_anim_offset_y = dy
        render_battle_screen(renderer, state)
        curses.napms(50)

    # Ensure offsets are zeroed
    battle.hero_anim_offset_x = 0
    battle.hero_anim_offset_y = 0
    battle.enemy_anim_offset_x = 0
    battle.enemy_anim_offset_y = 0


def _play_victory_celebration(renderer: Renderer, stdscr: curses.window) -> None:
    """Play a brief victory celebration overlay."""
    rows, cols = stdscr.getmaxyx()
    cx = cols // 2
    cy = rows // 2

    banner = [
        " __      __ _____  _____ _______ ____  _______     __",
        " \\ \\    / /|_   _|/ ____|__   __/ __ \\|  __ \\ \\   / /",
        "  \\ \\  / /   | | | |       | | | |  | | |__) \\ \\_/ / ",
        "   \\ \\/ /    | | | |       | | | |  | |  _  / \\   /  ",
        "    \\  /    _| |_| |____   | | | |__| | | \\ \\  | |   ",
        "     \\/    |_____|\\_____|  |_|  \\____/|_|  \\_\\ |_|   ",
    ]

    sparkle_frames = [
        # (row_offset, col_offset, char)
        [(-5, -20, "*"), (-3, 18, "*"), (-6, -8, "."), (-4, 25, "."),
         (4, -15, "*"), (5, 12, "*"), (3, -25, "."), (6, 22, ".")],
        [(-4, -22, "."), (-5, 15, "."), (-3, -12, "*"), (-6, 20, "*"),
         (5, -18, "."), (4, 16, "."), (6, -10, "*"), (3, 28, "*")],
        [(-6, -18, "*"), (-4, 22, "*"), (-5, -5, "."), (-3, 10, "."),
         (3, -20, "*"), (6, 14, "*"), (5, -28, "."), (4, 8, ".")],
    ]

    for frame_idx in range(6):
        renderer.clear()
        renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")

        # Draw banner
        bw = max(len(l) for l in banner)
        bx = cx - bw // 2
        by = cy - len(banner) // 2 - 2
        for i, line in enumerate(banner):
            renderer.draw_text(by + i, bx, line,
                               pair=ColorPair.HIGHLIGHT, attr=curses.A_BOLD)

        # Subtitle
        renderer.draw_centered(by + len(banner) + 2, cols, "Enemy Defeated!",
                               pair=ColorPair.HP_FILL, attr=curses.A_BOLD)

        # Sparkles
        sparkles = sparkle_frames[frame_idx % len(sparkle_frames)]
        for dy, dx, ch in sparkles:
            sr, sc = cy + dy, cx + dx
            if 1 <= sr < rows - 1 and 1 <= sc < cols - 1:
                pair = ColorPair.HIGHLIGHT if ch == "*" else ColorPair.TYPING_PENDING
                renderer.draw_text(sr, sc, ch, pair=pair, attr=curses.A_BOLD)

        renderer.refresh()
        curses.napms(180)


# ---------------------------------------------------------------------------
# Move-specific visual effects (data-driven ASCII animations)
# ---------------------------------------------------------------------------

# Each frame: list of (row_frac, col_frac, text, color_pair)
# Fractions 0.0 = hero tip, 1.0 = enemy core
# row_offset and col_offset are pixel adjustments from the interpolated point

_MoveFrame = list[tuple[float, int, int, str, "ColorPair"]]


def _ml(frac: float, row_off: int, col_off: int, lines: list[str], pair: ColorPair) -> _MoveFrame:
    """Build a multi-line frame block at one interpolation point."""
    return [(frac, row_off + i, col_off, line, pair) for i, line in enumerate(lines)]


# ---------------------------------------------------------------------------
# Player move effects — travel from hero (0.0) to enemy (1.0)
# ---------------------------------------------------------------------------

_SLASH_FRAMES: list[_MoveFrame] = [
    _ml(0.18, -1, -1, [
        " /",
        "/ ",
    ], ColorPair.HIGHLIGHT),
    _ml(0.36, -1, -2, [
        "  //",
        " // ",
        "//  ",
    ], ColorPair.HIGHLIGHT),
    _ml(0.56, -1, -3, [
        "   ///",
        " ///  ",
        "///   ",
    ], ColorPair.HIGHLIGHT) + [
        (0.56, 0, 4, "'", ColorPair.TYPING_PENDING),
    ],
    _ml(0.76, -1, -5, [
        "     ////>",
        "  ////    ",
        "////      ",
    ], ColorPair.HIGHLIGHT),
    _ml(0.92, -2, -5, [
        "    /\\    ",
        "---/  \\---",
        "  / XX \\  ",
        "---\\  /---",
        "    \\/    ",
    ], ColorPair.WARNING) + [
        (0.92, -2, -1, "/\\", ColorPair.HIGHLIGHT),
        (0.92, 2, -1, "\\/", ColorPair.HIGHLIGHT),
    ],
    _ml(0.95, -1, -4, [
        "  x   x  ",
        "   \\ /   ",
        "    '    ",
    ], ColorPair.TYPING_PENDING),
]

_FIREBALL_FRAMES: list[_MoveFrame] = [
    [
        (0.16, 0, 0, ".", ColorPair.HIGHLIGHT),
        (0.16, -1, -1, "'", ColorPair.WARNING),
    ],
    _ml(0.32, -1, -2, [
        "  .  ",
        " (o)~",
        "  '  ",
    ], ColorPair.HIGHLIGHT),
    _ml(0.50, -1, -3, [
        "  .-^. ",
        " <(o)>~",
        "  `-v' ",
    ], ColorPair.WARNING),
    _ml(0.68, -1, -4, [
        "   .-^-.",
        "~<( @ )>~",
        "   `-v-'",
    ], ColorPair.HIGHLIGHT),
    _ml(0.90, -2, -4, [
        "   .-^-.",
        " /%###%\\ ",
        "<##@@@##>",
        " \\%###%/ ",
        "   `-v-' ",
    ], ColorPair.WARNING) + [
        (0.90, 0, -4, "<##@@@##>", ColorPair.HIGHLIGHT),
    ],
    _ml(0.94, -1, -4, [
        "  . ' .  ",
        " '  *  ' ",
        "  . ' .  ",
    ], ColorPair.TYPING_PENDING) + [
        (0.94, 0, 0, "*", ColorPair.HIGHLIGHT),
    ],
]

_SHIELD_FRAMES: list[_MoveFrame] = [
    [
        (0.02, -1, 0, "+", ColorPair.HIGHLIGHT),
        (0.02, 0, -1, "[ ]", ColorPair.TITLE),
        (0.02, 1, 0, "+", ColorPair.HIGHLIGHT),
    ],
    _ml(0.03, -1, -3, [
        "  .+.  ",
        " [ + ] ",
        "  '+'  ",
    ], ColorPair.TITLE) + [
        (0.03, 0, 0, "+", ColorPair.HIGHLIGHT),
    ],
    _ml(0.04, -2, -5, [
        "   .---.   ",
        " /  + +  \\ ",
        "|  [###]  |",
        " \\  + +  / ",
        "   '---'   ",
    ], ColorPair.TITLE) + [
        (0.04, 0, -1, "[###]", ColorPair.HP_FILL),
    ],
    _ml(0.05, -2, -6, [
        "  /=====\\  ",
        " || + + || ",
        "|| [###] ||",
        " || + + || ",
        "  \\=====/  ",
    ], ColorPair.TITLE) + [
        (0.05, 0, -2, "[###]", ColorPair.HP_FILL),
    ],
    _ml(0.07, -2, -6, [
        " .*=====*. ",
        "<| ++++ |> ",
        "|| [###] ||",
        "<| ++++ |> ",
        " '.*=*.'   ",
    ], ColorPair.HIGHLIGHT) + [
        (0.07, 0, -2, "[###]", ColorPair.HP_FILL),
    ],
    _ml(0.08, -1, -4, [
        "  . . .  ",
        " [     ] ",
        "  ' ' '  ",
    ], ColorPair.TYPING_PENDING),
]

_FEINT_FRAMES: list[_MoveFrame] = [
    [
        (0.24, -2, 0, "'", ColorPair.TYPING_PENDING),
        (0.30, 1, 1, "'", ColorPair.TYPING_PENDING),
    ],
    [
        (0.38, -1, -1, "..>", ColorPair.TYPING_PENDING),
        (0.46, 1, -1, "..>", ColorPair.TYPING_PENDING),
    ],
    [
        (0.54, -2, -1, "-->", ColorPair.TYPING_PENDING),
        (0.62, 2, -1, "-->", ColorPair.HIGHLIGHT),
    ],
    _ml(0.78, -1, -4, [
        "    .   ",
        "=====>  ",
        "    '   ",
    ], ColorPair.HIGHLIGHT),
    _ml(0.91, -2, -6, [
        "   . ! .   ",
        "---< ! >---",
        "  --<!>--  ",
        "---< ! >---",
        "   ' ! '   ",
    ], ColorPair.WARNING),
    [
        (0.94, -1, -2, "'   '", ColorPair.TYPING_PENDING),
        (0.94, 0, 0, ".", ColorPair.HIGHLIGHT),
        (0.94, 1, -2, "'   '", ColorPair.TYPING_PENDING),
    ],
]

_MOVE_EFFECTS: dict[str, list[_MoveFrame]] = {
    "SLASH": _SLASH_FRAMES,
    "FIREBALL": _FIREBALL_FRAMES,
    "SHIELD": _SHIELD_FRAMES,
    "FEINT": _FEINT_FRAMES,
}


# ---------------------------------------------------------------------------
# Enemy move effects — travel from enemy (~0.85) to hero (~0.10)
# Each enemy move now has its own unique animation
# ---------------------------------------------------------------------------

_STAB_FRAMES: list[_MoveFrame] = [
    [
        (0.86, 0, 0, "<", ColorPair.ENEMY_GOBLIN),
        (0.90, -1, 1, "'", ColorPair.TYPING_PENDING),
    ],
    _ml(0.72, -1, -2, [
        " /|",
        "<= ",
        " \\|",
    ], ColorPair.ENEMY_GOBLIN),
    _ml(0.56, -1, -4, [
        "  /|",
        "<==|",
        "  \\|",
    ], ColorPair.HIGHLIGHT),
    _ml(0.34, -1, -6, [
        "   /| ",
        "<====|",
        "   \\| ",
    ], ColorPair.WARNING),
    _ml(0.12, -2, -4, [
        "   /\\   ",
        "  <||   ",
        "<==XX== ",
        "  <||   ",
        "   \\/   ",
    ], ColorPair.WARNING),
    _ml(0.10, -1, -3, [
        "  'x'  ",
        "   '   ",
        "  'x'  ",
    ], ColorPair.TYPING_PENDING),
]

_DIRT_TOSS_FRAMES: list[_MoveFrame] = [
    [
        (0.86, 0, 0, ".", ColorPair.DEFAULT),
        (0.84, -1, -2, ",", ColorPair.TYPING_PENDING),
        (0.82, 1, -1, "'", ColorPair.TYPING_PENDING),
    ],
    [
        (0.74, -1, -3, " .", ColorPair.DEFAULT),
        (0.72, 0, -1, ",o'", ColorPair.ENEMY_GOBLIN),
        (0.70, 1, -2, "^ .", ColorPair.DEFAULT),
    ],
    _ml(0.58, -1, -4, [
        " .  ^  . ",
        "', (o) ,'",
        " .  v  . ",
    ], ColorPair.DEFAULT) + [
        (0.58, 0, -1, "(o)", ColorPair.HIGHLIGHT),
    ],
    _ml(0.34, -2, -6, [
        " .  ^ .  ^ ",
        "^ ,/ \\, ^  ",
        "',(###).,' ",
        "v /___\\\\ v ",
        " '  '  '   ",
    ], ColorPair.DEFAULT) + [
        (0.34, 0, -3, "(###)", ColorPair.WARNING),
    ],
    _ml(0.12, -2, -6, [
        " .  ^ .  ^ ",
        "^ ,/ \\, .^ ",
        "',(#####),'",
        "v \\\\_// v  ",
        " '  ' '  ' ",
    ], ColorPair.WARNING),
    _ml(0.10, -1, -4, [
        "  . . .  ",
        " .     . ",
        "  ' . '  ",
    ], ColorPair.TYPING_PENDING),
]

_SCAMPER_FRAMES: list[_MoveFrame] = [
    [
        (0.90, 0, 0, "<<", ColorPair.ENEMY_GOBLIN),
        (0.96, 1, 0, "..", ColorPair.TYPING_PENDING),
    ],
    [
        (0.78, -1, -2, "<<\\", ColorPair.ENEMY_GOBLIN),
        (0.86, 0, -1, "<<", ColorPair.TYPING_PENDING),
        (0.94, 1, 0, "<<", ColorPair.TYPING_PENDING),
    ],
    [
        (0.66, -1, -3, "<<<<", ColorPair.ENEMY_GOBLIN),
        (0.74, 0, -2, "<<<", ColorPair.ENEMY_GOBLIN),
        (0.82, 1, -1, "<<", ColorPair.TYPING_PENDING),
    ],
    _ml(0.40, -2, -6, [
        "  //////  ",
        "<<<<<<<<< ",
        "  \\\\\\\\   ",
    ], ColorPair.WARNING),
    _ml(0.14, -2, -6, [
        "  //  //  ",
        " ///||/// ",
        "<<<=XX=<<<",
        " \\\\\\||\\\\\\",
        "  \\\\  \\\\  ",
    ], ColorPair.WARNING),
    _ml(0.10, -1, -3, [
        "  .   .  ",
        " '     ' ",
        "  .   .  ",
    ], ColorPair.TYPING_PENDING),
]

_BONE_CLUB_FRAMES: list[_MoveFrame] = [
    [
        (0.88, -2, 0, "o==o", ColorPair.ENEMY_SKELETON),
    ],
    [
        (0.76, -2, -2, " o==o", ColorPair.ENEMY_SKELETON),
        (0.76, -1, -1, "  \\", ColorPair.ENEMY_SKELETON),
    ],
    _ml(0.60, -2, -4, [
        "   o==o",
        "    \\\\",
        " <===  ",
    ], ColorPair.ENEMY_SKELETON),
    _ml(0.38, -2, -6, [
        "    o==o   ",
        "     \\\\    ",
        "<==== \\\\   ",
    ], ColorPair.HIGHLIGHT),
    _ml(0.12, -2, -6, [
        "    o==o    ",
        " ---/ /---  ",
        "<=== XX ===>",
        " ---\\ \\---  ",
        "    o==o    ",
    ], ColorPair.WARNING),
    _ml(0.10, -1, -4, [
        "  *   *  ",
        "   ' '   ",
        "  *   *  ",
    ], ColorPair.TYPING_PENDING),
]

_GRAVE_CHILL_FRAMES: list[_MoveFrame] = [
    [
        (0.86, 0, 0, "*", ColorPair.TITLE),
        (0.88, 1, 1, ".", ColorPair.TYPING_PENDING),
    ],
    _ml(0.74, -1, -2, [
        " .*. ",
        "~ * ~",
        " ' ' ",
    ], ColorPair.TITLE),
    _ml(0.58, -1, -4, [
        "  __*__  ",
        " <<***<< ",
        "  \\_|_/  ",
    ], ColorPair.TITLE),
    _ml(0.34, -2, -6, [
        "   .-*-..  ",
        " _/*****\\_ ",
        "<<__***__<<",
        "  \\_***_/  ",
        "   '---'   ",
    ], ColorPair.TITLE),
    _ml(0.12, -2, -5, [
        "  .-***-.  ",
        " /_*_*_*\\ ",
        "<*_**X**_*>",
        " \\_*_*_*/ ",
        "  '-----'  ",
    ], ColorPair.TITLE) + [
        (0.12, 0, 0, "X", ColorPair.WARNING),
    ],
    _ml(0.10, -1, -4, [
        "  *  *  * ",
        " *  .  *  ",
        "  *  *  * ",
    ], ColorPair.TYPING_PENDING),
]

_RATTLE_FRAMES: list[_MoveFrame] = [
    [
        (0.88, 0, 0, "x", ColorPair.ENEMY_SKELETON),
        (0.86, -1, -1, "o", ColorPair.ENEMY_SKELETON),
    ],
    [
        (0.74, -1, -2, "x o", ColorPair.ENEMY_SKELETON),
        (0.72, 1, -2, "o x", ColorPair.ENEMY_SKELETON),
    ],
    _ml(0.58, -1, -4, [
        " x  ^  x ",
        "<x x x x<",
        " x  v  x ",
    ], ColorPair.ENEMY_SKELETON),
    _ml(0.34, -2, -6, [
        " x  ^  x  ",
        "<x\\\\ | //x<",
        "  == o ==  ",
        "<x// | \\\\x<",
        " x  v  x  ",
    ], ColorPair.HIGHLIGHT),
    _ml(0.12, -2, -6, [
        " x  ^  x  ",
        "<x\\\\ | //x<",
        "  ==XX==   ",
        "<x// | \\\\x<",
        " x  v  x  ",
    ], ColorPair.WARNING),
    _ml(0.10, -1, -3, [
        "  x   x  ",
        "   ' '   ",
        "  x   x  ",
    ], ColorPair.TYPING_PENDING),
]

_CRUSH_FRAMES: list[_MoveFrame] = [
    [
        (0.86, 0, 0, "[_]", ColorPair.ENEMY_ORC),
    ],
    _ml(0.72, -1, -3, [
        "  ||  ",
        "<<[##]",
        "  ||  ",
    ], ColorPair.ENEMY_ORC),
    _ml(0.56, -1, -4, [
        "  ||||  ",
        "<<[####]",
        "  ||||  ",
    ], ColorPair.ENEMY_ORC),
    _ml(0.34, -2, -6, [
        "   ||||   ",
        " __[####]  ",
        "<<[####]<<",
        " \\_[____]  ",
        "   ||||   ",
    ], ColorPair.HIGHLIGHT),
    _ml(0.12, -2, -6, [
        "  _||||_  ",
        " / #### \\ ",
        "| [ XX ] |",
        " \\_####_/ ",
        "   /||\\   ",
    ], ColorPair.WARNING),
    _ml(0.10, -1, -4, [
        "  ..##..  ",
        "   ####   ",
        "  ..##..  ",
    ], ColorPair.TYPING_PENDING),
]

_AXE_CLEAVE_FRAMES: list[_MoveFrame] = [
    _ml(0.86, -2, -1, [
        "  __",
        "<=/ ",
        "  \\\\",
    ], ColorPair.ENEMY_ORC),
    _ml(0.72, -2, -3, [
        "   ___",
        "<==/##",
        "   \\\\_",
    ], ColorPair.ENEMY_ORC),
    _ml(0.56, -2, -5, [
        "    ____",
        "<===/###",
        "    \\\\__",
    ], ColorPair.HIGHLIGHT),
    _ml(0.34, -2, -7, [
        "     _____",
        "<====/#####",
        "     \\\\____",
    ], ColorPair.WARNING),
    _ml(0.12, -2, -8, [
        "    ____     ",
        "<==/####\\\\---",
        "  /## XX ##\\\\",
        "---\\\\####/==>",
        "     ----    ",
    ], ColorPair.WARNING),
    _ml(0.10, -1, -4, [
        "  \\\\  \\\\  ",
        "   \\\\ //  ",
        "    ' '   ",
    ], ColorPair.TYPING_PENDING),
]

_WAR_CRY_FRAMES: list[_MoveFrame] = [
    [
        (0.86, 0, 0, "!", ColorPair.ENEMY_ORC),
    ],
    _ml(0.72, -1, -2, [
        "  !  ",
        " (!) ",
        "  !  ",
    ], ColorPair.HIGHLIGHT),
    _ml(0.56, -1, -4, [
        "  ((!))  ",
        "<<(! !)<<",
        "  ((!))  ",
    ], ColorPair.ENEMY_ORC),
    _ml(0.34, -2, -6, [
        "   .-!-.   ",
        "  ((!!!))  ",
        "<<((!!!))<<",
        "  ((!!!))  ",
        "   '-!-'   ",
    ], ColorPair.WARNING),
    _ml(0.12, -2, -6, [
        " .-(!!!)-. ",
        "/ (( ! )) \\",
        "|((! X !))|",
        "\\ (( ! )) /",
        " '-(!!!)-' ",
    ], ColorPair.WARNING),
    _ml(0.10, -1, -5, [
        "  )   )   ) ",
        " (   (   (  ",
        "  )   )   ) ",
    ], ColorPair.TYPING_PENDING),
]

_HEX_FRAMES: list[_MoveFrame] = [
    [
        (0.88, 0, 0, "~", ColorPair.ENEMY_DARK_WIZARD),
        (0.90, -1, -1, ".", ColorPair.TYPING_PENDING),
    ],
    _ml(0.74, -1, -2, [
        " .~. ",
        "<{~}<",
        " 'v' ",
    ], ColorPair.ENEMY_DARK_WIZARD),
    _ml(0.58, -2, -4, [
        "   ~~~   ",
        " <{ x }> ",
        "  ~{~}~  ",
        "   ~~~   ",
    ], ColorPair.ENEMY_DARK_WIZARD),
    _ml(0.34, -2, -6, [
        "  .-x-x-.  ",
        " <{ x x }< ",
        "<{  xXx  }<",
        " <{ x x }< ",
        "  '-x-x-'  ",
    ], ColorPair.ENEMY_DARK_WIZARD),
    _ml(0.12, -2, -7, [
        "  .-x-x-x-.  ",
        " / <{ x }> \\ ",
        "|<{  xXx  }>|",
        " \\ <{ x }> / ",
        "  '-x-x-x-'  ",
    ], ColorPair.ENEMY_DARK_WIZARD) + [
        (0.12, 0, -1, "xXx", ColorPair.WARNING),
    ],
    _ml(0.10, -1, -4, [
        "  ~  ~  ~ ",
        " ~  .  ~  ",
        "  ~  ~  ~ ",
    ], ColorPair.TYPING_PENDING),
]

_SHADOW_BOLT_FRAMES: list[_MoveFrame] = [
    [
        (0.86, 0, 0, "<", ColorPair.ENEMY_DARK_WIZARD),
    ],
    [
        (0.72, 0, -2, "<<~", ColorPair.ENEMY_DARK_WIZARD),
        (0.72, -1, 1, ".", ColorPair.TYPING_PENDING),
    ],
    _ml(0.56, -1, -4, [
        "   .^. ",
        "<<{@}==",
        "   'v' ",
    ], ColorPair.ENEMY_DARK_WIZARD),
    _ml(0.34, -1, -6, [
        "    .^.   ",
        "<<<{@@}===",
        "    'v'   ",
    ], ColorPair.WARNING),
    _ml(0.12, -2, -6, [
        "   .\\/..   ",
        " <-{@@}->  ",
        "<<@@ XX @@>",
        " <-{@@}->  ",
        "   '../\\   ",
    ], ColorPair.ENEMY_DARK_WIZARD) + [
        (0.12, 0, -1, "XX", ColorPair.WARNING),
    ],
    _ml(0.10, -1, -4, [
        "  .   .  ",
        " '  .  ' ",
        "  .   .  ",
    ], ColorPair.TYPING_PENDING),
]

_METEOR_FRAMES: list[_MoveFrame] = [
    [
        (0.88, -8, 0, "*", ColorPair.HIGHLIGHT),
    ],
    _ml(0.78, -7, -1, [
        "  *",
        " / ",
    ], ColorPair.WARNING),
    _ml(0.66, -6, -2, [
        "   .*",
        "  /o ",
        " /   ",
    ], ColorPair.WARNING),
    _ml(0.52, -4, -3, [
        "    .*",
        "   /@@",
        "  /   ",
    ], ColorPair.HIGHLIGHT),
    _ml(0.32, -3, -5, [
        "     .'. ",
        "   _/@@\\\\",
        " _/@@@@ \\\\",
    ], ColorPair.WARNING),
    _ml(0.12, -2, -7, [
        "    .-^-..   ",
        "  _/#####\\\\_ ",
        " <##@@@@@##> ",
        "  \\\\_#####_/ ",
        "    \\\\_|_/   ",
    ], ColorPair.WARNING) + [
        (0.12, 0, -5, "<##@@@@@##>", ColorPair.HIGHLIGHT),
    ],
    _ml(0.10, -1, -6, [
        "   /^^^^^\\   ",
        "  <_#####_>  ",
        "   '     '   ",
    ], ColorPair.TYPING_PENDING),
]

# Fallback for unknown enemy moves
_ENEMY_PHYSICAL_FRAMES: list[_MoveFrame] = _STAB_FRAMES

_ENEMY_MOVE_EFFECTS: dict[str, list[_MoveFrame]] = {
    # Goblin
    "STAB": _STAB_FRAMES,
    "DIRT TOSS": _DIRT_TOSS_FRAMES,
    "SCAMPER": _SCAMPER_FRAMES,
    # Skeleton
    "BONE CLUB": _BONE_CLUB_FRAMES,
    "GRAVE CHILL": _GRAVE_CHILL_FRAMES,
    "RATTLE": _RATTLE_FRAMES,
    # Evil Robot
    "CRUSH": _CRUSH_FRAMES,
    "AXE CLEAVE": _AXE_CLEAVE_FRAMES,
    "WAR CRY": _WAR_CRY_FRAMES,
    # Dark Wizard
    "HEX": _HEX_FRAMES,
    "SHADOW BOLT": _SHADOW_BOLT_FRAMES,
    "METEOR": _METEOR_FRAMES,
}

_ENEMY_MOVE_SFX: dict[str, str] = {
    "STAB": "goblin_stab",
    "DIRT TOSS": "dirt_throw_skeleton",
    "SCAMPER": "quick_footsteps_goblin",
    "BONE CLUB": "bone_hit_skeleton",
    "GRAVE CHILL": "icy_wind_skeleton",
    "RATTLE": "bone_rattling_skeleton",
    "CRUSH": "metal_slam_robot",
    "AXE CLEAVE": "metal_cleave_robot",
    "WAR CRY": "alarm_robot",
    "HEX": "whisper_wizard",
    "SHADOW BOLT": "blast_wizard",
    "METEOR": "explostion_wizard",
}


def _play_move_effect(
    renderer: Renderer, state: GameState, move_name: str,
    *, enemy: bool = False,
) -> None:
    """Play a move-specific visual effect in the battle arena."""

    battle = state.battle
    if battle is None:
        return

    # Play sound effects
    if enemy:
        sfx = _ENEMY_MOVE_SFX.get(move_name)
        if sfx:
            play_sfx(sfx)
    else:
        _MOVE_SFX: dict[str, str] = {
            "SLASH": "slash",
            "FIREBALL": "fireball",
            "SHIELD": "shield",
        }
        sfx = _MOVE_SFX.get(move_name)
        if sfx:
            play_sfx(sfx)

    if enemy:
        frames = _ENEMY_MOVE_EFFECTS.get(move_name, _ENEMY_PHYSICAL_FRAMES)
    else:
        frames = _MOVE_EFFECTS.get(move_name)
    if not frames:
        return

    rows, cols = renderer.stdscr.getmaxyx()
    arena_h = rows - 12 - 12 - 1  # CMD_H + TYPE_H + border
    arena_top = 2

    # Hero tip: lower-left, front edge
    hero_row = arena_top + arena_h - 3
    hero_col = 6 + 40  # right edge of hero sprite area

    # Enemy core: upper-right, front edge
    enemy_row = arena_top + 8
    enemy_col = cols - 6 - 20  # left edge of enemy sprite area

    for frame_data in frames:
        render_battle_screen(renderer, state)

        for frac, row_off, col_off, text, pair in frame_data:
            r = int(hero_row + (enemy_row - hero_row) * frac) + row_off
            c = int(hero_col + (enemy_col - hero_col) * frac) + col_off
            if 0 <= r < rows and 0 <= c < cols:
                renderer.draw_text(r, c, text, pair=pair, attr=curses.A_BOLD)

        renderer.refresh()
        curses.napms(55)


def _make_elite_enemy(base: EnemyDefinition) -> EnemyDefinition:
    """Create a harder variant of a standard enemy for elite rooms."""

    return EnemyDefinition(
        key=base.key,
        name=base.name,
        max_hp=int(base.max_hp * 1.5),
        attack=int(base.attack * 1.2),
        defense=base.defense,
        moves=base.moves,
        sprite=base.sprite,
        color=base.color,
        theme_words=base.theme_words,
        is_boss=base.is_boss,
    )


def _resolve_unknown_room(room, state: GameState, rng: Random) -> str:
    """Pick a resolved room kind for a '?' room from a weighted pool."""

    roll = rng.random()
    if roll < 0.40:
        return "enemy"
    if roll < 0.60:
        return "item"
    if roll < 0.75:
        return "shrine"
    if roll < 0.85:
        return "heal"
    if roll < 0.95:
        return "trap"
    return "elite"


# ---------------------------------------------------------------------------
# Main menu
# ---------------------------------------------------------------------------

def _run_menu(stdscr: curses.window, renderer: Renderer) -> tuple[str, int]:
    """Show main menu with 3 save slots. Returns (action, slot).

    action: 'play' (new or continue), 'quit'
    slot: 1-3
    """

    selected = 0
    max_idx = 4  # 0-2 = slots, 3 = leaderboard, 4 = quit

    while True:
        slots = all_slots_info()

        if not render_menu_screen(renderer, selected, slots):
            read_key(stdscr)
            continue

        event = read_key(stdscr)
        if event.kind == "arrow_up" and selected > 0:
            selected -= 1
        elif event.kind == "arrow_down" and selected < max_idx:
            selected += 1
        elif event.kind == "character" and event.text in ("d", "D") and selected < 3:
            # Delete a save slot
            slot_num = selected + 1
            if has_save(slot=slot_num):
                delete_save(slot=slot_num)
        elif event.kind == "enter":
            if selected == 3:
                _run_leaderboard(stdscr, renderer)
                continue
            if selected == 4:
                return ("quit", 0)
            slot_num = selected + 1
            is_new = not has_save(slot=slot_num)
            if is_new:
                _run_tutorial(stdscr, renderer)
            return ("play", slot_num)


def _run_leaderboard(stdscr: curses.window, renderer: Renderer) -> None:
    """Show the leaderboard screen and wait for keypress."""

    entries = load_leaderboard()
    while True:
        if render_leaderboard_screen(renderer, entries):
            read_key(stdscr)
            break
        read_key(stdscr)


def _run_tutorial(stdscr: curses.window, renderer: Renderer) -> None:
    """Show the multi-page tutorial for new players."""

    page = 0
    total = tutorial_page_count()

    while True:
        if not render_tutorial_screen(renderer, page):
            read_key(stdscr)
            continue

        event = read_key(stdscr)
        if event.kind == "enter" or event.kind == "arrow_right":
            if page < total - 1:
                page += 1
            else:
                return  # done
        elif event.kind == "arrow_left" and page > 0:
            page -= 1
        elif event.kind == "character" and event.text in ("q", "Q"):
            return


# ---------------------------------------------------------------------------
# Floor summary (replaces permadeath exit)
# ---------------------------------------------------------------------------

def _show_floor_summary(
    stdscr: curses.window,
    renderer: Renderer,
    state: GameState,
    *,
    xp_earned: int,
    gold_earned: int,
    gold_lost: int,
    levels_gained: int,
) -> None:
    """Show the end-of-floor or death summary, wait for keypress."""

    while True:
        if render_score_screen(
            renderer, state,
            xp_earned=xp_earned,
            gold_earned=gold_earned,
            gold_lost=gold_lost,
            levels_gained=levels_gained,
        ):
            read_key(stdscr)
            break
        read_key(stdscr)


# ---------------------------------------------------------------------------
# Dungeon floor loop
# ---------------------------------------------------------------------------

def _run_floor(stdscr: curses.window, renderer: Renderer, state: GameState, rng: Random, *, slot: int = 0) -> str:
    """Run one dungeon floor. Returns 'cleared', 'died', or 'quit'."""

    state.phase = "dungeon"
    state.battle = None
    state.dungeon = generate_floor(state.floor, rng=rng)
    state.cursor_room_id = state.dungeon.current_room_id

    floor_gold = 0
    floor_xp = 0

    while state.phase in ("dungeon", "battle"):
        floor = state.dungeon
        if floor is None:
            break

        if state.battle is not None:
            stdscr.timeout(50)
            if not render_battle_screen(renderer, state):
                read_key(stdscr)
                continue
            prev_phase = state.battle.phase if state.battle else None
            event = read_key(stdscr)
            if event.kind == "unknown":
                # Tick: check auto-submit grace timer
                if (state.battle and state.battle.typing_buffer
                        and state.battle.typing_buffer.filled_at is not None
                        and not state.battle.typing_buffer.is_submitted):
                    from time import monotonic as _mono
                    if _mono() - state.battle.typing_buffer.filled_at >= 0.3:
                        from engine.input import normalize_key as _nk
                        handle_battle_event(state, _nk(10, timestamp=_mono()), rng=rng)
                continue
            handle_battle_event(state, event, rng=rng)
            # Play screen effects from battle events
            if state.battle is not None:
                if state.battle.pending_hero_lunge:
                    _play_lunge(renderer, state, hero=True)
                    state.battle.pending_hero_lunge = False
                    # Play move-specific effect after the lunge
                    move_name = state.battle.last_used_move_name or (
                        state.battle.active_move.name if state.battle.active_move else ""
                    )
                    if move_name:
                        _play_move_effect(renderer, state, move_name)
                if state.battle.pending_enemy_lunge:
                    _play_lunge(renderer, state, hero=False)
                    state.battle.pending_enemy_lunge = False
                    # Play enemy move effect based on element
                    enemy_move = state.battle.enemy_last_move
                    if enemy_move:
                        _play_move_effect(renderer, state, enemy_move.name,
                                          enemy=True)
                if state.battle.pending_shake:
                    render_battle_screen(renderer, state)
                    renderer.shake_screen(frames=2, delay_ms=30)
                    state.battle.pending_shake = False
                if state.battle.pending_flash:
                    render_battle_screen(renderer, state)
                    renderer.flash_screen()
                    state.battle.pending_flash = False
                if state.battle.pending_audio_cues:
                    curses.beep()
                    state.battle.pending_audio_cues.clear()
            # Save tempo band before battle is finalized
            last_tempo = state.battle.tempo_band if state.battle else "STEADY"
            if prev_phase == "victory" and state.battle is None:
                stdscr.timeout(-1)
                stop_music()
                play_sfx("enemy_beaten")
                _play_victory_celebration(renderer, stdscr)
                play_music("theme.mp3", volume=0.3)
                floor.current_room.cleared = True
                state.cursor_room_id = floor.current_room_id
                # Rewards per enemy
                is_elite = floor.current_room.kind == "elite"
                is_boss = floor.current_room.kind == "boss"
                # Tempo bonus: FRENZY gives +15% gold
                tempo_mult = 1.15 if last_tempo == "FRENZY" else 1.0
                enemy_gold = int((GOLD_PER_ENEMY + (GOLD_ELITE_BONUS if is_elite else 0) + (GOLD_BOSS_BONUS if is_boss else 0)) * tempo_mult)
                enemy_xp = XP_PER_ENEMY + (XP_ELITE_BONUS if is_elite else 0)
                state.grant_gold(enemy_gold)
                floor_gold += enemy_gold
                levels = state.grant_xp(enemy_xp)
                floor_xp += enemy_xp
                if is_boss:
                    _run_boss_reward(stdscr, renderer, state, rng)
                elif is_elite:
                    _run_perk_selection(stdscr, renderer, state, rng)
                elif should_offer_micro_reward(rng):
                    _run_micro_reward(stdscr, renderer, state, rng)
                if floor.all_rooms_cleared():
                    # Floor clear bonus
                    state.grant_gold(GOLD_PER_ENEMY)
                    floor_gold += GOLD_PER_ENEMY
                    clear_levels = state.grant_xp(XP_FLOOR_CLEAR)
                    floor_xp += XP_FLOOR_CLEAR
                    _run_perk_selection(stdscr, renderer, state, rng)
                    # Show summary, save, advance
                    _show_floor_summary(stdscr, renderer, state,
                                        xp_earned=floor_xp, gold_earned=floor_gold,
                                        gold_lost=0, levels_gained=0)
                    state.advance_floor()
                    save_game(state, slot=slot)
                    return "cleared"
            if prev_phase == "defeat" and state.battle is None:
                stdscr.timeout(-1)
                stop_music()
                play_music("theme.mp3", volume=0.3)
                return "died"
            continue

        if not render_dungeon_screen(renderer, state):
            read_key(stdscr)
            continue

        if state.cursor_room_id is None:
            state.cursor_room_id = floor.current_room_id

        event = read_key(stdscr)

        if event.kind == "character" and event.text in ("q", "Q"):
            return "quit"

        if event.kind == "character" and event.text in ("h", "H"):
            while True:
                if render_guide_screen(renderer):
                    read_key(stdscr)
                    break
                read_key(stdscr)
            continue

        direction_map = {
            "arrow_right": "right",
            "arrow_left": "left",
            "arrow_up": "up",
            "arrow_down": "down",
        }
        if event.kind in direction_map:
            direction = direction_map[event.kind]
            target = floor.connected_room_in_direction(state.cursor_room_id, direction)
            if target is not None:
                state.cursor_room_id = target

        elif event.kind == "enter":
            if floor.all_rooms_cleared():
                _run_perk_selection(stdscr, renderer, state, rng)
                state.grant_gold(GOLD_PER_ENEMY)
                floor_gold += GOLD_PER_ENEMY
                state.grant_xp(XP_FLOOR_CLEAR)
                floor_xp += XP_FLOOR_CLEAR
                _show_floor_summary(stdscr, renderer, state,
                                    xp_earned=floor_xp, gold_earned=floor_gold,
                                    gold_lost=0, levels_gained=0)
                state.advance_floor()
                save_game(state, slot=slot)
                return "cleared"
            cursor_id = state.cursor_room_id
            current_connections = floor.rooms[floor.current_room_id].connections
            if cursor_id is not None and cursor_id != floor.current_room_id and cursor_id in current_connections:
                room = floor.rooms[cursor_id]
                if room.cleared:
                    floor.move_to(cursor_id)
                    continue
                room = floor.move_to(cursor_id)
                play_transition(renderer, room.kind, room.label)
                curses.flushinp()
                if room.kind in ("enemy", "boss") and room.enemy:
                    play_music("enemy_theme.mp3", volume=0.3)
                    start_battle(state, room.enemy, rng=rng, room_affix=room.affix or "", room_kind=room.kind)
                elif room.kind == "elite" and room.enemy:
                    elite = _make_elite_enemy(room.enemy)
                    play_music("elite_theme.mp3", volume=0.3)
                    start_battle(state, elite, rng=rng, room_affix=room.affix or "", room_kind="elite")
                elif room.kind == "unknown":
                    room.revealed = True
                    resolved = _resolve_unknown_room(room, state, rng)
                    if resolved == "enemy":
                        room.kind = "enemy"
                        room.enemy = rng.choice(STANDARD_ENEMIES)
                        play_music("enemy_theme.mp3", volume=0.3)
                        start_battle(state, room.enemy, rng=rng, room_affix=room.affix or "", room_kind="enemy")
                    elif resolved == "elite":
                        room.kind = "elite"
                        room.enemy = rng.choice(STANDARD_ENEMIES)
                        elite = _make_elite_enemy(room.enemy)
                        play_music("elite_theme.mp3", volume=0.3)
                        start_battle(state, elite, rng=rng, room_affix=room.affix or "", room_kind="elite")
                    elif resolved == "item":
                        room.kind = "item"
                        room.cleared = True
                        _run_perk_selection(stdscr, renderer, state, rng)
                    elif resolved == "shrine":
                        room.kind = "shrine"
                        _run_shrine(stdscr, renderer, state, rng)
                        room.cleared = True
                    elif resolved == "heal":
                        room.kind = "heal"
                        heal_amount = int(state.player.max_hp * 0.15)
                        if state.has_curse("weaker_heals"):
                            heal_amount //= 2
                        state.player.hp = min(state.player.max_hp, state.player.hp + heal_amount)
                        _apply_second_wind(state)
                        room.cleared = True
                    elif resolved == "trap":
                        room.kind = "enemy"
                        trap_damage = state.player.max_hp // 10
                        state.apply_player_damage(trap_damage)
                        room.cleared = True
                        if state.player.hp <= 0:
                            state.stats.cause_of_death = "Killed by a trap"
                            return "died"
                elif room.kind == "campfire":
                    _run_campfire(stdscr, renderer, state, rng)
                    room.cleared = True
                elif room.kind == "shrine":
                    _run_shrine(stdscr, renderer, state, rng)
                    room.cleared = True
                elif room.kind == "heal":
                    heal_amount = int(state.player.max_hp * 0.15)
                    if state.has_curse("weaker_heals"):
                        heal_amount //= 2
                    state.player.hp = min(state.player.max_hp, state.player.hp + heal_amount)
                    _apply_second_wind(state)
                    room.cleared = True
                elif room.kind == "shop":
                    _run_shop(stdscr, renderer, state, rng)
                    room.cleared = True
                elif room.kind == "item":
                    room.cleared = True
                    _run_perk_selection(stdscr, renderer, state, rng)

    return "quit"


# ---------------------------------------------------------------------------
# Top-level game loop
# ---------------------------------------------------------------------------

def _run(stdscr: curses.window) -> None:
    renderer = Renderer(stdscr)
    renderer.setup()
    rng = Random()

    play_music("theme.mp3", volume=0.3)

    while True:
        restart_music_if_stopped("theme.mp3", volume=0.3)
        action, slot = _run_menu(stdscr, renderer)

        if action == "quit":
            break

        # Load or create state for the chosen slot
        state = load_game(slot=slot)
        if state is None:
            state = GameState()

        state.player.restore_full_health()

        # Play floors in a loop until quit
        while True:
            restart_music_if_stopped("theme.mp3", volume=0.3)
            result = _run_floor(stdscr, renderer, state, rng, slot=slot)

            if result == "cleared":
                # Partial heal between floors (50%), not full
                state.player.hp = min(
                    state.player.max_hp,
                    state.player.hp + int(state.player.max_hp * 0.5),
                )
                save_game(state, slot=slot)
                continue

            if result == "died":
                # Permadeath: record score, delete slot save
                score = calculate_score(state)
                record_entry(score, state.floor, state.player.level, state.stats.cause_of_death)
                _show_floor_summary(stdscr, renderer, state,
                                    xp_earned=0, gold_earned=0,
                                    gold_lost=0, levels_gained=0)
                delete_save(slot=slot)
                break

            # result == "quit"
            score = calculate_score(state)
            record_entry(score, state.floor, state.player.level, state.stats.cause_of_death)
            save_game(state, slot=slot)
            break


def main() -> None:
    sys.stdout.write(f"\033[8;{GAME_ROWS};{GAME_COLS}t")
    sys.stdout.flush()
    try:
        curses.wrapper(_run)
    finally:
        audio_cleanup()


if __name__ == "__main__":
    main()
