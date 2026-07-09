import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("--yes", action="store_true", help="Actually attack the block or entity under the crosshair.")
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    if not args.yes:
        pprint(mc.state()["looking_at"])
        print("Re-run with --yes to attack the block or entity under the crosshair.")
        raise SystemExit(0)

    pprint(mc.attack())
