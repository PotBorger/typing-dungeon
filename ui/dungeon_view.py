"""Curses rendering for the dungeon map screen."""

from __future__ import annotations

import curses

from entities.art import ROOM_ICONS
from entities.perks import PERKS_BY_KEY
from game.dungeon import DungeonFloor, ROOM_LABELS
from game.state import GameState
from ui.renderer import MIN_SCREEN_COLS, MIN_SCREEN_ROWS, ColorPair, Renderer

# ---------------------------------------------------------------------------
# Map background decoration patterns
# ---------------------------------------------------------------------------

_STONE_BAND_A = "[__]..[__]....[__].."
_STONE_BAND_B = "|__|  |__|  |__|  "

_CORNER_TOP = [
    ".=[##]=.",
    "| /__\\ |",
    "'=[##]='",
]

_CORNER_BOT = [
    ".=[##]=.",
    "| \\__/ |",
    "'=[##]='",
]

_MAP_CHAIN = [
    "  ||  ",
    "  ()  ",
    "  ||  ",
    "  ()  ",
    "  ||  ",
]

_MAP_TORCH = [
    "  .-. ",
    " (###)",
    "  \\#/ ",
    "   |  ",
    "  / \\ ",
]

_CRACK_L = [
    " __/  ",
    "/     ",
    "\\__   ",
    "  \\__ ",
]

_CRACK_R = [
    "  \\__ ",
    "     \\",
    "   __/",
    " __/  ",
]


