# Movement and looking

Minecraft Remote offers low-level key control, timed movement, measured movement, and camera helpers. Choose the smallest abstraction that matches the task.

## Resume the game first

```python
with MinecraftRemote() as mc:
    mc.resume_game()
    mc.walk_forward(3)
```

`resume_game()` focuses the window and closes an already-open single-player pause menu. Opening the pause menu afterward is an emergency stop signal for input commands.

## Timed keys

`key()` maps friendly names to Minecraft key mappings:

```python
mc.key("forward", True, seconds=0.5)
mc.press("jump", seconds=0.2)
mc.release("forward")
mc.release_all()
```

A zero-second key-down stays held:

```python
try:
    mc.key("sneak", True)
    mc.walk_forward(2)
finally:
    mc.release_all()
```

Supported names and aliases are listed in the [WebSocket protocol reference](../reference/websocket.md#key-names).

## Blocking behavior

Timed key operations wait by default:

```python
mc.move_forward(seconds=2)  # Python waits
```

Return immediately when independent Python work should continue:

```python
mc.move_forward(seconds=2, blocking=False)
while True:
    state = mc.state()
    print(state["position"])
    if state["pause_screen"]:
        break
```

The mod still releases the key after two seconds. `async_=True` has the same effect as `blocking=False`; it is not an `asyncio` API.

## Walk a measured distance

`walk_forward()` polls position instead of trusting a fixed duration:

```python
mc.walk_forward(5)
mc.walk_forward(-2)  # walk backward
mc.walk_forward(8, sprint=True, tolerance=0.25, timeout=10)
```

In blocking mode it:

1. records the starting position;
2. holds forward or backward;
3. polls horizontal distance;
4. releases input after reaching the target or timing out.

It measures displacement, not path length. Collisions, knockback, water, and sideways motion can affect the result.

## Walk toward a block

```python
mc.walk_to_block(10, 64, -3, stop_distance=1.5, timeout=15)
```

The helper aims toward the block center and uses short forward pulses. When progress stalls, it tries yaw offsets and occasional jumps. It is useful in open terrain and simple obstacles.

!!! warning "Not a pathfinder"

    `walk_to_block()` does not build a world graph, avoid cliffs, route around walls, or reason about hazards. Scan and validate the route yourself for consequential automation.

Stop farther away when the destination block should remain in front of the player:

```python
mc.walk_to_block(log["x"], log["y"], log["z"], stop_distance=2.5)
mc.look_at(log["x"], log["y"], log["z"])
```

## Relative and absolute looking

Use `look()` for a relative turn:

```python
mc.look(yaw=90)    # turn right or left according to Minecraft yaw convention
mc.look(pitch=20)  # change vertical angle
```

Use `set_look()` for an absolute orientation:

```python
mc.set_look(yaw=0, pitch=0, seconds=0.3)
```

Both animate by default. Set `seconds=0` for an immediate change:

```python
mc.set_look(180, 0, seconds=0)
```

Use `look_at()` when coordinates are more meaningful than angles:

```python
mc.look_at(x=12, y=65, z=-8)  # aims at block center
mc.look_at(x=12.2, y=65.9, z=-8.1, center=False)
```

## Verify an aim before acting

`look_at()` points toward a coordinate, but another block may obstruct the view:

```python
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
```

This observe-after-act pattern prevents many accidental interactions.

## Clean up on errors

Measured movement helpers release their own keys in `finally` blocks. Your multi-step automation should still have a top-level cleanup:

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteError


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
```
