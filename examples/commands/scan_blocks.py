import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("--radius", type=int, default=4)
parser.add_argument("--target")
parser.add_argument("--look", action="store_true", help="Look at the nearest matching block.")
parser.add_argument("--seconds", type=float, default=0.4)
args = parser.parse_args()

with MinecraftRemote() as mc:
    blocks = mc.scan_blocks(radius=args.radius)
    if args.target:
        blocks = [block for block in blocks if block["id"] == args.target]
        blocks.sort(key=lambda block: block["distance"])

    pprint(blocks)
    if args.look and blocks:
        mc.resume_game()
        nearest = blocks[0]
        pprint(mc.look_at(nearest["x"], nearest["y"], nearest["z"], seconds=args.seconds))
