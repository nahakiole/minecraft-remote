import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


def comma_ints(value: str) -> list[int]:
    return [int(item) for item in value.split(",") if item]


parser = argparse.ArgumentParser()
parser.add_argument("source", type=int, nargs="?")
parser.add_argument("target", type=int, nargs="?")
parser.add_argument("--over", type=comma_ints, default=[])
parser.add_argument("--button", type=int, default=0)
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    if args.source is None or args.target is None:
        pprint(mc.container())
        print("Pass source and target slots, for example: drag_slots.py 10 20 --over 11,12")
        raise SystemExit(0)

    pprint(mc.drag_slots(source=args.source, target=args.target, over=args.over, button=args.button))
