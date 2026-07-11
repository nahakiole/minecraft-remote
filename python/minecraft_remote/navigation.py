from __future__ import annotations

import heapq
import itertools
import math
from dataclasses import dataclass, field
from typing import Any, Iterable


Node = tuple[int, int, int]

AIR_IDS = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air"}
WATER_IDS = {"minecraft:water", "minecraft:bubble_column"}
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
PASSABLE_IDS = AIR_IDS | {
    "minecraft:short_grass",
    "minecraft:grass",
    "minecraft:tall_grass",
    "minecraft:fern",
    "minecraft:large_fern",
    "minecraft:dead_bush",
    "minecraft:vine",
    "minecraft:glow_lichen",
    "minecraft:torch",
    "minecraft:wall_torch",
    "minecraft:redstone_torch",
    "minecraft:redstone_wall_torch",
    "minecraft:tripwire",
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
    "_carpet",
    "_rail",
)
UNSAFE_SUPPORT_SUFFIXES = ("_fence", "_fence_gate", "_wall")


def is_passable(block_id: str | None) -> bool:
    """Return whether a conservative two-block-tall player can occupy a block."""

    if block_id is None or block_id in PASSABLE_IDS:
        return True
    return block_id.endswith(PASSABLE_SUFFIXES)


def horizontal_distance(node: Node, target: Node) -> float:
    return math.hypot(node[0] - target[0], node[2] - target[2])


@dataclass(slots=True)
class NavigationGrid:
    """Conservative standing-cell view built from one ``scan_blocks`` result."""

    center: Node
    radius: int
    blocks: dict[Node, str]
    max_drop: int = 1
    avoid_cliffs: bool = True
    avoid_water: bool = True
    avoid_hazards: bool = True
    avoid_caves: bool = True
    cave_penalty: float = 4.0
    cave_check_height: int = 6
    _standable_cache: dict[Node, bool] = field(default_factory=dict, init=False, repr=False)

    @classmethod
    def from_scan(
        cls,
        center: Node,
        radius: int,
        blocks: Iterable[dict[str, Any]],
        **options: Any,
    ) -> "NavigationGrid":
        block_map = {
            (int(block["x"]), int(block["y"]), int(block["z"])): str(block["id"])
            for block in blocks
        }
        return cls(center=center, radius=radius, blocks=block_map, **options)

    def contains(self, node: Node) -> bool:
        return all(abs(node[index] - self.center[index]) <= self.radius for index in range(3))

    def block_id(self, node: Node) -> str | None:
        return self.blocks.get(node)

    def _body_clear(self, node: Node) -> bool:
        block_id = self.block_id(node)
        if is_passable(block_id):
            return True
        return not self.avoid_water and block_id in WATER_IDS

    def _solid_support(self, node: Node) -> bool:
        block_id = self.block_id(node)
        if block_id is None or is_passable(block_id) or block_id in WATER_IDS or block_id in HAZARD_IDS:
            return False
        return not block_id.endswith(UNSAFE_SUPPORT_SUFFIXES)

    def _hazard_close(self, node: Node) -> bool:
        x, y, z = node
        checks = (
            (x, y, z),
            (x, y - 1, z),
            (x + 1, y, z),
            (x - 1, y, z),
            (x, y, z + 1),
            (x, y, z - 1),
        )
        return any(self.block_id(position) in HAZARD_IDS for position in checks)

    def _open_cliff_next_to(self, node: Node) -> bool:
        x, y, z = node
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            adjacent = (x + dx, y, z + dz)
            if not self.contains(adjacent):
                continue
            if not self._body_clear(adjacent) or not self._body_clear((x + dx, y + 1, z + dz)):
                continue

            safe_landing = False
            for drop in range(0, self.max_drop + 1):
                feet = (x + dx, y - drop, z + dz)
                if (
                    self.contains(feet)
                    and self._body_clear(feet)
                    and self._body_clear((feet[0], feet[1] + 1, feet[2]))
                    and self._solid_support((feet[0], feet[1] - 1, feet[2]))
                ):
                    safe_landing = True
                    break
            if not safe_landing:
                return True
        return False

    def standable(self, node: Node) -> bool:
        cached = self._standable_cache.get(node)
        if cached is not None:
            return cached

        x, y, z = node
        result = (
            self.contains(node)
            and self.contains((x, y + 1, z))
            and self.contains((x, y - 1, z))
            and self._body_clear(node)
            and self._body_clear((x, y + 1, z))
            and self._solid_support((x, y - 1, z))
            and (not self.avoid_hazards or not self._hazard_close(node))
            and (not self.avoid_cliffs or not self._open_cliff_next_to(node))
        )
        self._standable_cache[node] = result
        return result

    def roofed(self, node: Node) -> bool:
        if not self.avoid_caves:
            return False
        x, y, z = node
        for offset in range(2, self.cave_check_height + 1):
            roof = self.block_id((x, y + offset, z))
            if roof and not is_passable(roof) and not roof.endswith("_leaves"):
                return True
        return False

    def movement_cost(self, current: Node, neighbor: Node) -> float:
        vertical = neighbor[1] - current[1]
        cost = 1.0 + (0.4 if vertical > 0 else 0.15 if vertical < 0 else 0.0)
        if self.block_id(neighbor) in WATER_IDS:
            cost += 6.0
        if self.roofed(neighbor):
            cost += self.cave_penalty
        if neighbor[1] < self.center[1]:
            cost += (self.center[1] - neighbor[1]) * (0.35 if self.avoid_caves else 0.05)
        return cost

    def neighbors(self, node: Node) -> Iterable[tuple[Node, float]]:
        x, y, z = node
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for vertical in (0, 1, *range(-1, -self.max_drop - 1, -1)):
                neighbor = (x + dx, y + vertical, z + dz)
                if self.standable(neighbor):
                    yield neighbor, self.movement_cost(node, neighbor)
                    break


