import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("yaw", type=float, nargs="?", default=0.0)
parser.add_argument("pitch", type=float, nargs="?", default=0.0)
parser.add_argument("--seconds", type=float, default=0.25)
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    pprint(mc.set_look(yaw=args.yaw, pitch=args.pitch, seconds=args.seconds))
