import argparse
import math
import time

from minecraft_remote import MinecraftRemote, MinecraftRemoteError, MinecraftRemotePauseError


ORE_BLOCKS = {
    "minecraft:coal_ore",
    "minecraft:deepslate_coal_ore",
    "minecraft:copper_ore",
    "minecraft:deepslate_copper_ore",
    "minecraft:iron_ore",
    "minecraft:deepslate_iron_ore",
    "minecraft:gold_ore",
    "minecraft:deepslate_gold_ore",
    "minecraft:redstone_ore",
    "minecraft:deepslate_redstone_ore",
    "minecraft:lapis_ore",
    "minecraft:deepslate_lapis_ore",
    "minecraft:diamond_ore",
    "minecraft:deepslate_diamond_ore",
    "minecraft:emerald_ore",
    "minecraft:deepslate_emerald_ore",
    "minecraft:ancient_debris",
}

VALUABLE_BLOCKS = {
    "minecraft:gold_ore",
    "minecraft:deepslate_gold_ore",
    "minecraft:redstone_ore",
    "minecraft:deepslate_redstone_ore",
    "minecraft:lapis_ore",
    "minecraft:deepslate_lapis_ore",
    "minecraft:diamond_ore",
    "minecraft:deepslate_diamond_ore",
    "minecraft:emerald_ore",
    "minecraft:deepslate_emerald_ore",
    "minecraft:ancient_debris",
}

LAVA_BLOCKS = {"minecraft:lava"}
WATER_BLOCKS = {"minecraft:water"}

PICKAXES = [
    "minecraft:netherite_pickaxe",
    "minecraft:diamond_pickaxe",
    "minecraft:iron_pickaxe",
    "minecraft:stone_pickaxe",
    "minecraft:golden_pickaxe",
    "minecraft:wooden_pickaxe",
]

SHOVELS = [
    "minecraft:netherite_shovel",
    "minecraft:diamond_shovel",
    "minecraft:iron_shovel",
    "minecraft:stone_shovel",
    "minecraft:golden_shovel",
    "minecraft:wooden_shovel",
]

SHOVEL_BLOCKS = {
    "minecraft:clay",
    "minecraft:coarse_dirt",
    "minecraft:dirt",
    "minecraft:dirt_path",
    "minecraft:farmland",
    "minecraft:grass_block",
    "minecraft:gravel",
    "minecraft:mud",
    "minecraft:mycelium",
    "minecraft:podzol",
    "minecraft:red_sand",
    "minecraft:rooted_dirt",
    "minecraft:sand",
    "minecraft:snow",
    "minecraft:snow_block",
    "minecraft:soul_sand",
    "minecraft:soul_soil",
}

PICKAXE_BLOCKS = ORE_BLOCKS | {
    "minecraft:andesite",
    "minecraft:basalt",
    "minecraft:blackstone",
    "minecraft:calcite",
    "minecraft:cobbled_deepslate",
    "minecraft:cobblestone",
    "minecraft:deepslate",
    "minecraft:diorite",
    "minecraft:dripstone_block",
    "minecraft:granite",
    "minecraft:mossy_cobblestone",
    "minecraft:netherrack",
    "minecraft:stone",
    "minecraft:tuff",
}

TOOLS = {
    "pickaxe": PICKAXES,
    "shovel": SHOVELS,
}

