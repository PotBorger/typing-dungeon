"""Procedural dungeon floor generation with branching room graphs."""

from __future__ import annotations

from dataclasses import dataclass, field
from random import Random
from typing import Literal

from entities.enemies import BOSSES, STANDARD_ENEMIES, EnemyDefinition

RoomKind = Literal["start", "enemy", "boss", "unknown", "item", "heal", "campfire", "elite", "shrine", "shop"]

ROOM_LABELS: dict[RoomKind, str] = {
    "start": "@",
    "enemy": "E",
    "boss": "B",
    "unknown": "?",
    "item": "!",
    "heal": "+",
    "campfire": "~",
    "elite": "★",
    "shrine": "$",
    "shop": "S",
}


ROOM_AFFIXES: tuple[tuple[str, str], ...] = (
    ("Ambush", "Enemy starts with +1 poise & +25% gold"),
    ("Calm Air", "First typo won't break combo"),
    ("Cracked Ground", "Telegraphs -1s shorter, +25% gold"),
    ("Echo Chamber", "Quickstep max +1"),
    ("Blessed", "First SHIELD gets guaranteed block"),
)


@dataclass(slots=True)
class Room:
    """A single node in the dungeon floor graph."""

    room_id: int
    kind: RoomKind
    column: int = 0
    row: int = 0
    visited: bool = False
    cleared: bool = False
    connections: list[int] = field(default_factory=list)
    enemy: EnemyDefinition | None = None
    revealed: bool = False
    affix: str | None = None

    @property
    def label(self) -> str:
        if not self.revealed and self.kind == "unknown":
            return "?"
        return ROOM_LABELS.get(self.kind, "?")


@dataclass(slots=True)
class DungeonFloor:
    """A single floor of the dungeon, represented as a room graph."""

    floor_number: int
    rooms: dict[int, Room] = field(default_factory=dict)
    start_room_id: int = 0
    boss_room_id: int = -1
    current_room_id: int = 0

    @property
    def current_room(self) -> Room:
        return self.rooms[self.current_room_id]

    def adjacent_rooms(self, room_id: int | None = None) -> list[Room]:
        rid = room_id if room_id is not None else self.current_room_id
        return [self.rooms[cid] for cid in self.rooms[rid].connections if cid in self.rooms]

    def move_to(self, room_id: int) -> Room:
        room = self.rooms[room_id]
        room.visited = True
        self.current_room_id = room_id
        return room

    def connected_room_in_direction(self, from_id: int, direction: str) -> int | None:
        """Find the best connected room in a spatial direction.

        The map is vertical: UP = forward (higher column toward boss),
        DOWN = backward (lower column toward start), LEFT/RIGHT = lateral.

        Every connected room gets a score; lower is better.  Primary-axis
        matches score low, off-axis matches score high (fallback).
        """
        from_room = self.rooms[from_id]
        best: list[tuple[int, float]] = []

        for cid in from_room.connections:
            if cid not in self.rooms:
                continue
            other = self.rooms[cid]
            dc = other.column - from_room.column  # +forward / -backward
            dr = other.row - from_room.row        # +right   / -left

            score: float | None = None

            if direction == "up":
                if dc > 0:
                    score = dc * 10 + abs(dr)          # primary: forward
                elif dc == 0 and dr != 0:
                    score = abs(dr) + 200              # weak fallback: lateral
            elif direction == "down":
                if dc < 0:
                    score = abs(dc) * 10 + abs(dr)     # primary: backward
                elif dc == 0 and dr != 0:
                    score = abs(dr) + 200
            elif direction == "right":
                if dr > 0 and dc == 0:
                    score = dr                         # primary: same-depth lateral
                elif dr > 0:
                    score = dr + abs(dc) * 5 + 50      # diagonal ok
                elif dc > 0 and dr >= 0:
                    score = dc * 10 + 100              # fallback: forward
            elif direction == "left":
                if dr < 0 and dc == 0:
                    score = abs(dr)
                elif dr < 0:
                    score = abs(dr) + abs(dc) * 5 + 50
                elif dc < 0 and dr <= 0:
                    score = abs(dc) * 10 + 100         # fallback: backward

            if score is not None:
                best.append((cid, score))

        if not best:
            return None
        best.sort(key=lambda x: x[1])
        return best[0][0]

    def all_rooms_cleared(self) -> bool:
        return all(
            r.cleared for r in self.rooms.values() if r.kind in ("enemy", "boss", "elite")
        )


