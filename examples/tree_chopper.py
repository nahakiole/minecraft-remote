import time

from minecraft_remote import MinecraftRemote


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


with MinecraftRemote() as mc:
    nearby_logs = [block for block in mc.scan_blocks(radius=8) if block["id"] in LOGS]
    nearby_logs.sort(key=lambda block: block["distance"])
    if not nearby_logs:
        print("No logs found nearby. Stand near a tree and try again.")
        raise SystemExit(1)

    target = nearby_logs[0]
    mc.chat(f'Nearest log: {target["id"]} at {target["x"]} {target["y"]} {target["z"]}')
    print("Turn toward the log manually, then this script will hold attack.")
    time.sleep(3)
    mc.focus()
    mc.key("attack", True, seconds=4.0)
    time.sleep(4.1)
    mc.release_all()
