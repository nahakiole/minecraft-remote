import argparse
import math
import time

from minecraft_remote import MinecraftRemote, MinecraftRemoteError


LOG_HANDLE = None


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

LEAF_TYPES = WOOD_TYPES | {
    "azalea",
    "flowering_azalea",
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


NEIGHBOR_OFFSETS = [
    (dx, dy, dz)
    for dx in (-1, 0, 1)
    for dy in (-1, 0, 1)
    for dz in (-1, 0, 1)
    if dx != 0 or dy != 0 or dz != 0
]


def log(message: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {message}"
    print(line, flush=True)
    if LOG_HANDLE is not None:
        LOG_HANDLE.write(line + "\n")
        LOG_HANDLE.flush()


def scan_matching_blocks(mc: MinecraftRemote, radius: int, block_ids: set[str], label: str) -> list[dict]:
    checked_state(mc)
    blocks = [block for block in mc.scan_blocks(radius=radius) if block["id"] in block_ids]
    blocks.sort(key=lambda block: block["distance"])
    log(f"scan radius={radius} {label}={len(blocks)}")
    return blocks


def scan_tree_blocks(mc: MinecraftRemote, radius: int) -> list[dict]:
    return scan_matching_blocks(mc, radius, TREE_BLOCKS, "wood_blocks")


def is_paused(state: dict) -> bool:
    return bool(state.get("pause_screen"))


def stop_if_paused(mc: MinecraftRemote, state: dict) -> None:
    if not is_paused(state):
        return
    mc.release_all()
    log("Minecraft pause menu opened. Stopping tree chopper.")
    raise SystemExit(0)


def checked_state(mc: MinecraftRemote) -> dict:
    state = mc.state()
    stop_if_paused(mc, state)
    return state


def state_summary(state: dict) -> str:
    return (
        f"paused={state.get('paused')} pause_screen={state.get('pause_screen')} "
        f"screen={state.get('screen')} title={state.get('screen_title')}"
    )


def resume_game(mc: MinecraftRemote, timeout: float = 3.0, poll_seconds: float = 0.1) -> None:
    deadline = time.monotonic() + timeout
    attempt = 0

    while True:
        attempt += 1
        focus_result = mc.focus()
        state = mc.state()
        log(f"startup focus attempt={attempt} focus={focus_result} state={state_summary(state)}")
        if not is_paused(state):
            return
        if time.monotonic() >= deadline:
            raise MinecraftRemoteError(
                "Could not close the Minecraft pause menu at startup. "
                "Click Back to Game or press Escape, then run the script again."
            )
        time.sleep(poll_seconds)


def block_key(block: dict) -> tuple[int, int, int]:
    return (int(block["x"]), int(block["y"]), int(block["z"]))


def block_label(block: dict) -> str:
    return f'{block["id"]} at {block["x"]} {block["y"]} {block["z"]}'


def connected_tree_clusters(blocks: list[dict]) -> list[list[dict]]:
    by_key = {block_key(block): block for block in blocks}
    unseen = set(by_key)
    clusters = []

    while unseen:
        start = min(unseen, key=lambda key: by_key[key]["distance"])
        stack = [start]
        keys = set()
        unseen.remove(start)

        while stack:
            current = stack.pop()
            keys.add(current)
            for dx, dy, dz in NEIGHBOR_OFFSETS:
                neighbor = (current[0] + dx, current[1] + dy, current[2] + dz)
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)

        cluster = [by_key[key] for key in keys]
        cluster.sort(key=lambda block: block["distance"])
        clusters.append(cluster)

    clusters.sort(key=lambda cluster: cluster[0]["distance"])
    return clusters


def choose_tree_cluster(
    blocks: list[dict],
    current_tree_keys: set[tuple[int, int, int]] | None,
) -> tuple[list[dict] | None, set[tuple[int, int, int]] | None]:
    clusters = connected_tree_clusters(blocks)
    if not clusters:
        return None, None

    if current_tree_keys:
        for cluster in clusters:
            keys = {block_key(block) for block in cluster}
            if keys & current_tree_keys:
                return cluster, keys

    cluster = clusters[0]
    return cluster, {block_key(block) for block in cluster}


def same_block(left: dict | None, right: dict) -> bool:
    return (
        left is not None
        and left.get("x") == right["x"]
        and left.get("y") == right["y"]
        and left.get("z") == right["z"]
    )


def looking_at_tree_block(state: dict) -> dict | None:
    return looking_at_block(state, TREE_BLOCKS)


def looking_at_clearable_block(state: dict) -> dict | None:
    return looking_at_block(state, CLEARABLE_BLOCKS)


def looking_at_block(state: dict, block_ids: set[str]) -> dict | None:
    looking_at = state.get("looking_at", {})
    if looking_at.get("type") != "block" or looking_at.get("id") not in block_ids:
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
    return block_still_present_with_ids(mc, target, radius, TREE_BLOCKS)


def block_still_present_with_ids(mc: MinecraftRemote, target: dict, radius: int, block_ids: set[str]) -> bool:
    target_key = block_key(target)
    return any(
        block_key(block) == target_key and block["id"] in block_ids
        for block in scan_matching_blocks(mc, radius, block_ids, "matching_blocks")
    )


def walk_toward_target(
    mc: MinecraftRemote,
    target: dict,
    stop_distance: float,
    reach_distance: float,
    timeout: float,
    force: bool = False,
) -> bool:
    distance = horizontal_distance_to_block(checked_state(mc), target)
    if not force and distance <= reach_distance:
        log(f"walk skip target={block_label(target)} distance={distance:.2f}")
        return True

    log(f"walk target={block_label(target)} distance={distance:.2f} force={force}")
    try:
        mc.walk_to_block(
            target["x"],
            target["y"],
            target["z"],
            stop_distance=stop_distance,
            timeout=timeout,
        )
        return True
    except MinecraftRemoteError as error:
        log(f"walk blocked target={block_label(target)} error={error}")
        move_around_target(mc, target)
        try:
            mc.walk_to_block(
                target["x"],
                target["y"],
                target["z"],
                stop_distance=stop_distance,
                timeout=timeout,
            )
            return True
        except MinecraftRemoteError as retry_error:
            log(f"walk unreachable target={block_label(target)} error={retry_error}")
            mc.release_all()
            return False


def move_around_target(mc: MinecraftRemote, target: dict) -> None:
    log(f"move around target={block_label(target)}")
    mc.look_at(target["x"], target["y"], target["z"], seconds=0.15)
    for key in ("left", "right", "back"):
        mc.key("jump", True, seconds=0.2, blocking=False)
        mc.press(key, seconds=0.45)
        mc.release_all()
        time.sleep(0.05)


def collect_drops_near_block(mc: MinecraftRemote, block: dict, stop_distance: float, timeout: float) -> None:
    log(f"collect drops near={block_label(block)}")
    try:
        mc.walk_to_block(
            block["x"],
            block["y"],
            block["z"],
            stop_distance=stop_distance,
            timeout=timeout,
        )
        log(f"collect reached near={block_label(block)}")
    except MinecraftRemoteError as error:
        log(f"collect skipped near={block_label(block)} error={error}")
    finally:
        mc.release_all()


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
    allowed_targets: set[tuple[int, int, int]] | None,
    look_seconds: float,
    settle_seconds: float,
    poll_seconds: float,
    clear_obstructions: bool,
    radius: int,
    mine_timeout: float,
    confirm_seconds: float,
) -> dict | None:
    cleared = 0
    max_clears = 4 if clear_obstructions else 0

    while True:
        for point in aim_points_for_block(mc, block):
            mc.look_at(point[0], point[1], point[2], seconds=look_seconds, center=False)
            deadline = time.monotonic() + settle_seconds
            while True:
                state = checked_state(mc)
                visible = looking_at_tree_block(state)
                if (
                    visible is not None
                    and block_key(visible) not in failed_targets
                    and (allowed_targets is None or block_key(visible) in allowed_targets)
                ):
                    log(f"visible target={block_label(visible)} aimed_from={block_label(block)}")
                    return visible

                obstruction = looking_at_clearable_block(state)
                if obstruction is not None and cleared < max_clears:
                    log(f"clear obstruction={block_label(obstruction)} aimed_from={block_label(block)}")
                    if mine_block(
                        mc,
                        obstruction,
                        block_ids=CLEARABLE_BLOCKS,
                        radius=radius,
                        timeout=min(3.0, mine_timeout),
                        poll_seconds=poll_seconds,
                        confirm_seconds=confirm_seconds,
                        require_visible=False,
                    ):
                        cleared += 1
                        break

                if time.monotonic() >= deadline:
                    break
                time.sleep(poll_seconds)
            else:
                continue
            if cleared and cleared < max_clears:
                break
        else:
            log(f"not visible target={block_label(block)}")
            return None

        if cleared >= max_clears:
            log(f"obstruction clear limit reached target={block_label(block)}")
            return None

        continue


