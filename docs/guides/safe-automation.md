# Safe automation

Minecraft changes while a script runs. Treat every action as a small feedback loop: observe, decide, act, and verify.

## Start in a disposable test world

Develop destructive automation in a copy or throwaway world. Keep the initial radius, distance, and iteration counts small. Verify one action before putting it inside a loop.

## Always release held input

Timed keys release automatically on the mod side. For manual holds, use `try`/`finally`:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        try:
            mc.key("forward", True)
            # Observe the world while movement continues.
            print(mc.state()["position"])
        finally:
            mc.release_all()


if __name__ == "__main__":
    main()
```

Call `release_all()` explicitly in cleanup paths so input stops before your
next decision. As a final safety net, the mod also releases all managed keys
when a WebSocket disconnects. Disconnect detection is asynchronous, so it is
not a substitute for normal cleanup.

## Bound every loop

Use `time.monotonic()` for deadlines because it is not affected by wall-clock changes:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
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


if __name__ == "__main__":
    main()
```

Avoid unbounded `while True` loops around movement, mining, inventory clicks, or network calls.

## Verify before destructive actions

Commands such as `attack()`, `use()`, and `click_slot()` act on current game state. Read that state immediately before acting:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        target = mc.state()["looking_at"]
        if target.get("type") == "block" and target.get("id") == "minecraft:oak_log":
            mc.attack()


if __name__ == "__main__":
    main()
```

For inventory work, inspect `container()` after opening a screen. Container slot numbers differ by screen, and stale slot assumptions can move the wrong item.

## Keep scans focused

`scan_blocks()` examines a cube and the server caps the radius at 16. Prefer the smallest useful radius, then filter by namespaced IDs:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        ores = {
            "minecraft:iron_ore",
            "minecraft:deepslate_iron_ore",
        }
        nearby = [block for block in mc.scan_blocks(radius=6) if block["id"] in ores]
        nearby.sort(key=lambda block: block["distance"])


if __name__ == "__main__":
    main()
```

Shorter scans reduce work on Minecraft's client thread and make decisions easier to reason about.

## Catch only the errors you can handle

Every SDK exception inherits from `MinecraftRemoteError`, so existing broad
catches remain compatible. New code should normally catch a narrower type:

| Exception | Meaning |
| --- | --- |
| `MinecraftRemoteTimeoutError` | A socket or blocking helper reached its deadline |
| `MinecraftRemotePauseError` | Escape opened the Game Menu and stopped input |
| `MinecraftRemoteNavigationError` | No safe route was found or navigation stopped progressing |
| `MinecraftRemoteTargetError` | The requested block is not under the crosshair |
| `MinecraftRemoteCommandError` | The mod rejected another valid command |
| `MinecraftRemoteConnectionError` | The WebSocket could not connect, send, or receive |
| `MinecraftRemoteProtocolError` | The response from the mod was malformed |

For example, retrying a timeout must not swallow the Escape stop signal:

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteTimeoutError


def main() -> None:
    with MinecraftRemote() as mc:
        try:
            mc.walk_forward(5, timeout=4)
        except MinecraftRemoteTimeoutError:
            print("Walking was too slow; choose another plan")


if __name__ == "__main__":
    main()
```

`MinecraftRemotePauseError` is not a timeout, so it passes through this catch
and stops the script. If a top-level program wants a friendly pause message,
catch it separately and exit:

```python
from minecraft_remote import MinecraftRemote, MinecraftRemotePauseError


def run_automation(mc: MinecraftRemote) -> None:
    mc.resume_game()
    mc.walk_forward(5, timeout=4)


def main() -> None:
    with MinecraftRemote() as mc:
        try:
            run_automation(mc)
        except MinecraftRemotePauseError:
            print("Stopped because Escape opened the Game Menu")
            raise SystemExit(0)


if __name__ == "__main__":
    main()
```

`MinecraftRemoteTimeoutError` also inherits from Python's built-in
`TimeoutError`, but the SDK-specific name is clearer in automation code.

When several handlers are present, put subclasses before the base class:

```python
from minecraft_remote import (
    MinecraftRemote,
    MinecraftRemoteError,
    MinecraftRemotePauseError,
    MinecraftRemoteTimeoutError,
)


def run_automation(mc: MinecraftRemote) -> None:
    mc.resume_game()
    mc.walk_forward(5, timeout=4)


def main() -> None:
    with MinecraftRemote() as mc:
        try:
            run_automation(mc)
        except MinecraftRemotePauseError:
            raise SystemExit("Stopped with Escape")
        except MinecraftRemoteTimeoutError as error:
            print(f"Timed out: {error}")
        except MinecraftRemoteError as error:
            print(f"Minecraft Remote failed: {error}")


if __name__ == "__main__":
    main()
```

Command errors preserve the server's machine-readable `code` and human
`message` attributes for logging or advanced handling.

## Require confirmation for destructive modes

Command-line programs can make mutation explicit:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        import argparse

        parser = argparse.ArgumentParser()
        parser.add_argument("--yes", action="store_true", help="Actually modify the world")
        args = parser.parse_args()

        target = mc.state()["looking_at"]
        print("Target:", target)
        if not args.yes:
            raise SystemExit("Dry run only; pass --yes to continue")
        mc.attack()


if __name__ == "__main__":
    main()
```

The included attack and use command examples follow this pattern.

## Make stop conditions visible

Report why automation stopped:

```python
from minecraft_remote import MinecraftRemote


def stop_reason(state: dict) -> str | None:
    if state.get("pause_screen"):
        return "pause menu opened"
    if state["health"] <= 6:
        return f"low health ({state['health']})"
    if state["food"] <= 4:
        return f"low food ({state['food']})"
    return None


def main() -> None:
    with MinecraftRemote() as mc:
        reason = stop_reason(mc.state())
        print(reason or "Automation may continue")


if __name__ == "__main__":
    main()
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
