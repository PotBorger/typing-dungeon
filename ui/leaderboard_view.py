"""Curses rendering for the leaderboard screen."""

from __future__ import annotations

import curses

from game.leaderboard import LeaderboardEntry
from ui.renderer import MIN_SCREEN_COLS, MIN_SCREEN_ROWS, ColorPair, Renderer


def render_leaderboard_screen(
    renderer: Renderer,
    entries: list[LeaderboardEntry],
) -> bool:
    """Draw the top-10 leaderboard. Returns False if terminal too small."""

    if not renderer.ensure_minimum_size(MIN_SCREEN_ROWS, MIN_SCREEN_COLS):
        return False

    rows, cols = renderer.stdscr.getmaxyx()
    renderer.clear()
    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")
    renderer.draw_centered(2, cols - 4, "HIGH SCORES", left=2, pair=ColorPair.HIGHLIGHT, attr=curses.A_BOLD)

    if not entries:
        renderer.draw_centered(5, cols - 4, "No scores yet. Go slay some monsters!", left=2)
        renderer.draw_centered(rows - 2, cols - 4, "Press any key to return.", left=2)
        renderer.refresh()
        return True

    header_y = 4
    col_rank = max(4, (cols - 90) // 2)
    col_score = col_rank + 6
    col_floor = col_score + 10
    col_level = col_floor + 8
    col_cause = col_level + 8
    col_date = col_cause + 28

    renderer.draw_text(header_y, col_rank, "RANK", pair=ColorPair.TITLE, max_width=6)
    renderer.draw_text(header_y, col_score, "SCORE", pair=ColorPair.TITLE, max_width=10)
    renderer.draw_text(header_y, col_floor, "FLOOR", pair=ColorPair.TITLE, max_width=8)
    renderer.draw_text(header_y, col_level, "LEVEL", pair=ColorPair.TITLE, max_width=8)
    renderer.draw_text(header_y, col_cause, "CAUSE", pair=ColorPair.TITLE, max_width=26)
    renderer.draw_text(header_y, col_date, "DATE", pair=ColorPair.TITLE, max_width=12)

    sep = "-" * min(90, cols - 8)
    renderer.draw_centered(header_y + 1, cols - 4, sep, left=2, pair=ColorPair.BORDER)

    for i, entry in enumerate(entries):
        row = header_y + 2 + i
        if row >= rows - 3:
            break
        pair = ColorPair.HIGHLIGHT if i == 0 else ColorPair.DEFAULT
        renderer.draw_text(row, col_rank, f"#{i + 1}", pair=pair, max_width=6)
        renderer.draw_text(row, col_score, str(entry.score), pair=pair, max_width=10)
        renderer.draw_text(row, col_floor, str(entry.floor), pair=pair, max_width=8)
        renderer.draw_text(row, col_level, str(entry.level), pair=pair, max_width=8)
        cause = entry.cause_of_death[:24]
        renderer.draw_text(row, col_cause, cause, pair=pair, max_width=26)
        renderer.draw_text(row, col_date, entry.date_str, pair=pair, max_width=12)

    renderer.draw_centered(rows - 2, cols - 4, "Press any key to return.", left=2)
    renderer.refresh()
    return True
