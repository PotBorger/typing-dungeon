"""Curses rendering for the new-game tutorial screen."""

from __future__ import annotations

import curses

from ui.renderer import MIN_SCREEN_COLS, MIN_SCREEN_ROWS, ColorPair, Renderer

# Each page: list of (text, color_pair, bold)
_TUTORIAL_PAGES: list[list[tuple[str, ColorPair, bool]]] = [
    # --- Page 1: Overview ---
    [
        ("HOW TO PLAY", ColorPair.TITLE, True),
        ("", ColorPair.DEFAULT, False),
        ("You are a knight exploring a dungeon full of monsters.", ColorPair.DEFAULT, False),
        ("Combat is resolved by TYPING WORDS as fast and accurately as you can.", ColorPair.HIGHLIGHT, True),
        ("Your typing speed and accuracy determine how much damage you deal.", ColorPair.DEFAULT, False),
        ("", ColorPair.DEFAULT, False),
        ("DUNGEON MAP", ColorPair.TITLE, True),
        ("  Arrow keys  =  move cursor between rooms", ColorPair.DEFAULT, False),
        ("  Enter       =  enter the selected room", ColorPair.DEFAULT, False),
        ("  H           =  open combat guide", ColorPair.DEFAULT, False),
        ("  Q           =  quit to menu (progress saved)", ColorPair.DEFAULT, False),
        ("", ColorPair.DEFAULT, False),
        ("Room types:  E = Enemy   B = Boss   ? = Unknown   + = Heal", ColorPair.DEFAULT, False),
        ("             ~ = Campfire   S = Shop   $ = Shrine   ! = Loot", ColorPair.DEFAULT, False),
        ("", ColorPair.DEFAULT, False),
        ("PERMADEATH: If you die, your save is deleted!", ColorPair.WARNING, True),
        ("Your level and XP persist. Gold loses 30% on death.", ColorPair.DEFAULT, False),
    ],
    # --- Page 2: Combat ---
    [
        ("COMBAT", ColorPair.TITLE, True),
        ("", ColorPair.DEFAULT, False),
        ("Each turn: pick a move, type the word that appears, deal damage.", ColorPair.DEFAULT, False),
        ("The enemy then counterattacks. Repeat until one side falls.", ColorPair.DEFAULT, False),
        ("", ColorPair.DEFAULT, False),
        ("YOUR MOVES", ColorPair.TITLE, True),
        ("  SLASH     Easy words, reliable damage, builds combo & poise", ColorPair.HIGHLIGHT, False),
        ("  FIREBALL  Hard words, burst damage, high risk / high reward", ColorPair.WARNING, False),
        ("  SHIELD    Block/reflect if typed before enemy telegraph expires", ColorPair.TITLE, False),
        ("  FEINT     Cancel enemy attack, set up exposed for bonus damage", ColorPair.HP_FILL, False),
        ("", ColorPair.DEFAULT, False),
        ("COMBO: Perfect + fast words build a combo multiplier.", ColorPair.HIGHLIGHT, False),
        ("POISE: Moves build poise damage. Break poise = STAGGER the enemy.", ColorPair.HIGHLIGHT, False),
        ("QUICKSTEP: Perfect+fast lets you chain bonus turns without retaliation.", ColorPair.HP_FILL, False),
        ("", ColorPair.DEFAULT, False),
        ("MOVE SYNERGY: Rotating moves primes bonuses on the next move.", ColorPair.TITLE, False),
        ("  SLASH -> FIREBALL -> SHIELD -> FEINT -> SLASH ...", ColorPair.DEFAULT, False),
    ],
    # --- Page 3: Systems ---
    [
        ("ADVANCED SYSTEMS", ColorPair.TITLE, True),
        ("", ColorPair.DEFAULT, False),
        ("ENEMY DEBUFFS  Some attacks debuff your next word:", ColorPair.WARNING, True),
        ("  MIRROR = reversed word     FOG = hidden letter", ColorPair.DEFAULT, False),
        ("  SNARE = backspace penalty  HEX = perfect or combo breaks", ColorPair.DEFAULT, False),
        ("  FROST = harder crit window", ColorPair.DEFAULT, False),
        ("  Blocking with SHIELD cancels pending debuffs!", ColorPair.HP_FILL, False),
        ("", ColorPair.DEFAULT, False),
        ("TEMPO  Your rolling WPM sets a tempo band:", ColorPair.TITLE, True),
        ("  CALM (<30 WPM)   = easier words, longer telegraphs", ColorPair.DEFAULT, False),
        ("  STEADY (30-60)   = neutral", ColorPair.DEFAULT, False),
        ("  FRENZY (>60 WPM) = harder words, shorter telegraphs, +15% gold", ColorPair.HIGHLIGHT, False),
        ("", ColorPair.DEFAULT, False),
        ("SHOP  Visit shops (S rooms) to buy relics and upgrades with gold.", ColorPair.HIGHLIGHT, False),
        ("CAMPFIRE  Rest to heal or sharpen a move.", ColorPair.DEFAULT, False),
        ("SHRINE  Trade HP or take a curse for a perk.", ColorPair.DEFAULT, False),
    ],
]


def render_tutorial_screen(renderer: Renderer, page: int) -> bool:
    """Draw one page of the tutorial. Returns False if terminal too small."""

    if not renderer.ensure_minimum_size(MIN_SCREEN_ROWS, MIN_SCREEN_COLS):
        return False

    rows, cols = renderer.stdscr.getmaxyx()
    renderer.clear()
    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")

    total_pages = len(_TUTORIAL_PAGES)
    page_data = _TUTORIAL_PAGES[min(page, total_pages - 1)]

    content_top = 3
    for i, (text, pair, bold) in enumerate(page_data):
        attr = curses.A_BOLD if bold else 0
        renderer.draw_centered(content_top + i, cols - 8, text, left=4, pair=pair, attr=attr)

    # Page indicator
    renderer.draw_centered(rows - 4, cols - 4,
                           f"Page {page + 1} / {total_pages}",
                           left=2, pair=ColorPair.TITLE)

    if page < total_pages - 1:
        renderer.draw_centered(rows - 2, cols - 4,
                               "Press ENTER or RIGHT for next page    LEFT for previous    Q to skip",
                               left=2)
    else:
        renderer.draw_centered(rows - 2, cols - 4,
                               "Press ENTER to begin your adventure!    LEFT for previous",
                               left=2, pair=ColorPair.HP_FILL, attr=curses.A_BOLD)

    renderer.refresh()
    return True


def tutorial_page_count() -> int:
    return len(_TUTORIAL_PAGES)
