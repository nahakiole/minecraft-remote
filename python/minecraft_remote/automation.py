from __future__ import annotations

import contextlib
import math
import time
from collections.abc import Iterator
from pathlib import Path
from typing import TextIO

from .client import MinecraftRemote, MinecraftRemoteError


WOOD_TYPES = {
    "oak",
    "birch",
    "spruce",
    "jungle",
    "acacia",
    "dark_oak",
    "mangrove",
    "cherry",
    "pale_oak",
}

LEAF_TYPES = WOOD_TYPES | {"azalea", "flowering_azalea"}

WOOD_BLOCKS = {
    f"minecraft:{wood_type}_{suffix}"
    for wood_type in WOOD_TYPES
    for suffix in ("log", "wood")
} | {
    f"minecraft:stripped_{wood_type}_{suffix}"
    for wood_type in WOOD_TYPES
    for suffix in ("log", "wood")
} | {
    "minecraft:crimson_stem",
    "minecraft:crimson_hyphae",
    "minecraft:stripped_crimson_stem",
    "minecraft:stripped_crimson_hyphae",
    "minecraft:warped_stem",
    "minecraft:warped_hyphae",
    "minecraft:stripped_warped_stem",
    "minecraft:stripped_warped_hyphae",
}

LEAF_BLOCKS = {
    f"minecraft:{leaf_type}_leaves"
    for leaf_type in LEAF_TYPES
} | {
    "minecraft:mangrove_roots",
    "minecraft:muddy_mangrove_roots",
    "minecraft:nether_wart_block",
    "minecraft:warped_wart_block",
}

CLEARABLE_BLOCKS = LEAF_BLOCKS
MAX_LEAVES_TO_CLEAR = 12

NEIGHBOR_OFFSETS = [
    (dx, dy, dz)
    for dx in (-1, 0, 1)
    for dy in (-1, 0, 1)
    for dz in (-1, 0, 1)
    if dx != 0 or dy != 0 or dz != 0
]

LOG_HANDLE: TextIO | None = None


@contextlib.contextmanager
def log_to(path: str | None) -> Iterator[None]:
    global LOG_HANDLE
    previous = LOG_HANDLE
    if path is None:
        try:
            LOG_HANDLE = None
            yield
        finally:
            LOG_HANDLE = previous
        return

    with Path(path).open("w", encoding="utf-8") as file:
        LOG_HANDLE = file
        log(f"writing log to {path}")
        try:
            yield
        finally:
            LOG_HANDLE = previous


