import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("--radius", type=float, default=8.0)
args = parser.parse_args()

with MinecraftRemote() as mc:
    pprint(mc.scan_entities(radius=args.radius))
