"""Local terrain model and route planner used by the walking helpers.

The grid answers one question per block cell: can the player stand here, and
at which height is the floor? It is built either from the mod's ``nav_scan``
command, which reports real collision shapes (so open doors, slabs, paths and
snow layers are understood), or, for older mods, from ``scan_blocks`` block
names. Names are then only a best guess, and are also used for hazards.

``plan_path`` runs A* over standing cells (eight directions), then pulls the
path tight where a 0.6-wide player fits, so the follower gets few, straight
segments and knows where it has to jump.
"""

from __future__ import annotations

import heapq
import itertools
import math
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping


Node = tuple[int, int, int]
Box = tuple[float, float, float, float, float, float]

AIR_IDS = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air"}
WATER_IDS = {"minecraft:water", "minecraft:bubble_column"}
LAVA_IDS = {"minecraft:lava"}
HAZARD_IDS = {
    "minecraft:lava",
    "minecraft:fire",
    "minecraft:soul_fire",
    "minecraft:cactus",
    "minecraft:magma_block",
    "minecraft:powder_snow",
    "minecraft:sweet_berry_bush",
    "minecraft:wither_rose",
    "minecraft:campfire",
    "minecraft:soul_campfire",
}
# Blocks you can walk through (no collision box), used when the mod is too
# old to report collision shapes.
PASSABLE_IDS = AIR_IDS | {
    "minecraft:short_grass",
    "minecraft:grass",
    "minecraft:tall_grass",
    "minecraft:short_dry_grass",
    "minecraft:tall_dry_grass",
    "minecraft:fern",
    "minecraft:large_fern",
    "minecraft:dead_bush",
    "minecraft:vine",
    "minecraft:glow_lichen",
    "minecraft:torch",
    "minecraft:wall_torch",
    "minecraft:redstone_torch",
    "minecraft:redstone_wall_torch",
    "minecraft:soul_torch",
    "minecraft:soul_wall_torch",
    "minecraft:copper_torch",
    "minecraft:copper_wall_torch",
    "minecraft:redstone_wire",
    "minecraft:tripwire",
    "minecraft:tripwire_hook",
    "minecraft:lever",
    "minecraft:snow",
    "minecraft:dandelion",
    "minecraft:poppy",
    "minecraft:blue_orchid",
    "minecraft:allium",
    "minecraft:azure_bluet",
    "minecraft:oxeye_daisy",
    "minecraft:cornflower",
    "minecraft:lily_of_the_valley",
    "minecraft:torchflower",
    "minecraft:closed_eyeblossom",
    "minecraft:open_eyeblossom",
    "minecraft:sunflower",
    "minecraft:lilac",
    "minecraft:rose_bush",
    "minecraft:peony",
    "minecraft:pink_petals",
    "minecraft:wildflowers",
    "minecraft:leaf_litter",
    "minecraft:bush",
    "minecraft:firefly_bush",
    "minecraft:wheat",
    "minecraft:carrots",
    "minecraft:potatoes",
    "minecraft:beetroots",
    "minecraft:nether_wart",
    "minecraft:sugar_cane",
    "minecraft:seagrass",
    "minecraft:tall_seagrass",
    "minecraft:kelp",
    "minecraft:kelp_plant",
    "minecraft:cave_vines",
    "minecraft:cave_vines_plant",
    "minecraft:weeping_vines",
    "minecraft:weeping_vines_plant",
    "minecraft:twisting_vines",
    "minecraft:twisting_vines_plant",
    "minecraft:hanging_roots",
    "minecraft:pale_hanging_moss",
    "minecraft:pitcher_plant",
    "minecraft:pitcher_crop",
    "minecraft:torchflower_crop",
    "minecraft:crimson_fungus",
    "minecraft:warped_fungus",
    "minecraft:pumpkin_stem",
    "minecraft:melon_stem",
    "minecraft:attached_pumpkin_stem",
    "minecraft:attached_melon_stem",
    "minecraft:cobweb",
    "minecraft:scaffolding",
    "minecraft:light",
    "minecraft:structure_void",
    "minecraft:sculk_vein",
    "minecraft:resin_clump",
    "minecraft:frogspawn",
    "minecraft:spore_blossom",
    "minecraft:small_dripleaf",
    "minecraft:fire",
    "minecraft:soul_fire",
    "minecraft:sweet_berry_bush",
    "minecraft:wither_rose",
}
PASSABLE_SUFFIXES = (
    "_sapling",
    "_flower",
    "_tulip",
    "_orchid",
    "_mushroom",
    "_roots",
    "_sprouts",
    "_crop",
    "_rail",
    "_button",
    "_pressure_plate",
    "_sign",
    "_banner",
    "_coral",
    "_coral_fan",
    "_door",
    "_fence_gate",
    "_trapdoor",
    "_torch",
)
# Names that end like a passable plant but have a full collision box.
SOLID_IDS = {"minecraft:mangrove_roots", "minecraft:muddy_mangrove_roots", "minecraft:chorus_flower"}
FLOOR_HEIGHTS = {"minecraft:dirt_path": 0.9375, "minecraft:farmland": 0.9375}
UNSAFE_SUPPORT_SUFFIXES = ("_fence", "_fence_gate", "_wall")
# A roof only makes a route "cave-like" when it is natural underground rock.
CAVE_ROOF_IDS = {
    "minecraft:stone",
    "minecraft:deepslate",
    "minecraft:granite",
    "minecraft:diorite",
    "minecraft:andesite",
    "minecraft:tuff",
    "minecraft:calcite",
    "minecraft:dripstone_block",
    "minecraft:dirt",
    "minecraft:gravel",
    "minecraft:clay",
    "minecraft:netherrack",
    "minecraft:basalt",
    "minecraft:smooth_basalt",
    "minecraft:blackstone",
    "minecraft:end_stone",
}
SLOW_IDS = {"minecraft:cobweb": 8.0, "minecraft:sweet_berry_bush": 8.0}
CLIFF_DEPTH = 3  # drops up to this deep get no extra safety margin
STEP_HEIGHT = 0.6  # Minecraft walks up this much without jumping
JUMP_HEIGHT = 1.25
PLAYER_CLEARANCE = 0.35  # half the player's width plus a little margin
DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
ORTHOGONAL = DIRECTIONS[:4]

