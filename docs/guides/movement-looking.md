# Movement and looking

Minecraft Remote offers low-level key control, timed movement, measured movement, and camera helpers. Choose the smallest abstraction that matches the task.

## Resume the game first

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        mc.walk_forward(3)


if __name__ == "__main__":
    main()
```

`resume_game()` focuses the window and closes an already-open single-player pause menu. Opening the pause menu afterward is an emergency stop signal for input commands.

## Timed keys

`key()` maps friendly names to Minecraft key mappings:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.key("forward", True, seconds=0.5)
        mc.press("jump", seconds=0.2)
        mc.release("forward")
        mc.release_all()


if __name__ == "__main__":
    main()
```

A zero-second key-down stays held:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        try:
            mc.key("sneak", True)
            mc.walk_forward(2)
        finally:
            mc.release_all()


if __name__ == "__main__":
    main()
```

Supported names and aliases are listed in the [WebSocket protocol reference](../reference/websocket.md#key-names).

## Blocking behavior

Timed key operations wait by default:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.move_forward(seconds=2)  # Python waits


if __name__ == "__main__":
    main()
```

Return immediately when independent Python work should continue:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.move_forward(seconds=2, blocking=False)
        while True:
            state = mc.state()
            print(state["position"])
            if state["pause_screen"]:
                break


if __name__ == "__main__":
    main()
```

The mod still releases the key after two seconds. `async_=True` has the same effect as `blocking=False`; it is not an `asyncio` API.

## Walk a measured distance

`walk_forward()` polls position instead of trusting a fixed duration:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.walk_forward(5)
        mc.walk_forward(-2)  # walk backward
        mc.walk_forward(8, sprint=True, tolerance=0.25, timeout=10)


if __name__ == "__main__":
    main()
```

In blocking mode it:

1. records the starting position;
2. holds forward or backward;
3. polls horizontal distance;
4. releases input after reaching the target or timing out.

It measures displacement, not path length. Collisions, knockback, water, and sideways motion can affect the result.

## Walk toward a block

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.walk_to_block(10, 64, -3, stop_distance=1.5, timeout=15)


if __name__ == "__main__":
    main()
```

Blocking `walk_to_block()` uses safe local navigation by default. It scans the
nearby blocks, builds a graph of places where a two-block-tall player can
stand, and uses A* to select a route. The default route:

- walks around solid obstacles;
- refuses drops deeper than one block;
- keeps a safety cell between the route and deeper cliff edges;
- avoids water, lava, fire, cactus, magma, powder snow, berry bushes, wither
  roses, and campfires; and
- prefers open or level terrain over covered, descending terrain that may be a
  cave.

Forward stays held while the player follows a planned segment. Camera updates
steer smoothly between waypoints instead of stopping and restarting movement
for every correction. The navigator considers a waypoint complete either when
the player comes within the configured tolerance or when the player safely
passes it inside a narrow corridor. This prevents smooth movement from turning
back and circling around a corner missed by a fraction of a block.

Stall detection measures decreasing distance to the active waypoint. Walking
sideways or in a circle no longer counts as useful progress. When progress
stops, the navigator tries one short jump, then releases input, rescans the
terrain, and replans if the jump did not help.

Before starting forward movement, the navigator finishes large camera turns.
Forward remains held through straight sections and gentle corrections, but a
sharp corner temporarily uses sneak speed so the player does not walk a wide
circle around a one-block waypoint. Forward is released only for a near-U-turn.
If momentum carries the player past a waypoint outside its safe corridor,
navigation replans from the new position instead of turning around to chase the
missed point. Uphill steps trigger one jump per waypoint rather than
continuously refreshing the jump key.

Camera interpolation runs inside the mod at roughly one update per rendered
frame. Python sends one timed yaw/pitch target per steering interval, and a new
target continues from the camera's current angle. This avoids visible 10 Hz
camera jumps without flooding the WebSocket with animation frames.

Use the explicit navigator when you want to tune those decisions:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.navigate_to_block(
            10,
            64,
            -3,
            stop_distance=1.5,
            scan_radius=14,
            max_drop=0,
            avoid_cliffs=True,
            avoid_water=True,
            avoid_hazards=True,
            avoid_caves=True,
            cave_penalty=6.0,
            timeout=30,
        )


if __name__ == "__main__":
    main()
```

`max_drop=0` only permits level and upward transitions. The normal default of
`1` permits a one-block descent. Disabling `avoid_cliffs` removes the safety
margin, but transitions deeper than `max_drop` are still not planned.