def visible_tree_block(
    mc: MinecraftRemote,
    candidates: list[dict],
    failed_targets: set[tuple[int, int, int]],
    allowed_targets: set[tuple[int, int, int]],
    look_seconds: float,
    settle_seconds: float,
    poll_seconds: float,
    radius: int,
    mine_timeout: float,
    confirm_seconds: float,
) -> dict | None:
    for candidate in candidates:
        if block_key(candidate) in failed_targets:
            continue
        visible = look_for_tree_block(
            mc,
            candidate,
            failed_targets=failed_targets,
            allowed_targets=allowed_targets,
            look_seconds=look_seconds,
            settle_seconds=settle_seconds,
            poll_seconds=poll_seconds,
            clear_obstructions=True,
            radius=radius,
            mine_timeout=mine_timeout,
            confirm_seconds=confirm_seconds,
        )
        if visible is not None:
            return visible
    return None


def mine_block(
    mc: MinecraftRemote,
    target: dict,
    block_ids: set[str],
    radius: int,
    timeout: float,
    poll_seconds: float,
    confirm_seconds: float,
    require_visible: bool,
) -> bool:
    deadline = time.monotonic() + timeout
    next_scan = 0.0

    if require_visible:
        visible = looking_at_block(checked_state(mc), block_ids)
        if visible is None or not same_block(visible, target):
            log(f"mine abort target not visible target={block_label(target)}")
            return False

    log(f"mine start target={block_label(target)}")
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
                if not block_still_present_with_ids(mc, target, radius, block_ids):
                    log(f"mine success target gone target={block_label(target)}")
                    return True
                next_scan = now + confirm_seconds

            visible = looking_at_block(state, block_ids)
            if visible is not None and same_block(visible, target):
                pass
            elif not block_still_present_with_ids(mc, target, radius, block_ids):
                log(f"mine success target gone after look miss target={block_label(target)}")
                return True
            time.sleep(poll_seconds)
    finally:
        mc.release_all()

    mined = not block_still_present_with_ids(mc, target, radius, block_ids)
    log(f"mine done target={block_label(target)} mined={mined}")
    return mined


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
    if look_for_tree_block(
        mc,
        target,
        failed_targets=set(),
        allowed_targets={block_key(target)},
        look_seconds=look_seconds,
        settle_seconds=settle_seconds,
        poll_seconds=poll_seconds,
        clear_obstructions=True,
        radius=radius,
        mine_timeout=timeout,
        confirm_seconds=confirm_seconds,
    ) is None:
        log(f"mine abort target not visible target={block_label(target)}")
        return False

    return mine_block(
        mc,
        target,
        block_ids=TREE_BLOCKS,
        radius=radius,
        timeout=timeout,
        poll_seconds=poll_seconds,
        confirm_seconds=confirm_seconds,
        require_visible=True,
    )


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
parser.add_argument("--collect-drops", action=argparse.BooleanOptionalAction, default=True)
parser.add_argument("--collect-stop-distance", type=float, default=1.0)
parser.add_argument("--collect-timeout", type=float, default=4.0)
parser.add_argument("--log-file", default="tree_chopper.log")
args = parser.parse_args()

