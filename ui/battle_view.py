"""Curses rendering for the battle screen — hero left, enemy right."""

from __future__ import annotations

import curses

from entities.art import HERO_SPRITE
from game.battle import BattleState
from game.state import GameState
from ui.renderer import MIN_SCREEN_COLS, MIN_SCREEN_ROWS, ColorPair, Renderer

_HERO_COLOR_MAP: dict[str, ColorPair] = {
    "hero_plume": ColorPair.HERO_PLUME,
    "hero_face": ColorPair.HERO_FACE,
    "hero_emblem": ColorPair.HERO_EMBLEM,
    "hero_armor": ColorPair.HERO_ARMOR,
    "hero_base": ColorPair.HERO_BASE,
}

ENEMY_COLOR_PAIRS = {
    "goblin": ColorPair.ENEMY_GOBLIN,
    "skeleton": ColorPair.ENEMY_SKELETON,
    "orc": ColorPair.ENEMY_ORC,
    "dark_wizard": ColorPair.ENEMY_DARK_WIZARD,
}

# Bottom panel heights (fixed)
_CMD_H = 12
_TYPE_H = 12


def render_battle_screen(renderer: Renderer, game_state: GameState) -> bool:
    """Draw the battle with hero on the left, enemy on the right."""

    battle = game_state.battle
    if battle is None:
        return False

    if not renderer.ensure_minimum_size(max(MIN_SCREEN_ROWS, 40), MIN_SCREEN_COLS):
        return False

    rows, cols = renderer.stdscr.getmaxyx()
    renderer.clear()

    # Layout: arena fills the top, command + typing panels anchored to bottom
    cmd_top = rows - _CMD_H - _TYPE_H
    type_top = rows - _TYPE_H
    arena_h = cmd_top - 1  # row 1 to cmd_top-1

    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")
    renderer.draw_box(1, 1, arena_h, cols - 2, title=f"Floor {game_state.floor} Battle")
    renderer.draw_box(cmd_top, 1, _CMD_H, cols - 2, title="What will you do?")
    renderer.draw_box(type_top, 1, _TYPE_H, cols - 2, title="Type to attack")

    _draw_arena(renderer, game_state, battle, cols, arena_top=2, arena_h=arena_h - 2)
    _draw_command_panel(renderer, battle, cols, cmd_top)
    _draw_typing_panel(renderer, battle, cols, type_top)
    renderer.refresh()
    return True


