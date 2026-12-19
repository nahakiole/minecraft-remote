from __future__ import annotations

import math
from fnmatch import fnmatchcase
from typing import Any, Iterable, Mapping


def full_id(name: str) -> str:
    """Turn a friendly name into a full Minecraft ID.

    ``"oak_log"``, ``"Oak Log"``, and ``"minecraft:oak_log"`` all become
    ``"minecraft:oak_log"``. IDs from other namespaces, such as
    ``"mymod:ruby_ore"``, are kept as they are.
    """

    if not isinstance(name, str):
        raise TypeError(f"a block, item, or entity name must be text, not {type(name).__name__}")
    cleaned = name.strip().lower().replace(" ", "_").replace("-", "_")
    if not cleaned:
        raise ValueError("a block, item, or entity name cannot be empty")
    return cleaned if ":" in cleaned else f"minecraft:{cleaned}"


def short_name(identifier: str) -> str:
    """Remove the ``minecraft:`` prefix from an ID: ``"minecraft:cow"`` becomes ``"cow"``."""

    text = str(identifier)
    return text[len("minecraft:"):] if text.startswith("minecraft:") else text


def name_matcher(names: str | Iterable[str]):
    """Build a function that tests full IDs against one or more friendly names.

    A name may contain ``*`` as a wildcard, so ``"*_log"`` matches the log of
    every tree type.
    """

    wanted = [names] if isinstance(names, str) else list(names)
    if not wanted:
        raise ValueError("give at least one name to search for")
    patterns = [full_id(name) for name in wanted]
    exact = {pattern for pattern in patterns if "*" not in pattern and "?" not in pattern}
    wildcards = [pattern for pattern in patterns if pattern not in exact]

    def matches(identifier: Any) -> bool:
        if not isinstance(identifier, str):
            return False
        return identifier in exact or any(fnmatchcase(identifier, pattern) for pattern in wildcards)

    return matches


ANIMAL_CATEGORIES = frozenset({
    "creature",
    "ambient",
    "axolotls",
    "water_creature",
    "water_ambient",
    "underground_water_creature",
})

# Used only when an older mod does not report an entity category.
KNOWN_ANIMALS = frozenset({
    "allay", "armadillo", "axolotl", "bat", "bee", "camel", "cat", "chicken", "cod", "cow",
    "dolphin", "donkey", "fox", "frog", "glow_squid", "goat", "horse", "llama", "mooshroom",
    "mule", "ocelot", "panda", "parrot", "pig", "polar_bear", "pufferfish", "rabbit", "salmon",
    "sheep", "sniffer", "squid", "strider", "tadpole", "trader_llama", "tropical_fish", "turtle",
    "wolf",
})


AIR_BLOCKS = frozenset({"minecraft:air", "minecraft:cave_air", "minecraft:void_air"})

CROP_FULL_AGE = {
    "wheat": 7,
    "carrots": 7,
    "potatoes": 7,
    "beetroots": 3,
    "nether_wart": 3,
    "sweet_berry_bush": 3,
    "cocoa": 2,
    "torchflower_crop": 2,
    "pitcher_crop": 4,
}

# Best first. Used by hold() to choose between several matching tools.
TOOL_MATERIALS = ("netherite", "diamond", "iron", "stone", "golden", "wooden")


def tool_rank(item_id: str) -> int:
    """Return a smaller number for a better tool material; unknown items rank last."""

    name = short_name(item_id)
    for rank, material in enumerate(TOOL_MATERIALS):
        if name.startswith(material + "_"):
            return rank
    return len(TOOL_MATERIALS)