# --- breaking and building while walking ------------------------------------
# Seconds to break a block by hand (Minecraft: hardness x 1.5, or x 5 for a
# block that needs a tool, such as a snow block without a shovel).
LEAVES_SECONDS = 0.3
EARTH_SECONDS = {
    "minecraft:dirt": 0.75,
    "minecraft:grass_block": 0.9,
    "minecraft:coarse_dirt": 0.75,
    "minecraft:rooted_dirt": 0.75,
    "minecraft:podzol": 0.75,
    "minecraft:mycelium": 0.9,
    "minecraft:mud": 0.75,
    "minecraft:dirt_path": 0.975,
    "minecraft:farmland": 0.9,
    "minecraft:snow_block": 1.0,
    "minecraft:clay": 0.9,
}
EARTH_IDS = frozenset(EARTH_SECONDS)
# Blocks that fall when the block under them is removed.
FALLING_IDS = {
    "minecraft:sand",
    "minecraft:red_sand",
    "minecraft:suspicious_sand",
    "minecraft:gravel",
    "minecraft:suspicious_gravel",
    "minecraft:anvil",
    "minecraft:chipped_anvil",
    "minecraft:damaged_anvil",
    "minecraft:pointed_dripstone",
    "minecraft:dragon_egg",
    "minecraft:scaffolding",
}
# What may sit on top of a block that is dug away: natural ground cover only,
# never something a player put there (a torch, a door, a fence).
NATURAL_COVER_IDS = {
    "minecraft:short_grass", "minecraft:grass", "minecraft:tall_grass", "minecraft:fern",
    "minecraft:large_fern", "minecraft:dead_bush", "minecraft:snow", "minecraft:short_dry_grass",
    "minecraft:tall_dry_grass", "minecraft:dandelion", "minecraft:poppy", "minecraft:blue_orchid",
    "minecraft:allium", "minecraft:azure_bluet", "minecraft:oxeye_daisy", "minecraft:cornflower",
    "minecraft:lily_of_the_valley", "minecraft:pink_petals", "minecraft:wildflowers",
    "minecraft:leaf_litter", "minecraft:bush", "minecraft:firefly_bush", "minecraft:sunflower",
    "minecraft:lilac", "minecraft:rose_bush", "minecraft:peony", "minecraft:vine",
    "minecraft:glow_lichen", "minecraft:moss_carpet",
}
NATURAL_COVER_SUFFIXES = ("_tulip", "_mushroom", "_sapling")
# Cheap blocks the player may put down to build a way, in the order they are used.
DEFAULT_SCAFFOLD_BLOCKS = (
    "dirt",
    "cobblestone",
    "cobbled_deepslate",
    "netherrack",
    "stone",
    "sandstone",
    "*_planks",
)
# Planner costs, in "blocks of walking" (walking one block takes ~0.23 s).
WALK_SECONDS_PER_BLOCK = 0.23
BREAK_START_COST = 2.0  # stopping, aiming, starting again
BREAK_AIM_SECONDS = 0.35  # aiming and checking each block
BUILD_START_COST = 8.0  # building only pays off when it saves more than this
PLACE_COST = 1.5  # one placed block
PILLAR_LEVEL_COST = 3.0  # one jump and one placed block
MAX_PILLAR = 6
CAREFUL_DROP_COST = 3.0  # stop at the edge and step off slowly
MAX_BRIDGE = 3


def breaking_seconds(block_id: str, shovel_speed: float = 1.0) -> float:
    """Rough seconds to break a block by hand (or with a shovel for earth)."""

    if block_id.endswith("_leaves"):
        return LEAVES_SECONDS
    if block_id in EARTH_SECONDS:
        return EARTH_SECONDS[block_id] / max(1.0, shovel_speed)
    return 2.0


@dataclass(frozen=True, slots=True)
class BreakRules:
    """Which blocks the walker may break to get through.

    ``custom`` (a name test) replaces both the leaves and the earth tier.
    """

    leaves: bool = True
    earth: bool = True
    custom: Callable[[str], bool] | None = None
    shovel_speed: float = 1.0

    def allows(self, block_id: str | None) -> bool:
        if not block_id:
            return False
        if self.custom is not None:
            return bool(self.custom(block_id))
        if block_id.endswith("_leaves"):
            return self.leaves
        return self.earth and block_id in EARTH_IDS

    def seconds(self, block_id: str | None) -> float | None:
        if not self.allows(block_id):
            return None
        return breaking_seconds(str(block_id), self.shovel_speed)

    @property
    def enabled(self) -> bool:
        return self.custom is not None or self.leaves or self.earth


@dataclass(frozen=True, slots=True)
class NavAction:
    """Something the walker does before it can make the next move.

    ``kind`` is ``"break"`` (``cells`` are blocks to break, top first),
    ``"careful_drop"`` (``cells`` holds the landing cell: step off the edge
    slowly so the fall does not carry on past a narrow landing), or
    ``"pillar"``, ``"step_block"``, ``"bridge"`` or ``"landing"`` (``cells``
    are places for new blocks, in order). ``stand`` is where the player stands meanwhile, and
    ``trusted`` are cells that are safe to walk on once the work is done even
    though they are next to a drop.
    """

    kind: str
    stand: Node
    cells: tuple[Node, ...]
    trusted: tuple[Node, ...] = ()

    @property
    def places(self) -> int:
        return 0 if self.kind in ("break", "careful_drop") else len(self.cells)


def is_passable(block_id: str | None) -> bool:
    """Return whether the player can walk through a block, judged by its name."""

    if block_id is None or block_id in PASSABLE_IDS:
        return True
    if block_id in SOLID_IDS:
        return False
    return block_id.endswith(PASSABLE_SUFFIXES) or block_id.endswith("_carpet")


def horizontal_distance(node: Node, target: Node) -> float:
    return math.hypot(node[0] - target[0], node[2] - target[2])


class BlockInfo:
    """Collision facts about one block, from real shapes or from its name."""

    __slots__ = ("id", "boxes", "fluid", "top", "collides", "min_y", "kind", "gap_x", "gap_z", "supports")

    def __init__(self, block_id: str | None, boxes: Iterable[Iterable[float]] = (), fluid: str = "") -> None:
        self.id = block_id
        self.boxes: tuple[Box, ...] = tuple(tuple(float(v) for v in box) for box in boxes)  # type: ignore[misc]
        self.fluid = fluid
        self.collides = bool(self.boxes)
        self.top = max((box[4] for box in self.boxes), default=0.0)
        self.min_y = min((box[1] for box in self.boxes), default=1.0)
        x0 = min((box[0] for box in self.boxes), default=0.0)
        z0 = min((box[2] for box in self.boxes), default=0.0)
        x1 = max((box[3] for box in self.boxes), default=1.0)
        z1 = max((box[5] for box in self.boxes), default=1.0)
        # Is there a corridor wide enough for the player when moving along x / z?
        self.gap_x = not self.collides or max(z0, 1.0 - z1) >= 0.62
        self.gap_z = not self.collides or max(x0, 1.0 - x1) >= 0.62
        wide = (x1 - x0) >= 0.75 and (z1 - z0) >= 0.75
        if not self.collides:
            self.kind = "air"
        elif self.top < 0.999:
            self.kind = "floor"  # slab, path, snow layer, carpet: stand inside it
        elif self.top > 1.001:
            self.kind = "tall"  # fence, wall, closed gate: cannot step onto it
        elif self.gap_x or self.gap_z:
            self.kind = "panel"  # door or open trapdoor: pass beside it
        else:
            self.kind = "solid"
        hazard = block_id in HAZARD_IDS or fluid == "lava"
        self.supports = self.kind == "solid" and wide and not hazard

    def passable(self, axis: str | None = None) -> bool:
        """Can the body occupy this cell (moving along ``axis`` for a panel)?"""

        if self.kind == "air":
            return True
        if self.kind == "panel":
            return axis == "x" and self.gap_x or axis == "z" and self.gap_z
        return False

    def entry_top(self, dx: int, dz: int) -> float:
        """Highest collision top in the half of the block a player walks onto first."""

        x_range = (0.0, 0.5) if dx > 0 else (0.5, 1.0) if dx < 0 else (0.0, 1.0)
        z_range = (0.0, 0.5) if dz > 0 else (0.5, 1.0) if dz < 0 else (0.0, 1.0)
        return max(
            (
                box[4]
                for box in self.boxes
                if box[0] < x_range[1] and box[3] > x_range[0] and box[2] < z_range[1] and box[5] > z_range[0]
            ),
            default=0.0,
        )

    def __repr__(self) -> str:
        return f"BlockInfo({self.id!r}, kind={self.kind}, top={self.top}, fluid={self.fluid!r})"


AIR = BlockInfo("minecraft:air")
_FULL_BOX = ((0.0, 0.0, 0.0, 1.0, 1.0, 1.0),)
_NAME_CACHE: dict[str | None, BlockInfo] = {}


