# Safe automation

Minecraft changes while a script runs. Treat every action as a small feedback loop: observe, decide, act, and verify.

## Always release held input

Timed keys release automatically on the mod side. For manual holds, use `try`/`finally`:

```python
from minecraft_remote import MinecraftRemote

with MinecraftRemote() as mc:
    mc.resume_game()
    try:
        mc.key("forward", True)
        # Observe the world while movement continues.
        print(mc.state()["position"])
    finally:
        mc.release_all()
```

The context manager closes the socket, but closing a socket is not a substitute for releasing a key. Call `release_all()` explicitly in cleanup paths.

## Bound every loop

Use `time.monotonic()` for deadlines because it is not affected by wall-clock changes:

```python
import time

deadline = time.monotonic() + 5.0
while time.monotonic() < deadline:
    state = mc.state()
    if state.get("pause_screen"):
        mc.release_all()
        break
    if state["looking_at"].get("id") == "minecraft:diamond_ore":
        mc.attack()
        break
    time.sleep(0.1)
else:
    raise TimeoutError("Target was not found within five seconds")
```

Avoid unbounded `while True` loops around movement, mining, inventory clicks, or network calls.

## Verify before destructive actions

Commands such as `attack()`, `use()`, and `click_slot()` act on current game state. Read that state immediately before acting:

```python
target = mc.state()["looking_at"]
if target.get("type") == "block" and target.get("id") == "minecraft:oak_log":
    mc.attack()
```

For inventory work, inspect `container()` after opening a screen. Container slot numbers differ by screen, and stale slot assumptions can move the wrong item.

## Keep scans focused

`scan_blocks()` examines a cube and the server caps the radius at 16. Prefer the smallest useful radius, then filter by namespaced IDs:

```python
ores = {
    "minecraft:iron_ore",
    "minecraft:deepslate_iron_ore",
}
nearby = [block for block in mc.scan_blocks(radius=6) if block["id"] in ores]
nearby.sort(key=lambda block: block["distance"])
```

Shorter scans reduce work on Minecraft's client thread and make decisions easier to reason about.
