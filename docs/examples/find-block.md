# Find and approach a block

This complete program searches for an exact namespaced block ID, prints candidates, and optionally approaches the nearest result.

## Complete script

```python
from __future__ import annotations

import argparse
from collections.abc import Iterable

from minecraft_remote import MinecraftRemote, MinecraftRemoteError


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Find a nearby Minecraft block.")
    parser.add_argument(
        "block_id",
        nargs="?",
        default="minecraft:oak_log",
        help="Namespaced ID; defaults to minecraft:oak_log",
    )
    parser.add_argument("--radius", type=int, default=8, help="Scan radius; server maximum is 16")
    parser.add_argument("--approach", action="store_true", help="Walk toward the nearest match")
    parser.add_argument("--stop-distance", type=float, default=2.5)
    return parser.parse_args()


def matching_blocks(blocks: Iterable[dict], block_id: str) -> list[dict]:
    matches = [block for block in blocks if block["id"] == block_id]
    return sorted(matches, key=lambda block: block["distance"])


def describe(block: dict) -> str:
    return (
        f"{block['id']} at ({block['x']}, {block['y']}, {block['z']}) "
        f"distance={block['distance']:.1f}"
    )


def main() -> int:
    args = parse_args()

    try:
        with MinecraftRemote() as mc:
            matches = matching_blocks(mc.scan_blocks(args.radius), args.block_id)
            if not matches:
                print(f"No {args.block_id} found within radius {args.radius}.")
                return 1

            print(f"Found {len(matches)} match(es):")
            for block in matches[:10]:
                print(" ", describe(block))

            if not args.approach:
                return 0

            target = matches[0]
            mc.resume_game()
            mc.walk_to_block(
                target["x"],
                target["y"],
                target["z"],
                stop_distance=args.stop_distance,
                timeout=15,
            )
            mc.look_at(target["x"], target["y"], target["z"])

            visible = mc.state()["looking_at"]
            if visible.get("type") == "block":
                print("Now looking at:", visible.get("id"), visible.get("x"), visible.get("y"), visible.get("z"))
            else:
                print("Reached the area, but no block is under the crosshair.")
            return 0
    except MinecraftRemoteError as error:
        print(f"Minecraft command failed: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
```

## Run it

Save the file as `find_block.py`, then run:

```sh
uv run python find_block.py minecraft:oak_log
```

```sh
uv run python find_block.py minecraft:crafting_table --radius 12 --approach
```

## Why the program is structured this way

- `matching_blocks()` is pure and can be unit-tested without Minecraft.
- Observation happens before `resume_game()` because scans do not need to close the pause menu.
- Movement is opt-in through `--approach`.
- `stop_distance=2.5` avoids trying to occupy the target block.
- The script aims and reads the crosshair after walking instead of assuming success.
- SDK errors become a clear exit code rather than a hidden traceback.

## Add a hazard check

Before approaching, reject nearby lava:

```python
from minecraft_remote import MinecraftRemote


def nearest_lava(mc: MinecraftRemote) -> dict | None:
    lava = [block for block in mc.scan_blocks(6) if block["id"] == "minecraft:lava"]
    return min(lava, key=lambda block: block["distance"], default=None)


def main() -> int:
    with MinecraftRemote() as mc:
        lava = nearest_lava(mc)
        if lava is not None:
            print(f"Lava detected {lava['distance']:.1f} blocks away; not moving.")
            return 1
        print("No lava found nearby")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

`walk_to_block()` now performs conservative local route analysis by default,
including cliff, water, and common-hazard avoidance. The explicit pre-check is
still useful when any nearby lava should cancel the entire action rather than
merely route around it. Navigation remains local and cannot predict moving
entities or blocks that change after a scan.
