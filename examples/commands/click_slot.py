import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("slot", type=int, nargs="?")
parser.add_argument("--button", type=int, default=0)
parser.add_argument("--click-type", default="pickup")
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    if args.slot is None:
        pprint(mc.container())
        print("Pass a slot number to click it, for example: click_slot.py 10")
        raise SystemExit(0)

    pprint(mc.click_slot(slot=args.slot, button=args.button, click_type=args.click_type))
