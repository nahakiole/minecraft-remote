import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("x", type=float)
parser.add_argument("y", type=float)
parser.add_argument("z", type=float)
parser.add_argument("--seconds", type=float, default=0.4)
parser.add_argument("--no-center", action="store_true", help="Aim at the exact coordinate instead of the block center.")
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    pprint(mc.look_at(args.x, args.y, args.z, seconds=args.seconds, center=not args.no_center))
