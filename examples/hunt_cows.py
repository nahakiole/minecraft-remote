from __future__ import annotations

import argparse
import math
import time

from minecraft_remote import (
    MinecraftRemote,
    MinecraftRemoteNavigationError,
    MinecraftRemotePauseError,
    MinecraftRemoteTimeoutError,
)


COW_ID = "minecraft:cow"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Find, approach, and optionally attack one cow.")
    parser.add_argument("--radius", type=float, default=16.0, help="Entity scan radius, from 1 to 64")
    parser.add_argument("--max-hits", type=int, default=6, help="Maximum attacks before stopping")
    parser.add_argument("--timeout", type=float, default=30.0, help="Overall hunt deadline in seconds")
    parser.add_argument("--attack", action="store_true", help="Actually attack after verifying the cow")
    return parser.parse_args()


def cows_nearby(mc: MinecraftRemote, radius: float) -> list[dict]:
    cows = [entity for entity in mc.scan_entities(radius) if entity["type"] == COW_ID]
    return sorted(cows, key=lambda entity: entity["distance"])


def cow_with_id(mc: MinecraftRemote, entity_id: int, radius: float) -> dict | None:
    return next(
        (cow for cow in cows_nearby(mc, radius) if cow["id"] == entity_id),
        None,
    )


def aim_at_cow(mc: MinecraftRemote, cow: dict) -> dict:
    position = cow["position"]
    mc.look_at(
        float(position["x"]),
        float(position["y"]) + 0.9,
        float(position["z"]),
        center=False,
        seconds=0.15,
    )
    return mc.looking_at


def approach_last_position(mc: MinecraftRemote, cow: dict, timeout: float) -> None:
    if float(cow["distance"]) <= 2.8:
        return
    position = cow["position"]
    mc.navigate_to_block(
        math.floor(float(position["x"])),
        math.floor(float(position["y"])),
        math.floor(float(position["z"])),
        stop_distance=2.2,
        tolerance=0.35,
        scan_radius=10,
        max_drop=1,
        avoid_caves=False,
        timeout=timeout,
    )


def hunt_cow(
    mc: MinecraftRemote,
    *,
    radius: float,
    max_hits: int,
    timeout: float,
    attack: bool,
) -> int:
    deadline = time.monotonic() + timeout
    cows = cows_nearby(mc, radius)
    if not cows:
        print(f"No cows found within {radius:.0f} blocks")
        return 0

    entity_id = int(cows[0]["id"])
    print(f"Tracking {cows[0]['name']} with entity id {entity_id}")
    hits = 0

    while time.monotonic() < deadline and hits < max_hits:
        state = mc.state()
        if state.get("pause_screen"):
            raise MinecraftRemotePauseError("Game is paused")

        cow = cow_with_id(mc, entity_id, radius)
        if cow is None:
            print("The cow left the scan area or is no longer alive")
            return hits

        remaining = max(1.0, deadline - time.monotonic())
        try:
            approach_last_position(mc, cow, timeout=min(12.0, remaining))
        except (MinecraftRemoteNavigationError, MinecraftRemoteTimeoutError) as error:
            # The destination is only the cow's last known position. Partial
            # progress is useful, so reacquire the moving cow and try again.
            print(f"Could not finish this approach ({error}); reacquiring cow")
            time.sleep(0.2)
            continue

        # The cow may move while we walk, so reacquire it before aiming.
        cow = cow_with_id(mc, entity_id, radius)
        if cow is None:
            continue
        target = aim_at_cow(mc, cow)
        if target.get("type") != "entity" or target.get("entity_id") != entity_id:
            print("Cow moved or another block obscured it; trying again")
            time.sleep(0.2)
            continue

        if not attack:
            print("Cow is under the crosshair. Re-run with --attack to hit it.")
            return hits

        mc.attack()
        hits += 1
        print(f"Hit {hits}/{max_hits}")
        time.sleep(0.6)

    if hits < max_hits:
        print("Overall hunt deadline reached; stopping")
    return hits


def main() -> int:
    args = parse_args()
    if args.max_hits <= 0 or args.timeout <= 0:
        raise SystemExit("--max-hits and --timeout must be positive")
    if not 1 <= args.radius <= 64:
        raise SystemExit("--radius must be between 1 and 64")

    try:
        with MinecraftRemote() as mc:
            mc.resume_game()
            try:
                hits = hunt_cow(
                    mc,
                    radius=args.radius,
                    max_hits=args.max_hits,
                    timeout=args.timeout,
                    attack=args.attack,
                )
            finally:
                mc.release_all()
        print(f"Finished after {hits} hit(s)")
        return 0
    except MinecraftRemotePauseError:
        print("Stopped because Escape opened the Game Menu")
        return 0
    except (MinecraftRemoteNavigationError, MinecraftRemoteTimeoutError) as error:
        print(f"Could not reach the cow safely: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
