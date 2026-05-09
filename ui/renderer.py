"""Shared curses rendering utilities."""

from __future__ import annotations

import curses
from enum import IntEnum

MIN_SCREEN_ROWS = 24
MIN_SCREEN_COLS = 80


class ColorPair(IntEnum):
    DEFAULT = 1
    BORDER = 2
    TITLE = 3
    HIGHLIGHT = 4
    HERO_PLUME = 5
    HERO_FACE = 6
    HERO_EMBLEM = 7
    HERO_ARMOR = 8
    HERO_BASE = 9
    ENEMY_GOBLIN = 10
    ENEMY_SKELETON = 11
    ENEMY_ORC = 12
    ENEMY_DARK_WIZARD = 13
    HP_FILL = 14
    HP_EMPTY = 15
    WARNING = 16
    TYPING_CURSOR = 17
    TYPING_PENDING = 18


PAIR_DEFINITIONS: dict[ColorPair, tuple[int, int, int]] = {
    ColorPair.DEFAULT: (curses.COLOR_WHITE, -1, 0),
    ColorPair.BORDER: (curses.COLOR_WHITE, -1, 0),
    ColorPair.TITLE: (curses.COLOR_CYAN, -1, curses.A_BOLD),
    ColorPair.HIGHLIGHT: (curses.COLOR_YELLOW, -1, curses.A_BOLD),
    ColorPair.HERO_PLUME: (curses.COLOR_YELLOW, -1, curses.A_BOLD),
    ColorPair.HERO_FACE: (curses.COLOR_WHITE, -1, 0),
    ColorPair.HERO_EMBLEM: (curses.COLOR_CYAN, -1, curses.A_BOLD),
    ColorPair.HERO_ARMOR: (curses.COLOR_WHITE, -1, 0),
    ColorPair.HERO_BASE: (curses.COLOR_WHITE, -1, 0),
    ColorPair.ENEMY_GOBLIN: (curses.COLOR_GREEN, -1, curses.A_BOLD),
    ColorPair.ENEMY_SKELETON: (curses.COLOR_WHITE, -1, curses.A_BOLD),
    ColorPair.ENEMY_ORC: (curses.COLOR_RED, -1, curses.A_BOLD),
    ColorPair.ENEMY_DARK_WIZARD: (curses.COLOR_MAGENTA, -1, curses.A_BOLD),
    ColorPair.HP_FILL: (curses.COLOR_GREEN, -1, curses.A_BOLD),
    ColorPair.HP_EMPTY: (curses.COLOR_WHITE, -1, 0),
    ColorPair.WARNING: (curses.COLOR_RED, -1, curses.A_BOLD),
    ColorPair.TYPING_CURSOR: (curses.COLOR_YELLOW, -1, curses.A_BOLD | curses.A_REVERSE),
    ColorPair.TYPING_PENDING: (curses.COLOR_WHITE, -1, curses.A_DIM),
}


def bar_fill_width(current: int, maximum: int, width: int) -> int:
    """Return the number of filled cells to show in a fixed-width meter."""

    if maximum <= 0 or width <= 0:
        return 0

    clamped = max(0, min(current, maximum))
    if clamped == 0:
        return 0

    filled = int((clamped / maximum) * width)
    return max(1, min(width, filled))


def clipped_text(text: str, width: int | None) -> str:
    """Clip text so curses writes stay inside a panel."""

    if width is None:
        return text
    if width <= 0:
        return ""
    return text[:width]


def centered_block_top(
    rows: int,
    block_height: int,
    *,
    min_top: int = 0,
    bottom_margin: int = 0,
) -> int:
    """Return a clamped top row for vertically centering a block."""

    if block_height <= 0:
        return min_top

    centered = (rows - block_height) // 2
    max_top = max(min_top, rows - bottom_margin - block_height)
    return min(max(centered, min_top), max_top)