def info_from_id(block_id: str | None) -> BlockInfo:
    """Best-guess collision facts from a block name (for mods without nav_scan)."""

    cached = _NAME_CACHE.get(block_id)
    if cached is not None:
        return cached
    if block_id is None or block_id in AIR_IDS:
        info = AIR
    elif block_id in WATER_IDS or block_id in {"minecraft:seagrass", "minecraft:tall_seagrass", "minecraft:kelp", "minecraft:kelp_plant"}:
        info = BlockInfo(block_id, (), "water")
    elif block_id in LAVA_IDS:
        info = BlockInfo(block_id, (), "lava")
    elif block_id in FLOOR_HEIGHTS:
        info = BlockInfo(block_id, ((0, 0, 0, 1, FLOOR_HEIGHTS[block_id], 1),))
    elif block_id.endswith("_carpet"):
        info = BlockInfo(block_id, ((0, 0, 0, 1, 0.0625, 1),))
    elif is_passable(block_id):
        info = BlockInfo(block_id, ())
    elif block_id.endswith(UNSAFE_SUPPORT_SUFFIXES):
        info = BlockInfo(block_id, ((0, 0, 0, 1, 1.5, 1),))
    elif block_id == "minecraft:cactus":
        info = BlockInfo(block_id, ((0.0625, 0, 0.0625, 0.9375, 1, 0.9375),))
    else:
        info = BlockInfo(block_id, _FULL_BOX)
    _NAME_CACHE[block_id] = info
    return info


def info_from_palette(entry: Mapping[str, Any]) -> BlockInfo:
    """Collision facts from one ``nav_scan`` palette entry."""

    block_id = str(entry.get("id") or "minecraft:air")
    boxes = entry.get("boxes")
    if boxes is None:  # Only the summary fields: model the shape as one full-width box.
        boxes = [(0, 0, 0, 1, float(entry.get("top", 1.0)), 1)] if entry.get("collides") else []
    return BlockInfo(block_id, boxes, str(entry.get("fluid") or ""))


