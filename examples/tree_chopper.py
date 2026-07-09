import argparse

from minecraft_remote import MinecraftRemote
from minecraft_remote.automation import chop_one_wood, collect_drops, describe, find_tree, log, log_to, resume_game


parser = argparse.ArgumentParser()
parser.add_argument("--radius", type=int, default=16)
parser.add_argument("--max-blocks", type=int, default=96)
parser.add_argument("--log-file", default="tree_chopper.log")
parser.add_argument("--collect-drops", action=argparse.BooleanOptionalAction, default=True)
args = parser.parse_args()


with log_to(args.log_file):
    with MinecraftRemote() as mc:
        resume_game(mc)
        skipped_blocks = set()
        chopped = 0

        while chopped < args.max_blocks:
            tree = find_tree(mc, radius=args.radius, skipped=skipped_blocks)
            if not tree:
                log(f"No reachable tree found. Chopped {chopped} block(s).")
                break

            wood = chop_one_wood(mc, tree, radius=args.radius, skipped=skipped_blocks)
            if wood is None:
                log("Could not reach any more wood on this tree. Trying another tree.")
                skipped_blocks.update((block["x"], block["y"], block["z"]) for block in tree)
                continue

            chopped += 1
            log(f"Chopped {describe(wood)}. Total chopped: {chopped}.")

            if args.collect_drops:
                collect_drops(mc, wood)

            skipped_blocks.clear()
        else:
            log(f"Stopped after chopping {args.max_blocks} block(s).")
