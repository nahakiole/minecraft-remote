import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("--yes", action="store_true", help="Actually use the selected hotbar item.")
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    if not args.yes:
        pprint(mc.state()["looking_at"])
        print("Re-run with --yes to use the selected hotbar item.")
        raise SystemExit(0)

    pprint(mc.use())
