"""Curses rendering for the main menu screen."""

from __future__ import annotations

import curses

from ui.renderer import MIN_SCREEN_COLS, MIN_SCREEN_ROWS, ColorPair, Renderer


def render_menu_screen(
    renderer: Renderer,
    selected_index: int,
    slots: list[dict | None],
) -> bool:
    """Draw the main menu with 3 save slots. Returns False if terminal is too small."""

    if not renderer.ensure_minimum_size(MIN_SCREEN_ROWS, MIN_SCREEN_COLS):
        return False

    rows, cols = renderer.stdscr.getmaxyx()
    renderer.clear()
    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")

    # Title art — sword-framed banner
    title_lines = [
        r"  ______                 __                ",
        r" /_  __/ __  __ ____   (_)____   ____ _   ",
        r"  / /   / / / // __ \ / // __ \ / __ `/   ",
        r" / /   / /_/ // /_/ // // / / // /_/ /    ",
        r"/_/    \__, // .___//_//_/ /_/ \__, /     ",
        r"      /____//_/              /____/       ",
        "",
        r"    ____                                            ",
        r"   / __ \ __  __ ____   ____ _ ___   ____   ____   ",
        r"  / / / // / / // __ \ / __ `// _ \ / __ \ / __ \  ",
        r" / /_/ // /_/ // / / // /_/ //  __// /_/ // / / /  ",
        r"/_____/ \__,_//_/ /_/ \__, / \___/ \____//_/ /_/   ",
        r"                     /____/                        ",
    ]
    art_top = 2
    # Decorative frame
    frame_w = 56
    renderer.draw_centered(art_top - 1, cols - 4,
                           "//" + "=" * frame_w + "\\\\",
                           left=2, pair=ColorPair.BORDER)
    for i, line in enumerate(title_lines):
        pair = ColorPair.HIGHLIGHT if i < 6 else ColorPair.TITLE
        renderer.draw_centered(art_top + i, cols - 4, line.rstrip(), left=2, pair=pair, attr=curses.A_BOLD)
    renderer.draw_centered(art_top + len(title_lines), cols - 4,
                           "\\\\" + "=" * frame_w + "//",
                           left=2, pair=ColorPair.BORDER)
    # Sword accents
    renderer.draw_centered(art_top + len(title_lines) + 1, cols - 4,
                           "---==[=====>       <====]==---",
                           left=2, pair=ColorPair.TYPING_PENDING)

    # --- 3 save slots ---
    slot_top = art_top + len(title_lines) + 3
    renderer.draw_centered(slot_top, cols - 4, "~ SELECT A SAVE SLOT ~", left=2, pair=ColorPair.TITLE, attr=curses.A_BOLD)
    slot_top += 2

    card_h = 4
    card_w = min(60, cols - 8)
    card_left = max(4, (cols - card_w) // 2)

    for i in range(3):
        row = slot_top + i * (card_h + 1)
        info = slots[i]
        is_sel = i == selected_index

        pair = ColorPair.HIGHLIGHT if is_sel else ColorPair.BORDER
        attr = curses.A_BOLD if is_sel else 0

        renderer.draw_box(row, card_left, card_h, card_w, pair=pair)
        prefix = ">>" if is_sel else "  "

        if info is not None:
            level = info.get("level", 1)
            floor = info.get("floor", 1)
            gold = info.get("gold", 0)
            renderer.draw_text(row + 1, card_left + 2,
                               f"{prefix} SLOT {i + 1}  —  Level {level}  |  Floor {floor}  |  {gold} Gold",
                               pair=pair, attr=attr, max_width=card_w - 4)
        else:
            renderer.draw_text(row + 1, card_left + 2,
                               f"{prefix} SLOT {i + 1}  —  Empty",
                               pair=pair, attr=attr, max_width=card_w - 4)

    # Extra menu items below slots
    extra_items = [("LEADERBOARD", "View high scores"), ("QUIT", "Exit the game")]
    extra_top = slot_top + 3 * (card_h + 1) + 1

    for j, (name, desc) in enumerate(extra_items):
        idx = 3 + j  # indices 3 and 4
        row = extra_top + j * (card_h + 1)
        is_sel = idx == selected_index
        pair = ColorPair.HIGHLIGHT if is_sel else ColorPair.BORDER
        attr = curses.A_BOLD if is_sel else 0

        renderer.draw_box(row, card_left, card_h, card_w, pair=pair)
        prefix = ">>" if is_sel else "  "
        renderer.draw_text(row + 1, card_left + 2, f"{prefix} {name}", pair=pair, attr=attr, max_width=card_w - 4)

    renderer.draw_centered(rows - 2, cols - 4,
                           "UP/DOWN = select    ENTER = play/confirm    D = delete slot",
                           left=2)

    renderer.refresh()
    return True