PRESETS = {
    "ores": ORE_BLOCKS,
    "valuable": VALUABLE_BLOCKS,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strip", action="store_true", help="Build stairs, then dig left/right strip mine branches.")
    parser.add_argument("--stair-steps", type=int, default=8, help="How many descending stair steps to dig first.")
    parser.add_argument("--steps", type=int, default=12, help="How many main tunnel stations to dig after the stairs.")
    parser.add_argument("--side-length", type=int, default=4, help="How many blocks to dig left and right at each station.")
    parser.add_argument("--stair-branch-length", type=int, default=4, help="Branch length for same-height ores found while building stairs.")
    parser.add_argument("--scan-radius", type=int, default=8, help="Radius for finding ore and hazards.")
    parser.add_argument("--water-radius", type=float, default=2.0, help="Only stop for water this close.")
    parser.add_argument("--preset", choices=PRESETS, default="ores")
    parser.add_argument("--target", action="append", default=[], help="Extra block id to search for, repeatable.")
    parser.add_argument("--tools", action=argparse.BooleanOptionalAction, default=True, help="Require and select shovel/pickaxe from hotbar.")
    parser.add_argument("--mine-timeout", type=float, default=5.0)
    parser.add_argument("--move-timeout", type=float, default=3.0)
    return parser.parse_args()


def check_stop(mc: MinecraftRemote) -> dict:
    state = mc.state()
    if state.get("pause_screen"):
        mc.release_all()
        print("Pause menu opened. Stopping miner.")
        raise SystemExit(0)
    return state


def block_key(block: dict) -> tuple[int, int, int]:
    return (int(block["x"]), int(block["y"]), int(block["z"]))


def describe(block: dict) -> str:
    return f'{block["id"]} at {block["x"]} {block["y"]} {block["z"]}'


def scan_for(mc: MinecraftRemote, targets: set[str], radius: int) -> list[dict]:
    blocks = [block for block in mc.scan_blocks(radius=radius) if block["id"] in targets]
    blocks.sort(key=lambda block: block["distance"])
    return blocks


def report_blocks(label: str, blocks: list[dict], limit: int = 8) -> None:
    if not blocks:
        return
    print(label)
    for block in blocks[:limit]:
        print(f"  {describe(block)} distance={block['distance']:.1f}")


def looking_at_block(state: dict) -> dict | None:
    block = state.get("looking_at", {})
    if block.get("type") != "block" or block.get("id") == "minecraft:air":
        return None
    return {"id": block["id"], "x": block["x"], "y": block["y"], "z": block["z"]}


def block_at(mc: MinecraftRemote, target: dict, radius: int) -> dict | None:
    target_key = block_key(target)
    for block in mc.scan_blocks(radius=radius):
        if block_key(block) == target_key:
            return block
    return None


def tool_kind_for(block_id: str) -> str | None:
    if block_id in SHOVEL_BLOCKS:
        return "shovel"
    if block_id in PICKAXE_BLOCKS:
        return "pickaxe"
    return None


def hotbar_tools(mc: MinecraftRemote) -> dict[str, dict]:
    tools = {}
    for slot in mc.inventory()["slots"]:
        if not 0 <= slot["slot"] <= 8:
            continue
        item = slot.get("item")
        if item in PICKAXES and "pickaxe" not in tools:
            tools["pickaxe"] = slot
        if item in SHOVELS and "shovel" not in tools:
            tools["shovel"] = slot
    return tools


def check_tools(mc: MinecraftRemote, enabled: bool) -> None:
    if not enabled:
        return
    tools = hotbar_tools(mc)
    missing = [kind for kind in ("pickaxe", "shovel") if kind not in tools]
    if missing:
        print(f"Missing required hotbar tool(s): {', '.join(missing)}")
        print("Put a pickaxe and shovel in hotbar slots 0-8, or run with --no-tools.")
        raise SystemExit(1)


def select_tool_for(mc: MinecraftRemote, block_id: str, enabled: bool) -> bool:
    if not enabled:
        return True

    kind = tool_kind_for(block_id)
    if kind is None:
        return True

    tools = hotbar_tools(mc)
    tool = tools.get(kind)
    if tool is None:
        print(f"Missing {kind} in hotbar for {block_id}.")
        return False

    selected = mc.inventory().get("selected_hotbar")
    if selected != tool["slot"]:
        print(f"Select {tool['item']} in hotbar slot {tool['slot']} for {block_id}")
        mc.select_hotbar(tool["slot"])
    return True


def mine_until_gone(mc: MinecraftRemote, target: dict, radius: int, timeout: float, use_tools: bool) -> bool:
    existing = block_at(mc, target, radius=radius)
    if existing is None:
        return True
    target = {**target, "id": existing["id"]}

    mc.look_at(target["x"], target["y"], target["z"], seconds=0.15)
    visible = looking_at_block(check_stop(mc))
    if visible is not None and block_key(visible) == block_key(target):
        target = {**target, "id": visible["id"]}

    if not select_tool_for(mc, target["id"], enabled=use_tools):
        return False

    print(f"Mine {describe(target)}")
    mc.key("attack", True, blocking=False)
    try:
        mc.attack()
    except MinecraftRemotePauseError:
        raise
    except MinecraftRemoteError:
        pass

    deadline = time.monotonic() + timeout
    try:
        while time.monotonic() < deadline:
            check_stop(mc)
            if block_at(mc, target, radius=radius) is None:
                return True
            time.sleep(0.1)
    finally:
        mc.release_all()

    print(f"Timed out mining {describe(target)}")
    return False


def direction_from_yaw(yaw: float) -> tuple[int, int]:
    radians = math.radians(yaw)
    x = -math.sin(radians)
    z = math.cos(radians)
    if abs(x) > abs(z):
        return (1 if x > 0 else -1, 0)
    return (0, 1 if z > 0 else -1)


def yaw_for_direction(dx: int, dz: int) -> float:
    return math.degrees(math.atan2(-dx, dz))


def turn_to(mc: MinecraftRemote, direction: tuple[int, int]) -> None:
    mc.set_look(yaw_for_direction(*direction), 0.0, seconds=0.1)


def left_of(direction: tuple[int, int]) -> tuple[int, int]:
    dx, dz = direction
    return (-dz, dx)


def right_of(direction: tuple[int, int]) -> tuple[int, int]:
    dx, dz = direction
    return (dz, -dx)


def block(x: int, y: int, z: int) -> dict:
    return {"id": "target", "x": x, "y": y, "z": z}


def mine_two_high(mc: MinecraftRemote, x: int, y: int, z: int, radius: int, timeout: float, use_tools: bool) -> bool:
    return (
        mine_until_gone(mc, block(x, y + 1, z), radius=radius, timeout=timeout, use_tools=use_tools)
        and mine_until_gone(mc, block(x, y, z), radius=radius, timeout=timeout, use_tools=use_tools)
    )


def mine_stair_cell(
    mc: MinecraftRemote,
    x: int,
    y: int,
    z: int,
    radius: int,
    timeout: float,
    use_tools: bool,
) -> bool:
    return (
        mine_until_gone(mc, block(x, y + 2, z), radius=radius, timeout=timeout, use_tools=use_tools)
        and mine_until_gone(mc, block(x, y + 1, z), radius=radius, timeout=timeout, use_tools=use_tools)
        and mine_until_gone(mc, block(x, y, z), radius=radius, timeout=timeout, use_tools=use_tools)
    )


def mine_stair_step(mc: MinecraftRemote, direction: tuple[int, int], radius: int, timeout: float, use_tools: bool) -> tuple[int, int, int] | None:
    state = check_stop(mc)
    dx, dz = direction
    x = int(state["block_x"]) + dx
    y = int(state["block_y"]) - 1
    z = int(state["block_z"]) + dz
    next_x = x + dx
    next_y = y - 1
    next_z = z + dz

    if not mine_stair_cell(mc, x, y, z, radius=radius, timeout=timeout, use_tools=use_tools):
        return None
    if not mine_stair_cell(mc, next_x, next_y, next_z, radius=radius, timeout=timeout, use_tools=use_tools):
        return None
    return x, y, z


def walk_to(mc: MinecraftRemote, position: tuple[int, int, int], timeout: float) -> bool:
    x, y, z = position
    try:
        mc.walk_to_block(x, y, z, stop_distance=0.35, tolerance=0.2, timeout=timeout)
        return True
    except MinecraftRemotePauseError:
        raise
    except MinecraftRemoteError as error:
        mc.release_all()
        print(f"Could not walk to {x} {y} {z}: {error}")
        return False


def hazard_nearby(mc: MinecraftRemote, scan_radius: int, water_radius: float) -> bool:
    lava = scan_for(mc, LAVA_BLOCKS, radius=scan_radius)
    water = [block for block in scan_for(mc, WATER_BLOCKS, radius=scan_radius) if block["distance"] <= water_radius]
    if lava or water:
        report_blocks("Hazard nearby, stopping:", lava + water, limit=4)
        mc.release_all()
        return True
    return False


def report_targets(mc: MinecraftRemote, targets: set[str], radius: int) -> None:
    report_blocks("Found target blocks:", scan_for(mc, targets, radius=radius))


def same_height_targets(mc: MinecraftRemote, targets: set[str], radius: int, y: int) -> list[dict]:
    blocks = [block for block in scan_for(mc, targets, radius=radius) if int(block["y"]) == y]
    blocks.sort(key=lambda block: block["distance"])
    return blocks


def branch_direction_toward(base: tuple[int, int, int], target: dict, forward: tuple[int, int]) -> tuple[str, tuple[int, int]]:
    base_x, _, base_z = base
    left = left_of(forward)
    right = right_of(forward)
    target_dx = int(target["x"]) - base_x
    target_dz = int(target["z"]) - base_z
    left_score = target_dx * left[0] + target_dz * left[1]
    right_score = target_dx * right[0] + target_dz * right[1]
    if left_score >= right_score:
        return "left", left
    return "right", right


def dig_side_branch(
    mc: MinecraftRemote,
    base: tuple[int, int, int],
    direction: tuple[int, int],
    length: int,
    radius: int,
    timeout: float,
    use_tools: bool,
    label: str,
) -> bool:
    base_x, base_y, base_z = base
    dx, dz = direction
    print(f"Dig {label} branch {length} block(s)")
    for distance in range(1, length + 1):
        x = base_x + dx * distance
        z = base_z + dz * distance
        if not mine_two_high(mc, x, base_y, z, radius=radius, timeout=timeout, use_tools=use_tools):
            return False
    return True


def branch_to_same_height_ore(
    mc: MinecraftRemote,
    base: tuple[int, int, int],
    targets: set[str],
    forward: tuple[int, int],
    radius: int,
    length: int,
    timeout: float,
    use_tools: bool,
) -> bool:
    same_y = same_height_targets(mc, targets, radius=radius, y=base[1])
    if not same_y:
        return True

    report_blocks("Same-height target found while building stairs:", same_y, limit=3)
    label, direction = branch_direction_toward(base, same_y[0], forward)
    return dig_side_branch(mc, base, direction, length, 4, timeout, use_tools, f"stair {label}")


def dig_main_step(
    mc: MinecraftRemote,
    direction: tuple[int, int],
    radius: int,
    timeout: float,
    move_timeout: float,
    use_tools: bool,
) -> tuple[int, int, int] | None:
    state = check_stop(mc)
    dx, dz = direction
    x = int(state["block_x"]) + dx
    y = int(state["block_y"])
    z = int(state["block_z"]) + dz

    if not mine_two_high(mc, x, y, z, radius=radius, timeout=timeout, use_tools=use_tools):
        return None
    turn_to(mc, direction)
    if not walk_to(mc, (x, y, z), timeout=move_timeout):
        return None
    return x, y, z


def build_stairs(mc: MinecraftRemote, direction: tuple[int, int], targets: set[str], args: argparse.Namespace) -> bool:
    for step in range(1, args.stair_steps + 1):
        print(f"\nStair step {step}/{args.stair_steps}")
        if hazard_nearby(mc, args.scan_radius, args.water_radius):
            return False
        target = mine_stair_step(
            mc,
            direction,
            radius=4,
            timeout=args.mine_timeout,
            use_tools=args.tools,
        )
        if target is None:
            return False
        turn_to(mc, direction)
        if not walk_to(mc, target, timeout=args.move_timeout):
            return False
        if not branch_to_same_height_ore(
            mc,
            base=target,
            targets=targets,
            forward=direction,
            radius=args.scan_radius,
            length=args.stair_branch_length,
            timeout=args.mine_timeout,
            use_tools=args.tools,
        ):
            return False
    return True


def strip_mine(mc: MinecraftRemote, args: argparse.Namespace) -> None:
    check_tools(mc, enabled=args.tools)
    targets = set(PRESETS[args.preset]) | set(args.target)
    direction = direction_from_yaw(check_stop(mc)["yaw"])
    left = left_of(direction)
    right = right_of(direction)

    mc.chat(f"Stair strip mining: {args.stair_steps} stairs, {args.steps} stations.")
    if not build_stairs(mc, direction, targets, args):
        return

    for step in range(1, args.steps + 1):
        print(f"\nStation {step}/{args.steps}")
        if hazard_nearby(mc, args.scan_radius, args.water_radius):
            return
        report_targets(mc, targets, radius=args.scan_radius)

        state = check_stop(mc)
        base = (int(state["block_x"]), int(state["block_y"]), int(state["block_z"]))
        if not dig_side_branch(mc, base, left, args.side_length, 4, args.mine_timeout, args.tools, "left"):
            return
        if not dig_side_branch(mc, base, right, args.side_length, 4, args.mine_timeout, args.tools, "right"):
            return
        if dig_main_step(mc, direction, 4, args.mine_timeout, args.move_timeout, args.tools) is None:
            return

    print(f"Finished {args.stair_steps} stair step(s) and {args.steps} strip mine station(s).")


def mine_crosshair_block(mc: MinecraftRemote, timeout: float, use_tools: bool) -> None:
    state = check_stop(mc)
    target = looking_at_block(state)
    if target is None:
        print("Look at a block first.")
        return
    mine_until_gone(mc, target, radius=6, timeout=timeout, use_tools=use_tools)


args = parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    if args.strip:
        strip_mine(mc, args)
    else:
        mc.chat("Mining the block under the crosshair")
        mine_crosshair_block(mc, timeout=args.mine_timeout, use_tools=args.tools)