def generate_floor(floor_number: int, *, rng: Random | None = None) -> DungeonFloor:
    """Build a branching room graph for one dungeon floor.

    Layout: rooms are placed in columns (left to right).  The start room is in
    column 0 and the boss/exit room is in the rightmost column.  Intermediate
    columns each have 1-2 rooms with forward connections that guarantee at
    least one path from start to the exit.
    """

    roller = rng or Random()
    is_boss_floor = floor_number % 3 == 0
    num_columns = roller.randint(4, 5)
    rooms: dict[int, Room] = {}
    next_id = 0

    # Column layout: list of lists of room_ids per column.
    columns: list[list[int]] = []

    # Column 0: start room
    start = Room(room_id=next_id, kind="start", column=0, row=0, visited=True, revealed=True, cleared=True)
    rooms[next_id] = start
    columns.append([next_id])
    next_id += 1

    # Intermediate columns
    for col in range(1, num_columns):
        row_count = roller.randint(1, 2)
        col_rooms: list[int] = []
        for row in range(row_count):
            kind = _pick_room_kind(roller, is_boss_floor=False)
            room = Room(room_id=next_id, kind=kind, column=col, row=row)
            if kind == "enemy":
                room.enemy = roller.choice(STANDARD_ENEMIES)
                room.revealed = True
                if roller.random() < 0.40:
                    room.affix = roller.choice(ROOM_AFFIXES)[0]
            elif kind == "elite":
                room.enemy = roller.choice(STANDARD_ENEMIES)
                room.revealed = True
                if roller.random() < 0.40:
                    room.affix = roller.choice(ROOM_AFFIXES)[0]
            elif kind in ("item", "heal"):
                room.revealed = True
            elif kind in ("campfire", "shrine"):
                room.revealed = True
            rooms[next_id] = room
            col_rooms.append(next_id)
            next_id += 1
        columns.append(col_rooms)

    # Final column: boss or exit enemy room
    if is_boss_floor:
        boss = Room(room_id=next_id, kind="boss", column=num_columns, row=0, revealed=True)
        boss.enemy = roller.choice(BOSSES)
    else:
        boss = Room(room_id=next_id, kind="enemy", column=num_columns, row=0, revealed=True)
        boss.enemy = roller.choice(STANDARD_ENEMIES)
    rooms[next_id] = boss
    columns.append([next_id])
    boss_id = next_id

    # Wire connections: every room in column N connects to at least one room
    # in column N+1.  If column N+1 has two rooms, randomly add the second
    # connection so the graph stays interesting but always connected.
    for col_index in range(len(columns) - 1):
        current_col = columns[col_index]
        next_col = columns[col_index + 1]
        for rid in current_col:
            # Always connect to the first room in the next column
            target = roller.choice(next_col)
            if target not in rooms[rid].connections:
                rooms[rid].connections.append(target)
            if rid not in rooms[target].connections:
                rooms[target].connections.append(rid)

            # Optionally connect to additional rooms in the next column
            for other in next_col:
                if other != target and roller.random() < 0.5:
                    if other not in rooms[rid].connections:
                        rooms[rid].connections.append(other)
                    if rid not in rooms[other].connections:
                        rooms[other].connections.append(rid)

        # Ensure every room in the next column is reachable from at least
        # one room in the current column.
        for nrid in next_col:
            has_back_link = any(nrid in rooms[r].connections for r in current_col)
            if not has_back_link:
                source = roller.choice(current_col)
                rooms[source].connections.append(nrid)
                rooms[nrid].connections.append(source)

    # Guarantee exactly 1 shop per floor: convert an eligible intermediate room
    shop_candidates = [
        rid for rid, r in rooms.items()
        if r.kind in ("item", "heal", "campfire", "shrine", "unknown")
    ]
    if shop_candidates:
        shop_id = roller.choice(shop_candidates)
        rooms[shop_id].kind = "shop"
        rooms[shop_id].revealed = True

    floor = DungeonFloor(
        floor_number=floor_number,
        rooms=rooms,
        start_room_id=start.room_id,
        boss_room_id=boss_id,
        current_room_id=start.room_id,
    )
    return floor


def has_path(floor: DungeonFloor, start_id: int, end_id: int) -> bool:
    """BFS to verify connectivity between two rooms."""

    visited: set[int] = set()
    queue: list[int] = [start_id]
    while queue:
        current = queue.pop(0)
        if current == end_id:
            return True
        if current in visited:
            continue
        visited.add(current)
        for neighbor in floor.rooms[current].connections:
            if neighbor not in visited:
                queue.append(neighbor)
    return False


def _pick_room_kind(rng: Random, *, is_boss_floor: bool) -> RoomKind:
    """Choose a room type for an intermediate room."""

    roll = rng.random()
    if roll < 0.45:
        return "enemy"
    if roll < 0.60:
        return "unknown"
    if roll < 0.68:
        return "campfire"
    if roll < 0.74:
        return "heal"
    if roll < 0.86:
        return "elite"
    if roll < 0.93:
        return "shrine"
    return "item"
