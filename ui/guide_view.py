"""Combat guide screen — moves, poise, synergy."""

from __future__ import annotations

from ui.renderer import ColorPair, Renderer, MIN_SCREEN_ROWS, MIN_SCREEN_COLS


def render_guide_screen(renderer: Renderer) -> bool:
    """Draw the combat guide. Returns False if terminal too small."""

    if not renderer.ensure_minimum_size(MIN_SCREEN_ROWS, MIN_SCREEN_COLS):
        return False

    rows, cols = renderer.stdscr.getmaxyx()
    renderer.clear()
    renderer.draw_box(0, 0, rows, cols, title="Typing Dungeon")

    renderer.draw_centered(2, cols - 4, "~ COMBAT GUIDE ~", left=2, pair=ColorPair.TITLE)

    # Your moves
    renderer.draw_centered(4, cols - 4, "YOUR MOVES", left=2, pair=ColorPair.TITLE)

    from entities.moves import PLAYER_MOVES
    from game.battle import POISE_DAMAGE
    for i, m in enumerate(PLAYER_MOVES):
        if m.power > 0:
            poise = POISE_DAMAGE.get(m.name, 0)
            renderer.draw_centered(5 + i, cols - 4,
                                   f"{m.name}  Pwr {m.power}  Poise {poise}  — {m.description}",
                                   left=2, pair=ColorPair.HIGHLIGHT)

    # Poise / Stagger system
    poise_top = 10
    renderer.draw_centered(poise_top, cols - 4, "POISE & STAGGER", left=2, pair=ColorPair.TITLE)
    renderer.draw_centered(poise_top + 1, cols - 4,
                           "Every enemy has a Poise meter. Moves build poise damage.", left=2)
    renderer.draw_centered(poise_top + 2, cols - 4,
                           "SLASH=2  FIREBALL=1  SHIELD=0 (1 on block)  FEINT=3", left=2, pair=ColorPair.HP_FILL)
    renderer.draw_centered(poise_top + 3, cols - 4,
                           "Perfect+fast typing adds +1 bonus poise.", left=2, pair=ColorPair.HP_FILL)
    renderer.draw_centered(poise_top + 4, cols - 4,
                           "When poise breaks: enemy STAGGERED! (skip attack, +30% next hit)", left=2, pair=ColorPair.WARNING)

    # Move roles
    roles_top = poise_top + 6
    renderer.draw_centered(roles_top, cols - 4, "MOVE ROLES", left=2, pair=ColorPair.TITLE)
    renderer.draw_centered(roles_top + 1, cols - 4, "SLASH: reliable damage, builds poise, combo builder", left=2)
    renderer.draw_centered(roles_top + 2, cols - 4, "FIREBALL: burst damage, hard words, high risk", left=2)
    renderer.draw_centered(roles_top + 3, cols - 4, "SHIELD: block/reflect if typed before telegraph expires", left=2)
    renderer.draw_centered(roles_top + 4, cols - 4, "FEINT: cancel enemy attack if typed before telegraph!", left=2)

    # Move synergy ring
    synergy_top = roles_top + 6
    renderer.draw_centered(synergy_top, cols - 4, "MOVE SYNERGY", left=2, pair=ColorPair.TITLE)
    renderer.draw_centered(synergy_top + 1, cols - 4,
                           "Switching moves primes a bonus on the next move:", left=2)
    renderer.draw_centered(synergy_top + 2, cols - 4,
                           "SLASH -> FIREBALL: easier words", left=2, pair=ColorPair.HP_FILL)
    renderer.draw_centered(synergy_top + 3, cols - 4,
                           "FIREBALL -> SHIELD: +3s block window", left=2, pair=ColorPair.HP_FILL)
    renderer.draw_centered(synergy_top + 4, cols - 4,
                           "SHIELD -> FEINT: +2s interrupt window", left=2, pair=ColorPair.HP_FILL)
    renderer.draw_centered(synergy_top + 5, cols - 4,
                           "FEINT -> SLASH: +1 free combo", left=2, pair=ColorPair.HP_FILL)
    renderer.draw_centered(synergy_top + 6, cols - 4,
                           "Repeating the same move gives harder words!", left=2, pair=ColorPair.WARNING)

    # Debuffs
    debuff_top = synergy_top + 8
    renderer.draw_centered(debuff_top, cols - 4, "ENEMY DEBUFFS", left=2, pair=ColorPair.TITLE)
    renderer.draw_centered(debuff_top + 1, cols - 4, "MIRROR: word reversed  |  FOG: one letter hidden", left=2)
    renderer.draw_centered(debuff_top + 2, cols - 4, "SNARE: backspace +0.3s  |  HEX: perfect or combo breaks", left=2)
    renderer.draw_centered(debuff_top + 3, cols - 4, "FROST: crit window halved  |  Block to prevent debuffs!", left=2, pair=ColorPair.WARNING)

    # Enemy info
    enemies_top = debuff_top + 5
    renderer.draw_centered(enemies_top, cols - 4, "ENEMIES", left=2, pair=ColorPair.TITLE)

    from entities.enemies import STANDARD_ENEMIES, BOSSES
    for i, enemy in enumerate((*STANDARD_ENEMIES, *BOSSES)):
        renderer.draw_centered(
            enemies_top + 1 + i, cols - 4,
            f"{enemy.name:.<16} Poise: {enemy.max_poise}  HP: {enemy.max_hp}",
            left=2,
        )

    # Footer
    renderer.draw_centered(rows - 2, cols - 4, "Press any key to return.", left=2, pair=ColorPair.HIGHLIGHT)

    renderer.refresh()
    return True
