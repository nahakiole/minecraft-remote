import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("x", type=int, nargs="?")
parser.add_argument("y", type=int, nargs="?")
parser.add_argument("z", type=int, nargs="?")
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    if args.x is None or args.y is None or args.z is None:
        pprint(mc.state()["looking_at"])
        print("Pass block coordinates to interact with them, for example: interact_block.py 10 64 -3")
        raise SystemExit(0)

    pprint(mc.interact_block(args.x, args.y, args.z))
