"""Curses rendering for the gold shop room."""

from __future__ import annotations

import curses

from entities.relics import RelicDefinition
from entities.shop import ShopItemDefinition
from ui.renderer import MIN_SCREEN_COLS, MIN_SCREEN_ROWS, ColorPair, Renderer, centered_block_top


def render_shop_screen(
    renderer: Renderer,
    items: list[ShopItemDefinition | RelicDefinition],
    purchased: set[int],
    selected_index: int,
    player_gold: int,
    status_msg: str = "",
) -> bool:
    """Draw the shop screen. Returns False if terminal too small."""

    if not renderer.ensure_minimum_size(MIN_SCREEN_ROWS, MIN_SCREEN_COLS):
        return False

    rows, cols = renderer.stdscr.getmaxyx()
    renderer.clear()
    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")

    renderer.draw_centered(2, cols - 4, "SHOP", left=2, pair=ColorPair.TITLE, attr=curses.A_BOLD)
    renderer.draw_centered(3, cols - 4, "Spend your gold wisely.", left=2)

    gold_label = f"Gold: {player_gold}"
    renderer.draw_text(2, cols - 4 - len(gold_label), gold_label, pair=ColorPair.HIGHLIGHT)

    card_h = 5
    card_gap = 1
    card_w = min(60, cols - 8)
    card_left = max(4, (cols - card_w) // 2)
    cards_h = len(items) * card_h + max(0, len(items) - 1) * card_gap
    options_h = cards_h + 5
    start_row = centered_block_top(rows, options_h, min_top=6, bottom_margin=3)

    for i, item in enumerate(items):
        row = start_row + i * (card_h + card_gap)
        is_sel = i == selected_index
        is_bought = i in purchased
        affordable = player_gold >= item.price and not is_bought

        if is_bought:
            pair = ColorPair.TYPING_PENDING
            attr = curses.A_DIM
        elif is_sel:
            pair = ColorPair.HIGHLIGHT
            attr = curses.A_BOLD
        elif not affordable:
            pair = ColorPair.WARNING
            attr = 0
        else:
            pair = ColorPair.BORDER
            attr = 0

        renderer.draw_box(row, card_left, card_h, card_w, pair=pair)
        prefix = ">>" if is_sel else "  "
        price_tag = "SOLD" if is_bought else f"{item.price}g"
        header = f"{prefix} {item.name}  [{price_tag}]"
        renderer.draw_text(row + 1, card_left + 2, header, pair=pair, attr=attr, max_width=card_w - 4)
        renderer.draw_text(row + 2, card_left + 4, item.description, max_width=card_w - 6)

    if status_msg:
        msg_row = start_row + cards_h + 2
        renderer.draw_centered(msg_row, cols - 4, status_msg, left=2, pair=ColorPair.HP_FILL)

    # Last item index is "Leave"
    leave_row = start_row + cards_h + 4
    is_leave_sel = selected_index == len(items)
    leave_pair = ColorPair.HIGHLIGHT if is_leave_sel else ColorPair.DEFAULT
    leave_attr = curses.A_BOLD if is_leave_sel else 0
    leave_prefix = ">>" if is_leave_sel else "  "
    renderer.draw_text(leave_row, card_left + 2, f"{leave_prefix} LEAVE SHOP", pair=leave_pair, attr=leave_attr)

    renderer.draw_centered(rows - 2, cols - 4, "UP/DOWN = select    ENTER = buy/leave", left=2)

    renderer.refresh()
    return True
