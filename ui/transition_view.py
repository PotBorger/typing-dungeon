"""First-person corridor transition animation between dungeon rooms.

Each room type has a unique themed transition with custom wall characters,
decorative elements, final frame art, and flavor text.
"""

from __future__ import annotations

import curses
import random
from typing import Callable

from entities.art import TRANSITION_ART
from ui.renderer import ColorPair, Renderer

# Accent callback: (renderer, frame, rows, cols, left, right, top, bot, depth)
_AccentFn = Callable[
    ["Renderer", int, int, int, int, int, int, int, int],
    None,
]

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def play_transition(renderer: Renderer, room_kind: str, room_label: str) -> None:
    """Play a room-type-specific corridor animation, then show what's ahead."""

    dispatch = {
        "enemy": _transition_enemy,
        "boss": _transition_boss,
        "unknown": _transition_unknown,
        "item": _transition_item,
        "heal": _transition_heal,
        "start": _transition_start,
        "campfire": _transition_campfire,
        "elite": _transition_elite,
        "shrine": _transition_shrine,
        "shop": _transition_shop,
    }
    fn = dispatch.get(room_kind, _transition_default)
    fn(renderer, room_label)


# ---------------------------------------------------------------------------
# Generic corridor (parameterised base)
# ---------------------------------------------------------------------------


def _draw_corridor(
    renderer: Renderer,
    rows: int,
    cols: int,
    *,
    wall_char: str = "=",
    corner_char: str = "+",
    side_char: str = "|",
    num_frames: int = 7,
    frame_delay: int = 150,
    accent_char: str | None = None,
    accent_color: ColorPair = ColorPair.HIGHLIGHT,
    accent_fn: _AccentFn | None = None,
    shake: bool = False,
) -> None:
    """Animate a first-person corridor zoom.

    *accent_fn*, when provided, is called each frame with
    ``(renderer, frame, rows, cols, left, right, top, bot, depth)``
    so room-specific decorations can be drawn on the walls.
    """

    cx = cols // 2  # horizontal center for symmetric corridor

    for frame in range(num_frames):
        renderer.clear()

        # Optional shake offset (boss room)
        ox = 0
        if shake:
            ox = 1 if frame % 2 == 0 else -1

        for depth in range(6):
            d = depth + frame
            half_w = max(4, cx - 4 - d * 5)
            margin_y = 2 + d * 2

            left = cx - half_w + ox
            right = cx + half_w + ox
            top = margin_y
            bot = rows - 1 - margin_y

            if left >= right - 1 or top >= bot - 1:
                break

            # Depth-based color
            if depth <= 1:
                pair = ColorPair.DEFAULT
            elif depth <= 3:
                pair = ColorPair.TITLE
            else:
                pair = ColorPair.HIGHLIGHT

            wall_w = right - left - 1

            # Top / bottom walls
            renderer.draw_text(top, left + 1, wall_char * wall_w, pair=pair, max_width=wall_w)
            renderer.draw_text(bot, left + 1, wall_char * wall_w, pair=pair, max_width=wall_w)

            # Side walls
            for y in range(top + 1, bot):
                renderer.draw_text(y, left, side_char, pair=pair)
                renderer.draw_text(y, right, side_char, pair=pair)

            # Corners
            for cy_, cx_ in [(top, left), (top, right), (bot, left), (bot, right)]:
                renderer.draw_text(cy_, cx_, corner_char, pair=pair)

            # Floor dots
            if depth <= 2:
                floor_y = bot - 1
                for fx in range(left + 2, right, 3):
                    renderer.draw_text(floor_y, fx, ".")

            # Per-room accent decorations
            if accent_fn is not None:
                accent_fn(renderer, frame, rows, cols, left, right, top, bot, depth)

        # Perspective lines
        if frame < num_frames - 1:
            _draw_perspective_lines(renderer, rows, cols, frame, ox)

        renderer.refresh()
        curses.napms(frame_delay)