class Position(tuple):
    """A place in the world: three numbers ``x``, ``y`` and ``z``.

    A ``Position`` is still a tuple, so ``x, y, z = spot`` and every command
    that takes ``(x, y, z)`` keep working. On top of that you can calculate
    with it::

        spot = mc.position_ahead(2)
        spot.x, spot.y, spot.z       # the three numbers
        spot.up(3)                   # 3 blocks higher; also down, north, south, east, west
        spot + (1, 0, 0)             # add another position or three numbers
        other - spot                 # the difference: how far, in x, y and z
        spot * 2                     # every number times 2
        spot.distance_to(other)      # straight-line distance in blocks

    Nothing changes the position itself: every calculation gives a new one.
    """

    __slots__ = ()

    def __new__(cls, x: Any = 0, y: Any = None, z: Any = None) -> "Position":
        if y is None and z is None:
            x, y, z = cls._three(x)
        elif y is None or z is None:
            raise TypeError("a position needs three numbers: x, y, z")
        return super().__new__(cls, (x, y, z))

    @staticmethod
    def _three(value: Any) -> tuple[Any, Any, Any]:
        """Read x, y, z from a position, a tuple, a block, an entity or the player position."""

        if isinstance(value, Mapping):
            source = value.get("position") if isinstance(value.get("position"), Mapping) and "x" not in value else value
            try:
                return source["x"], source["y"], source["z"]
            except (KeyError, TypeError):
                raise TypeError("this value has no x, y, z coordinates") from None
        if all(hasattr(value, name) for name in ("x", "y", "z")):
            return value.x, value.y, value.z
        try:
            x, y, z = value
        except (TypeError, ValueError):
            raise TypeError("a position needs three numbers: x, y, z") from None
        return x, y, z

    @property
    def x(self) -> float:
        """East (bigger) and west (smaller)."""

        return self[0]

    @property
    def y(self) -> float:
        """Height: up (bigger) and down (smaller)."""

        return self[1]

    @property
    def z(self) -> float:
        """South (bigger) and north (smaller)."""

        return self[2]

    # -- calculating -------------------------------------------------------
    def __add__(self, other: Any) -> "Position":
        ox, oy, oz = self._three(other)
        return Position(self[0] + ox, self[1] + oy, self[2] + oz)

    __radd__ = __add__

    def __sub__(self, other: Any) -> "Position":
        ox, oy, oz = self._three(other)
        return Position(self[0] - ox, self[1] - oy, self[2] - oz)

    def __rsub__(self, other: Any) -> "Position":
        ox, oy, oz = self._three(other)
        return Position(ox - self[0], oy - self[1], oz - self[2])

    def __mul__(self, number: float) -> "Position":
        if isinstance(number, bool) or not isinstance(number, (int, float)):
            return NotImplemented
        return Position(self[0] * number, self[1] * number, self[2] * number)

    __rmul__ = __mul__

    def __neg__(self) -> "Position":
        return Position(-self[0], -self[1], -self[2])

    def offset(self, x: float = 0, y: float = 0, z: float = 0) -> "Position":
        """Move by some blocks along x, y and z: ``spot.offset(x=2, y=1)``."""

        return Position(self[0] + x, self[1] + y, self[2] + z)

    def up(self, blocks: float = 1) -> "Position":
        """The position this many blocks higher."""

        return self.offset(y=blocks)

    def down(self, blocks: float = 1) -> "Position":
        """The position this many blocks lower."""

        return self.offset(y=-blocks)

    def north(self, blocks: float = 1) -> "Position":
        """The position this many blocks to the north (smaller z)."""

        return self.offset(z=-blocks)

    def south(self, blocks: float = 1) -> "Position":
        """The position this many blocks to the south (bigger z)."""

        return self.offset(z=blocks)

    def east(self, blocks: float = 1) -> "Position":
        """The position this many blocks to the east (bigger x)."""

        return self.offset(x=blocks)

    def west(self, blocks: float = 1) -> "Position":
        """The position this many blocks to the west (smaller x)."""

        return self.offset(x=-blocks)

    # -- measuring ---------------------------------------------------------
    def distance_to(self, other: Any) -> float:
        """Straight-line distance to another position, in blocks."""

        return (Position(other) - self).length

    @property
    def length(self) -> float:
        """How long this is as an arrow from ``(0, 0, 0)``. Useful for a difference."""

        return math.sqrt(self[0] ** 2 + self[1] ** 2 + self[2] ** 2)

    @property
    def block(self) -> "Position":
        """The block this position is in: whole numbers, rounded down."""

        return Position(math.floor(self[0]), math.floor(self[1]), math.floor(self[2]))


