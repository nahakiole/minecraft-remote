import argparse
import time

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("key", nargs="?", default="forward")
parser.add_argument("--seconds", type=float, default=0.5)
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.focus()
    print(mc.key(args.key, True, seconds=args.seconds))
    time.sleep(args.seconds + 0.1)
    mc.release(args.key)
