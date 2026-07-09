import argparse
import time

from minecraft_remote import MinecraftRemote, MinecraftRemoteError


LOGS = {
    "minecraft:oak_log",
    "minecraft:birch_log",
    "minecraft:spruce_log",
    "minecraft:jungle_log",
    "minecraft:acacia_log",
    "minecraft:dark_oak_log",
    "minecraft:mangrove_log",
    "minecraft:cherry_log",
}


def nearest_log(mc: MinecraftRemote, radius: int) -> dict | None:
    logs = [block for block in mc.scan_blocks(radius=radius) if block["id"] in LOGS]
    logs.sort(key=lambda block: block["distance"])
    return logs[0] if logs else None


def is_looking_at_target(state: dict, target: dict) -> bool:
    looking_at = state.get("looking_at", {})
    return (
        looking_at.get("type") == "block"
        and looking_at.get("x") == target["x"]
        and looking_at.get("y") == target["y"]
        and looking_at.get("z") == target["z"]
        and looking_at.get("id") in LOGS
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
parser.add_argument("--radius", type=int, default=8)
parser.add_argument("--mine-timeout", type=float, default=12.0)
parser.add_argument("--poll-seconds", type=float, default=0.1)
parser.add_argument("--max-logs", type=int, default=96)
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.focus()
    chopped = 0

    while chopped < args.max_logs:
        target = nearest_log(mc, args.radius)
        if target is None:
            mc.release_all()
            print(f"No logs found nearby. Chopped {chopped} log(s).")
            break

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