def _tile(pattern: str, width: int) -> str:
    return (pattern * ((width // len(pattern)) + 1))[:width]


def _draw_map_background(renderer: Renderer, *, top: int, width: int, height: int) -> None:
    """Draw atmospheric dungeon frame around the map edges."""
    bottom = top + height - 1

    # Top and bottom stone bands
    renderer.draw_text(top, 2, _tile(_STONE_BAND_A, width - 4), pair=ColorPair.BORDER)
    renderer.draw_text(top + 1, 2, _tile(_STONE_BAND_B, width - 4), pair=ColorPair.TYPING_PENDING)
    renderer.draw_text(bottom - 1, 2, _tile(_STONE_BAND_B, width - 4), pair=ColorPair.TYPING_PENDING)
    renderer.draw_text(bottom, 2, _tile(_STONE_BAND_A, width - 4), pair=ColorPair.BORDER)

    # Corner ornaments
    for i, line in enumerate(_CORNER_TOP):
        renderer.draw_text(top + i, 2, line, pair=ColorPair.BORDER)
        renderer.draw_text(top + i, width - 2 - len(line), line, pair=ColorPair.BORDER)

    for i, line in enumerate(_CORNER_BOT):
        renderer.draw_text(bottom - 2 + i, 2, line, pair=ColorPair.BORDER)
        renderer.draw_text(bottom - 2 + i, width - 2 - len(line), line, pair=ColorPair.BORDER)

    # Upper chains (left and right gutters)
    for i, line in enumerate(_MAP_CHAIN):
        renderer.draw_text(top + 4 + i, 4, line, pair=ColorPair.TYPING_PENDING)
        renderer.draw_text(top + 4 + i, width - 4 - len(line), line, pair=ColorPair.TYPING_PENDING)

    # Side torches
    for i, line in enumerate(_MAP_TORCH):
        renderer.draw_text(top + 11 + i, 4, line, pair=ColorPair.WARNING)
        renderer.draw_text(top + 11 + i, width - 4 - len(line), line, pair=ColorPair.WARNING)

    # Lower wall cracks
    for i, line in enumerate(_CRACK_L):
        renderer.draw_text(bottom - 8 + i, 5, line, pair=ColorPair.TYPING_PENDING)

    for i, line in enumerate(_CRACK_R):
        renderer.draw_text(bottom - 8 + i, width - 5 - len(line), line, pair=ColorPair.TYPING_PENDING)


# Friendly display names for room kinds
_ROOM_NAMES: dict[str, str] = {
    "start": "Start",
    "enemy": "Enemy",
    "boss": "BOSS",
    "unknown": "???",
    "item": "Loot",
    "heal": "Heal",
    "campfire": "Campfire",
    "elite": "Elite",
    "shrine": "Shrine",
    "shop": "Shop",
}


def render_dungeon_screen(renderer: Renderer, game_state: GameState) -> bool:
    """Draw the dungeon map and return True when the layout fits."""

    floor = game_state.dungeon
    if floor is None:
        return False

    if not renderer.ensure_minimum_size(MIN_SCREEN_ROWS, MIN_SCREEN_COLS):
        return False

    rows, cols = renderer.stdscr.getmaxyx()
    renderer.clear()
    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")

    # Header row: floor + gold + HP
    renderer.draw_text(1, 4, f"Floor {game_state.floor}", pair=ColorPair.TITLE)
    gold_label = f"{game_state.gold} Gold"
    renderer.draw_text(1, 4 + len(f"Floor {game_state.floor}") + 4, gold_label, pair=ColorPair.HIGHLIGHT)
    hp_label = f"HP {game_state.player.hp}/{game_state.player.max_hp}"
    renderer.draw_text(1, cols - 4 - len(hp_label) - 18, hp_label, pair=ColorPair.TITLE)
    renderer.draw_meter(1, cols - 4 - 16, 16, game_state.player.hp, game_state.player.max_hp)

    # Map takes up most of the screen (rows 3 to rows-5)
    map_top = 3
    map_height = rows - 7
    _draw_map(renderer, floor, game_state, top=map_top, width=cols, height=map_height)

    # Cursor room info bar (1 line)
    cursor_id = game_state.cursor_room_id
    if cursor_id is not None and cursor_id in floor.rooms:
        cursor_room = floor.rooms[cursor_id]
        name = _room_name(cursor_room, floor)
        label = _room_display_label(cursor_room, floor, cursor_id=cursor_id)
        is_adjacent = cursor_id in floor.rooms[floor.current_room_id].connections
        is_current = cursor_id == floor.current_room_id

        if is_current:
            info = f"[{label}] {name} -- You are here"
        elif cursor_room.cleared:
            info = f"[{label}] {name} -- Already cleared"
        elif is_adjacent:
            info = f"[{label}] {name} -- Press ENTER to move here"
        else:
            info = f"[{label}] {name} -- Not connected"

        renderer.draw_centered(rows - 4, cols - 4, info, left=2, pair=ColorPair.HIGHLIGHT)

    # Status line
    if floor.all_rooms_cleared():
        renderer.draw_centered(rows - 3, cols - 4, "All enemies cleared! Press ENTER to advance to next floor.", left=2, pair=ColorPair.HP_FILL)

    # Perk panel (right side)
    if game_state.perks:
        perk_names = [PERKS_BY_KEY[k].name for k in game_state.perks if k in PERKS_BY_KEY]
        if perk_names:
            perk_left = cols - 22
            renderer.draw_text(2, perk_left, "Perks:", pair=ColorPair.TITLE, max_width=20)
            for i, name in enumerate(perk_names[:5]):
                renderer.draw_text(3 + i, perk_left, name, pair=ColorPair.HIGHLIGHT, max_width=20)

    # Footer
    renderer.draw_centered(rows - 2, cols - 4, "Arrows = move cursor    Enter = go to room    H = type guide    Q = quit", left=2)

    renderer.refresh()
    return True


def _room_art(room, floor: DungeonFloor, is_current: bool) -> tuple[list[str], str]:
    """Return (5-line box art, border_char) for a room based on its state."""

    if room.cleared and not is_current:
        border, lines = ROOM_ICONS["cleared"]
        return lines, border

    if is_current:
        border, lines = ROOM_ICONS["current"]
        return lines, border

    kind = room.kind
    if not room.revealed and kind == "unknown":
        kind = "unknown"

    border, lines = ROOM_ICONS.get(kind, ROOM_ICONS["unknown"])
    return lines, border


def _draw_map(
    renderer: Renderer,
    floor: DungeonFloor,
    game_state: GameState,
    *,
    top: int,
    width: int,
    height: int,
) -> None:
    """Render a vertical map — start at bottom, boss at top (walk-up feel)."""

    # Group rooms by their dungeon column (progression depth)
    columns: dict[int, list[int]] = {}
    for room in floor.rooms.values():
        columns.setdefault(room.column, []).append(room.room_id)

    if not columns:
        return

    _draw_map_background(renderer, top=top, width=width, height=height)

    sorted_cols = sorted(columns.keys())
    num_cols = len(sorted_cols)

    node_w = 18
    node_h = 6  # 5 for box + 1 for name label

    # Vertical: each dungeon column becomes a screen row (spaced vertically)
    # Horizontal: rooms within a column spread left/right
    max_rooms_in_col = max(len(ids) for ids in columns.values())
    row_spacing = max(7, min(9, (height - 2) // max(1, num_cols)))
    col_spacing = max(22, min(28, (width - 8) // max(1, max_rooms_in_col)))

    map_h = (num_cols - 1) * row_spacing + node_h
    map_w = (max_rooms_in_col - 1) * col_spacing + node_w

    left_offset = max(2, (width - map_w) // 2)
    top_offset = top + max(0, (height - map_h) // 2)

    # Positions — column index maps to Y (inverted: highest column = top),
    # room index within column maps to X
    positions: dict[int, tuple[int, int]] = {}
    for ci, col_key in enumerate(sorted_cols):
        room_ids = sorted(columns[col_key])
        # Invert: first column (start) at bottom, last column (boss) at top
        screen_row = (num_cols - 1 - ci)
        y = top_offset + screen_row * row_spacing
        # Center rooms in this row horizontally
        row_w = (len(room_ids) - 1) * col_spacing
        row_left = left_offset + (map_w - row_w) // 2
        for ri, rid in enumerate(room_ids):
            x = row_left + ri * col_spacing
            positions[rid] = (y, x)

    cursor_id = game_state.cursor_room_id
    current_id = floor.current_room_id

    # Room nodes — draw first so edges overlay cleanly outside boxes
    for rid, (ry, rx) in positions.items():
        room = floor.rooms[rid]
        name = _room_name(room, floor)
        is_current = rid == current_id
        is_cursor = rid == cursor_id

        # Choose color
        if is_cursor:
            pair = ColorPair.HIGHLIGHT
            attr = curses.A_BOLD | curses.A_REVERSE
        elif is_current:
            pair = ColorPair.HIGHLIGHT
            attr = curses.A_BOLD
        elif room.cleared:
            pair = ColorPair.DEFAULT
            attr = curses.A_DIM
        elif room.kind == "boss":
            pair = ColorPair.WARNING
            attr = curses.A_BOLD
        elif room.kind == "heal":
            pair = ColorPair.HP_FILL
            attr = 0
        elif room.kind == "item":
            pair = ColorPair.TITLE
            attr = 0
        elif room.kind == "campfire":
            pair = ColorPair.WARNING
            attr = 0
        elif room.kind == "elite":
            pair = ColorPair.WARNING
            attr = curses.A_BOLD
        elif room.kind == "shrine":
            pair = ColorPair.TITLE
            attr = 0
        elif room.kind == "shop":
            pair = ColorPair.HIGHLIGHT
            attr = 0
        elif not room.revealed and room.kind == "unknown":
            pair = ColorPair.TYPING_PENDING
            attr = 0
        else:
            pair = ColorPair.DEFAULT
            attr = 0

        # Get ASCII art for this room
        art_lines, _ = _room_art(room, floor, is_current)

        # Draw the 5-line box
        for i, line in enumerate(art_lines):
            renderer.draw_text(ry + i, rx, line, pair=pair, attr=attr, max_width=node_w)

        # Draw centered name below the box (line 6)
        name_display = name[:node_w]
        name_x = rx + max(0, (16 - len(name_display)) // 2)
        name_attr = attr if is_cursor else (curses.A_BOLD if is_current else 0)
        renderer.draw_text(ry + 5, name_x, name_display, pair=pair, attr=name_attr, max_width=node_w)

    # Which rooms are adjacent to current position (for highlighting reachable paths)
    current_connections: set[int] = set()
    if current_id in floor.rooms:
        current_connections = set(floor.rooms[current_id].connections)

    # Collect edges, classify as active or inactive
    edges: list[tuple[int, int, bool]] = []
    seen_edges: set[tuple[int, int]] = set()
    for room in floor.rooms.values():
        if room.room_id not in positions:
            continue
        for cid in room.connections:
            if cid not in positions:
                continue
            edge_key = (min(room.room_id, cid), max(room.room_id, cid))
            if edge_key in seen_edges:
                continue
            seen_edges.add(edge_key)
            is_active = (
                room.room_id == cursor_id
                or cid == cursor_id
                or room.room_id == current_id
                or cid == current_id
            )
            edges.append((room.room_id, cid, is_active))

    # Draw inactive edges first, then active on top
    for rid, cid, is_active in edges:
        if is_active:
            continue
        ry, rx = positions[rid]
        cy, cx = positions[cid]
        _draw_edge_vertical(renderer, ry, rx, cy, cx, node_w, node_h, active=False)
    for rid, cid, is_active in edges:
        if not is_active:
            continue
        ry, rx = positions[rid]
        cy, cx = positions[cid]
        _draw_edge_vertical(renderer, ry, rx, cy, cx, node_w, node_h, active=True)


def _room_display_label(room, floor: DungeonFloor, *, cursor_id: int | None = None) -> str:
    if room.room_id == floor.current_room_id:
        return "@"
    if room.room_id == cursor_id and cursor_id != floor.current_room_id:
        return ">"
    if room.cleared:
        return "."
    if not room.revealed and room.kind == "unknown":
        return "?"
    return ROOM_LABELS.get(room.kind, "?")


def _room_name(room, floor: DungeonFloor) -> str:
    if room.room_id == floor.current_room_id:
        return "YOU"
    if room.cleared:
        return "Clear"
    if not room.revealed and room.kind == "unknown":
        return "???"
    name = ""
    if room.kind in ("enemy", "boss") and room.enemy:
        name = room.enemy.name
    else:
        name = _ROOM_NAMES.get(room.kind, "???")
    if room.affix and not room.cleared:
        name = f"{name} [{room.affix[:4]}]"
    return name


def _draw_edge_vertical(
    renderer: Renderer,
    y1: int, x1: int,
    y2: int, x2: int,
    node_w: int, node_h: int,
    *,
    active: bool = False,
) -> None:
    """Draw a visible path between two vertically-arranged rooms.

    Active paths (connected to cursor) are bright yellow with box-drawing
    style characters.  Inactive paths are dim dotted lines.
    """

    if active:
        pair = ColorPair.HIGHLIGHT
        attr = curses.A_BOLD
        v_char = "║"
        h_char = "═"
        corner_dr = "╔"
        corner_dl = "╗"
        corner_ur = "╚"
        corner_ul = "╝"
        arrow_up = "▲"
        arrow_dn = "▼"
    else:
        pair = ColorPair.TYPING_PENDING
        attr = 0
        v_char = ":"
        h_char = "·"
        corner_dr = "·"
        corner_dl = "·"
        corner_ur = "·"
        corner_ul = "·"
        arrow_up = ":"
        arrow_dn = ":"

    # Midpoints of each room box
    mid_x1 = x1 + node_w // 2
    mid_x2 = x2 + node_w // 2

    # Figure out which room is higher (lower y) and which is lower (higher y)
    if y1 < y2:
        top_y, bot_y = y1, y2
        top_mx, bot_mx = mid_x1, mid_x2
    else:
        top_y, bot_y = y2, y1
        top_mx, bot_mx = mid_x2, mid_x1

    # Start below the top room's box, end above the bottom room's box
    start_y = top_y + node_h
    end_y = bot_y - 1

    if start_y > end_y:
        return

    if top_mx == bot_mx:
        # Straight vertical line with arrow at top (direction = up toward boss)
        renderer.draw_text(start_y, top_mx, arrow_up, pair=pair, attr=attr)
        for y in range(start_y + 1, end_y):
            renderer.draw_text(y, top_mx, v_char, pair=pair, attr=attr)
        if end_y > start_y:
            renderer.draw_text(end_y, top_mx, arrow_dn, pair=pair, attr=attr)
    else:
        mid_y = (start_y + end_y) // 2
        # Arrow leaving top room
        renderer.draw_text(start_y, top_mx, arrow_up, pair=pair, attr=attr)
        # Vertical from top room down to bend
        for y in range(start_y + 1, mid_y):
            renderer.draw_text(y, top_mx, v_char, pair=pair, attr=attr)
        # Corners and horizontal bend
        if top_mx < bot_mx:
            renderer.draw_text(mid_y, top_mx, corner_ur, pair=pair, attr=attr)
            renderer.draw_text(mid_y, bot_mx, corner_dl, pair=pair, attr=attr)
        else:
            renderer.draw_text(mid_y, top_mx, corner_ul, pair=pair, attr=attr)
            renderer.draw_text(mid_y, bot_mx, corner_dr, pair=pair, attr=attr)
        for x in range(min(top_mx, bot_mx) + 1, max(top_mx, bot_mx)):
            renderer.draw_text(mid_y, x, h_char, pair=pair, attr=attr)
        # Vertical from bend down to bottom room
        for y in range(mid_y + 1, end_y):
            renderer.draw_text(y, bot_mx, v_char, pair=pair, attr=attr)
        # Arrow entering bottom room
        if end_y > mid_y:
            renderer.draw_text(end_y, bot_mx, arrow_dn, pair=pair, attr=attr)
