"""Shop item definitions for the gold shop room."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ShopCategory = Literal["consumable", "upgrade", "relic"]


@dataclass(frozen=True, slots=True)
class ShopItemDefinition:
    """A single purchasable shop item."""

    key: str
    name: str
    description: str
    price: int
    category: ShopCategory


# Consumables
HEAL_POTION = ShopItemDefinition(
    key="shop_heal", name="HEAL POTION",
    description="Restore 25% HP.", price=30, category="consumable",
)
CURSE_REMOVAL = ShopItemDefinition(
    key="shop_curse_removal", name="PURGE SCROLL",
    description="Remove one active curse.", price=50, category="consumable",
)
REWARD_REROLL = ShopItemDefinition(
    key="shop_reroll", name="LUCKY COIN",
    description="Reroll your next reward choice.", price=20, category="consumable",
)

# Permanent run upgrades
SLASH_POWER_UP = ShopItemDefinition(
    key="shop_slash_power", name="WHETSTONE",
    description="SLASH gains +2 power this run.", price=60, category="upgrade",
)
SHIELD_BLOCK_UP = ShopItemDefinition(
    key="shop_shield_block", name="IRON BUCKLER",
    description="SHIELD blocks +1 tier this run.", price=60, category="upgrade",
)
FIREBALL_BURN = ShopItemDefinition(
    key="shop_fireball_burn", name="FIRESTARTER",
    description="FIREBALL has 30% burn chance (+3 dmg).", price=75, category="upgrade",
)

CONSUMABLE_POOL: tuple[ShopItemDefinition, ...] = (
    HEAL_POTION, CURSE_REMOVAL, REWARD_REROLL,
)
UPGRADE_POOL: tuple[ShopItemDefinition, ...] = (
    SLASH_POWER_UP, SHIELD_BLOCK_UP, FIREBALL_BURN,
)

SHOP_ITEMS_BY_KEY: dict[str, ShopItemDefinition] = {
    item.key: item for item in (*CONSUMABLE_POOL, *UPGRADE_POOL)
}
