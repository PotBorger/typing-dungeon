"""Curses rendering for the perk selection screen."""

from __future__ import annotations

import curses

from entities.perks import PerkDefinition
from ui.renderer import MIN_SCREEN_COLS, MIN_SCREEN_ROWS, ColorPair, Renderer


def render_perk_screen(
    renderer: Renderer,
    choices: list[PerkDefinition],
    selected_index: int,
) -> bool:
    """Draw a perk draft screen showing up to 3 perks.

    Returns False if the terminal is too small.
    """

    if not renderer.ensure_minimum_size(MIN_SCREEN_ROWS, MIN_SCREEN_COLS):
        return False

    rows, cols = renderer.stdscr.getmaxyx()
    renderer.clear()
    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")

    renderer.draw_centered(2, cols - 4, "CHOOSE A PERK", left=2, pair=ColorPair.HIGHLIGHT, attr=curses.A_BOLD)
    renderer.draw_centered(3, cols - 4, "Use UP/DOWN arrows to select, ENTER to confirm", left=2)

    card_h = 6
    total_h = len(choices) * (card_h + 1)
    start_row = max(5, (rows - total_h) // 2)
    card_w = min(70, cols - 8)
    card_left = max(4, (cols - card_w) // 2)

    for i, perk in enumerate(choices):
        row = start_row + i * (card_h + 1)
        is_selected = i == selected_index

        pair = ColorPair.HIGHLIGHT if is_selected else ColorPair.BORDER
        attr = curses.A_BOLD if is_selected else 0

        renderer.draw_box(row, card_left, card_h, card_w, pair=pair)

        prefix = ">>" if is_selected else "  "
        inner_w = card_w - 4
        renderer.draw_text(row + 1, card_left + 2, f"{prefix} {perk.name}", pair=pair, attr=attr, max_width=inner_w)

        desc = perk.description
        desc_w = card_w - 6
        if len(desc) <= desc_w:
            renderer.draw_text(row + 3, card_left + 4, desc, max_width=desc_w)
        else:
            # Word-wrap into two lines
            split = desc[:desc_w].rfind(" ")
            if split == -1:
                split = desc_w
            renderer.draw_text(row + 3, card_left + 4, desc[:split], max_width=desc_w)
            renderer.draw_text(row + 4, card_left + 4, desc[split:].strip(), max_width=desc_w)

    renderer.refresh()
    return True