@dataclass(slots=True)
class NavigationGrid:
    """Standing cells around the player, built from one terrain scan."""

    center: Node
    radius: int
    blocks: dict[Node, str]
    max_drop: int = 2
    avoid_cliffs: bool = True
    avoid_water: bool = True
    avoid_hazards: bool = True
    avoid_caves: bool = True
    cave_penalty: float = 4.0
    cave_check_height: int = 6
    infos: dict[Node, BlockInfo] | None = None
    blocked: set[Node] = field(default_factory=set)
    uses_collision_data: bool = False
    breaking: BreakRules | None = None
    no_break: set[Node] = field(default_factory=set)
    scaffold: int = 0  # blocks the player may place for this plan
    no_build: set[Node] = field(default_factory=set)
    trusted: set[Node] = field(default_factory=set)
    _standable_cache: dict[tuple[Node, bool], bool] = field(default_factory=dict, init=False, repr=False)
    _floor_cache: dict[tuple[Node, bool], float | None] = field(default_factory=dict, init=False, repr=False)
    _break_cache: dict[Node, float | None] = field(default_factory=dict, init=False, repr=False)
    _step_cache: dict[tuple[Any, ...], Any] = field(default_factory=dict, init=False, repr=False)
    _planned_landings: set[Node] = field(default_factory=set, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.infos is None:
            self.infos = {node: info_from_id(block_id) for node, block_id in self.blocks.items()}

    @classmethod
    def from_scan(
        cls,
        center: Node,
        radius: int,
        blocks: Iterable[Mapping[str, Any]],
        **options: Any,
    ) -> "NavigationGrid":
        """Build a grid from ``scan_blocks`` results, judging blocks by name."""

        block_map = {
            (int(block["x"]), int(block["y"]), int(block["z"])): str(block["id"])
            for block in blocks
        }
        return cls(center=center, radius=radius, blocks=block_map, **options)

    @classmethod
    def from_nav_scan(cls, payload: Mapping[str, Any], **options: Any) -> "NavigationGrid":
        """Build a grid from a ``nav_scan`` result, using real collision shapes.

        Raises:
            KeyError, TypeError, ValueError: If the payload is incomplete.
        """

        origin = payload["origin"]
        ox, oy, oz = int(origin["x"]), int(origin["y"]), int(origin["z"])
        size = int(payload["size"])
        palette = [info_from_palette(entry) for entry in payload["palette"]]
        cells = payload["cells"]
        if size <= 0 or len(cells) != size ** 3 or not palette:
            raise ValueError("nav_scan payload has the wrong number of cells")
        infos: dict[Node, BlockInfo] = {}
        blocks: dict[Node, str] = {}
        index = 0
        for dy in range(size):
            for dz in range(size):
                for dx in range(size):
                    entry = cells[index]
                    index += 1
                    if entry:
                        info = palette[entry]
                        node = (ox + dx, oy + dy, oz + dz)
                        infos[node] = info
                        if info.id:
                            blocks[node] = info.id
        radius = size // 2
        center = (ox + radius, oy + radius, oz + radius)
        return cls(center=center, radius=radius, blocks=blocks, infos=infos, uses_collision_data=True, **options)

    # --- cell facts
    def contains(self, node: Node) -> bool:
        return all(abs(node[index] - self.center[index]) <= self.radius for index in range(3))

    def block_id(self, node: Node) -> str | None:
        return self.blocks.get(node)

    def info(self, node: Node) -> BlockInfo:
        assert self.infos is not None
        return self.infos.get(node, AIR)

    def break_time(self, node: Node) -> float | None:
        """Seconds to break the block in ``node`` on the way, or None if it must stay.

        Only full blocks of the allowed kinds are broken, never one next to
        water or lava, under a falling block, or under something that is not
        natural ground cover.
        """

        if self.breaking is None:
            return None
        if node in self._break_cache:
            return self._break_cache[node]
        result: float | None = None
        info = self.info(node)
        x, y, z = node
        if (
            node not in self.no_break
            and info.kind == "solid"
            and not info.fluid
            and self.contains((x, y + 1, z))
        ):
            result = self.breaking.seconds(info.id)
        if result is not None:
            for nx, ny, nz in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
                if self.info((nx, ny, nz)).fluid:
                    result = None
                    break
        if result is not None:
            above = self.info((x, y + 1, z)).id
            if above and above not in AIR_IDS and not self.breaking.allows(above):
                if above in FALLING_IDS or not (above in NATURAL_COVER_IDS or above.endswith(NATURAL_COVER_SUFFIXES)):
                    result = None
        self._break_cache[node] = result
        return result

    def body(self, node: Node, virtual: bool = True) -> BlockInfo:
        """The block in a cell the body passes through, as air if it may be broken."""

        if virtual and self.breaking is not None and self.break_time(node) is not None:
            return AIR
        return self.info(node)

    def floor(self, node: Node, virtual: bool = True) -> float | None:
        """Floor height if a player could stand with feet in ``node``, else None.

        Only collision and headroom are checked here, not hazards or cliffs.
        With ``virtual``, blocks the player may break count as air for the
        feet and head (never for the floor underneath).
        """

        virtual = virtual and self.breaking is not None
        key = (node, virtual)
        if key in self._floor_cache:
            return self._floor_cache[key]
        x, y, z = node
        result: float | None = None
        if self.contains(node) and self.contains((x, y + 1, z)) and self.contains((x, y - 1, z)):
            feet = self.body(node, virtual)
            head = self.body((x, y + 1, z), virtual)
            if head.kind in ("air", "panel") and "lava" not in (feet.fluid, head.fluid):
                if feet.kind == "floor":
                    above = self.info((x, y + 2, z))
                    if feet.top <= 0.2 or not above.collides or above.min_y >= feet.top - 0.2:
                        result = y + feet.top
                elif feet.kind in ("air", "panel") and self.info((x, y - 1, z)).supports:
                    result = float(y)
        self._floor_cache[key] = result
        return result

    def _wet(self, node: Node) -> bool:
        x, y, z = node
        return self.info(node).fluid == "water" or self.info((x, y + 1, z)).fluid == "water"

    def _hazard_close(self, node: Node) -> bool:
        x, y, z = node
        checks = (
            (x, y, z),
            (x, y - 1, z),
            (x, y + 1, z),
            (x + 1, y, z),
            (x - 1, y, z),
            (x, y, z + 1),
            (x, y, z - 1),
        )
        for position in checks:
            info = self.info(position)
            if info.id in HAZARD_IDS or info.fluid == "lava":
                return True
        return False

    def _landing_below(self, column: tuple[int, int], y: int, deepest: int) -> tuple[int, Node | None]:
        """Find where a player stepping off into ``column`` at height ``y`` lands."""

        x, z = column
        for drop in range(0, deepest + 1):
            feet = (x, y - drop, z)
            if not self.contains(feet):
                return drop, None
            if self.floor(feet, virtual=False) is not None:
                return drop, feet
            if not self.info(feet).passable() and self.info(feet).kind != "floor":
                return drop, None
        return deepest + 1, None

    def _open_cliff_next_to(self, node: Node) -> bool:
        x, y, z = node
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            adjacent = (x + dx, y, z + dz)
            if not self.contains(adjacent):
                continue
            feet, head = self.info(adjacent), self.info((x + dx, y + 1, z + dz))
            if feet.kind not in ("air", "floor") or not head.passable():
                continue
            _, landing = self._landing_below((x + dx, z + dz), y, CLIFF_DEPTH)
            if landing is None or (self.avoid_hazards and self._hazard_close(landing)):
                return True
        return False

    def standable(self, node: Node, virtual: bool = True) -> bool:
        virtual = virtual and self.breaking is not None
        key = (node, virtual)
        cached = self._standable_cache.get(key)
        if cached is not None:
            return cached
        result = (
            node not in self.blocked
            and self.floor(node, virtual) is not None
            and (not self.avoid_water or not self._wet(node))
            and (not self.avoid_hazards or not self._hazard_close(node))
            and (node in self.trusted or not self.avoid_cliffs or not self._open_cliff_next_to(node))
        )
        self._standable_cache[key] = result
        return result

    def _relaxed_standable(self, node: Node) -> bool:
        """Standable, at the edge of a drop as well (used to start and end a bridge)."""

        return (
            node not in self.blocked
            and self.floor(node, virtual=False) is not None
            and not self._wet(node)
            and not self._hazard_close(node)
        )

    def open_floor(self, node: Node, floor: float) -> bool:
        """Standable, at exactly ``floor`` height, and with nothing to squeeze past."""

        if not self.standable(node, virtual=False):
            return False
        node_floor = self.floor(node, virtual=False)
        if node_floor is None or abs(node_floor - floor) > 1e-6:
            return False
        x, y, z = node
        return self.info(node).kind in ("air", "floor") and self.info((x, y + 1, z)).kind == "air"

    def target_is_solid(self, target: Node) -> bool:
        """True when nobody can stand in or on the target's column near its height."""

        x, y, z = target
        if not self.contains(target):
            return False
        return all(self.floor((x, y + offset, z), virtual=False) is None for offset in range(-1, 3))

    def roofed(self, node: Node) -> bool:
        if not self.avoid_caves:
            return False
        x, y, z = node
        for offset in range(2, self.cave_check_height + 1):
            roof = self.block_id((x, y + offset, z))
            if roof and (roof in CAVE_ROOF_IDS or roof.endswith("_ore")):
                return True
        return False

    def resolve_start(self, position: Mapping[str, Any]) -> Node:
        """The standing cell that matches an exact player position."""

        px, py, pz = float(position["x"]), float(position["y"]), float(position["z"])
        bx, by, bz = math.floor(px), math.floor(py + 1e-3), math.floor(pz)
        best: Node | None = None
        best_error = math.inf
        for y in (by, by + 1, by - 1):
            floor = self.floor((bx, y, bz), virtual=False)
            if floor is not None and abs(floor - py) < best_error:
                best, best_error = (bx, y, bz), abs(floor - py)
        if best is None or best_error > 0.3:
            # Hanging over an edge: the block that holds the player is one
            # the hitbox (0.6 wide) still overlaps.
            for x in {math.floor(px - 0.299), math.floor(px + 0.299)}:
                for z in {math.floor(pz - 0.299), math.floor(pz + 0.299)}:
                    if (x, z) == (bx, bz):
                        continue
                    floor = self.floor((x, by, z), virtual=False)
                    if floor is not None and abs(floor - py) < min(best_error, 0.3):
                        best, best_error = (x, by, z), abs(floor - py)
        return best if best is not None else (bx, by, bz)

    # --- moves
    def movement_cost(self, current: Node, neighbor: Node, *, length: float = 1.0, jump: bool = False) -> float:
        vertical = neighbor[1] - current[1]
        cost = length + (0.4 if jump or vertical > 0 else 0.15 * -vertical if vertical < 0 else 0.0)
        if self._wet(neighbor):
            cost += 6.0
        cost += SLOW_IDS.get(self.block_id(neighbor) or "", 0.0)
        if self.roofed(neighbor):
            cost += self.cave_penalty
        if neighbor[1] < self.center[1]:
            cost += (self.center[1] - neighbor[1]) * (0.35 if self.avoid_caves else 0.05)
        return cost

    def step(self, node: Node, dx: int, dz: int) -> tuple[Node, bool] | None:
        """Where a move in direction (dx, dz) ends, and whether it needs a jump."""

        move = self.step_ex(node, dx, dz)
        return None if move is None or move[3] else (move[0], move[1])

    def step_ex(self, node: Node, dx: int, dz: int) -> tuple[Node, bool, tuple[Node, ...], bool] | None:
        """Like :meth:`step`, plus the blocks that must be broken first, and
        whether the move is a drop onto a narrow landing that needs a careful
        step off the edge.

        A move without breaking always wins over one that needs it.
        """

        key = ("step", node, dx, dz, self.breaking is None)
        if key in self._step_cache:
            return self._step_cache[key]
        move = self._step_ex(node, dx, dz)
        self._step_cache[key] = move
        return move

    def _step_ex(self, node: Node, dx: int, dz: int) -> tuple[Node, bool, tuple[Node, ...], bool] | None:
        move = self._step_pass(node, dx, dz, virtual=False)
        if move is None and self.breaking is not None and not (dx and dz):
            # Of the heights that work with breaking, take the one with the
            # fewest blocks to break (cut a step rather than dig a tunnel).
            options = [
                move
                for only in (0, 1, *range(-1, -self.max_drop - 1, -1))
                if (move := self._step_pass(node, dx, dz, virtual=True, only=only)) is not None
            ]
            if options:
                return min(options, key=lambda option: len(option[2]))
        return move

    def _step_pass(
        self,
        node: Node,
        dx: int,
        dz: int,
        virtual: bool,
        only: int | None = None,
    ) -> tuple[Node, bool, tuple[Node, ...], bool] | None:
        x, y, z = node
        start_floor = self.floor(node, virtual=False)
        if start_floor is None:
            start_floor = float(y)
        if dx and dz:
            target = (x + dx, y, z + dz)
            if not self.open_floor(target, start_floor):
                return None
            for corner in ((x + dx, y, z), (x, y, z + dz)):
                if not self.open_floor(corner, start_floor):
                    return None
            if self.info(node).kind == "panel" or self.info((x, y + 1, z)).kind == "panel":
                return None
            return target, False, (), False

        axis = "x" if dx else "z"
        breaks: list[Node] = []

        def clear(cell: Node) -> bool:
            if self.info(cell).passable(axis):
                return True
            if virtual and self.break_time(cell) is not None:
                breaks.append(cell)
                return True
            return False

        here_feet = self.info(node)
        if here_feet.kind == "panel" and not here_feet.passable(axis):
            return None
        if not clear((x, y + 1, z)):
            return None
        nx, nz = x + dx, z + dz
        for vertical in (0, 1, *range(-1, -self.max_drop - 1, -1)):
            if only is not None and vertical != only:
                continue
            target = (nx, y + vertical, nz)
            if not self.standable(target, virtual):
                continue
            floor = self.floor(target, virtual)
            assert floor is not None
            rise = floor - start_floor
            if rise > JUMP_HEIGHT or -rise > self.max_drop + 0.5:
                return None
            if not self.info(target).passable(axis) and self.info(target).kind != "floor":
                if not (virtual and self.break_time(target) is not None):
                    return None
                breaks.append(target)
            if not clear((nx, y + vertical + 1, nz)):
                return None
            jump = rise > STEP_HEIGHT
            if vertical > 0:
                if jump and self.info((nx, y, nz)).entry_top(dx, dz) <= STEP_HEIGHT + 1e-6:
                    jump = False  # stairs: two half steps
                if jump and self.info((x, y + 2, z)).collides:
                    if not (virtual and self.break_time((x, y + 2, z)) is not None):
                        return None  # no headroom to jump
                    breaks.append((x, y + 2, z))
            careful = False
            if vertical < 0:
                if breaks and not self._notch(node, target, breaks, vertical):
                    return None  # never dig downward, except a notch at an earth edge
                # The player walks over the edge at the old height before falling.
                for level in range(y + vertical + 2, y + 2):
                    if not self.info((nx, level, nz)).passable(axis):
                        if not (virtual and vertical == -1 and self.break_time((nx, level, nz)) is not None):
                            return None
                        breaks.append((nx, level, nz))
                if -rise >= 0.75 and not self._safe_runout(target, floor, start_floor, dx, dz):
                    careful = True  # only with a slow step off the edge
            return target, jump, tuple(dict.fromkeys(sorted(breaks, key=lambda cell: -cell[1]))), careful
        return None

    def dig_down(self, node: Node, dx: int, dz: int) -> tuple[Node, tuple[Node, ...], bool] | None:
        """One stair step dug down into earth ahead (never the block under
        the player), as ``(target, blocks to break)``."""

        if self.breaking is None:
            return None
        key = ("dig", node, dx, dz)
        if key in self._step_cache:
            return self._step_cache[key]
        result = None
        x, y, z = node
        if self.break_time((x + dx, y - 1, z + dz)) is not None:
            move = self._step_pass(node, dx, dz, virtual=True, only=-1)
            if move is not None and move[2]:
                result = move[0], move[2], move[3]
        self._step_cache[key] = result
        return result

    def _notch(self, node: Node, target: Node, breaks: list[Node], vertical: int) -> bool:
        """One stair cut down into earth: the blocks of the next cell, down
        to one level below the player, are dug (at most three).

        The block under the player is never part of it, and the new floor
        must be solid, so a staircase goes down one step at a time.
        """

        if vertical != -1 or target not in breaks:
            return False
        x, y, z = target
        body = {target, (x, y + 1, z), (x, y + 2, z), (node[0], node[1] + 1, node[2])}
        if any(cell not in body for cell in breaks):
            return False
        below = self.info((x, y - 1, z))
        return below.collides and not below.fluid and below.id not in FALLING_IDS

    def _safe_runout(self, landing: Node, floor: float, start_floor: float, dx: int, dz: int) -> bool:
        """After a fall the player keeps moving forward: about a block, two
        after a deep fall. Those cells must stop the player or be at nearly
        the same height, so two drops never add up to a bigger fall."""

        x, y, z = landing
        cells = 2 if start_floor - floor >= 1.5 else 1
        for step in range(1, cells + 1):
            runout = (x + dx * step, y, z + dz * step)
            if not self.contains(runout):
                return False
            info = self.info(runout)
            if info.collides and info.kind != "floor" and self.info((runout[0], y + 1, runout[2])).collides:
                return True  # a wall stops the player
            if info.collides and info.kind != "floor":
                runout_floor = self.floor((runout[0], y + 1, runout[2]), virtual=False)
            else:
                _, spot = self._landing_below((runout[0], runout[2]), y, self.max_drop + 2)
                runout_floor = None if spot is None else self.floor(spot, virtual=False)
            if runout_floor is None:
                return False
            if runout_floor > floor + STEP_HEIGHT + 1e-6:
                return True  # a step up: the player bumps into it
            landing_spot = (runout[0], math.floor(runout_floor + 1e-6), runout[2])
            if (self.avoid_water and self._wet(landing_spot)) or (self.avoid_hazards and self._hazard_close(landing_spot)):
                return False
            if start_floor - runout_floor > self.max_drop + 0.5:
                return False
        return True

    def break_cost(self, cells: Iterable[Node]) -> float:
        cells = list(cells)
        if not cells:
            return 0.0
        seconds = sum((self.break_time(cell) or 0.0) + BREAK_AIM_SECONDS for cell in cells)
        return BREAK_START_COST + seconds / WALK_SECONDS_PER_BLOCK

    # --- building
    def _air(self, node: Node) -> bool:
        info = self.info(node)
        return self.contains(node) and info.kind == "air" and not info.fluid

    def build_moves(self, node: Node, budget: int) -> Iterable[tuple[Node, float, NavAction]]:
        """Moves that need new blocks: pillar up, a step block, or a bridge."""

        if budget <= 0 or node in self.no_build or self._wet(node):
            return
        x, y, z = node
        floor = self.floor(node, virtual=False)
        if floor is None and node in self._planned_landings:
            floor = float(y)  # standing on a landing block placed earlier on this route
        if floor is None or abs(floor - y) > 1e-6:
            return  # build only from a full block
        yield from self._landing_moves(node, budget)

        def target_ok(target: Node, base: float) -> float | None:
            if not self.standable(target, virtual=False):
                return None
            target_floor = self.floor(target, virtual=False)
            if target_floor is None:
                return None
            rise = target_floor - base
            return rise if -0.01 <= rise <= JUMP_HEIGHT else None

        # Pillar: jump and put a block under yourself, k times, then step off.
        column_clear = self._air((x, y + 1, z))
        for k in range(1, min(budget, MAX_PILLAR) + 1):
            column_clear = column_clear and self._air((x, y + k + 1, z))
            if not column_clear:
                break
            if not self._air((x, y + k + 2, z)):
                break  # the head would hit a ceiling while jumping
            top = y + k
            for dx, dz in ORTHOGONAL:
                for vertical in (0, 1):
                    target = (x + dx, top + vertical, z + dz)
                    rise = target_ok(target, float(top))
                    if rise is None or (vertical == 0 and rise > STEP_HEIGHT):
                        continue
                    cost = BUILD_START_COST + k * PILLAR_LEVEL_COST + 1.0 + (0.4 if rise > STEP_HEIGHT else 0.0)
                    cells = tuple((x, y + level, z) for level in range(k))
                    yield target, cost, NavAction("pillar", node, cells, ((x, top, z),))

        for dx, dz in ORTHOGONAL:
            # Step block: put one block in front, hop onto it, hop on.
            spot = (x + dx, y, z + dz)
            if (
                self._air(spot)
                and self._air((x + dx, y + 1, z + dz))
                and self._air((x + dx, y + 2, z + dz))
                and self._air((x, y + 2, z))
                and (self.info((x + dx, y - 1, z + dz)).collides or self.info((x + 2 * dx, y, z + 2 * dz)).collides)
                and not self.info((x + dx, y - 1, z + dz)).fluid
            ):
                for vertical in (0, 1):
                    target = (x + 2 * dx, y + 1 + vertical, z + 2 * dz)
                    if vertical and not self._air((x + dx, y + 3, z + dz)):
                        continue
                    rise = target_ok(target, float(y + 1))
                    if rise is None:
                        continue
                    cost = BUILD_START_COST + PLACE_COST + 2.8
                    yield target, cost, NavAction("step_block", node, (spot,), ((x + dx, y + 1, z + dz),))

            # Bridge: put blocks into a gap 1-3 wide, all from solid ground.
            stand = node
            first = 1
            edge = (x + dx, y, z + dz)
            if self.floor(edge, virtual=False) == float(y) and self._relaxed_standable(edge):
                stand, first = edge, 2
            gaps: list[Node] = []
            for index in range(first, first + MAX_BRIDGE):
                cell = (x + index * dx, y, z + index * dz)
                if self.floor(cell, virtual=False) is not None:
                    break
                below = (cell[0], y - 1, cell[2])
                if not (
                    self._air(cell)
                    and self._air((cell[0], y + 1, cell[2]))
                    and self.contains(below)
                    and self.info(below).kind == "air"
                    and not self._lava_beside(cell)
                ):
                    break
                gaps.append(cell)
                if len(gaps) > budget:
                    break
                landing = (x + (index + 1) * dx, y, z + (index + 1) * dz)
                if self.floor(landing, virtual=False) == float(y) and self._relaxed_standable(landing):
                    places = tuple((gap[0], y - 1, gap[2]) for gap in gaps)
                    cost = BUILD_START_COST + PLACE_COST * len(gaps) + index + 1 - (first - 1)
                    yield landing, cost, NavAction("bridge", stand, places, (stand, *gaps, landing))
                    break

    def _landing_moves(self, node: Node, budget: int) -> Iterable[tuple[Node, float, NavAction]]:
        """Landing block: down a drop deeper than ``max_drop``, put a block
        against the cliff face (or on the ground at its foot) to step down onto."""

        stands: list[tuple[Node, float]] = [(node, 0.0)]
        nx, ny, nz = node
        for ex, ez in ORTHOGONAL:
            # The edge of a deep drop is not a place to stand on a walk, but
            # it is where a landing block gets placed from.
            edge = (nx + ex, ny, nz + ez)
            if (
                edge not in self.no_build
                and not self.standable(edge, virtual=False)
                and self._relaxed_standable(edge)
                and abs((self.floor(edge, virtual=False) or -1e9) - ny) < 1e-6
                and self._air((nx + ex, ny + 1, nz + ez))
            ):
                stands.append((edge, WALK_SECONDS_PER_BLOCK + 1.0))
        for stand, extra in stands:
            yield from self._landings_from(stand, node, extra)

    def _landings_from(self, stand: Node, came_from: Node, extra: float) -> Iterable[tuple[Node, float, NavAction]]:
        x, y, z = stand
        for dx, dz in ORTHOGONAL:
            if (x + dx, y, z + dz) == came_from:
                continue
            column = (x + dx, z + dz)
            if not (self._air((x + dx, y, z + dz)) and self._air((x + dx, y + 1, z + dz))):
                continue
            depth, ground = self._landing_below(column, y, 24)
            if ground is None or depth <= self.max_drop:
                continue
            ground_y = ground[1]
            for top in range(y - 1, ground_y, -1):
                first = y - top
                if first > self.max_drop:
                    break
                if top - ground_y > self.max_drop and first < self.max_drop:
                    continue  # a deeper landing leaves less to climb down
                cell = (x + dx, top - 1, z + dz)
                cx, cy, cz = cell
                supported = any(
                    self.info(spot).collides and not self.info(spot).fluid
                    for spot in ((cx, cy - 1, cz), (cx + 1, cy, cz), (cx - 1, cy, cz), (cx, cy, cz + 1), (cx, cy, cz - 1))
                )
                reach = math.hypot(1.0, y + 1.62 - (top - 0.5))
                if not supported or reach > 4.6 or not self._air(cell):
                    continue
                target = (x + dx, top, z + dz)
                if self._wet(target) or self._hazard_close(target):
                    continue
                cost = extra + BUILD_START_COST + PLACE_COST + 0.15 * first + (3.0 if first >= 1.5 else 0.0)
                self._planned_landings.add(target)
                yield target, cost, NavAction("landing", stand, (cell,), (target,))

    def _lava_beside(self, cell: Node) -> bool:
        x, y, z = cell
        for position in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y + 1, z)):
            info = self.info(position)
            if info.fluid == "lava" or info.id in HAZARD_IDS:
                return True
        return False

    def neighbors(self, node: Node) -> Iterable[tuple[Node, float]]:
        for dx, dz in DIRECTIONS:
            move = self.step(node, dx, dz)
            if move is not None:
                neighbor, jump = move
                length = math.sqrt(2.0) if dx and dz else 1.0
                yield neighbor, self.movement_cost(node, neighbor, length=length, jump=jump)

    # --- path smoothing
    def line_clear(self, a: Node, b: Node, floor: float) -> bool:
        """Can a 0.6-wide player walk straight from cell ``a`` to cell ``b``?"""

        # Do not shortcut under a cave roof the planner chose to walk around.
        allow_roof = self.roofed(a) or self.roofed(b)
        return self.segment_clear((a[0] + 0.5, a[2] + 0.5), (b[0] + 0.5, b[2] + 0.5), a[1], floor, allow_roof)

    def segment_clear(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        y: int,
        floor: float,
        allow_roof: bool = False,
    ) -> bool:
        """Like :meth:`line_clear` for any two horizontal points at one height."""

        ax, az = start
        bx, bz = end
        length = math.hypot(bx - ax, bz - az)
        samples = max(1, int(length / 0.1))
        checked: set[Node] = set()
        for index in range(samples + 1):
            t = index / samples
            px, pz = ax + (bx - ax) * t, az + (bz - az) * t
            for cx in range(math.floor(px - PLAYER_CLEARANCE), math.floor(px + PLAYER_CLEARANCE) + 1):
                for cz in range(math.floor(pz - PLAYER_CLEARANCE), math.floor(pz + PLAYER_CLEARANCE) + 1):
                    cell = (cx, y, cz)
                    if cell in checked:
                        continue
                    checked.add(cell)
                    if not self.open_floor(cell, floor) or (not allow_roof and self.roofed(cell)):
                        return False
                    if SLOW_IDS.get(self.block_id(cell) or ""):
                        return False
        return True

    # --- explanations
    def describe_obstacle(self, start: Node, target: Node) -> str | None:
        """Name the first thing between ``start`` and ``target`` that stops a walk."""

        sx, sz = start[0] + 0.5, start[2] + 0.5
        tx, tz = target[0] + 0.5, target[2] + 0.5
        length = math.hypot(tx - sx, tz - sz)
        axis = "x" if abs(tx - sx) >= abs(tz - sz) else "z"
        y = start[1]
        seen: set[tuple[int, int]] = {(start[0], start[2])}
        steps = max(1, int(length / 0.25))
        for index in range(1, steps + 1):
            px, pz = sx + (tx - sx) * index / steps, sz + (tz - sz) * index / steps
            column = (math.floor(px), math.floor(pz))
            if column in seen:
                continue
            seen.add(column)
            x, z = column
            if not self.contains((x, y, z)):
                return None
            reason = self._describe_cell(x, y, z, axis)
            if reason:
                return reason
            floor = self.floor((x, y, z))
            if floor is None and self.floor((x, y + 1, z)) is not None:
                y += 1  # walked up a step
        return None

    def _describe_cell(self, x: int, y: int, z: int, axis: str) -> str | None:
        for level in (y, y + 1, y - 1):
            info = self.info((x, level, z))
            if info.fluid == "lava" or (self.avoid_hazards and info.id in HAZARD_IDS):
                return f"{info.id} at {x}, {level}, {z}"
        for level in (y, y - 1):
            if self.avoid_water and self.info((x, level, z)).fluid == "water":
                return f"water at {x}, {level}, {z}"
        for level in (y, y + 1):
            node = (x, level, z)
            info = self.info(node)
            if node in self.blocked:
                name = info.id if info.id and info.id not in AIR_IDS else "something"
                return f"{name} at {x}, {level}, {z}"
            if (
                info.id
                and info.id.endswith(("_door", "_fence_gate", "_trapdoor"))
                and info.collides
                and not info.passable(axis)
            ):
                return f"a closed door ({info.id}) at {x}, {level}, {z}"
        feet, head = self.info((x, y, z)), self.info((x, y + 1, z))
        if feet.kind in ("solid", "tall", "panel") and not feet.passable(axis):
            step_up = feet.kind == "solid" and self.floor((x, y + 1, z)) is not None
            if step_up and not self.info((x, y + 2, z)).collides:
                return None  # an ordinary one-block step
            return f"{feet.id} at {x}, {y}, {z}"
        if not head.passable(axis):
            return f"{head.id} at {x}, {y + 1}, {z}"
        if self.floor((x, y, z)) is None and feet.kind == "air":
            drop, landing = self._landing_below((x, z), y, 24)
            if landing is None:
                return f"a deep drop at {x}, {y}, {z}"
            if drop > self.max_drop or drop >= 2:  # too deep, or no way back up
                return f"a drop of {drop} blocks at {x}, {y}, {z}"
        return None