def _draw_arena(
    renderer: Renderer,
    game_state: GameState,
    battle: BattleState,
    cols: int,
    arena_top: int,
    arena_h: int,
) -> None:
    """Enemy upper-right, hero lower-left, dungeon chamber backdrop."""

    enemy_lines = battle.enemy.sprite.splitlines()
    hero_lines = HERO_SPRITE

    hero_sprite_h = len(hero_lines)
    enemy_sprite_h = len(enemy_lines)
    hero_max_w = max((len(l) for l, _ in hero_lines), default=0)
    enemy_max_w = max((len(l) for l in enemy_lines), default=0)

    margin = 6
    bar_w = min(18, cols // 2 - 12)

    # --- Compute sprite positions first (for avoid rects) ---

    # Enemy: upper-right — right-aligned with small right margin.
    # Since hero is lower-left, enemy can span most of the width.
    enemy_right_edge = cols - margin + battle.enemy_anim_offset_x
    enemy_area_w = min(enemy_max_w, cols - margin * 2 - 4)
    enemy_left = enemy_right_edge - enemy_area_w
    enemy_sprite_top = arena_top + 3 + battle.enemy_anim_offset_y

    # Hero: lower-left with margin from left edge
    hero_left = margin + battle.hero_anim_offset_x
    hero_bottom = arena_top + arena_h - 1
    hero_info_top = hero_bottom - hero_sprite_h - 2 + battle.hero_anim_offset_y
    hero_sprite_top = hero_info_top + 2

    # Avoid rects: (row, col, height, width) — 1-cell padding
    avoid = [
        (arena_top, enemy_left - 1, 2, enemy_area_w + 2),
        (enemy_sprite_top - 1, enemy_left - 1, enemy_sprite_h + 2, enemy_area_w + 2),
        (hero_info_top - 1, hero_left - 1, hero_sprite_h + 4, hero_max_w + 2),
    ]

    # --- 1. Dungeon backdrop (behind everything) ---
    _draw_dungeon_backdrop(renderer, arena_top, arena_h, cols, avoid, room_kind=battle.room_kind)

    # --- 2. Enemy (upper-right) ---
    enemy_pair = ENEMY_COLOR_PAIRS.get(battle.enemy.definition.key, ColorPair.DEFAULT)
    phase2 = " P2!" if battle.phase_break_triggered else ""
    stance_tag = f"  [{battle.enemy_stance}]" if battle.enemy_stance else ""
    enemy_label = f"{battle.enemy.name}{stance_tag}  HP {battle.enemy.hp}/{battle.enemy.max_hp}{phase2}"

    label_col = max(cols // 2, enemy_right_edge - len(enemy_label))
    renderer.draw_text(arena_top, label_col, enemy_label, pair=ColorPair.TITLE,
                       max_width=cols - label_col - 3)
    renderer.draw_meter(arena_top + 1, enemy_right_edge - bar_w, bar_w,
                        battle.enemy.hp, battle.enemy.max_hp)

    # Poise bar
    if battle.enemy_max_poise > 0:
        poise_label = f"POISE {battle.enemy_poise}/{battle.enemy_max_poise}"
        poise_col = max(cols // 2, enemy_right_edge - len(poise_label) - bar_w - 2)
        renderer.draw_text(arena_top + 2, enemy_right_edge - bar_w - len(poise_label) - 1,
                           poise_label, pair=ColorPair.HIGHLIGHT, max_width=len(poise_label) + 1)
        poise_filled = int(bar_w * min(1.0, battle.enemy_poise / battle.enemy_max_poise))
        poise_empty = bar_w - poise_filled
        renderer.draw_text(arena_top + 2, enemy_right_edge - bar_w, "#" * poise_filled,
                           pair=ColorPair.HIGHLIGHT)
        if poise_empty > 0:
            renderer.draw_text(arena_top + 2, enemy_right_edge - bar_w + poise_filled,
                               "-" * poise_empty, pair=ColorPair.HP_EMPTY)

    # Right-align the entire sprite block as a unit using max width
    enemy_block_left = max(3, enemy_right_edge - enemy_max_w)
    for i, line in enumerate(enemy_lines):
        renderer.draw_text(enemy_sprite_top + i, enemy_block_left, line,
                           pair=enemy_pair, max_width=cols - 5)

    # --- 3. Hero (lower-left) ---
    hero_label = f"{game_state.player.name}  HP {game_state.player.hp}/{game_state.player.max_hp}"
    renderer.draw_text(hero_info_top, hero_left, hero_label,
                       pair=ColorPair.TITLE, max_width=cols // 2)
    renderer.draw_meter(hero_info_top + 1, hero_left, bar_w,
                        game_state.player.hp, game_state.player.max_hp)

    for i, (line, color_key) in enumerate(hero_lines):
        pair = _HERO_COLOR_MAP.get(color_key, ColorPair.DEFAULT)
        renderer.draw_text(hero_sprite_top + i, hero_left, line,
                           pair=pair, max_width=cols - 5)


# ---------------------------------------------------------------------------
# Dungeon chamber backdrop
# ---------------------------------------------------------------------------

_BRICK_A = "|___|____|__|___|____|__|"
_BRICK_B = "__|____|___|__|____|___|_"
_FLOOR_A = "  __    ___   __    ____   __    "
_FLOOR_B = " _/  \\__/   \\_/  \\__/    \\_/  \\_"
_FLOOR_C = " \\___/  \\___/ \\___/ \\____/  \\___/"

_TORCH_L = [" ^ ", "(*)", " | ", "/ \\"]
_TORCH_R = [" ^ ", "(*)", " | ", "/ \\"]

_WEB = ["\\|/", "-+-", "/|\\"]
_SKULL = [" ,oo, ", " \\__/ "]
_BONE = ["o==o"]
_POT = ["(_)"]
_RUBBLE = [";,."]

_MIST_A = "  .-~~-.     .-~~-.     .-~~-.  "
_MIST_B = "~~      ~~~ ~~      ~~~ ~~      ~~"

# ---------------------------------------------------------------------------
# Set pieces — larger dungeon props for filling the arena
# ---------------------------------------------------------------------------

_ARCH = [
    "   .--.   ",
    "  / __ \\  ",
    " | |  | | ",
    " | |[]| | ",
    " | |  | | ",
    " |_|__|_| ",
]

_BANNER_L = [
    " |\\    ",
    " | \\   ",
    " |  \\_ ",
    " |  _/ ",
    " |_|   ",
]

_BANNER_R = [
    "    /| ",
    "   / | ",
    " _/  | ",
    " \\_  | ",
    "   |_| ",
]

_SLIT = [
    " .----. ",
    " | || | ",
    " | || | ",
    " '----' ",
]

_WEAPON_RACK = [
    "  /\\   /\\  ",
    " /==\\ /==\\ ",
    "  ||   ||  ",
    " _||___||_ ",
]

_PILLAR = [
    " [==] ",
    "  ||  ",
    "  ||  ",
    "  ||  ",
    " [__] ",
    " /__\\ ",
]

_CAGE = [
    " .----. ",
    " | [] | ",
    " | [] | ",
    " '----' ",
    "  /  \\  ",
]

_URN = [
    "  __  ",
    " /  \\ ",
    " \\__/ ",
]

_BARREL = [
    " .--. ",
    " |==| ",
    " |  | ",
    " |==| ",
    " '--' ",
]

_SHIELD_WALL = [
    " /--\\ ",
    " |<>| ",
    " \\--/ ",
]

_CANDELABRA = [
    " \\|/ ",
    " -+- ",
    "  |  ",
    " /_\\ ",
]

# --- Elite-specific set pieces ---

_SKULL_PIKE = [
    " ,--,  ",
    "( xx ) ",
    " \\__/  ",
    "  ||   ",
    " _||_  ",
    "/_||_\\ ",
]

_SKULL_PILE = [
    " ,oo, ,oo, ",
    " \\__/ \\__/ ",
    " /||\\ /|\\\\ ",
    "o_||_o_||_o ",
]

_TORN_BANNER_L = [
    " |\\!!! ",
    " | \\!! ",
    " |  \\! ",
    " |  _/ ",
    " |_|   ",
]

_TORN_BANNER_R = [
    " !!!/| ",
    " !!/ | ",
    " !/  | ",
    " \\_  | ",
    "   |_| ",
]

_RUNE_STONE = [
    "  /\\  ",
    " /<>\\ ",
    "| /\\ |",
    "| \\/ |",
    " \\__/ ",
]

_BLOOD_SMEAR = [
    " ..::.. ",
    ".::::::.",
    " '..::'  ",
]

_BROKEN_WEAPONS = [
    "\\ | /\\ | / ",
    " \\|/  \\|/  ",
    "  X    X   ",
    " /_\\  /_\\  ",
]


def _repeat_to_width(pattern: str, width: int, offset: int = 0) -> str:
    s = pattern * ((width // max(1, len(pattern))) + 3)
    return s[offset:offset + width]


def _rect_overlaps(r: int, c: int, h: int, w: int,
                   avoid: list[tuple[int, int, int, int]]) -> bool:
    for ar, ac, ah, aw in avoid:
        if not (r + h <= ar or ar + ah <= r or c + w <= ac or ac + aw <= c):
            return True
    return False


def _stamp(renderer: Renderer, row: int, col: int, lines: list[str],
           pair: ColorPair, avoid: list[tuple[int, int, int, int]]) -> None:
    h = len(lines)
    w = max((len(s) for s in lines), default=0)
    if _rect_overlaps(row, col, h, w, avoid):
        return
    for dy, line in enumerate(lines):
        renderer.draw_text(row + dy, col, line, pair=pair)


def _draw_dungeon_backdrop(
    renderer: Renderer,
    arena_top: int,
    arena_h: int,
    cols: int,
    avoid: list[tuple[int, int, int, int]],
    room_kind: str = "",
) -> None:
    """Layered dungeon chamber: brick ceiling, flagstone floor, torches, debris."""

    inner_left = 3
    inner_right = cols - 4
    wall_w = inner_right - inner_left
    floor_row = arena_top + arena_h - 1

    # --- Layer 1: Brick wall ceiling (top 2 rows) ---
    renderer.draw_text(arena_top, inner_left,
                       _repeat_to_width(_BRICK_A, wall_w),
                       pair=ColorPair.TYPING_PENDING)
    renderer.draw_text(arena_top + 1, inner_left,
                       _repeat_to_width(_BRICK_B, wall_w, offset=3),
                       pair=ColorPair.TYPING_PENDING)

    # --- Layer 2: Chains hanging from ceiling ---
    chain_specs = [
        (cols // 2 - 15, 5),
        (cols // 2, 4),
        (cols // 2 + 14, 3),
    ]
    for cx, length in chain_specs:
        for dy in range(length):
            ch = "o" if dy % 2 == 0 else "|"
            if not _rect_overlaps(arena_top + 2 + dy, cx, 1, 1, avoid):
                renderer.draw_text(arena_top + 2 + dy, cx, ch,
                                   pair=ColorPair.TYPING_PENDING)

    # Cobweb in upper-center gap
    _stamp(renderer, arena_top + 3, cols // 2 - 6, _WEB,
           ColorPair.TYPING_PENDING, avoid)
    _stamp(renderer, arena_top + 4, cols // 2 + 16, _WEB,
           ColorPair.TYPING_PENDING, avoid)

    # --- Layer 3: Torch sconces on walls ---
    for y in range(arena_top + 3, floor_row - 4, 6):
        # Left wall torch
        _stamp(renderer, y, inner_left, _TORCH_L, ColorPair.WARNING, avoid)
        # Right wall torch
        _stamp(renderer, y, inner_right - 2, _TORCH_R, ColorPair.WARNING, avoid)

    # --- Layer 4: Wall cracks and moss (side thirds, sparse) ---
    cracks = ["`|", "/'", "\\_", "|/", "_."]
    moss_pats = ["~", "~~", ".~.", ",~~"]
    for idx, y in enumerate(range(arena_top + 4, floor_row - 6, 3)):
        start = inner_left + 8 + (idx % 2) * 5
        for n, x in enumerate(range(start, inner_right - 8, 15)):
            if cols // 2 - 16 <= x <= cols // 2 + 16:
                continue
            crack = cracks[(idx + n) % len(cracks)]
            if not _rect_overlaps(y, x, 1, len(crack), avoid):
                renderer.draw_text(y, x, crack, pair=ColorPair.TYPING_PENDING)
            if (idx + n) % 2 == 0:
                m = moss_pats[(idx * 2 + n) % len(moss_pats)]
                if not _rect_overlaps(y + 1, x + 2, 1, len(m), avoid):
                    renderer.draw_text(y + 1, x + 2, m,
                                       pair=ColorPair.TYPING_PENDING)

    # --- Layer 5: Mist band in center (mid-height) ---
    mist_left = inner_left + 26
    mist_w = min(50, inner_right - mist_left - 16)
    if mist_w > 10:
        mist_row = floor_row - 6
        if not _rect_overlaps(mist_row, mist_left, 2, mist_w, avoid):
            renderer.draw_text(mist_row, mist_left,
                               _repeat_to_width(_MIST_A, mist_w, offset=2),
                               pair=ColorPair.TYPING_PENDING)
            renderer.draw_text(mist_row + 1, mist_left - 2,
                               _repeat_to_width(_MIST_B, mist_w + 4),
                               pair=ColorPair.TYPING_PENDING)

    # --- Layer 6: Dungeon set pieces ---
    set_pieces: list[tuple[int, int, list[str], ColorPair]] = [
        # Central arch between hero and enemy
        (arena_top + 7, cols // 2 - 5, _ARCH, ColorPair.BORDER),
        # Banners flanking the arch
        (arena_top + 2, cols // 2 - 32, _BANNER_L, ColorPair.WARNING),
        (arena_top + 3, cols // 2 + 24, _BANNER_R, ColorPair.WARNING),
        # Hanging cage under a chain
        (arena_top + 6, cols // 2 + 10, _CAGE, ColorPair.TYPING_PENDING),
        # Slit windows on walls
        (arena_top + 10, inner_left + 14, _SLIT, ColorPair.TYPING_PENDING),
        (arena_top + 18, inner_right - 20, _SLIT, ColorPair.TYPING_PENDING),
        # Weapon rack on left wall
        (arena_top + 16, inner_left + 30, _WEAPON_RACK, ColorPair.BORDER),
        # Pillars in lower-middle
        (floor_row - 10, cols // 2 - 24, _PILLAR, ColorPair.TYPING_PENDING),
        (floor_row - 10, cols // 2 + 12, _PILLAR, ColorPair.TYPING_PENDING),
        # Barrels and urns on the floor
        (floor_row - 7, inner_right - 34, _BARREL, ColorPair.TYPING_PENDING),
        (floor_row - 5, inner_right - 46, _URN, ColorPair.DEFAULT),
        (floor_row - 5, inner_left + 44, _URN, ColorPair.DEFAULT),
        # Shield on right wall
        (arena_top + 12, inner_right - 10, _SHIELD_WALL, ColorPair.BORDER),
        # Candelabra in the mid-arena
        (arena_top + 14, cols // 2 - 14, _CANDELABRA, ColorPair.WARNING),
        # Extra cobwebs
        (arena_top + 5, inner_left + 20, _WEB, ColorPair.TYPING_PENDING),
        (arena_top + 8, inner_right - 24, _WEB, ColorPair.TYPING_PENDING),
    ]
    for py, px, art, pair in set_pieces:
        _stamp(renderer, py, px, art, pair, avoid)

    # --- Layer 6b: Elite room decorations ---
    if room_kind == "elite":
        elite_pieces: list[tuple[int, int, list[str], ColorPair]] = [
            # Skull pikes flanking the arena
            (arena_top + 4, inner_left + 6, _SKULL_PIKE, ColorPair.WARNING),
            (arena_top + 4, inner_right - 12, _SKULL_PIKE, ColorPair.WARNING),
            # Torn warning banners on upper walls
            (arena_top + 2, inner_left + 22, _TORN_BANNER_L, ColorPair.WARNING),
            (arena_top + 2, inner_right - 28, _TORN_BANNER_R, ColorPair.WARNING),
            # Rune stone on back wall (center gap)
            (arena_top + 5, cols // 2 + 6, _RUNE_STONE, ColorPair.TITLE),
            # Skull pile on floor (left)
            (floor_row - 6, inner_left + 38, _SKULL_PILE, ColorPair.TYPING_PENDING),
            # Broken weapons on floor (right)
            (floor_row - 6, inner_right - 42, _BROKEN_WEAPONS, ColorPair.TYPING_PENDING),
            # Blood smears on floor
            (floor_row - 4, cols // 2 - 18, _BLOOD_SMEAR, ColorPair.WARNING),
            (floor_row - 4, cols // 2 + 14, _BLOOD_SMEAR, ColorPair.WARNING),
            # Extra skull pike mid-ground
            (arena_top + 10, cols // 2 + 20, _SKULL_PIKE, ColorPair.WARNING),
        ]
        for py, px, art, pair in elite_pieces:
            _stamp(renderer, py, px, art, pair, avoid)

    # --- Layer 7: Flagstone floor (bottom 3 rows) ---
    renderer.draw_text(floor_row - 2, inner_left,
                       _repeat_to_width(_FLOOR_A, wall_w, offset=1),
                       pair=ColorPair.TYPING_PENDING)
    renderer.draw_text(floor_row - 1, inner_left,
                       _repeat_to_width(_FLOOR_B, wall_w),
                       pair=ColorPair.DEFAULT)
    renderer.draw_text(floor_row, inner_left,
                       _repeat_to_width(_FLOOR_C, wall_w, offset=2),
                       pair=ColorPair.TYPING_PENDING)

    # --- Layer 7: Floor debris (skull, bones, pot, rubble) ---
    props: list[tuple[int, int, list[str]]] = [
        (floor_row - 2, inner_left + 18, _BONE),
        (floor_row - 3, cols // 2 - 3, _SKULL),
        (floor_row - 2, inner_right - 30, _POT),
        (floor_row - 2, inner_right - 16, _RUBBLE),
        (floor_row - 2, inner_left + 50, _BONE),
    ]
    for py, px, art in props:
        _stamp(renderer, py, px, art, ColorPair.DEFAULT, avoid)


def _enemy_intent_text(battle: BattleState) -> str:
    """Format the enemy's telegraphed next move for display."""
    move = battle.last_announced_move
    if move is None or battle.phase in {"victory", "defeat"}:
        return ""
    tempo = "FAST" if move.telegraph_time > 0 and move.telegraph_time <= 5.0 else "HEAVY"
    tags = [tempo]
    if move.interruptible:
        tags.append("INTERRUPTIBLE")
    if move.next_word_debuff:
        tags.append(f"→{move.next_word_debuff}")
    if move.ritual_words:
        tags.append("RITUAL")
    return f"Enemy is charging {move.name} ({', '.join(tags)})..."


def _draw_command_panel(renderer: Renderer, battle: BattleState, cols: int, cmd_top: int) -> None:
    r = cmd_top + 1
    panel_w = cols - 4

    if battle.phase in {"victory", "defeat"}:
        renderer.draw_centered(r, panel_w, battle.status_lines[0], left=2)
        renderer.draw_centered(r + 1, panel_w, battle.status_lines[1], left=2)
        renderer.draw_centered(r + 3, panel_w, "Press Enter to continue.", left=2, pair=ColorPair.HIGHLIGHT)
        return

    # --- Info lines above the move grid ---
    cur = r  # current row cursor

    # Status line
    status = battle.status_lines[0]
    if battle.status_lines[1]:
        status = f"{status}  {battle.status_lines[1]}"
    renderer.draw_centered(cur, panel_w, status, left=2)
    cur += 1

    # Quickstep prompt
    if battle.quickstep_active:
        arrows = "▶" * battle.quickstep_count
        qs_prompt = f"QUICKSTEP x{battle.quickstep_count} {arrows} — Switch moves for bonus action!"
        renderer.draw_centered(cur, panel_w, qs_prompt, left=2, pair=ColorPair.HP_FILL, attr=curses.A_BOLD)
        cur += 1

    # Enemy intent
    intent = _enemy_intent_text(battle)
    if intent:
        renderer.draw_centered(cur, panel_w, intent, left=2, pair=ColorPair.WARNING)
        cur += 1

    # Bounty + Affix + Tempo on same line to save space
    info_parts: list[str] = []
    if battle.bounty_desc:
        bounty_status = "✓" if battle.bounty_completed else "○"
        info_parts.append(f"BOUNTY: {battle.bounty_desc} (+{battle.bounty_reward}g) [{bounty_status}]")
    if battle.room_affix:
        info_parts.append(f"Affix: {battle.room_affix.upper()}")
    if battle.tempo_band != "STEADY":
        tempo_hint = "+15% gold" if battle.tempo_band == "FRENZY" else "easier words"
        info_parts.append(f"TEMPO: {battle.tempo_band} ({tempo_hint})")
    if info_parts:
        info_pair = ColorPair.HP_FILL if battle.bounty_completed else ColorPair.TYPING_PENDING
        renderer.draw_centered(cur, panel_w, "  |  ".join(info_parts), left=2, pair=info_pair)
        cur += 1

    # Pending debuff warning
    if battle.pending_word_debuff:
        renderer.draw_centered(cur, panel_w,
                               f"Next word: {battle.pending_word_debuff}!",
                               left=2, pair=ColorPair.WARNING)
        cur += 1

    # --- 2×2 move grid, centered ---
    move_cell_w = 24
    grid_w = move_cell_w * 2
    grid_left = max(4, (cols - grid_w) // 2)
    move_top = cur + 1

    for index, move in enumerate(battle.player_moves):
        row = move_top + (index // 2)
        col = grid_left + (index % 2) * move_cell_w
        selected = index == battle.selected_move_index
        prefix = ">>" if selected else "  "
        pair = ColorPair.HIGHLIGHT if selected else ColorPair.DEFAULT
        attr = curses.A_BOLD if selected else 0
        suffix = ""
        if battle.primed_move == move.name:
            suffix = " *PRIMED"
            if not selected:
                pair = ColorPair.HP_FILL
        elif move.name == battle.last_used_move_name and battle.same_move_streak >= 1:
            streak = battle.same_move_streak + 1  # would be next use
            if streak >= 3:
                suffix = " !HARD"
                if not selected:
                    pair = ColorPair.WARNING
            elif streak >= 2:
                suffix = " ~RPT"
                if not selected:
                    pair = ColorPair.WARNING
        label = f"{prefix} {move.name}{suffix}"
        renderer.draw_text(row, col, label, pair=pair, attr=attr, max_width=move_cell_w)


def _draw_typing_panel(renderer: Renderer, battle: BattleState, cols: int, type_top: int) -> None:
    r = type_top + 1
    panel_w = cols - 4

    if battle.phase == "typing" and battle.typing_buffer is not None:
        buf = battle.typing_buffer
        typed = len(buf.typed_text)
        total = len(buf.target_word)

        if buf.is_submitted:
            elapsed = buf.time_taken
        elif buf.started_at is not None:
            from time import monotonic
            elapsed = monotonic() - buf.started_at
        else:
            elapsed = 0.0

        # Compact stats line: MOVE · WPM · ACC · COMBO · DEBUFF · RITUAL
        move_name = battle.active_move.name if battle.active_move else ""
        parts: list[str] = [move_name]
        if battle.active_word_debuff:
            parts.append(f"[{battle.active_word_debuff}]")
        if battle.ritual_words:
            parts.append(f"RITUAL {battle.ritual_index + 1}/{len(battle.ritual_words)}")
        if elapsed > 0 and typed > 0:
            wpm = int((typed / 5.0) / (elapsed / 60.0))
            acc = int(100 * (typed - buf.error_count) / max(1, typed))
            parts.append(f"{wpm} WPM")
            parts.append(f"{acc}%")
        if battle.combo_count >= 1:
            parts.append(f"x{battle.combo_count}")
        if battle.quickstep_count >= 1:
            parts.append(f"QS x{battle.quickstep_count}")
        renderer.draw_centered(r, panel_w, "  ·  ".join(parts), left=2, pair=ColorPair.TITLE)

        # Draw the word (big boxed letters, centered)
        _draw_word_centered(renderer, battle, row=r + 2, cols=cols)

        # Pace indicator (below the big letter block: 3 rows for letters + 1 caret)
        pace_row = r + 2 + _LETTER_H + 1
        deadline = float(total)
        crit_time = total / 6.0
        if elapsed > 0 and elapsed <= crit_time:
            tick_phase = int(elapsed * 10) % 2
            pace_attr = curses.A_BOLD if tick_phase == 0 else 0
            renderer.draw_centered(pace_row, panel_w, f"CRIT PACE  {elapsed:.1f}s", left=2, pair=ColorPair.HP_FILL, attr=pace_attr)
        elif elapsed > deadline:
            renderer.draw_centered(pace_row, panel_w, f"SLOW  {elapsed:.1f}s", left=2, pair=ColorPair.WARNING)
        elif elapsed > 0:
            renderer.draw_centered(pace_row, panel_w, f"{elapsed:.1f}s", left=2, pair=ColorPair.TYPING_PENDING)

        # Telegraph bar
        _draw_telegraph_bar(renderer, battle, pace_row + 1, cols)

        # Error repair hint
        if buf.is_filled and not buf.is_submitted and buf.error_count > 0:
            renderer.draw_centered(pace_row + 2, panel_w, "Backspace to fix errors", left=2, pair=ColorPair.WARNING)
    else:
        # Non-typing phase: prompt, feedback, combo, status
        renderer.draw_centered(r, panel_w, _typing_prompt(battle), left=2, pair=ColorPair.TITLE)

        if battle.quickstep_active:
            arrows = "▶" * battle.quickstep_count
            qs_label = f">> QUICKSTEP x{battle.quickstep_count} {arrows} — Switch moves! <<"
            renderer.draw_centered(r + 1, panel_w, qs_label, left=2, pair=ColorPair.WARNING)

        if battle.combo_count >= 1:
            combo = battle.combo_count
            if combo >= 3:
                combo_label = f">> ON FIRE x{combo}! <<"
            elif combo >= 2:
                combo_label = f">> HOT x{combo}! <<"
            else:
                combo_label = f">> COMBO x{combo} <<"
            renderer.draw_centered(r + 2, panel_w, combo_label, left=2, pair=ColorPair.HIGHLIGHT)

        renderer.draw_centered(r + 4, panel_w, _typing_status(battle), left=2)


def _typing_prompt(battle: BattleState) -> str:
    if battle.phase == "typing" and battle.active_word:
        return f"Word for {battle.active_move.name}:" if battle.active_move else "Current word:"
    if battle.feedback_label:
        # Enhanced post-word result tags
        tags: list[str] = [battle.feedback_label]
        if battle.shield_blocked:
            tags.append("BLOCKED!")
        if battle.shield_reflected:
            tags.append(f"REFLECTED {battle.last_reflected_damage}!")
        return "  ·  ".join(tags)
    return "Select a move to receive a word."


def _typing_status(battle: BattleState) -> str:
    if battle.phase == "typing":
        return "Backspace works. Press Enter after the full word."
    if battle.last_time_taken > 0:
        extra = ""
        if battle.shield_blocked:
            extra = "  BLOCKED!"
            if battle.shield_reflected:
                extra = f"  BLOCKED! Reflected {battle.last_reflected_damage}!"
        return f"Last word: {battle.last_time_taken:.1f}s  Player {battle.last_player_damage}  Enemy {battle.last_enemy_damage}{extra}"
    return "Arrow keys move the cursor in the battle menu."


def _draw_telegraph_bar(renderer: Renderer, battle: BattleState, row: int, cols: int) -> None:
    """Draw a draining bar showing the enemy's telegraph timer."""
    move = battle.last_announced_move
    if move is None or move.telegraph_time <= 0:
        return
    if battle.phase != "typing" or battle.typing_buffer is None:
        return

    buf = battle.typing_buffer
    if buf.is_submitted:
        elapsed = buf.time_taken
    elif buf.started_at is not None:
        from time import monotonic
        elapsed = monotonic() - buf.started_at
    else:
        elapsed = 0.0

    from game.battle import _effective_enemy_telegraph
    telegraph = _effective_enemy_telegraph(battle, move)
    remaining = max(0.0, telegraph - elapsed)
    ratio = remaining / telegraph if telegraph > 0 else 0.0

    label = move.name
    bar_w = min(20, cols // 3)
    total_elem_w = len(label) + 2 + 1 + bar_w + 1 + 1 + 5
    bar_left = max(3, (cols - total_elem_w) // 2)

    if ratio > 0.5:
        bar_pair = ColorPair.HP_FILL
    elif ratio > 0.25:
        bar_pair = ColorPair.HIGHLIGHT
    else:
        bar_pair = ColorPair.WARNING

    renderer.draw_text(row, bar_left, label, pair=bar_pair, max_width=len(label) + 2)
    bar_col = bar_left + len(label) + 2
    filled = int(bar_w * ratio)
    empty = bar_w - filled
    renderer.draw_text(row, bar_col, "[", pair=ColorPair.BORDER)
    renderer.draw_text(row, bar_col + 1, "#" * filled, pair=bar_pair)
    if empty > 0:
        renderer.draw_text(row, bar_col + 1 + filled, "-" * empty, pair=ColorPair.HP_EMPTY)
    renderer.draw_text(row, bar_col + 1 + bar_w, "]", pair=ColorPair.BORDER)
    renderer.draw_text(row, bar_col + bar_w + 3, f"{remaining:.1f}s", pair=bar_pair, max_width=6)


_LETTER_W = 4    # columns per letter cell (wide spacing, no box)
_LETTER_H = 3    # rows per letter cell (top line, char, underline)


def _draw_word_centered(renderer: Renderer, battle: BattleState, *, row: int, cols: int) -> None:
    """Draw the typing word as large spaced letters with vivid per-letter coloring."""

    if battle.typing_buffer is None:
        placeholder = battle.active_word or ""
        if placeholder:
            total_w = len(placeholder) * _LETTER_W
            start_col = max(2, (cols - total_w) // 2)
            for i, ch in enumerate(placeholder):
                _draw_big_letter(renderer, row, start_col + i * _LETTER_W,
                                 ch, ColorPair.TYPING_PENDING, 0)
        return

    buf = battle.typing_buffer
    states = buf.letter_states()
    total_w = len(states) * _LETTER_W
    start_col = max(2, (cols - total_w) // 2)

    fog_idx = battle.fog_hidden_index if battle.active_word_debuff == "FOG" else None
    for i, ls in enumerate(states):
        col = start_col + i * _LETTER_W
        pair, attr = _letter_style(ls.status)
        attr |= curses.A_BOLD
        ch = ls.character
        # FOG: hide letter until cursor reaches it
        if fog_idx is not None and i == fog_idx and buf.cursor <= i:
            ch = "?"
            pair = ColorPair.TYPING_PENDING
        _draw_big_letter(renderer, row, col, ch, pair, attr)

    # Caret cursor below the letters
    if not buf.is_submitted and buf.cursor < len(states):
        caret_col = start_col + buf.cursor * _LETTER_W + _LETTER_W // 2
        from time import monotonic
        if buf.started_at is not None:
            tick = int((monotonic() - buf.started_at) * 5) % 2
        else:
            tick = 0
        caret_ch = "/\\" if tick == 0 else "\\/"
        renderer.draw_text(row + _LETTER_H, caret_col - 1, caret_ch, pair=ColorPair.TYPING_CURSOR)


def _draw_big_letter(
    renderer: Renderer, row: int, col: int,
    ch: str, pair: ColorPair, attr: int,
) -> None:
    """Draw a single letter as a bold 3-row character without boxes."""
    upper = ch.upper()
    # Row 0: dot above
    renderer.draw_text(row, col + 1, ".", pair=pair, attr=attr)
    # Row 1: the character itself, large and bold with flanking dots
    renderer.draw_text(row + 1, col, f" {upper} ", pair=pair, attr=attr | curses.A_BOLD | curses.A_REVERSE)
    # Row 2: underline
    renderer.draw_text(row + 2, col + 1, "~", pair=pair, attr=attr)


def _letter_style(status: str) -> tuple[ColorPair, int]:
    """Return (color_pair, extra_attr) for a letter status."""
    if status == "incorrect":
        return ColorPair.WARNING, curses.A_BOLD
    if status == "correct":
        return ColorPair.HIGHLIGHT, 0
    if status == "current":
        return ColorPair.TYPING_CURSOR, curses.A_BOLD
    return ColorPair.TYPING_PENDING, 0
