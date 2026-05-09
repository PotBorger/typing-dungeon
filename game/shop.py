"""Shop logic — drafting inventory, purchasing, applying items."""

from __future__ import annotations

from random import Random

from entities.relics import RELIC_POOL, RelicDefinition
from entities.shop import (
    CONSUMABLE_POOL,
    UPGRADE_POOL,
    ShopItemDefinition,
)
from game.state import GameState


def draft_shop_inventory(
    state: GameState, rng: Random,
) -> list[ShopItemDefinition | RelicDefinition]:
    """Pick 3 shop items: 1 consumable, 1 upgrade, 1 relic."""

    items: list[ShopItemDefinition | RelicDefinition] = []

    consumables = list(CONSUMABLE_POOL)
    rng.shuffle(consumables)
    items.append(consumables[0])

    available_upgrades = [u for u in UPGRADE_POOL if not state.has_shop_upgrade(u.key)]
    if available_upgrades:
        rng.shuffle(available_upgrades)
        items.append(available_upgrades[0])
    else:
        items.append(consumables[1 % len(consumables)])

    available_relics = [r for r in RELIC_POOL if not state.has_relic(r.key)]
    if available_relics:
        rng.shuffle(available_relics)
        items.append(available_relics[0])
    else:
        items.append(consumables[2 % len(consumables)])

    return items


def can_afford(state: GameState, item: ShopItemDefinition | RelicDefinition) -> bool:
    return state.gold >= item.price


def apply_shop_purchase(
    state: GameState,
    item: ShopItemDefinition | RelicDefinition,
) -> str:
    """Apply a purchased item. Returns a status message."""

    state.gold = max(0, state.gold - item.price)

    if isinstance(item, RelicDefinition):
        state.grant_relic(item.key)
        return f"Acquired {item.name}!"

    if item.key == "shop_heal":
        heal = int(state.player.max_hp * 0.25)
        if state.has_curse("weaker_heals"):
            heal //= 2
        state.player.hp = min(state.player.max_hp, state.player.hp + heal)
        return "HP restored!"
    elif item.key == "shop_curse_removal":
        removed = state.remove_one_curse()
        if removed:
            return f"Curse '{removed}' purged!"
        return "No curses to remove."
    elif item.key == "shop_reroll":
        state.reward_reroll_available = True
        return "Next reward can be rerolled!"
    else:
        state.grant_shop_upgrade(item.key)
        return f"Acquired {item.name}!"