@dataclass(frozen=True, slots=True)
class NavigationPlan:
    """A route within the current scan and whether it reaches the goal.

    ``path`` is the tightened route (few corners) for steering. ``nodes`` is
    every cell, ``floors`` their floor heights, and ``jumps[i]`` tells whether
    stepping into ``nodes[i]`` needs a jump.
    """

    path: tuple[Node, ...]
    reaches_target: bool
    endpoint_distance: float
    nodes: tuple[Node, ...] = ()
    floors: tuple[float, ...] = ()
    jumps: tuple[bool, ...] = ()
    goal_distance: float = 0.0
    actions: tuple[NavAction | None, ...] = ()
    cost: float = 0.0

    def first_action(self) -> tuple[int, NavAction] | None:
        """Index into ``nodes`` and the first thing to break or build, if any."""

        for index, action in enumerate(self.actions):
            if action is not None:
                return index, action
        return None

    @property
    def blocks_to_place(self) -> int:
        return sum(action.places for action in self.actions if action is not None)


def _reconstruct(came_from: dict[Node, Node], endpoint: Node) -> list[Node]:
    path = [endpoint]
    while endpoint in came_from:
        endpoint = came_from[endpoint]
        path.append(endpoint)
    path.reverse()
    return path


def _compress(path: list[Node]) -> tuple[Node, ...]:
    """Merge straight runs; never merges across a change in height."""

    if len(path) <= 2:
        return tuple(path)
    compressed = [path[0]]
    previous_direction = None
    for index in range(1, len(path)):
        previous = path[index - 1]
        current = path[index]
        direction = (current[0] - previous[0], current[1] - previous[1], current[2] - previous[2])
        if previous_direction is not None and (direction != previous_direction or direction[1] != 0):
            compressed.append(previous)
        previous_direction = direction
    compressed.append(path[-1])
    return tuple(dict.fromkeys(compressed))


