import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("slot", type=int, nargs="?", default=0)
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    pprint(mc.select_hotbar(args.slot))