class Block(dict):
    """One block found in the world.

    A ``Block`` is still the dictionary returned by the mod, so
    ``block["x"]`` keeps working. It also has friendly attributes::

        block.name      # "oak_log"
        block.id        # "minecraft:oak_log"
        block.x, block.y, block.z
        block.distance  # how many blocks away it was when scanned

    You can hand a ``Block`` straight to :meth:`MinecraftRemote.walk_to`,
    :meth:`MinecraftRemote.look_at`, and :meth:`MinecraftRemote.mine_block`.
    """

    __slots__ = ()

    @property
    def id(self) -> str:
        """Full Minecraft ID, for example ``"minecraft:oak_log"``."""

        return str(self.get("id", ""))

    @property
    def name(self) -> str:
        """Short name without the ``minecraft:`` prefix, for example ``"oak_log"``."""

        return short_name(self.id)

    @property
    def x(self) -> int:
        """Block X coordinate."""

        return int(self["x"])

    @property
    def y(self) -> int:
        """Block Y coordinate (height)."""

        return int(self["y"])

    @property
    def z(self) -> int:
        """Block Z coordinate."""

        return int(self["z"])

    @property
    def position(self) -> Position:
        """The ``(x, y, z)`` coordinates as one :class:`Position`."""

        return Position(self.x, self.y, self.z)

    @property
    def distance(self) -> float:
        """Distance from the player in blocks at the moment of the scan."""

        return float(self.get("distance", math.nan))

    @property
    def is_air(self) -> bool:
        """True when nothing is there (air), so a block could be placed."""

        return bool(self.get("air", self.id in AIR_BLOCKS))

    @property
    def properties(self) -> dict[str, str]:
        """Extra details about this block, as text values.

        For example a wheat crop has ``{"age": "7"}`` and a door has
        ``{"open": "false", ...}``. Only blocks from
        :meth:`MinecraftRemote.block_at` and the crosshair carry details; for
        blocks from a scan this is empty.
        """

        details = self.get("properties")
        return dict(details) if isinstance(details, Mapping) else {}

    @property
    def is_fully_grown(self) -> bool:
        """True for a crop that is ready to harvest, such as wheat at age 7.

        False for young crops, for blocks that are not crops, and when the
        block carries no details.
        """

        full_age = CROP_FULL_AGE.get(self.name)
        try:
            return full_age is not None and int(self.properties.get("age", -1)) >= full_age
        except ValueError:
            return False

    def __repr__(self) -> str:
        return f"Block({self.name!r} at {self.x}, {self.y}, {self.z})"

    __str__ = __repr__