def smooth_path(grid: NavigationGrid, nodes: list[Node], floors: list[float]) -> tuple[Node, ...]:
    """Pull a cell path tight where the player fits; keeps every height change."""

    if len(nodes) <= 2:
        return tuple(nodes)
    kept = [0]
    index = 0
    while index < len(nodes) - 1:
        best = index + 1
        candidate = index + 2
        while (
            candidate < len(nodes)
            and nodes[candidate][1] == nodes[index][1]
            and abs(floors[candidate] - floors[index]) < 1e-6
            and abs(floors[candidate - 1] - floors[index]) < 1e-6
            and grid.line_clear(nodes[index], nodes[candidate], floors[index])
        ):
            best = candidate
            candidate += 1
        kept.append(best)
        index = best
    return tuple(nodes[i] for i in kept)


def plan_path(
    grid: NavigationGrid,
    start: Node,
    target: Node,
    stop_distance: float,
    *,
    max_visited: int = 20_000,
    horizon: float | None = None,
    level: tuple[float, float] | None = None,
) -> NavigationPlan | None:
    """Plan a safe local A* route, or the best reachable progress route.

    With ``level`` (lowest, highest feet height), a goal cell must also be
    at that height, so standing on top of a wall above the target does not
    count as arriving.

    A cell counts as the goal when its center is within ``stop_distance`` of
    the target horizontally. When the target is a solid block nobody can
    stand in or on (a tree trunk), any cell within 1.5 blocks counts too.

    When the grid allows breaking (``grid.breaking``) or building
    (``grid.scaffold``), moves that need it are part of the search with a
    cost, and ``plan.actions`` says where they happen. A route never places
    more than ``grid.scaffold`` blocks.
    """

    if horizon is None:
        horizon = max(1.0, grid.radius - 1.0)
    goal = max(0.0, stop_distance)
    if grid.target_is_solid(target):
        goal = max(goal, 1.5)
    counter = itertools.count()
    frontier: list[tuple[float, int, Node]] = [(horizontal_distance(start, target), next(counter), start)]
    came_from: dict[Node, Node] = {}
    jump_into: dict[Node, bool] = {}
    action_into: dict[Node, NavAction] = {}
    used: dict[Node, int] = {start: 0}
    dug: dict[Node, frozenset[Node]] = {start: frozenset()}
    one_way: set[Node] = set()
    fall_chain: dict[Node, float] = {}  # drops in a row that end at a node
    costs = {start: 0.0}
    closed: set[Node] = set()
    best = start
    best_score = (horizontal_distance(start, target), 0.0)
    visited = 0
    reached: Node | None = None

    def relax(current: Node, neighbor: Node, cost: float, jump: bool, action: NavAction | None, dug_after: frozenset[Node]) -> None:
        new_cost = costs[current] + cost
        if new_cost >= costs.get(neighbor, math.inf):
            return
        costs[neighbor] = new_cost
        came_from[neighbor] = current
        jump_into[neighbor] = jump
        if action is None:
            action_into.pop(neighbor, None)
        else:
            action_into[neighbor] = action
        used[neighbor] = used[current] + (action.places if action is not None else 0)
        dug[neighbor] = dug_after
        drop = (grid.floor(current) or float(current[1])) - (grid.floor(neighbor) or float(neighbor[1]))
        stops = action is not None and action.kind != "break"
        fall_chain[neighbor] = (0.0 if stops else fall_chain.get(current, 0.0)) + drop if drop >= 0.75 else 0.0
        if current in one_way or drop > JUMP_HEIGHT:
            one_way.add(neighbor)
        else:
            one_way.discard(neighbor)
        heapq.heappush(frontier, (new_cost + horizontal_distance(neighbor, target), next(counter), neighbor))

    while frontier and visited < max_visited:
        _, _, current = heapq.heappop(frontier)
        if current in closed:
            continue
        closed.add(current)
        visited += 1
        distance = horizontal_distance(current, target)
        score = (distance, costs[current])
        # A partial route ends inside a circle around the start, so it already
        # points at a far target instead of at a corner of the square scan.
        # It must also not end below a drop the player cannot climb back up,
        # unless the target is lower still and blocks can be placed (going
        # down toward it is progress, and a pillar leads back up).
        downhill = grid.scaffold > 0 and target[1] - 1 <= current[1] and target[1] < start[1] - 1
        if (
            score < best_score
            and horizontal_distance(current, start) <= horizon
            and (current not in one_way or downhill)
        ):
            best = current
            best_score = score
        if distance <= goal + 1e-9 and (level is None or level[0] <= current[1] <= level[1]):
            reached = current
            break

        dug_here = dug[current]
        for dx, dz in DIRECTIONS:
            move = grid.step_ex(current, dx, dz)
            if move is None:
                continue
            neighbor, jump, breaks, careful = move
            if (neighbor[0], neighbor[1] - 1, neighbor[2]) in dug_here:
                continue  # its floor was dug away earlier on this route
            breaks = tuple(cell for cell in breaks if cell not in dug_here)
            length = math.sqrt(2.0) if dx and dz else 1.0
            cost = grid.movement_cost(current, neighbor, length=length, jump=jump) + grid.break_cost(breaks)
            action = NavAction("break", current, breaks) if breaks else None
            if not careful and fall_chain.get(current, 0.0) > 0.0:
                # Drops in a row add up when walked at speed, also round a
                # corner: stop in between when the sum is too much.
                here = grid.floor(current) or float(current[1])
                after = grid.floor(neighbor) or float(neighbor[1])
                if here - after >= 0.75 and fall_chain[current] + here - after > grid.max_drop + 0.5:
                    careful = True
            if careful:
                cost += CAREFUL_DROP_COST
                if not breaks:
                    action = NavAction("careful_drop", current, (neighbor,))
            relax(current, neighbor, cost, jump, action, dug_here | frozenset(breaks) if breaks else dug_here)

        if grid.breaking is not None and current[1] > target[1]:
            # Stairs are only dug on the way down to a lower target.
            for dx, dz in ORTHOGONAL:
                stair = grid.dig_down(current, dx, dz)
                if stair is None:
                    continue
                neighbor, breaks, careful = stair
                if (neighbor[0], neighbor[1] - 1, neighbor[2]) in dug_here:
                    continue
                breaks = tuple(cell for cell in breaks if cell not in dug_here)
                cost = grid.movement_cost(current, neighbor, length=1.0) + grid.break_cost(breaks)
                cost += CAREFUL_DROP_COST if careful else 0.0
                action = NavAction("break", current, breaks) if breaks else None
                relax(current, neighbor, cost, False, action, dug_here | frozenset(breaks))

        budget = grid.scaffold - used[current]
        if budget > 0:
            for neighbor, cost, action in grid.build_moves(current, budget):
                if any(cell in dug_here for cell in action.cells):
                    continue
                relax(current, neighbor, cost + grid.movement_cost(current, neighbor, length=0.0), False, action, dug_here)

    endpoint = reached if reached is not None else best
    if reached is None and best == start:
        return None
    nodes = _reconstruct(came_from, endpoint)
    floors = [grid.floor(node) if grid.floor(node) is not None else float(node[1]) for node in nodes]
    jumps = tuple(jump_into.get(node, False) if index else False for index, node in enumerate(nodes))
    actions = tuple(action_into.get(node) if index else None for index, node in enumerate(nodes))
    return NavigationPlan(
        path=smooth_path(grid, nodes, floors),  # type: ignore[arg-type]
        reaches_target=reached is not None,
        endpoint_distance=horizontal_distance(endpoint, target),
        nodes=tuple(nodes),
        floors=tuple(floors),  # type: ignore[arg-type]
        jumps=jumps,
        goal_distance=goal,
        actions=actions,
        cost=costs[endpoint],
    )