class Renderer:
    """Thin wrapper around a curses window with common drawing helpers."""

    def __init__(self, stdscr: curses.window) -> None:
        self.stdscr = stdscr

    def setup(self) -> None:
        try:
            curses.curs_set(0)
        except curses.error:
            pass

        self.stdscr.keypad(True)
        self.stdscr.nodelay(False)

        if not curses.has_colors():
            return

        curses.start_color()
        try:
            curses.use_default_colors()
        except curses.error:
            pass

        for pair, (fg, bg, _attr) in PAIR_DEFINITIONS.items():
            curses.init_pair(int(pair), fg, bg)

    def color(self, pair: ColorPair) -> int:
        return curses.color_pair(int(pair)) | PAIR_DEFINITIONS[pair][2]

    def clear(self) -> None:
        self.stdscr.erase()

    def refresh(self) -> None:
        self.stdscr.refresh()

    def ensure_minimum_size(self, min_rows: int = MIN_SCREEN_ROWS, min_cols: int = MIN_SCREEN_COLS) -> bool:
        rows, cols = self.stdscr.getmaxyx()
        if rows >= min_rows and cols >= min_cols:
            return True

        self.clear()
        warning = f"Terminal too small. Need at least {min_cols}x{min_rows}."
        self.draw_centered(max(0, rows // 2 - 1), cols, warning, pair=ColorPair.WARNING)
        self.draw_centered(max(0, rows // 2 + 1), cols, "Resize the terminal, then press any key.")
        self.refresh()
        return False

    def draw_text(
        self,
        row: int,
        col: int,
        text: str,
        *,
        pair: ColorPair = ColorPair.DEFAULT,
        attr: int = 0,
        max_width: int | None = None,
    ) -> None:
        if row < 0 or col < 0:
            return

        visible = clipped_text(text, max_width)
        if not visible:
            return

        try:
            self.stdscr.addstr(row, col, visible, self.color(pair) | attr)
        except curses.error:
            pass

    def draw_centered(
        self,
        row: int,
        width: int,
        text: str,
        *,
        left: int = 0,
        pair: ColorPair = ColorPair.DEFAULT,
        attr: int = 0,
    ) -> None:
        clipped = clipped_text(text, width)
        col = left + max(0, (width - len(clipped)) // 2)
        self.draw_text(row, col, clipped, pair=pair, attr=attr, max_width=width)

    def draw_box(
        self,
        top: int,
        left: int,
        height: int,
        width: int,
        *,
        title: str | None = None,
        pair: ColorPair = ColorPair.BORDER,
    ) -> None:
        if height < 2 or width < 2:
            return

        horizontal = "-" * max(0, width - 2)
        self.draw_text(top, left, "+" + horizontal + "+", pair=pair)

        for row in range(top + 1, top + height - 1):
            self.draw_text(row, left, "|", pair=pair)
            self.draw_text(row, left + width - 1, "|", pair=pair)

        self.draw_text(top + height - 1, left, "+" + horizontal + "+", pair=pair)

        if title:
            self.draw_text(top, left + 2, f"[ {title} ]", pair=ColorPair.TITLE, max_width=max(0, width - 4))

    def shake_screen(self, *, frames: int = 3, delay_ms: int = 35) -> None:
        """Simulate a screen shake by shifting content left/right."""
        rows, cols = self.stdscr.getmaxyx()
        offsets = [1, -1, 1] if frames >= 3 else [1, -1]
        for offset in offsets[:frames]:
            # Save current content by copying the screen pad
            # Shift by erasing and redrawing with offset
            saved: list[list[tuple[int, int]]] = []
            for r in range(rows):
                row_data: list[tuple[int, int]] = []
                for c in range(cols):
                    try:
                        row_data.append((self.stdscr.inch(r, c) & 0xFF, self.stdscr.inch(r, c)))
                    except curses.error:
                        row_data.append((32, 0))
                saved.append(row_data)
            self.stdscr.erase()
            for r in range(rows):
                for c in range(cols):
                    nc = c + offset
                    if 0 <= nc < cols:
                        ch = saved[r][c][1]
                        try:
                            self.stdscr.addch(r, nc, ch)
                        except curses.error:
                            pass
            self.stdscr.refresh()
            curses.napms(delay_ms)
        # Restore original by redrawing from saved
        self.stdscr.erase()
        for r in range(rows):
            for c in range(cols):
                ch = saved[r][c][1]
                try:
                    self.stdscr.addch(r, c, ch)
                except curses.error:
                    pass
        self.stdscr.refresh()

    def flash_screen(self) -> None:
        """Quick visual flash using curses.flash()."""
        try:
            curses.flash()
        except curses.error:
            pass

    def draw_meter(
        self,
        row: int,
        col: int,
        width: int,
        current: int,
        maximum: int,
        *,
        fill_pair: ColorPair = ColorPair.HP_FILL,
        empty_pair: ColorPair = ColorPair.HP_EMPTY,
    ) -> None:
        filled = bar_fill_width(current, maximum, width)
        empty = max(0, width - filled)
        self.draw_text(row, col, "#" * filled, pair=fill_pair, max_width=width)
        if empty:
            self.draw_text(row, col + filled, "-" * empty, pair=empty_pair, max_width=empty)