class Entity(dict):
    """One creature or object found in the world, such as a cow or a dropped item.

    An ``Entity`` is still the dictionary returned by the mod, so
    ``entity["position"]["x"]`` keeps working. It also has friendly
    attributes::

        entity.name          # "cow"
        entity.type          # "minecraft:cow"
        entity.display_name  # "Cow", or the name from a name tag
        entity.x, entity.y, entity.z
        entity.distance
        entity.entity_id     # number Minecraft uses for this one creature
        entity.item, entity.count   # for a dropped item: "oak_log", 3

    Creatures move. Scan again when you need a fresh position.
    """

    __slots__ = ()

    @property
    def type(self) -> str:
        """Full Minecraft type ID, for example ``"minecraft:cow"``."""

        return str(self.get("type", ""))

    @property
    def name(self) -> str:
        """Short type name without the ``minecraft:`` prefix, for example ``"cow"``."""

        return short_name(self.type)

    @property
    def display_name(self) -> str:
        """Name shown in the game, for example ``"Cow"`` or a name-tag name."""

        return str(self.get("name", ""))

    @property
    def entity_id(self) -> int:
        """Number Minecraft uses for this entity while it stays loaded."""

        return int(self["id"])

    @property
    def item(self) -> str:
        """For an item lying on the ground: what it is, for example ``"oak_log"``.

        Empty for everything else, and when the installed mod is too old to
        report it.
        """

        return short_name(str(self.get("item", "")))

    @property
    def count(self) -> int:
        """For an item lying on the ground: how many are in the pile. ``0`` for everything else."""

        return int(self.get("count", 0) or 0)

    @property
    def category(self) -> str:
        """Minecraft's group for this entity, such as ``"creature"``, ``"monster"``, or ``"misc"``.

        Empty when the installed mod is too old to report it.
        """

        return str(self.get("category", ""))

    @property
    def is_animal(self) -> bool:
        """True for animals such as cows, sheep, fish, and bats.

        Dropped items, arrows, boats, monsters, and villagers are not animals.
        """

        if "category" in self:
            return self.category in ANIMAL_CATEGORIES
        return self.name in KNOWN_ANIMALS

    @property
    def is_monster(self) -> bool:
        """True for hostile mobs such as zombies, skeletons, and creepers."""

        return self.category == "monster"

    @property
    def x(self) -> float:
        """Precise X coordinate."""

        return float(self["position"]["x"])

    @property
    def y(self) -> float:
        """Precise Y coordinate (height of the entity's feet)."""

        return float(self["position"]["y"])

    @property
    def z(self) -> float:
        """Precise Z coordinate."""

        return float(self["position"]["z"])

    @property
    def position(self) -> Position:
        """The ``(x, y, z)`` coordinates as one :class:`Position`."""

        return Position(self.x, self.y, self.z)

    @property
    def distance(self) -> float:
        """Distance from the player in blocks at the moment of the scan."""

        return float(self.get("distance", math.nan))

    def __repr__(self) -> str:
        return f"Entity({self.name!r} at {self.x:.1f}, {self.y:.1f}, {self.z:.1f})"

    __str__ = __repr__


def block_coordinates(x: Any, y: Any = None, z: Any = None) -> tuple[int, int, int]:
    """Resolve ``(x, y, z)`` numbers, a :class:`Block`, or an :class:`Entity` to block coordinates."""

    if isinstance(x, (tuple, list)) or (
        not isinstance(x, (Mapping, str)) and all(hasattr(x, name) for name in ("x", "y", "z"))
    ):
        if y is not None or z is not None:
            raise TypeError("pass either one position or three x, y, z numbers, not both")
        if not hasattr(x, "x") and any(isinstance(part, (tuple, list, Mapping)) for part in x):
            # mc.create_block(mc.sphere(center, 4)): many positions where one is needed.
            raise TypeError(
                f"this is a list of {len(x)} positions, but one position is needed here. "
                'For many blocks at once use mc.create_blocks(positions, "stone"), or go through them with a for loop'
            )
        try:
            px, py, pz = (x.x, x.y, x.z) if hasattr(x, "x") else x
        except ValueError:
            raise TypeError("a position needs exactly three numbers: x, y, z") from None
        return (math.floor(px), math.floor(py), math.floor(pz))
    if isinstance(x, Mapping):
        if y is not None or z is not None:
            raise TypeError("pass either one block/entity or three x, y, z numbers, not both")
        source = x.get("position") if isinstance(x.get("position"), Mapping) and "x" not in x else x
        try:
            return (
                math.floor(float(source["x"])),
                math.floor(float(source["y"])),
                math.floor(float(source["z"])),
            )
        except (KeyError, TypeError, ValueError):
            raise TypeError("this value has no x, y, z coordinates") from None
    if x is None or y is None or z is None:
        raise TypeError("give a block, or all three x, y, z numbers")
    return (x, y, z)