def _draw_perspective_lines(
    renderer: Renderer, rows: int, cols: int, frame: int, ox: int = 0,
) -> None:
    """Diagonal lines connecting outer rectangle to the next."""

    cx = cols // 2
    outer_hw = max(4, cx - 4 - frame * 5)
    outer_my = 2 + frame * 2
    inner_hw = max(4, cx - 4 - (frame + 1) * 5)
    inner_my = 2 + (frame + 1) * 2

    ol = cx - outer_hw + ox
    ort = cx + outer_hw + ox
    ot = outer_my
    ob = rows - 1 - outer_my

    il = cx - inner_hw + ox
    irt = cx + inner_hw + ox
    it_ = inner_my
    ib = rows - 1 - inner_my

    steps = min(abs(outer_hw - inner_hw), inner_my - outer_my)
    for s in range(1, steps):
        frac = s / steps
        x = int(ol + (il - ol) * frac)
        y = int(ot + (it_ - ot) * frac)
        renderer.draw_text(y, x, "\\")
        x = int(ort + (irt - ort) * frac)
        renderer.draw_text(y, x, "/")
        y = int(ob + (ib - ob) * frac)
        x = int(ol + (il - ol) * frac)
        renderer.draw_text(y, x, "/")
        x = int(ort + (irt - ort) * frac)
        renderer.draw_text(y, x, "\\")