For normal surface travel, keep `max_drop=1`. Use `0` only when the automation
must never step downhill; on rolling terrain it can make an otherwise easy
destination unreachable.

### How cave avoidance works

The block scan does not report a semantic “this is a cave” flag. The planner
therefore uses a soft heuristic: a standing cell costs more when solid blocks
form a nearby roof or when the route descends below the current planning
height. It chooses an open detour when the extra cost is worthwhile, but it can
still use a covered route when no open route exists.

Set `avoid_caves=False` to choose mainly by path length:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.navigate_to_block(10, 64, -3, avoid_caves=False)


if __name__ == "__main__":
    main()
```

### Smooth direct steering

For an open, already-checked area, skip path planning but keep continuous
movement and live steering:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.walk_to_block(10, 64, -3, pathfinding=False)


if __name__ == "__main__":
    main()
```

Direct mode holds forward, smoothly corrects yaw, and tries steering offsets
and occasional jumps after a stall. It does not inspect the ground ahead.

Non-blocking `walk_to_block(..., blocking=False)` also uses the direct one-shot
estimate because safe navigation requires repeated scans and state checks.

!!! warning "Local navigation, not omniscient navigation"

    Each scan is limited to radius 16. Far targets are reached through local
    segments with a brief stop to rescan between them. The planner does not
    predict moving entities, block changes, knockback, or every unusual block
    collision shape. It replans after a stall, but consequential automation
    should still use timeouts, a practice world, and the Escape stop signal.

If movement appears to freeze, enable the
[socket and navigation debug trace](../troubleshooting.md#a-movement-call-appears-to-block)
to distinguish a slow scan, missing response, rejected command, and physical
movement stall.

Stop farther away when the destination block should remain in front of the player:

```python
from minecraft_remote import MinecraftRemote


def nearest_log(mc: MinecraftRemote) -> dict | None:
    logs = mc.find_nearby_blocks("minecraft:oak_log", radius=8)
    return min(logs, key=lambda block: block["distance"], default=None)


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        log = nearest_log(mc)
        if log is None:
            print("No oak log found")
            return
        mc.walk_to_block(log["x"], log["y"], log["z"], stop_distance=2.5)
        mc.look_at(log["x"], log["y"], log["z"])


if __name__ == "__main__":
    main()
```

## Relative and absolute looking

Use `look()` for a relative turn:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.look(yaw=90)    # turn right or left according to Minecraft yaw convention
        mc.look(pitch=20)  # change vertical angle


if __name__ == "__main__":
    main()
```

Use `set_look()` for an absolute orientation:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.set_look(yaw=0, pitch=0, seconds=0.3)


if __name__ == "__main__":
    main()
```

All three helpers animate inside the mod by default and follow the shortest yaw
direction. Set `seconds=0` for an immediate change. The older `steps` argument
is retained for source compatibility but no longer controls interpolation:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.set_look(180, 0, seconds=0)


if __name__ == "__main__":
    main()
```

Use `look_at()` when coordinates are more meaningful than angles:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.look_at(x=12, y=65, z=-8)  # aims at block center
        mc.look_at(x=12.2, y=65.9, z=-8.1, center=False)


if __name__ == "__main__":
    main()
```

## Verify an aim before acting

`look_at()` points toward a coordinate, but another block may obstruct the view:

```python
from minecraft_remote import MinecraftRemote


def nearest_log(mc: MinecraftRemote) -> dict | None:
    logs = mc.find_nearby_blocks("minecraft:oak_log", radius=8)
    return min(logs, key=lambda block: block["distance"], default=None)


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        target = nearest_log(mc)
        if target is None:
            print("No oak log found")
            return
        mc.look_at(target["x"], target["y"], target["z"])
        visible = mc.state()["looking_at"]

        if (
            visible.get("type") == "block"
            and visible.get("x") == target["x"]
            and visible.get("y") == target["y"]
            and visible.get("z") == target["z"]
        ):
            mc.attack()
        else:
            print("Target is not under the crosshair")


if __name__ == "__main__":
    main()
```

This observe-after-act pattern prevents many accidental interactions.

## Clean up on errors

Measured movement helpers release their own keys in `finally` blocks. Your multi-step automation should still have a top-level cleanup:

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteError


def main() -> None:
    with MinecraftRemote() as mc:
        try:
            mc.resume_game()
            mc.walk_forward(5)
            mc.look(yaw=90)
            mc.walk_forward(2)
        except MinecraftRemoteError as error:
            print(f"Stopped: {error}")
        finally:
            mc.release_all()


if __name__ == "__main__":
    main()
```
