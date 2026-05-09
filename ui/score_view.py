"""Curses rendering for the floor-end / death summary screen."""

from __future__ import annotations

import curses

from entities.perks import CURSES_BY_KEY, PERKS_BY_KEY, UPGRADES_BY_KEY
from game.score import average_wpm, calculate_score
from game.state import GameState
from ui.renderer import MIN_SCREEN_COLS, MIN_SCREEN_ROWS, ColorPair, Renderer, centered_block_top


def render_score_screen(renderer: Renderer, state: GameState, *, xp_earned: int = 0, gold_earned: int = 0, gold_lost: int = 0, levels_gained: int = 0) -> bool:
    """Draw the end-of-floor or death summary screen.

    Returns False if the terminal is too small.
    """

    if not renderer.ensure_minimum_size(MIN_SCREEN_ROWS, MIN_SCREEN_COLS):
        return False

    rows, cols = renderer.stdscr.getmaxyx()
    renderer.clear()
    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")

    is_death = state.player.hp <= 0
    header = "DEFEATED" if is_death else "FLOOR COMPLETE"
    header_pair = ColorPair.WARNING if is_death else ColorPair.HIGHLIGHT

    # Stats panel
    stats = state.stats
    wpm = average_wpm(state)
    score = calculate_score(state)

    stat_lines: list[tuple[str, str, ColorPair]] = [
        ("Level", str(state.player.level), ColorPair.HIGHLIGHT),
        ("Floor Reached", str(state.floor), ColorPair.DEFAULT),
        ("Enemies Defeated", str(stats.enemies_defeated), ColorPair.DEFAULT),
        ("Total Damage Dealt", str(stats.total_damage_dealt), ColorPair.DEFAULT),
        ("Average WPM", f"{wpm:.1f}", ColorPair.DEFAULT),
        ("Highest Combo", f"x{stats.highest_combo}", ColorPair.DEFAULT),
        ("Critical Hits", str(stats.crit_count), ColorPair.DEFAULT),
    ]

    if xp_earned > 0:
        lvl_text = f"+{xp_earned} XP"
        if levels_gained > 0:
            lvl_text += f"  (LEVEL UP! x{levels_gained})"
        stat_lines.append(("XP Earned", lvl_text, ColorPair.HIGHLIGHT))

    if gold_earned > 0:
        stat_lines.append(("Gold Earned", f"+{gold_earned}", ColorPair.HIGHLIGHT))
    if gold_lost > 0:
        stat_lines.append(("Gold Lost", f"-{gold_lost}", ColorPair.WARNING))

    stat_lines.append(("Total Gold", str(state.gold), ColorPair.TITLE))

    if is_death:
        stat_lines.insert(0, ("Cause", stats.cause_of_death, ColorPair.WARNING))

    history = state.run_history
    recap_blocks: list[tuple[str, list[tuple[str, ColorPair]]]] = []

    # Enemies defeated by type
    if history.enemies_defeated_by_key:
        enemy_parts: list[str] = []
        for key, count in history.enemies_defeated_by_key.items():
            enemy_parts.append(f"{key.upper()} x{count}")
        recap_blocks.append(("-- Enemies Slain --", [("  ".join(enemy_parts), ColorPair.DEFAULT)]))

    # Perks list
    if state.perks:
        perk_lines: list[tuple[str, ColorPair]] = []
        for perk_key in state.perks:
            defn = PERKS_BY_KEY.get(perk_key)
            perk_lines.append((defn.name if defn else perk_key, ColorPair.HIGHLIGHT))
        recap_blocks.append(("-- Perks --", perk_lines))

    # Move upgrades
    if history.move_upgrades_taken:
        upgrade_lines: list[tuple[str, ColorPair]] = []
        for ukey in history.move_upgrades_taken:
            udef = UPGRADES_BY_KEY.get(ukey)
            upgrade_lines.append((udef.name if udef else ukey, ColorPair.DEFAULT))
        recap_blocks.append(("-- Upgrades --", upgrade_lines))

    # Curses taken
    if history.curses_taken:
        curse_lines: list[tuple[str, ColorPair]] = []
        for ckey in history.curses_taken:
            cdef = CURSES_BY_KEY.get(ckey)
            curse_lines.append((cdef.name if cdef else ckey, ColorPair.WARNING))
        recap_blocks.append(("-- Curses --", curse_lines))

    recap_h = sum(1 + len(lines) + 1 for _, lines in recap_blocks)
    header_h = 2 if is_death else 1
    panel_h = len(stat_lines) + 4
    content_h = header_h + 2 + panel_h + recap_h + 3
    content_top = centered_block_top(rows, content_h, min_top=2, bottom_margin=2)

    renderer.draw_centered(content_top, cols - 4, header, left=2, pair=header_pair, attr=curses.A_BOLD)
    if is_death:
        renderer.draw_centered(content_top + 1, cols - 4, "You can try this floor again.", left=2)

    panel_left = max(4, (cols - 50) // 2)
    panel_w = min(50, cols - 8)
    panel_top = content_top + header_h + 3

    renderer.draw_box(panel_top - 1, panel_left - 2, len(stat_lines) + 4, panel_w + 4, title="Summary")

    for i, (label, value, val_pair) in enumerate(stat_lines):
        row = panel_top + i
        renderer.draw_text(row, panel_left, f"{label}:", pair=ColorPair.TITLE, max_width=panel_w - 10)
        renderer.draw_text(row, panel_left + panel_w - len(value), value, pair=val_pair, max_width=panel_w)

    # --- Build Recap ---
    recap_row = panel_top + len(stat_lines) + 3
    for title_text, lines in recap_blocks:
        if recap_row < rows - 4:
            renderer.draw_centered(recap_row, cols - 4, title_text, left=2, pair=ColorPair.TITLE)
        recap_row += 1
        for line_text, pair in lines:
            if recap_row < rows - 4:
                renderer.draw_centered(recap_row, cols - 4, line_text, left=2, pair=pair)
            recap_row += 1
        recap_row += 1

    # Final score
    score_row = min(recap_row, rows - 4)
    renderer.draw_centered(score_row, cols - 4, f"SCORE: {score}", left=2, pair=ColorPair.HIGHLIGHT, attr=curses.A_BOLD)
    renderer.draw_centered(score_row + 2, cols - 4, "Press any key to return to menu.", left=2)

    renderer.refresh()
    return True
