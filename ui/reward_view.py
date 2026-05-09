"""Curses rendering for the reward choice screen (boss rewards + micro-rewards)."""

from __future__ import annotations

import curses

from game.rewards import RewardOption
from ui.renderer import MIN_SCREEN_COLS, MIN_SCREEN_ROWS, ColorPair, Renderer, centered_block_top


def render_reward_screen(
    renderer: Renderer,
    title: str,
    subtitle: str,
    choices: tuple[RewardOption, RewardOption],
    selected_index: int,
) -> bool:
    """Draw a 2-card reward choice screen. Returns False if terminal is too small."""

    if not renderer.ensure_minimum_size(MIN_SCREEN_ROWS, MIN_SCREEN_COLS):
        return False

    rows, cols = renderer.stdscr.getmaxyx()
    renderer.clear()
    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")

    card_h = 6
    card_w = min(50, (cols - 12) // 2)
    total_w = card_w * 2 + 4
    left_start = max(4, (cols - total_w) // 2)
    content_h = 13
    content_top = centered_block_top(rows, content_h, min_top=2, bottom_margin=2)
    card_top = content_top + 4

    renderer.draw_centered(content_top, cols - 4, title, left=2, pair=ColorPair.HIGHLIGHT, attr=curses.A_BOLD)
    renderer.draw_centered(content_top + 1, cols - 4, subtitle, left=2)

    for i, option in enumerate(choices):
        card_left = left_start + i * (card_w + 4)
        is_selected = i == selected_index

        pair = ColorPair.HIGHLIGHT if is_selected else ColorPair.BORDER
        attr = curses.A_BOLD if is_selected else 0

        renderer.draw_box(card_top, card_left, card_h, card_w, pair=pair)

        prefix = ">>" if is_selected else "  "
        inner_w = card_w - 4
        renderer.draw_text(card_top + 1, card_left + 2, f"{prefix} {option.title}",
                           pair=pair, attr=attr, max_width=inner_w)

        desc = option.description
        desc_w = card_w - 6
        if len(desc) <= desc_w:
            renderer.draw_text(card_top + 3, card_left + 4, desc, max_width=desc_w)
        else:
            split = desc[:desc_w].rfind(" ")
            if split == -1:
                split = desc_w
            renderer.draw_text(card_top + 3, card_left + 4, desc[:split], max_width=desc_w)
            renderer.draw_text(card_top + 4, card_left + 4, desc[split:].strip(), max_width=desc_w)

    renderer.draw_centered(card_top + card_h + 2, cols - 4,
                           "LEFT/RIGHT to choose, ENTER to confirm.", left=2)

    renderer.refresh()
    return True
