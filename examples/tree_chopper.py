import argparse
import math
import time

from minecraft_remote import MinecraftRemote, MinecraftRemoteError


WOOD_TYPES = {
    "oak",
    "birch",
    "spruce",
    "jungle",
    "acacia",
    "dark_oak",
    "mangrove",
    "cherry",
}

TREE_BLOCKS = {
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


def nearest_tree_block(mc: MinecraftRemote, radius: int) -> dict | None:
    tree_blocks = [block for block in mc.scan_blocks(radius=radius) if block["id"] in TREE_BLOCKS]
    tree_blocks.sort(key=lambda block: block["distance"])
    return tree_blocks[0] if tree_blocks else None


def horizontal_distance_to_block(state: dict, block: dict) -> float:
    position = state["position"]
    return math.hypot(
        float(position["x"]) - (float(block["x"]) + 0.5),
        float(position["z"]) - (float(block["z"]) + 0.5),
    )


def is_looking_at_target(state: dict, target: dict) -> bool:
    looking_at = state.get("looking_at", {})
    return (
        looking_at.get("type") == "block"
        and looking_at.get("x") == target["x"]
        and looking_at.get("y") == target["y"]
        and looking_at.get("z") == target["z"]
        and looking_at.get("id") in TREE_BLOCKS
    )


def walk_toward_target(
    mc: MinecraftRemote,
    target: dict,
    stop_distance: float,
    reach_distance: float,
    timeout: float,
) -> None:
    distance = horizontal_distance_to_block(mc.state(), target)
    if distance <= reach_distance:
        return

    mc.walk_to_block(
        target["x"],
        target["y"],
        target["z"],
        stop_distance=stop_distance,
        timeout=timeout,
    )


def mine_log(mc: MinecraftRemote, target: dict, timeout: float, poll_seconds: float) -> bool:
    mc.look_at(target["x"], target["y"], target["z"], seconds=0.25)
    deadline = time.monotonic() + timeout
    seen_target = False

    mc.key("attack", True, blocking=False)
    try:
        while time.monotonic() < deadline:
            state = mc.state()
            if is_looking_at_target(state, target):
                seen_target = True
            elif seen_target:
                return True
            else:
                mc.look_at(target["x"], target["y"], target["z"], seconds=0.1)
            time.sleep(poll_seconds)
    finally:
        mc.release("attack")

    return False


parser = argparse.ArgumentParser()
parser.add_argument("--radius", type=int, default=16)
parser.add_argument("--reach-distance", type=float, default=4.0)
parser.add_argument("--walk-stop-distance", type=float, default=2.5)
parser.add_argument("--walk-timeout", type=float, default=12.0)
parser.add_argument("--mine-timeout", type=float, default=12.0)
parser.add_argument("--poll-seconds", type=float, default=0.1)
parser.add_argument("--max-logs", type=int, default=96)
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.focus()
    chopped = 0

    while chopped < args.max_logs:
        target = nearest_tree_block(mc, args.radius)
        if target is None:
            mc.release_all()
            print(f"No tree wood blocks found nearby. Chopped {chopped} block(s).")
            break

        walk_toward_target(
            mc,
            target,
            stop_distance=args.walk_stop_distance,
            reach_distance=args.reach_distance,
            timeout=args.walk_timeout,
        )
        mc.chat(f'Chopping {target["id"]} at {target["x"]} {target["y"]} {target["z"]}')
        mined = mine_log(mc, target, timeout=args.mine_timeout, poll_seconds=args.poll_seconds)
        if not mined:
            raise MinecraftRemoteError(
                f'Timed out mining {target["id"]} at {target["x"]} {target["y"]} {target["z"]}'
            )
        chopped += 1
    else:
        mc.release_all()
        print(f"Stopped after --max-logs={args.max_logs}. Increase the limit if the tree is still not gone.")
