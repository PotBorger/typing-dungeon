"""Curses rendering for the campfire room choice screen."""

from __future__ import annotations

import curses

from entities.perks import MoveUpgrade
from ui.renderer import MIN_SCREEN_COLS, MIN_SCREEN_ROWS, ColorPair, Renderer, centered_block_top


def render_campfire_screen(
    renderer: Renderer,
    selected_index: int,
    upgrades: list[MoveUpgrade] | None = None,
    sub_selected: int = 0,
    show_upgrades: bool = False,
) -> bool:
    """Draw a campfire choice screen: Rest or Sharpen.

    Returns False if the terminal is too small.
    """

    if not renderer.ensure_minimum_size(MIN_SCREEN_ROWS, MIN_SCREEN_COLS):
        return False

    rows, cols = renderer.stdscr.getmaxyx()
    renderer.clear()
    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")

    renderer.draw_centered(2, cols - 4, "CAMPFIRE", left=2, pair=ColorPair.WARNING, attr=curses.A_BOLD)
    renderer.draw_centered(3, cols - 4, "The fire crackles warmly. What will you do?", left=2)

    # Fire ASCII art
    fire_art = [
        "      ) ) )",
        "     (  (  (",
        "      ) ) )",
        "    ~~~~~~~~",
        "   /  FIRE  \\",
        "   \\________/",
    ]
    if not show_upgrades:
        # Show main choices: Rest or Sharpen
        choices = [
            ("REST", "Heal 30% of your max HP."),
            ("SHARPEN", "Upgrade one of your moves for this run."),
        ]

        card_h = 5
        card_gap = 1
        card_w = min(60, cols - 8)
        card_left = max(4, (cols - card_w) // 2)
        cards_h = len(choices) * card_h + max(0, len(choices) - 1) * card_gap
        content_h = len(fire_art) + 2 + cards_h
        art_top = centered_block_top(rows, content_h, min_top=5, bottom_margin=3)
        for i, line in enumerate(fire_art):
            renderer.draw_centered(art_top + i, cols - 4, line.strip(), left=2, pair=ColorPair.WARNING)
        start_row = art_top + len(fire_art) + 2

        for i, (name, desc) in enumerate(choices):
            row = start_row + i * (card_h + card_gap)
            is_sel = i == selected_index
            pair = ColorPair.HIGHLIGHT if is_sel else ColorPair.BORDER
            attr = curses.A_BOLD if is_sel else 0

            renderer.draw_box(row, card_left, card_h, card_w, pair=pair)
            prefix = ">>" if is_sel else "  "
            renderer.draw_text(row + 1, card_left + 2, f"{prefix} {name}", pair=pair, attr=attr, max_width=card_w - 4)
            renderer.draw_text(row + 2, card_left + 4, desc, max_width=card_w - 6)

        renderer.draw_centered(rows - 2, cols - 4, "UP/DOWN = select    ENTER = confirm", left=2)
    else:
        # Show move upgrade sub-menu
        if upgrades is None:
            upgrades = []

        card_h = 5
        card_gap = 1
        card_w = min(60, cols - 8)
        card_left = max(4, (cols - card_w) // 2)
        cards_h = len(upgrades) * card_h + max(0, len(upgrades) - 1) * card_gap
        content_h = len(fire_art) + 3 + cards_h
        art_top = centered_block_top(rows, content_h, min_top=5, bottom_margin=3)
        for i, line in enumerate(fire_art):
            renderer.draw_centered(art_top + i, cols - 4, line.strip(), left=2, pair=ColorPair.WARNING)

        renderer.draw_centered(art_top + len(fire_art) + 1, cols - 4, "Choose a move to upgrade:", left=2, pair=ColorPair.TITLE)
        start_row = art_top + len(fire_art) + 3

        for i, upgrade in enumerate(upgrades):
            row = start_row + i * (card_h + card_gap)
            is_sel = i == sub_selected
            pair = ColorPair.HIGHLIGHT if is_sel else ColorPair.BORDER
            attr = curses.A_BOLD if is_sel else 0

            renderer.draw_box(row, card_left, card_h, card_w, pair=pair)
            prefix = ">>" if is_sel else "  "
            renderer.draw_text(row + 1, card_left + 2, f"{prefix} {upgrade.name}", pair=pair, attr=attr, max_width=card_w - 4)
            renderer.draw_text(row + 2, card_left + 4, upgrade.description, max_width=card_w - 6)

        renderer.draw_centered(rows - 2, cols - 4, "UP/DOWN = select    ENTER = confirm", left=2)

    renderer.refresh()
    return True