def log(message: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {message}"
    print(line, flush=True)
    if LOG_HANDLE is not None:
        LOG_HANDLE.write(line + "\n")
        LOG_HANDLE.flush()


def resume_game(mc: MinecraftRemote) -> None:
    deadline = time.monotonic() + 3.0
    while True:
        mc.focus()
        state = mc.state()
        log(f"game state paused={state.get('paused')} screen={state.get('screen')}")
        if not state.get("pause_screen"):
            return
        if time.monotonic() >= deadline:
            raise MinecraftRemoteError("Open Minecraft and close the pause menu, then run the script again.")
        time.sleep(0.1)


def check_stop(mc: MinecraftRemote) -> dict:
    state = mc.state()
    if state.get("pause_screen"):
        mc.release_all()
        log("pause menu opened; stopping")
        raise SystemExit(0)
    return state


def block_key(block: dict) -> tuple[int, int, int]:
    return (int(block["x"]), int(block["y"]), int(block["z"]))


def describe(block: dict) -> str:
    return f'{block["id"]} at {block["x"]} {block["y"]} {block["z"]}'


def find_tree(mc: MinecraftRemote, radius: int = 16, skipped: set[tuple[int, int, int]] | None = None) -> list[dict]:
    skipped = skipped or set()
    wood_blocks = [
        block
        for block in mc.scan_blocks(radius=radius)
        if block["id"] in WOOD_BLOCKS and block_key(block) not in skipped
    ]
    wood_blocks.sort(key=lambda block: block["distance"])
    trees = connected_clusters(wood_blocks)
    if not trees:
        return []
    log(f"found tree with {len(trees[0])} wood block(s), nearest {describe(trees[0][0])}")
    return trees[0]


def chop_one_wood(
    mc: MinecraftRemote,
    tree: list[dict],
    radius: int = 16,
    skipped: set[tuple[int, int, int]] | None = None,
) -> dict | None:
    skipped = skipped or set()
    tree_keys = {block_key(block) for block in tree}

    for wood in tree:
        if block_key(wood) in skipped:
            continue
        if not walk_near(mc, wood, radius=radius):
            skipped.add(block_key(wood))
            continue

        visible_wood = look_for_wood(mc, wood, tree_keys, skipped, radius)
        if visible_wood is None:
            skipped.add(block_key(wood))
            continue

        if mine_block(mc, visible_wood, WOOD_BLOCKS, radius=radius, timeout=6.0):
            return visible_wood
        skipped.add(block_key(visible_wood))

    return None


def collect_drops(mc: MinecraftRemote, block: dict) -> None:
    log(f"collect drops near {describe(block)}")
    try:
        mc.walk_to_block(block["x"], block["y"], block["z"], stop_distance=1.0, timeout=3.0)
    except MinecraftRemoteError as error:
        log(f"could not walk to drops: {error}")
    finally:
        mc.release_all()


def connected_clusters(blocks: list[dict]) -> list[list[dict]]:
    by_key = {block_key(block): block for block in blocks}
    unseen = set(by_key)
    clusters = []

    while unseen:
        start = min(unseen, key=lambda key: by_key[key]["distance"])
        stack = [start]
        keys = {start}
        unseen.remove(start)

        while stack:
            x, y, z = stack.pop()
            for dx, dy, dz in NEIGHBOR_OFFSETS:
                neighbor = (x + dx, y + dy, z + dz)
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    keys.add(neighbor)
                    stack.append(neighbor)

        cluster = [by_key[key] for key in keys]
        cluster.sort(key=lambda block: block["distance"])
        clusters.append(cluster)

    clusters.sort(key=lambda cluster: cluster[0]["distance"])
    return clusters


def walk_near(mc: MinecraftRemote, block: dict, radius: int) -> bool:
    distance = horizontal_distance(check_stop(mc)["position"], block)
    if distance <= 4.0:
        return True

    log(f"walk to {describe(block)}")
    try:
        mc.walk_to_block(block["x"], block["y"], block["z"], stop_distance=2.5, timeout=5.0)
        return True
    except MinecraftRemoteError as error:
        mc.release_all()
        log(f"walk blocked near {describe(block)}: {error}")

    if clear_leaves_toward(mc, block, radius=radius):
        log(f"retry walk to {describe(block)} after clearing leaves")
        try:
            mc.walk_to_block(block["x"], block["y"], block["z"], stop_distance=2.5, timeout=5.0)
            return True
        except MinecraftRemoteError as error:
            log(f"cannot reach {describe(block)}: {error}")

    mc.release_all()
    return False


def look_for_wood(
    mc: MinecraftRemote,
    wood: dict,
    tree_keys: set[tuple[int, int, int]],
    skipped: set[tuple[int, int, int]],
    radius: int,
) -> dict | None:
    cleared = 0

    while cleared < MAX_LEAVES_TO_CLEAR:
        for point in aim_points(mc, wood):
            mc.look_at(*point, seconds=0.2, center=False)
            state = check_stop(mc)
            visible_wood = looking_at(state, WOOD_BLOCKS)
            if (
                visible_wood is not None
                and block_key(visible_wood) in tree_keys
                and block_key(visible_wood) not in skipped
            ):
                log(f"target {describe(visible_wood)}")
                return visible_wood

            leaf = looking_at(state, CLEARABLE_BLOCKS)
            if leaf is not None and mine_block(mc, leaf, CLEARABLE_BLOCKS, radius=radius, timeout=2.0):
                cleared += 1
                log(f"cleared {describe(leaf)} near {describe(wood)}")
                break
        else:
            return None

    log(f"too many leaves block {describe(wood)}")
    return None


def clear_leaves_toward(mc: MinecraftRemote, block: dict, radius: int) -> bool:
    for point in aim_points(mc, block):
        mc.look_at(*point, seconds=0.2, center=False)
        leaf = looking_at(check_stop(mc), CLEARABLE_BLOCKS)
        if leaf is None:
            continue
        if mine_block(mc, leaf, CLEARABLE_BLOCKS, radius=radius, timeout=2.0):
            log(f"cleared {describe(leaf)} while walking to {describe(block)}")
            return True
    return False


def mine_block(mc: MinecraftRemote, block: dict, allowed_ids: set[str], radius: int, timeout: float) -> bool:
    log(f"mine {describe(block)}")
    mc.key("attack", True, blocking=False)
    try:
        mc.attack()
    except MinecraftRemoteError:
        pass

    deadline = time.monotonic() + timeout
    try:
        while time.monotonic() < deadline:
            check_stop(mc)
            if not block_exists(mc, block, allowed_ids, radius):
                log(f"mined {describe(block)}")
                return True
            time.sleep(0.15)
    finally:
        mc.release_all()

    log(f"gave up mining {describe(block)}")
    return False


def block_exists(mc: MinecraftRemote, target: dict, allowed_ids: set[str], radius: int) -> bool:
    target_key = block_key(target)
    return any(
        block_key(block) == target_key and block["id"] in allowed_ids
        for block in mc.scan_blocks(radius=radius)
    )


def looking_at(state: dict, allowed_ids: set[str]) -> dict | None:
    block = state.get("looking_at", {})
    if block.get("type") != "block" or block.get("id") not in allowed_ids:
        return None
    return {"id": block["id"], "x": block["x"], "y": block["y"], "z": block["z"]}


def aim_points(mc: MinecraftRemote, block: dict) -> list[tuple[float, float, float]]:
    position = check_stop(mc)["position"]
    center_x = float(block["x"]) + 0.5
    center_y = float(block["y"]) + 0.5
    center_z = float(block["z"]) + 0.5
    side_x = center_x + (0.49 if float(position["x"]) >= center_x else -0.49)
    side_z = center_z + (0.49 if float(position["z"]) >= center_z else -0.49)
    return [
        (center_x, center_y, center_z),
        (side_x, center_y, center_z),
        (center_x, center_y, side_z),
        (center_x, float(block["y"]) + 0.25, center_z),
        (center_x, float(block["y"]) + 0.75, center_z),
    ]


def horizontal_distance(position: dict, block: dict) -> float:
    return math.hypot(
        float(position["x"]) - (float(block["x"]) + 0.5),
        float(position["z"]) - (float(block["z"]) + 0.5),
    )
