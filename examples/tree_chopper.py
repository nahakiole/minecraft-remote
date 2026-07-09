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


def scan_tree_blocks(mc: MinecraftRemote, radius: int) -> list[dict]:
    tree_blocks = [block for block in mc.scan_blocks(radius=radius) if block["id"] in TREE_BLOCKS]
    tree_blocks.sort(key=lambda block: block["distance"])
    return tree_blocks


def block_key(block: dict) -> tuple[int, int, int]:
    return (int(block["x"]), int(block["y"]), int(block["z"]))


def same_block(left: dict | None, right: dict) -> bool:
    return (
        left is not None
        and left.get("x") == right["x"]
        and left.get("y") == right["y"]
        and left.get("z") == right["z"]
    )


def looking_at_tree_block(state: dict) -> dict | None:
    looking_at = state.get("looking_at", {})
    if looking_at.get("type") != "block" or looking_at.get("id") not in TREE_BLOCKS:
        return None
    return {
        "id": looking_at["id"],
        "x": looking_at["x"],
        "y": looking_at["y"],
        "z": looking_at["z"],
    }


def horizontal_distance_to_block(state: dict, block: dict) -> float:
    position = state["position"]
    return math.hypot(
        float(position["x"]) - (float(block["x"]) + 0.5),
        float(position["z"]) - (float(block["z"]) + 0.5),
    )


def is_looking_at_target(state: dict, target: dict) -> bool:
    return same_block(looking_at_tree_block(state), target)


def block_still_present(mc: MinecraftRemote, target: dict, radius: int) -> bool:
    target_key = block_key(target)
    return any(block_key(block) == target_key and block["id"] in TREE_BLOCKS for block in scan_tree_blocks(mc, radius))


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


def visible_tree_block(
    mc: MinecraftRemote,
    candidates: list[dict],
    failed_targets: set[tuple[int, int, int]],
    look_seconds: float = 0.18,
) -> dict | None:
    for candidate in candidates:
        if block_key(candidate) in failed_targets:
            continue
        mc.look_at(candidate["x"], candidate["y"], candidate["z"], seconds=look_seconds)
        visible = looking_at_tree_block(mc.state())
        if visible is not None and block_key(visible) not in failed_targets:
            return visible
    return None


def mine_tree_block(
    mc: MinecraftRemote,
    target: dict,
    radius: int,
    timeout: float,
    poll_seconds: float,
    confirm_seconds: float,
) -> bool:
    mc.look_at(target["x"], target["y"], target["z"], seconds=0.25)
    deadline = time.monotonic() + timeout
    next_scan = 0.0

    mc.key("attack", True, blocking=False)
    try:
        mc.attack()
    except MinecraftRemoteError:
        pass

    try:
        while time.monotonic() < deadline:
            now = time.monotonic()
            state = mc.state()
            if now >= next_scan:
                if not block_still_present(mc, target, radius):
                    return True
                next_scan = now + confirm_seconds

            if is_looking_at_target(state, target):
                pass
            elif not block_still_present(mc, target, radius):
                return True
            else:
                mc.look_at(target["x"], target["y"], target["z"], seconds=0.1)
            time.sleep(poll_seconds)
    finally:
        mc.release("attack")

    return not block_still_present(mc, target, radius)


parser = argparse.ArgumentParser()
parser.add_argument("--radius", type=int, default=16)
parser.add_argument("--reach-distance", type=float, default=4.0)
parser.add_argument("--walk-stop-distance", type=float, default=2.5)
parser.add_argument("--walk-timeout", type=float, default=12.0)
parser.add_argument("--mine-timeout", type=float, default=12.0)
parser.add_argument("--poll-seconds", type=float, default=0.1)
parser.add_argument("--confirm-seconds", type=float, default=0.35)
parser.add_argument("--max-logs", type=int, default=96)
parser.add_argument("--target-candidates", type=int, default=12)
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.focus()
    chopped = 0
    failed_targets: set[tuple[int, int, int]] = set()
    last_failure: str | None = None

    while chopped < args.max_logs:
        all_candidates = scan_tree_blocks(mc, args.radius)
        if not all_candidates:
            mc.release_all()
            print(f"No tree wood blocks found nearby. Chopped {chopped} block(s).")
            break

        candidates = [block for block in all_candidates if block_key(block) not in failed_targets]
        if not candidates:
            mc.release_all()
            raise MinecraftRemoteError(
                f"Could not mine {len(all_candidates)} remaining tree wood block(s). Last failure: {last_failure}"
            )

        nearest = candidates[0]
        walk_toward_target(
            mc,
            nearest,
            stop_distance=args.walk_stop_distance,
            reach_distance=args.reach_distance,
            timeout=args.walk_timeout,
        )

        candidates = [
            block for block in scan_tree_blocks(mc, args.radius)
            if block_key(block) not in failed_targets
        ]
        target = visible_tree_block(mc, candidates[:args.target_candidates], failed_targets)
        if target is None:
            skipped = candidates[:args.target_candidates]
            failed_targets.update(block_key(block) for block in skipped)
            last_failure = "could not get a visible tree wood block under the crosshair"
            continue

        mc.chat(f'Chopping {target["id"]} at {target["x"]} {target["y"]} {target["z"]}')
        mined = mine_tree_block(
            mc,
            target,
            radius=args.radius,
            timeout=args.mine_timeout,
            poll_seconds=args.poll_seconds,
            confirm_seconds=args.confirm_seconds,
        )
        if not mined:
            failed_targets.add(block_key(target))
            last_failure = f'Timed out mining {target["id"]} at {target["x"]} {target["y"]} {target["z"]}'
            continue

        chopped += 1
        failed_targets.clear()
    else:
        mc.release_all()
        print(f"Stopped after --max-logs={args.max_logs}. Increase the limit if the tree is still not gone.")
