# Build a safe patrol

This example walks a square patrol with bounded iterations, health and hazard checks, pause handling, cleanup, and a final distance summary.

## Complete script

```python
from __future__ import annotations

import argparse
import math

from minecraft_remote import MinecraftRemote, MinecraftRemoteError


HAZARDS = {"minecraft:lava", "minecraft:fire"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Walk a cautious square patrol.")
    parser.add_argument("--side", type=float, default=3.0, help="Blocks per side")
    parser.add_argument("--laps", type=int, default=1, help="Number of square laps")
    parser.add_argument("--scan-radius", type=int, default=4)
    parser.add_argument("--minimum-health", type=float, default=8.0)
    return parser.parse_args()


def horizontal_distance(a: dict, b: dict) -> float:
    return math.hypot(float(a["x"]) - float(b["x"]), float(a["z"]) - float(b["z"]))


def can_continue(mc: MinecraftRemote, minimum_health: float, scan_radius: int) -> bool:
    state = mc.state()
    if state.get("pause_screen"):
        print("Pause menu opened; stopping patrol.")
        return False
    if state["health"] < minimum_health:
        print(f"Health is {state['health']}; stopping patrol.")
        return False

    hazards = [block for block in mc.scan_blocks(scan_radius) if block["id"] in HAZARDS]
    if hazards:
        nearest = min(hazards, key=lambda block: block["distance"])
        print(f"Hazard {nearest['id']} is {nearest['distance']:.1f} blocks away; stopping patrol.")
        return False
    return True


def patrol(mc: MinecraftRemote, side: float, laps: int, scan_radius: int, minimum_health: float) -> None:
    for lap in range(1, laps + 1):
        print(f"Lap {lap}/{laps}")
        for edge in range(1, 5):
            if not can_continue(mc, minimum_health, scan_radius):
                return
            print(f"  edge {edge}/4")
            mc.walk_forward(side, timeout=max(5.0, side * 2.0))
            mc.look(yaw=90, seconds=0.3)


def main() -> int:
    args = parse_args()
    if args.side <= 0 or args.laps <= 0:
        raise SystemExit("--side and --laps must be positive")

    try:
        with MinecraftRemote() as mc:
            mc.resume_game()
            start = mc.state()["position"]
            try:
                patrol(mc, args.side, args.laps, args.scan_radius, args.minimum_health)
            finally:
                mc.release_all()
            finish = mc.state()["position"]
            print(f"Finished {horizontal_distance(start, finish):.2f} blocks from the start.")
        return 0
    except MinecraftRemoteError as error:
        print(f"Patrol stopped: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
```

## Run it

Start in a clear, flat area:

```sh
uv run python patrol.py --side 4 --laps 2
```

## Safety properties

- The number of laps and edges is finite.
- Each measured walk has a timeout.
- The patrol checks health, the pause screen, and nearby hazards before every edge.
- `release_all()` runs even when walking or looking raises an error.
- The script reports errors instead of continuing with unknown state.

## Known limitations

The scan detects hazards in a cube, not specifically on the route. It may stop for lava behind a wall, and it cannot prove there is no cliff or hole ahead. The square may also drift because movement is measured as displacement and each turn follows Minecraft's current yaw.

That is the important pattern: write down what a safety check guarantees and what it does not.
