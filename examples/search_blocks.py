import argparse

from minecraft_remote import MinecraftRemote


TARGETS = {
    "minecraft:oak_log",
    "minecraft:birch_log",
    "minecraft:spruce_log",
    "minecraft:diamond_ore",
    "minecraft:iron_ore",
    "minecraft:coal_ore",
}

parser = argparse.ArgumentParser()
parser.add_argument("--look", action="store_true", help="Look at the nearest matching block.")
parser.add_argument("--seconds", type=float, default=0.4)
args = parser.parse_args()

with MinecraftRemote() as mc:
    blocks = mc.scan_blocks(radius=12)
    found = [block for block in blocks if block["id"] in TARGETS]
    found.sort(key=lambda block: block["distance"])
    for block in found[:30]:
        print(f'{block["id"]} at ({block["x"]}, {block["y"]}, {block["z"]}), distance {block["distance"]:.1f}')

    if args.look and found:
        nearest = found[0]
        mc.resume_game()
        mc.look_at(nearest["x"], nearest["y"], nearest["z"], seconds=args.seconds)
