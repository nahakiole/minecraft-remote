import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser()
parser.add_argument("entity_id", type=int, nargs="?")
parser.add_argument("--radius", type=float, default=8.0)
args = parser.parse_args()

with MinecraftRemote() as mc:
    mc.resume_game()
    if args.entity_id is None:
        pprint(mc.scan_entities(radius=args.radius))
        print("Pass an entity id from the list above, for example: interact_entity.py 42")
        raise SystemExit(0)

    pprint(mc.interact_entity(args.entity_id))
