import argparse
from pprint import pprint

from minecraft_remote import MinecraftRemote


parser = argparse.ArgumentParser(description="Navigate to a block over scanned, walkable terrain.")
parser.add_argument("x", type=int)
parser.add_argument("y", type=int)
parser.add_argument("z", type=int)
parser.add_argument("--stop-distance", type=float, default=1.25)
parser.add_argument("--tolerance", type=float, default=0.25)
parser.add_argument("--sprint", action="store_true")
parser.add_argument("--timeout", type=float, default=30.0)
parser.add_argument("--scan-radius", type=int, default=12)
parser.add_argument("--max-drop", type=int, default=1)
parser.add_argument("--allow-cliffs", action="store_true")
parser.add_argument("--allow-water", action="store_true")
parser.add_argument("--allow-hazards", action="store_true")
parser.add_argument("--allow-caves", action="store_true")
parser.add_argument("--cave-penalty", type=float, default=4.0)
parser.add_argument("--debug", action="store_true", help="Trace WebSocket and navigation events to stderr.")
args = parser.parse_args()

with MinecraftRemote(debug=args.debug) as mc:
    mc.resume_game()
    pprint(
        mc.navigate_to_block(
            args.x,
            args.y,
            args.z,
            stop_distance=args.stop_distance,
            tolerance=args.tolerance,
            sprint=args.sprint,
            timeout=args.timeout,
            scan_radius=args.scan_radius,
            max_drop=args.max_drop,
            avoid_cliffs=not args.allow_cliffs,
            avoid_water=not args.allow_water,
            avoid_hazards=not args.allow_hazards,
            avoid_caves=not args.allow_caves,
            cave_penalty=args.cave_penalty,
        )
    )
