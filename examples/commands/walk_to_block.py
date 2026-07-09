import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("x", type=int)
parser.add_argument("y", type=int)
parser.add_argument("z", type=int)
parser.add_argument("--stop-distance", type=float, default=1.25)
parser.add_argument("--tolerance", type=float, default=0.25)
parser.add_argument("--sprint", action="store_true")
parser.add_argument("--timeout", type=float, default=20.0)
parser.add_argument("--step-seconds", type=float, default=0.35)
parser.add_argument("--async", dest="blocking", action="store_false")
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    pprint(
        mc.walk_to_block(
            args.x,
            args.y,
            args.z,
            stop_distance=args.stop_distance,
            tolerance=args.tolerance,
            sprint=args.sprint,
            timeout=args.timeout,
            step_seconds=args.step_seconds,
            blocking=args.blocking,
        )
    )