# --- geometry for following a route ------------------------------------------------
@dataclass(slots=True)
class Route:
    """A plan turned into a 2D polyline the follower can steer along."""

    points: list[tuple[float, float]]
    lengths: list[float]
    rises: list[tuple[float, float, float]]  # face x, face z, floor height after the jump
    drops: list[tuple[float, float, float]] = field(default_factory=list)  # edge x, edge z, floor below

    @classmethod
    def from_plan(
        cls,
        plan: NavigationPlan,
        target: tuple[float, float] | None = None,
        start: tuple[float, float] | None = None,
    ) -> "Route":
        points = [(node[0] + 0.5, node[2] + 0.5) for node in plan.path]
        if start is not None and len(points) > 1 and math.dist(start, points[0]) < 0.75:
            points[0] = start  # the player is somewhere inside the start cell
        if target is not None and math.dist(points[-1], target) > 1e-6:
            points.append(target)
        if len(points) == 1:
            points.append(points[0])
        lengths = [0.0]
        for a, b in zip(points, points[1:]):
            lengths.append(lengths[-1] + math.dist(a, b))
        rises = []
        for index in range(1, len(plan.nodes)):
            if plan.jumps and plan.jumps[index]:
                a, b = plan.nodes[index - 1], plan.nodes[index]
                rises.append(((a[0] + b[0]) / 2 + 0.5, (a[2] + b[2]) / 2 + 0.5, plan.floors[index]))
        drops = []
        for index in range(1, len(plan.nodes)):
            if plan.floors and plan.floors[index - 1] - plan.floors[index] >= 1.5:
                a, b = plan.nodes[index - 1], plan.nodes[index]
                drops.append(((a[0] + b[0]) / 2 + 0.5, (a[2] + b[2]) / 2 + 0.5, plan.floors[index]))
        return cls(points, lengths, rises, drops)

    @property
    def length(self) -> float:
        return self.lengths[-1]

    def project(self, x: float, z: float, first_segment: int = 0) -> tuple[float, int, float]:
        """Arc length of the closest point, its segment, and the sideways distance."""

        best = (math.inf, first_segment, 0.0)
        for index in range(first_segment, len(self.points) - 1):
            (ax, az), (bx, bz) = self.points[index], self.points[index + 1]
            seg = self.lengths[index + 1] - self.lengths[index]
            t = 0.0 if seg <= 1e-9 else max(0.0, min(1.0, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / (seg * seg)))
            px, pz = ax + (bx - ax) * t, az + (bz - az) * t
            lateral = math.hypot(x - px, z - pz)
            if lateral < best[0] - 1e-9:
                best = (lateral, index, self.lengths[index] + seg * t)
            if lateral > best[0] + 3.0:
                break
        lateral, segment, arc = best
        return arc, segment, lateral

    def point_at(self, arc: float) -> tuple[float, float]:
        arc = max(0.0, min(self.length, arc))
        for index in range(len(self.points) - 1):
            if arc <= self.lengths[index + 1] + 1e-9:
                seg = self.lengths[index + 1] - self.lengths[index]
                t = 0.0 if seg <= 1e-9 else (arc - self.lengths[index]) / seg
                (ax, az), (bx, bz) = self.points[index], self.points[index + 1]
                return ax + (bx - ax) * t, az + (bz - az) * t
        return self.points[-1]

    def turn_ahead(self, arc: float, distance: float) -> float:
        """Largest heading change (degrees) at a corner within ``distance`` ahead."""

        largest = 0.0
        for index in range(1, len(self.points) - 1):
            if arc < self.lengths[index] <= arc + distance:
                (ax, az), (bx, bz), (cx, cz) = self.points[index - 1], self.points[index], self.points[index + 1]
                first = math.atan2(bz - az, bx - ax)
                second = math.atan2(cz - bz, cx - bx)
                turn = abs((math.degrees(second - first) + 180.0) % 360.0 - 180.0)
                largest = max(largest, turn)
        return largest
