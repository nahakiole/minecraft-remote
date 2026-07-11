# Safe automation

Minecraft changes while a script runs. Treat every action as a small feedback loop: observe, decide, act, and verify.

## Start in a disposable test world

Develop destructive automation in a copy or throwaway world. Keep the initial radius, distance, and iteration counts small. Verify one action before putting it inside a loop.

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

Call `release_all()` explicitly in cleanup paths so input stops before your
next decision. As a final safety net, the mod also releases all managed keys
when a WebSocket disconnects. Disconnect detection is asynchronous, so it is
not a substitute for normal cleanup.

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

## Separate transport errors from command errors

Server-side failures become `MinecraftRemoteError`:

```python
from minecraft_remote import MinecraftRemoteError


try:
    mc.attack()
except MinecraftRemoteError as error:
    print(f"Minecraft rejected the command: {error}")
```

A refused connection or broken socket can come from `websocket-client` or the standard library instead. Catch broadly only at the top-level program boundary, log the actual exception, and always clean up input.

## Require confirmation for destructive modes

Command-line programs can make mutation explicit:

```python
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--yes", action="store_true", help="Actually modify the world")
args = parser.parse_args()

target = mc.state()["looking_at"]
print("Target:", target)
if not args.yes:
    raise SystemExit("Dry run only; pass --yes to continue")
mc.attack()
```

The included attack and use command examples follow this pattern.

## Make stop conditions visible

Report why automation stopped:

```python
def stop_reason(state: dict) -> str | None:
    if state.get("pause_screen"):
        return "pause menu opened"
    if state["health"] <= 6:
        return f"low health ({state['health']})"
    if state["food"] <= 4:
        return f"low food ({state['food']})"
    return None
```

Clear stop reasons are much easier to debug than a loop that simply returns.

## Safety checklist

Before running a larger automation, answer these questions:

- Is the world disposable or backed up?
- Is the target selection precise and printed before mutation?
- Is every loop bounded by iterations or a monotonic deadline?
- Does every movement have a timeout?
- Are held keys released in `finally`?
- Can Escape stop the run without being automatically dismissed?
- Are health, hazards, and screen state checked at appropriate points?
- Is inventory state reread after every screen transition?
- Does the program verify each destructive action?
- Will errors stop the program instead of being silently ignored?