@dataclass(frozen=True, slots=True)
class NavigationPlan:
    """A path within the current scan and whether it reaches the final goal."""

    path: tuple[Node, ...]
    reaches_target: bool
    endpoint_distance: float


def _reconstruct(came_from: dict[Node, Node], endpoint: Node) -> list[Node]:
    path = [endpoint]
    while endpoint in came_from:
        endpoint = came_from[endpoint]
        path.append(endpoint)
    path.reverse()
    return path


def _compress(path: list[Node]) -> tuple[Node, ...]:
    if len(path) <= 2:
        return tuple(path)
    compressed = [path[0]]
    previous_direction = None
    for index in range(1, len(path)):
        previous = path[index - 1]
        current = path[index]
        direction = (
            current[0] - previous[0],
            current[1] - previous[1],
            current[2] - previous[2],
        )
        if previous_direction is not None and direction != previous_direction:
            compressed.append(previous)
        previous_direction = direction
    compressed.append(path[-1])
    return tuple(compressed)


def plan_path(
    grid: NavigationGrid,
    start: Node,
    target: Node,
    stop_distance: float,
    *,
    max_visited: int = 20_000,
) -> NavigationPlan | None:
    """Plan a safe local A* route, or the best reachable progress route."""

    counter = itertools.count()
    frontier: list[tuple[float, int, Node]] = [(horizontal_distance(start, target), next(counter), start)]
    came_from: dict[Node, Node] = {}
    costs = {start: 0.0}
    best = start
    best_score = (horizontal_distance(start, target), 0.0)
    visited = 0

    while frontier and visited < max_visited:
        _, _, current = heapq.heappop(frontier)
        visited += 1
        distance = horizontal_distance(current, target)
        score = (distance, costs[current])
        if score < best_score:
            best = current
            best_score = score
        if distance <= stop_distance:
            path = _compress(_reconstruct(came_from, current))
            return NavigationPlan(path, True, distance)

        for neighbor, move_cost in grid.neighbors(current):
            new_cost = costs[current] + move_cost
            if new_cost >= costs.get(neighbor, math.inf):
                continue
            costs[neighbor] = new_cost
            came_from[neighbor] = current
            priority = new_cost + horizontal_distance(neighbor, target)
            heapq.heappush(frontier, (priority, next(counter), neighbor))

    if best == start:
        return None
    path = _compress(_reconstruct(came_from, best))
    return NavigationPlan(path, False, horizontal_distance(best, target))
