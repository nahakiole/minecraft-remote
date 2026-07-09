import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("blocks", type=float)
parser.add_argument("--sprint", action="store_true")
parser.add_argument("--tolerance", type=float, default=0.15)
parser.add_argument("--timeout", type=float)
parser.add_argument("--async", dest="blocking", action="store_false")
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    pprint(
        mc.walk_forward(
            args.blocks,
            sprint=args.sprint,
            tolerance=args.tolerance,
            timeout=args.timeout,
            blocking=args.blocking,
        )
    )
