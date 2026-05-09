"""Curses rendering for the shrine room choice screen."""

from __future__ import annotations

import curses

from ui.renderer import MIN_SCREEN_COLS, MIN_SCREEN_ROWS, ColorPair, Renderer


def render_shrine_screen(
    renderer: Renderer,
    selected_index: int,
    player_hp: int,
    player_max_hp: int,
) -> bool:
    """Draw a shrine choice screen: Sacrifice, Dark Bargain, or Leave.

    Returns False if the terminal is too small.
    """

    if not renderer.ensure_minimum_size(MIN_SCREEN_ROWS, MIN_SCREEN_COLS):
        return False

    rows, cols = renderer.stdscr.getmaxyx()
    renderer.clear()
    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")

    renderer.draw_centered(2, cols - 4, "SHRINE", left=2, pair=ColorPair.TITLE, attr=curses.A_BOLD)
    renderer.draw_centered(3, cols - 4, "A dark altar hums with power. Will you pay the price?", left=2)

    # Shrine art
    shrine_art = [
        "    ___$$$___",
        "   /        \\",
        "  |  SHRINE  |",
        "  |    $$    |",
        "   \\________/",
    ]
    art_top = 5
    for i, line in enumerate(shrine_art):
        renderer.draw_centered(art_top + i, cols - 4, line.strip(), left=2, pair=ColorPair.TITLE)

    hp_cost = player_max_hp // 5
    choices = [
        ("SACRIFICE", f"Lose {hp_cost} HP (20%) to gain a perk."),
        ("DARK BARGAIN", "Accept a curse in exchange for a rare perk."),
        ("LEAVE", "Walk away from the shrine."),
    ]

    card_h = 5
    card_w = min(60, cols - 8)
    card_left = max(4, (cols - card_w) // 2)
    start_row = art_top + len(shrine_art) + 2

    for i, (name, desc) in enumerate(choices):
        row = start_row + i * (card_h + 1)
        is_sel = i == selected_index
        pair = ColorPair.HIGHLIGHT if is_sel else ColorPair.BORDER
        attr = curses.A_BOLD if is_sel else 0

        renderer.draw_box(row, card_left, card_h, card_w, pair=pair)
        prefix = ">>" if is_sel else "  "
        renderer.draw_text(row + 1, card_left + 2, f"{prefix} {name}", pair=pair, attr=attr, max_width=card_w - 4)
        renderer.draw_text(row + 2, card_left + 4, desc, max_width=card_w - 6)

    # HP bar at bottom (centered)
    hp_label = f"HP {player_hp}/{player_max_hp}"
    hp_total_w = len(hp_label) + 2 + 20
    hp_left = max(4, (cols - hp_total_w) // 2)
    renderer.draw_text(rows - 3, hp_left, hp_label, pair=ColorPair.TITLE)
    renderer.draw_meter(rows - 3, hp_left + len(hp_label) + 2, 20, player_hp, player_max_hp)

    renderer.draw_centered(rows - 2, cols - 4, "UP/DOWN = select    ENTER = confirm", left=2)

    renderer.refresh()
    return True