if args.log_file:
    LOG_HANDLE = open(args.log_file, "w", encoding="utf-8")
    log(f"writing log to {args.log_file}")

with MinecraftRemote() as mc:
    resume_game(mc)
    chopped = 0
    current_tree_keys: set[tuple[int, int, int]] | None = None
    failed_targets: set[tuple[int, int, int]] = set()
    last_failure: str | None = None

    try:
        while chopped < args.max_logs:
            all_candidates = scan_tree_blocks(mc, args.radius)
            if not all_candidates:
                mc.release_all()
                log(f"No tree wood blocks found nearby. Chopped {chopped} block(s).")
                break

            tree_cluster, current_tree_keys = choose_tree_cluster(all_candidates, current_tree_keys)
            if tree_cluster is None or current_tree_keys is None:
                mc.release_all()
                log(f"No connected tree cluster found. Chopped {chopped} block(s).")
                break

            log(f"selected tree size={len(tree_cluster)} nearest={block_label(tree_cluster[0])}")

            candidates = [block for block in tree_cluster if block_key(block) not in failed_targets]
            if not candidates:
                log(f"tree candidates exhausted, moving to next tree. Last failure: {last_failure}")
                current_tree_keys = None
                failed_targets.clear()
                continue

            nearest = candidates[0]
            if not walk_toward_target(
                mc,
                nearest,
                stop_distance=args.walk_stop_distance,
                reach_distance=args.reach_distance,
                timeout=args.walk_timeout,
            ):
                failed_targets.add(block_key(nearest))
                last_failure = f"Could not reach {block_label(nearest)}"
                log(last_failure)
                continue

            all_candidates = scan_tree_blocks(mc, args.radius)
            tree_cluster, current_tree_keys = choose_tree_cluster(all_candidates, current_tree_keys)
            candidates = [] if tree_cluster is None else [
                block for block in tree_cluster
                if block_key(block) not in failed_targets
            ]
            if not candidates:
                current_tree_keys = None
                failed_targets.clear()
                continue

            target = visible_tree_block(
                mc,
                candidates[:args.target_candidates],
                failed_targets,
                current_tree_keys,
                look_seconds=args.aim_seconds,
                settle_seconds=args.aim_settle_seconds,
                poll_seconds=args.poll_seconds,
                radius=args.radius,
                mine_timeout=args.mine_timeout,
                confirm_seconds=args.confirm_seconds,
            )
            if target is None:
                nearest = candidates[0]
                if not walk_toward_target(
                    mc,
                    nearest,
                    stop_distance=args.walk_stop_distance,
                    reach_distance=args.reach_distance,
                    timeout=args.walk_timeout,
                    force=True,
                ):
                    failed_targets.add(block_key(nearest))
                    last_failure = f"Could not reach {block_label(nearest)}"
                    log(last_failure)
                    continue
                target = look_for_tree_block(
                    mc,
                    nearest,
                    failed_targets=failed_targets,
                    allowed_targets=current_tree_keys,
                    look_seconds=args.aim_seconds,
                    settle_seconds=args.aim_settle_seconds,
                    poll_seconds=args.poll_seconds,
                    clear_obstructions=True,
                    radius=args.radius,
                    mine_timeout=args.mine_timeout,
                    confirm_seconds=args.confirm_seconds,
                )
                if target is None:
                    failed_targets.add(block_key(nearest))
                    last_failure = "could not get a visible tree wood block under the crosshair"
                    log(f"target failure {last_failure} nearest={block_label(nearest)}")
                    continue

            confirmed = look_for_tree_block(
                mc,
                target,
                failed_targets=failed_targets,
                allowed_targets=current_tree_keys,
                look_seconds=args.aim_seconds,
                settle_seconds=args.aim_settle_seconds,
                poll_seconds=args.poll_seconds,
                clear_obstructions=True,
                radius=args.radius,
                mine_timeout=args.mine_timeout,
                confirm_seconds=args.confirm_seconds,
            )
            if confirmed is None:
                failed_targets.add(block_key(target))
                last_failure = "lost visible tree wood block before mining"
                log(f"target failure {last_failure} target={block_label(target)}")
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
                log(last_failure)
                continue

            chopped += 1
            log(f"chopped count={chopped}")
            if args.collect_drops:
                collect_drops_near_block(
                    mc,
                    target,
                    stop_distance=args.collect_stop_distance,
                    timeout=args.collect_timeout,
                )
            failed_targets.clear()
        else:
            mc.release_all()
            log(f"Stopped after --max-logs={args.max_logs}. Increase the limit if the tree is still not gone.")
    except MinecraftRemoteError as error:
        if "Game is paused" not in str(error):
            raise
        mc.release_all()
        log("Minecraft pause menu opened. Stopping tree chopper.")
    finally:
        if LOG_HANDLE is not None:
            LOG_HANDLE.close()
