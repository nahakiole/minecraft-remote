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
    checked_state(mc)
    tree_blocks = [block for block in mc.scan_blocks(radius=radius) if block["id"] in TREE_BLOCKS]
    tree_blocks.sort(key=lambda block: block["distance"])
    return tree_blocks


def is_paused(state: dict) -> bool:
    return bool(state.get("pause_screen") or (state.get("paused") and state.get("screen")))


def stop_if_paused(mc: MinecraftRemote, state: dict) -> None:
    if not is_paused(state):
        return
    mc.release_all()
    print("Minecraft pause menu opened. Stopping tree chopper.")
    raise SystemExit(0)


def checked_state(mc: MinecraftRemote) -> dict:
    state = mc.state()
    stop_if_paused(mc, state)
    return state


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
    force: bool = False,
) -> None:
    distance = horizontal_distance_to_block(checked_state(mc), target)
    if not force and distance <= reach_distance:
        return

    mc.walk_to_block(
        target["x"],
        target["y"],
        target["z"],
        stop_distance=stop_distance,
        timeout=timeout,
    )


def aim_points_for_block(mc: MinecraftRemote, block: dict) -> list[tuple[float, float, float]]:
    position = checked_state(mc)["position"]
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


def look_for_tree_block(
    mc: MinecraftRemote,
    block: dict,
    failed_targets: set[tuple[int, int, int]],
    look_seconds: float,
    settle_seconds: float,
    poll_seconds: float,
) -> dict | None:
    for point in aim_points_for_block(mc, block):
        mc.look_at(point[0], point[1], point[2], seconds=look_seconds, center=False)
        deadline = time.monotonic() + settle_seconds
        while True:
            visible = looking_at_tree_block(checked_state(mc))
            if visible is not None and block_key(visible) not in failed_targets:
                return visible
            if time.monotonic() >= deadline:
                break
            time.sleep(poll_seconds)
    return None


def visible_tree_block(
    mc: MinecraftRemote,
    candidates: list[dict],
    failed_targets: set[tuple[int, int, int]],
    look_seconds: float,
    settle_seconds: float,
    poll_seconds: float,
) -> dict | None:
    for candidate in candidates:
        if block_key(candidate) in failed_targets:
            continue
        visible = look_for_tree_block(
            mc,
            candidate,
            failed_targets=failed_targets,
            look_seconds=look_seconds,
            settle_seconds=settle_seconds,
            poll_seconds=poll_seconds,
        )
        if visible is not None:
            return visible
    return None


def mine_tree_block(
    mc: MinecraftRemote,
    target: dict,
    radius: int,
    timeout: float,
    poll_seconds: float,
    confirm_seconds: float,
    look_seconds: float,
    settle_seconds: float,
) -> bool:
    deadline = time.monotonic() + timeout
    next_scan = 0.0

    if look_for_tree_block(
        mc,
        target,
        failed_targets=set(),
        look_seconds=look_seconds,
        settle_seconds=settle_seconds,
        poll_seconds=poll_seconds,
    ) is None:
        return False

    mc.key("attack", True, blocking=False)
    try:
        mc.attack()
    except MinecraftRemoteError:
        pass

    try:
        while time.monotonic() < deadline:
            now = time.monotonic()
            state = checked_state(mc)
            if now >= next_scan:
                if not block_still_present(mc, target, radius):
                    return True
                next_scan = now + confirm_seconds

            if is_looking_at_target(state, target):
                pass
            elif not block_still_present(mc, target, radius):
                return True
            else:
                look_for_tree_block(
                    mc,
                    target,
                    failed_targets=set(),
                    look_seconds=0.1,
                    settle_seconds=settle_seconds,
                    poll_seconds=poll_seconds,
                )
            time.sleep(poll_seconds)
    finally:
        mc.release_all()

    return not block_still_present(mc, target, radius)


parser = argparse.ArgumentParser()
parser.add_argument("--radius", type=int, default=16)
parser.add_argument("--reach-distance", type=float, default=4.0)
parser.add_argument("--walk-stop-distance", type=float, default=2.5)
parser.add_argument("--walk-timeout", type=float, default=12.0)
parser.add_argument("--mine-timeout", type=float, default=12.0)
parser.add_argument("--poll-seconds", type=float, default=0.1)
parser.add_argument("--confirm-seconds", type=float, default=0.35)
parser.add_argument("--aim-seconds", type=float, default=0.25)
parser.add_argument("--aim-settle-seconds", type=float, default=0.2)
parser.add_argument("--max-logs", type=int, default=96)
parser.add_argument("--target-candidates", type=int, default=12)
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.focus()
    chopped = 0
    failed_targets: set[tuple[int, int, int]] = set()
    last_failure: str | None = None

    try:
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
            if not candidates:
                failed_targets.clear()
                continue

            target = visible_tree_block(
                mc,
                candidates[:args.target_candidates],
                failed_targets,
                look_seconds=args.aim_seconds,
                settle_seconds=args.aim_settle_seconds,
                poll_seconds=args.poll_seconds,
            )
            if target is None:
                nearest = candidates[0]
                walk_toward_target(
                    mc,
                    nearest,
                    stop_distance=args.walk_stop_distance,
                    reach_distance=args.reach_distance,
                    timeout=args.walk_timeout,
                    force=True,
                )
                target = look_for_tree_block(
                    mc,
                    nearest,
                    failed_targets=failed_targets,
                    look_seconds=args.aim_seconds,
                    settle_seconds=args.aim_settle_seconds,
                    poll_seconds=args.poll_seconds,
                )
                if target is None:
                    failed_targets.add(block_key(nearest))
                    last_failure = "could not get a visible tree wood block under the crosshair"
                    continue

            confirmed = look_for_tree_block(
                mc,
                target,
                failed_targets=failed_targets,
                look_seconds=args.aim_seconds,
                settle_seconds=args.aim_settle_seconds,
                poll_seconds=args.poll_seconds,
            )
            if confirmed is None:
                failed_targets.add(block_key(target))
                last_failure = "lost visible tree wood block before mining"
                continue
            target = confirmed

            mc.chat(f'Chopping {target["id"]} at {target["x"]} {target["y"]} {target["z"]}')
            mined = mine_tree_block(
                mc,
                target,
                radius=args.radius,
                timeout=args.mine_timeout,
                poll_seconds=args.poll_seconds,
                confirm_seconds=args.confirm_seconds,
                look_seconds=args.aim_seconds,
                settle_seconds=args.aim_settle_seconds,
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
    except MinecraftRemoteError as error:
        if "Game is paused" not in str(error):
            raise
        mc.release_all()
        print("Minecraft pause menu opened. Stopping tree chopper.")
