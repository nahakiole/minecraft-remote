import argparse
from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("key", nargs="?", default="forward")
parser.add_argument("--seconds", type=float, default=0.5)
parser.add_argument("--async", dest="blocking", action="store_false")
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    print(mc.key(args.key, True, seconds=args.seconds, blocking=args.blocking))
