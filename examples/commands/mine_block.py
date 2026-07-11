import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser(
    description="Mine the block under the crosshair, or a reachable block at X Y Z."
)
parser.add_argument("coordinates", nargs="*", type=int, metavar="COORDINATE")
parser.add_argument("--timeout", type=float, default=10.0)
parser.add_argument("--yes", action="store_true", help="Actually mine the displayed block.")
args = parser.parse_args()

if len(args.coordinates) not in {0, 3}:
    parser.error("pass either no coordinates or exactly X Y Z")

with MinecraftRemote() as mc:
    mc.resume_game()
    if args.coordinates:
        target_state = mc.look_at(*args.coordinates)
        target = target_state["looking_at"]
    else:
        target = mc.looking_at

    print("Target:")
    pprint(target)
    if not args.yes:
        print("Re-run with --yes to mine this block until it is gone.")
        raise SystemExit(0)

    result = mc.mine_block(*args.coordinates, timeout=args.timeout)
    print("Block mined. Now looking at:")
    pprint(result["looking_at"])
