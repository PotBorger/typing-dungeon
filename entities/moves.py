"""Static move definitions for the player and enemies."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Move:
    """Pure move data shared by battles, enemies, and UI."""

    name: str
    power: int
    description: str = ""
    telegraph_time: float = 0.0
    word_tiers: tuple[int, ...] | None = None
    ritual_words: tuple[str, ...] = ()
    next_word_debuff: str | None = None
    interruptible: bool = False


SLASH = Move(name="SLASH", power=8, description="Reliable sword strike.", word_tiers=(1,))
FIREBALL = Move(name="FIREBALL", power=12, description="Heavy fire spell.", word_tiers=(2, 3))
SHIELD = Move(name="SHIELD", power=6, description="Defensive holy bash.", word_tiers=(1, 2))
FEINT = Move(name="FEINT", power=7, description="Precision interrupt.", word_tiers=(2,))
RUN = Move(name="RUN", power=0, description="Retreat option.")

STAB = Move(name="STAB", power=6, description="Quick jab.", telegraph_time=8.0, next_word_debuff="FOG")
DIRT_TOSS = Move(name="DIRT TOSS", power=7, description="Cheap shot.", telegraph_time=7.0, next_word_debuff="SNARE")
SCAMPER = Move(name="SCAMPER", power=9, description="Fast follow-up.", telegraph_time=6.0)

BONE_CLUB = Move(name="BONE CLUB", power=10, description="Balanced attack.", telegraph_time=7.0)
GRAVE_CHILL = Move(name="GRAVE CHILL", power=12, description="Cold strike.", telegraph_time=6.0, next_word_debuff="FROST")
RATTLE = Move(name="RATTLE", power=9, description="Sharp bone burst.", telegraph_time=8.0, interruptible=True)

CRUSH = Move(name="CRUSH", power=14, description="Heavy blow.", telegraph_time=6.0, next_word_debuff="SNARE")
AXE_CLEAVE = Move(name="AXE CLEAVE", power=17, description="Brutal chop.", telegraph_time=5.0, interruptible=True)
WAR_CRY = Move(name="WAR CRY", power=12, description="Aggressive shout.", telegraph_time=7.0)

HEX = Move(name="HEX", power=11, description="Dark spell.", telegraph_time=5.0, next_word_debuff="HEX", interruptible=True)
SHADOW_BOLT = Move(name="SHADOW BOLT", power=18, description="Dark magic blast.", telegraph_time=4.0, next_word_debuff="MIRROR", interruptible=True)
METEOR = Move(name="METEOR", power=24, description="Boss fire finisher.", telegraph_time=4.0, interruptible=True, ritual_words=("ashen", "sigil"))

PLAYER_MOVES: tuple[Move, ...] = (SLASH, FIREBALL, SHIELD, FEINT)

MOVE_CATALOG: dict[str, Move] = {
    move.name: move
    for move in (
        *PLAYER_MOVES,
        RUN,
        STAB,
        DIRT_TOSS,
        SCAMPER,
        BONE_CLUB,
        GRAVE_CHILL,
        RATTLE,
        CRUSH,
        AXE_CLEAVE,
        WAR_CRY,
        HEX,
        SHADOW_BOLT,
        METEOR,
    )
}