def _draw_final_art(
    renderer: Renderer,
    art_lines: list[str],
    label: str,
    flavor: str,
    art_color: ColorPair,
    flavor_color: ColorPair,
    hold_ms: int = 1800,
) -> None:
    """Clear screen and draw centered ASCII art inside a decorative frame."""

    rows, cols = renderer.stdscr.getmaxyx()
    cy = rows // 2

    renderer.clear()

    # Strip leading/trailing whitespace from art for true centering
    stripped_art = [line.strip() for line in art_lines]
    art_max_w = max((len(line) for line in stripped_art), default=0)

    # Size the box to fit art, label, and flavor
    box_w = max(art_max_w + 8, len(flavor) + 8, len(label) + 12, 40)
    box_w = min(box_w, cols - 4)
    box_h = len(stripped_art) + 10
    box_left = (cols - box_w) // 2
    box_top = max(1, cy - box_h // 2)

    renderer.draw_box(box_top, box_left, box_h, box_w, pair=art_color)

    inner_w = box_w - 4
    inner_left = box_left + 2

    # Art centered inside the frame
    art_top = box_top + 2
    for i, line in enumerate(stripped_art):
        renderer.draw_centered(art_top + i, inner_w, line, left=inner_left, pair=art_color)

    # Divider line
    divider_row = art_top + len(stripped_art) + 1
    renderer.draw_centered(divider_row, inner_w, "-" * min(inner_w, 30), left=inner_left, pair=art_color)

    # Label and flavor
    renderer.draw_centered(divider_row + 2, inner_w, f"[ {label} ]", left=inner_left, pair=ColorPair.HIGHLIGHT, attr=curses.A_BOLD)
    renderer.draw_centered(divider_row + 4, inner_w, flavor, left=inner_left, pair=flavor_color)

    renderer.refresh()
    curses.napms(hold_ms)


# ---------------------------------------------------------------------------
# Enemy room — flickering torches on stone walls
# ---------------------------------------------------------------------------


def _enemy_accents(
    renderer: Renderer, frame: int, rows: int, cols: int,
    left: int, right: int, top: int, bot: int, depth: int,
) -> None:
    """Draw '*' torch symbols on the walls, alternating positions each frame."""
    if depth > 3:
        return
    interval = 4
    offset = (frame % 2) * 2
    for y in range(top + 1 + offset, bot, interval):
        renderer.draw_text(y, left, "*", pair=ColorPair.WARNING)
    for y in range(top + 1 + (2 - offset), bot, interval):
        renderer.draw_text(y, right, "*", pair=ColorPair.WARNING)


def _transition_enemy(renderer: Renderer, room_label: str) -> None:
    rows, cols = renderer.stdscr.getmaxyx()
    if rows < 20 or cols < 40:
        return

    _draw_corridor(
        renderer, rows, cols,
        wall_char="#", accent_fn=_enemy_accents,
        accent_color=ColorPair.WARNING,
    )

    _draw_final_art(
        renderer, TRANSITION_ART["enemy"], room_label,
        "A hostile presence stirs ahead...",
        ColorPair.WARNING, ColorPair.WARNING,
    )


# ---------------------------------------------------------------------------
# Boss room — shake effect, warning symbols
# ---------------------------------------------------------------------------


def _boss_accents(
    renderer: Renderer, frame: int, rows: int, cols: int,
    left: int, right: int, top: int, bot: int, depth: int,
) -> None:
    """Draw occasional '!' warning symbols on the walls."""
    if depth > 2:
        return
    interval = 5
    for y in range(top + 2, bot, interval):
        renderer.draw_text(y, left, "!", pair=ColorPair.WARNING)
        renderer.draw_text(y, right, "!", pair=ColorPair.WARNING)


def _transition_boss(renderer: Renderer, room_label: str) -> None:
    rows, cols = renderer.stdscr.getmaxyx()
    if rows < 20 or cols < 40:
        return

    _draw_corridor(
        renderer, rows, cols,
        wall_char="#", num_frames=5, frame_delay=140,
        accent_fn=_boss_accents, accent_color=ColorPair.WARNING,
        shake=True,
    )

    _draw_final_art(
        renderer, TRANSITION_ART["boss"], room_label,
        "The air grows heavy. A BOSS awaits.",
        ColorPair.WARNING, ColorPair.WARNING,
    )


# ---------------------------------------------------------------------------
# Unknown room — foggy/misty approach
# ---------------------------------------------------------------------------


def _unknown_accents(
    renderer: Renderer, frame: int, rows: int, cols: int,
    left: int, right: int, top: int, bot: int, depth: int,
) -> None:
    """Scatter fog particles ('.' and '~') that drift each frame."""
    if depth > 3:
        return
    rng = random.Random(frame * 100 + depth)
    for _ in range(6):
        y = rng.randint(top + 1, max(top + 1, bot - 1))
        x = rng.randint(left + 1, max(left + 1, right - 1))
        ch = rng.choice([".", "~"])
        renderer.draw_text(y, x, ch, pair=ColorPair.TITLE)


def _transition_unknown(renderer: Renderer, room_label: str) -> None:
    rows, cols = renderer.stdscr.getmaxyx()
    if rows < 20 or cols < 40:
        return

    _draw_corridor(
        renderer, rows, cols,
        wall_char="~", side_char=".", num_frames=7, frame_delay=160,
        accent_fn=_unknown_accents, accent_color=ColorPair.TITLE,
    )

    _draw_final_art(
        renderer, TRANSITION_ART["unknown"], room_label,
        "You can't see what lies ahead...",
        ColorPair.TITLE, ColorPair.TITLE,
    )


# ---------------------------------------------------------------------------
# Item / Loot room — glittering sparkles
# ---------------------------------------------------------------------------


def _item_accents(
    renderer: Renderer, frame: int, rows: int, cols: int,
    left: int, right: int, top: int, bot: int, depth: int,
) -> None:
    """Scatter random '*' sparkle characters inside the corridor."""
    if depth > 3:
        return
    rng = random.Random(frame * 77 + depth)
    for _ in range(4):
        y = rng.randint(top + 1, max(top + 1, bot - 1))
        x = rng.randint(left + 1, max(left + 1, right - 1))
        renderer.draw_text(y, x, "*", pair=ColorPair.HIGHLIGHT)


def _transition_item(renderer: Renderer, room_label: str) -> None:
    rows, cols = renderer.stdscr.getmaxyx()
    if rows < 20 or cols < 40:
        return

    _draw_corridor(
        renderer, rows, cols,
        wall_char="=", accent_fn=_item_accents,
        accent_color=ColorPair.HIGHLIGHT,
    )

    _draw_final_art(
        renderer, TRANSITION_ART["item"], room_label,
        "Something glimmers in the shadows.",
        ColorPair.HIGHLIGHT, ColorPair.HIGHLIGHT,
    )


# ---------------------------------------------------------------------------
# Heal room — warm gentle glow
# ---------------------------------------------------------------------------


def _heal_accents(
    renderer: Renderer, frame: int, rows: int, cols: int,
    left: int, right: int, top: int, bot: int, depth: int,
) -> None:
    """Inner rectangles get a warm green tint with '+' glow markers."""
    if depth < 2:
        return
    mid_y = (top + bot) // 2
    renderer.draw_text(mid_y, left + 1, "+", pair=ColorPair.HP_FILL)
    renderer.draw_text(mid_y, right - 1, "+", pair=ColorPair.HP_FILL)


def _transition_heal(renderer: Renderer, room_label: str) -> None:
    rows, cols = renderer.stdscr.getmaxyx()
    if rows < 20 or cols < 40:
        return

    _draw_corridor(
        renderer, rows, cols,
        wall_char="~", side_char="|", num_frames=7, frame_delay=160,
        accent_fn=_heal_accents, accent_color=ColorPair.HP_FILL,
    )

    _draw_final_art(
        renderer, TRANSITION_ART["heal"], room_label,
        "A gentle warmth fills the corridor.",
        ColorPair.HP_FILL, ColorPair.HP_FILL,
    )


# ---------------------------------------------------------------------------
# Start room — simple entrance text
# ---------------------------------------------------------------------------


def _transition_start(renderer: Renderer, room_label: str) -> None:
    rows, cols = renderer.stdscr.getmaxyx()
    if rows < 20 or cols < 40:
        return

    renderer.clear()
    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")
    renderer.draw_centered(rows // 2 - 1, cols - 4, f"[ {room_label} ]", left=2, pair=ColorPair.HIGHLIGHT, attr=curses.A_BOLD)
    renderer.draw_centered(rows // 2 + 1, cols - 4, "The entrance hall.", left=2, pair=ColorPair.DEFAULT)
    renderer.refresh()
    curses.napms(1500)


# ---------------------------------------------------------------------------
# Campfire room — warm flickering glow
# ---------------------------------------------------------------------------


def _campfire_accents(
    renderer: Renderer, frame: int, rows: int, cols: int,
    left: int, right: int, top: int, bot: int, depth: int,
) -> None:
    """Draw warm fire symbols on the walls."""
    if depth > 3:
        return
    interval = 3
    offset = frame % 2
    for y in range(top + 1 + offset, bot, interval):
        renderer.draw_text(y, left + 1, "~", pair=ColorPair.WARNING)
    for y in range(top + 2 - offset, bot, interval):
        renderer.draw_text(y, right - 1, "~", pair=ColorPair.WARNING)


def _transition_campfire(renderer: Renderer, room_label: str) -> None:
    rows, cols = renderer.stdscr.getmaxyx()
    if rows < 20 or cols < 40:
        return

    _draw_corridor(
        renderer, rows, cols,
        wall_char="~", side_char="|", num_frames=6, frame_delay=170,
        accent_fn=_campfire_accents, accent_color=ColorPair.WARNING,
    )

    _draw_final_art(
        renderer, TRANSITION_ART["campfire"], room_label,
        "A campfire flickers ahead. Rest here?",
        ColorPair.WARNING, ColorPair.WARNING,
    )


# ---------------------------------------------------------------------------
# Elite room — ominous, intense approach
# ---------------------------------------------------------------------------


def _elite_accents(
    renderer: Renderer, frame: int, rows: int, cols: int,
    left: int, right: int, top: int, bot: int, depth: int,
) -> None:
    """Draw skull niches, warning marks, and wall scratches."""
    if depth > 3:
        return
    interval = 4
    offset = frame % 2
    # Warning pennants and scratches on alternating frames
    for y in range(top + 1 + offset, bot, interval):
        renderer.draw_text(y, left, "/!\\", pair=ColorPair.WARNING)
    for y in range(top + 2 - offset, bot, interval):
        renderer.draw_text(y, right - 2, "\\!/", pair=ColorPair.WARNING)
    # Skull niches on deeper walls
    if depth >= 1:
        mid_y = (top + bot) // 2
        renderer.draw_text(mid_y, left + 1, "[xx]", pair=ColorPair.TYPING_PENDING)
        renderer.draw_text(mid_y, right - 4, "[xx]", pair=ColorPair.TYPING_PENDING)
    # Floor blood drips on shallowest layers
    if depth <= 1:
        floor_y = bot - 1
        for fx in range(left + 2, right - 2, 5):
            renderer.draw_text(floor_y, fx, ".::", pair=ColorPair.WARNING)


def _transition_elite(renderer: Renderer, room_label: str) -> None:
    rows, cols = renderer.stdscr.getmaxyx()
    if rows < 20 or cols < 40:
        return

    _draw_corridor(
        renderer, rows, cols,
        wall_char="#", side_char="!", num_frames=7, frame_delay=140,
        accent_fn=_elite_accents, accent_color=ColorPair.WARNING,
        shake=True,
    )

    _draw_final_art(
        renderer, TRANSITION_ART["elite"], room_label,
        "A powerful foe awaits... steel yourself.",
        ColorPair.WARNING, ColorPair.WARNING,
    )


# ---------------------------------------------------------------------------
# Shrine room — mystical, glowing approach
# ---------------------------------------------------------------------------


def _shrine_accents(
    renderer: Renderer, frame: int, rows: int, cols: int,
    left: int, right: int, top: int, bot: int, depth: int,
) -> None:
    """Scatter '$' glyphs inside the corridor."""
    if depth > 3:
        return
    rng = random.Random(frame * 55 + depth)
    for _ in range(3):
        y = rng.randint(top + 1, max(top + 1, bot - 1))
        x = rng.randint(left + 1, max(left + 1, right - 1))
        renderer.draw_text(y, x, "$", pair=ColorPair.TITLE)


def _transition_shrine(renderer: Renderer, room_label: str) -> None:
    rows, cols = renderer.stdscr.getmaxyx()
    if rows < 20 or cols < 40:
        return

    _draw_corridor(
        renderer, rows, cols,
        wall_char="=", side_char="|", num_frames=7, frame_delay=160,
        accent_fn=_shrine_accents, accent_color=ColorPair.TITLE,
    )

    _draw_final_art(
        renderer, TRANSITION_ART["shrine"], room_label,
        "Dark power emanates from within...",
        ColorPair.TITLE, ColorPair.TITLE,
    )


# ---------------------------------------------------------------------------
# Shop room — gold sparkles
# ---------------------------------------------------------------------------


def _shop_accents(
    renderer: Renderer, frame: int, rows: int, cols: int,
    left: int, right: int, top: int, bot: int, depth: int,
) -> None:
    """Scatter '$' gold symbols inside the corridor."""
    if depth > 3:
        return
    rng = random.Random(frame * 33 + depth)
    for _ in range(4):
        y = rng.randint(top + 1, max(top + 1, bot - 1))
        x = rng.randint(left + 1, max(left + 1, right - 1))
        renderer.draw_text(y, x, "$", pair=ColorPair.HIGHLIGHT)


def _transition_shop(renderer: Renderer, room_label: str) -> None:
    rows, cols = renderer.stdscr.getmaxyx()
    if rows < 20 or cols < 40:
        return

    _draw_corridor(
        renderer, rows, cols,
        wall_char="=", side_char="|", num_frames=6, frame_delay=150,
        accent_fn=_shop_accents, accent_color=ColorPair.HIGHLIGHT,
    )

    _draw_final_art(
        renderer, TRANSITION_ART["shop"], room_label,
        "A merchant awaits with wares.",
        ColorPair.HIGHLIGHT, ColorPair.HIGHLIGHT,
    )


# ---------------------------------------------------------------------------
# Default fallback (for any unknown room kinds)
# ---------------------------------------------------------------------------


def _transition_default(renderer: Renderer, room_label: str) -> None:
    rows, cols = renderer.stdscr.getmaxyx()
    if rows < 20 or cols < 40:
        return

    _draw_corridor(renderer, rows, cols)

    _draw_final_art(
        renderer, TRANSITION_ART["default"], room_label,
        "You enter the room.",
        ColorPair.TITLE, ColorPair.DEFAULT,
    )
