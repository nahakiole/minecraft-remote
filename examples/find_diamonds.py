from __future__ import annotations

import argparse

from minecraft_remote import (
    MinecraftRemote,
    MinecraftRemoteNavigationError,
    MinecraftRemotePauseError,
    MinecraftRemoteTargetError,
    MinecraftRemoteTimeoutError,
)


DIAMOND_ORES = {
    "minecraft:diamond_ore",
    "minecraft:deepslate_diamond_ore",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Find nearby diamond ore and optionally approach or mine it.")
    parser.add_argument("--radius", type=int, default=12, help="Block scan radius, from 1 to 16")
    parser.add_argument("--approach", action="store_true", help="Walk near the closest diamond ore")
    parser.add_argument("--mine", action="store_true", help="Mine after exact line-of-sight verification")
    parser.add_argument("--hotbar-slot", type=int, help="Zero-based pickaxe slot to select before mining")
    parser.add_argument("--timeout", type=float, default=30.0)
    return parser.parse_args()


def nearby_diamonds(mc: MinecraftRemote, radius: int) -> list[dict]:
    diamonds = [block for block in mc.scan_blocks(radius) if block["id"] in DIAMOND_ORES]
    return sorted(diamonds, key=lambda block: block["distance"])


def same_block(target: dict, visible: dict) -> bool:
    return (
        visible.get("type") == "block"
        and visible.get("x") == target["x"]
        and visible.get("y") == target["y"]
        and visible.get("z") == target["z"]
    )


def report_diamonds(diamonds: list[dict]) -> None:
    if not diamonds:
        print("No diamond ore found in this scan")
        return
    print(f"Found {len(diamonds)} diamond ore block(s):")
    for block in diamonds[:10]:
        print(
            f"  {block['id']} at ({block['x']}, {block['y']}, {block['z']}) "
            f"distance={block['distance']:.1f}"
        )


def approach_and_verify(mc: MinecraftRemote, target: dict, timeout: float) -> bool:
    mc.navigate_to_block(
        target["x"],
        target["y"],
        target["z"],
        stop_distance=2.5,
        max_drop=0,
        timeout=timeout,
    )
    mc.look_at(target["x"], target["y"], target["z"])
    visible = mc.looking_at
    if not same_block(target, visible):
        print("The ore is still behind another block or outside reach")
        return False
    print("Verified under crosshair:", visible["id"])
    return True


def main() -> int:
    args = parse_args()
    if not 1 <= args.radius <= 16:
        raise SystemExit("--radius must be between 1 and 16")
    if args.timeout <= 0:
        raise SystemExit("--timeout must be positive")
    if args.hotbar_slot is not None and not 0 <= args.hotbar_slot <= 8:
        raise SystemExit("--hotbar-slot must be between 0 and 8")
    should_approach = args.approach or args.mine

    try:
        with MinecraftRemote() as mc:
            diamonds = nearby_diamonds(mc, args.radius)
            report_diamonds(diamonds)
            if not diamonds or not should_approach:
                return 0

            mc.resume_game()
            target = diamonds[0]
            if not approach_and_verify(mc, target, args.timeout):
                return 1
            if not args.mine:
                print("Re-run with --mine to break the verified ore")
                return 0
            if args.hotbar_slot is None:
                print("Mining cancelled: pass --hotbar-slot with a suitable pickaxe slot")
                return 1

            mc.select_hotbar(args.hotbar_slot)
            mc.mine_block(target["x"], target["y"], target["z"], timeout=15)
            print("Diamond ore mined")
            return 0
    except MinecraftRemotePauseError:
        print("Stopped because Escape opened the Game Menu")
        return 0
    except (MinecraftRemoteNavigationError, MinecraftRemoteTargetError, MinecraftRemoteTimeoutError) as error:
        print(f"Could not reach or mine the diamond ore: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
