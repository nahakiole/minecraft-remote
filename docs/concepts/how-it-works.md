# How it works

Minecraft Remote has two parts that communicate over a local WebSocket connection.

```text
Your Python program
        │
        │ JSON request/response
        ▼
ws://127.0.0.1:8765
        │
        ▼
Minecraft Remote Fabric mod
        │
        ├── reads player, world, screen, and inventory state
        └── schedules commands on Minecraft's client thread
```

## The Fabric mod

The mod starts when the Minecraft client starts. Unless disabled in its configuration, it listens on `127.0.0.1:8765`. Commands that inspect or alter Minecraft are scheduled on Minecraft's client thread so they use the game's own state and input systems.

Timed camera commands are interpolated by the mod rather than by repeated
Python requests. This keeps walking turns smooth even when socket timing is not
perfect. Opening the pause menu, calling `release_all`, or disconnecting the
client cancels an active camera animation together with managed input.

The server does not start a world for you. Minecraft must be running with the mod loaded, and most commands require an open single-player world.

## The Python client

`MinecraftRemote` is a synchronous client. A method sends one JSON request and waits for the matching response:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        result = mc.ping()
        print(result)  # {'ok': True}


if __name__ == "__main__":
    main()
```

The context manager calls `connect()` on entry and `close()` on exit. You can also manage the connection manually, but the context manager is the safest default.

## Command lifecycle

For `mc.scan_blocks(radius=6)`, the sequence is:

1. Python allocates a request ID.
2. The client sends `{"id": 1, "method": "scan_blocks", "params": {"radius": 6}}`.
3. The mod schedules the scan on Minecraft's client thread.
4. The mod sends a result with the same ID.
5. The SDK extracts and returns the `blocks` list.

Individual request/response pairs are serialized within one client instance. This prevents threads from consuming each other's replies, but it does not make simultaneous game-control decisions safe. Coordinate higher-level automation yourself.

## Blocking and non-blocking actions

Timed key helpers block the Python caller by default:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.move_forward(seconds=1.0)  # returns after about one second


if __name__ == "__main__":
    main()
```

The mod always schedules the timed release. `blocking=False` only changes whether Python waits:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.move_forward(seconds=1.0, blocking=False)
        print("Python continues while Minecraft moves")


if __name__ == "__main__":
    main()
```

`async_=True` is an alias for `blocking=False`. These methods are not `asyncio` coroutines and should not be awaited.

Measured helpers such as `walk_forward()` and `walk_to_block()` are different:
in blocking mode they repeatedly inspect player state. Target navigation also
scans blocks, plans local standing cells, and keeps forward held while steering
through a route. The planner also counts breaking a leaf or an earth block and
placing a block as possible steps, each with a time cost, so a walk can dig or
build its way through when that is clearly shorter (see
[Smart walking](../guides/movement-looking.md#smart-walking-break-dig-and-build-on-the-way)).
Non-blocking movement can only estimate a timed direct action.

A timed key press (`key` with `seconds`) is counted in game ticks inside the
mod, not in milliseconds, so it moves the player the same distance however
fast the game draws frames. That is what makes `walk_forward()` exact for
short distances.

## Focus and the pause-menu stop signal

Input commands focus the Minecraft window. Call `resume_game()` before starting an automation:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        mc.walk_forward(4)


if __name__ == "__main__":
    main()
```

`resume_game()` focuses Minecraft and closes an already-open single-player pause menu. After the automation starts, opening that pause menu acts as a stop signal. Input commands release managed keys and return a `Game is paused` error rather than silently closing the menu.

Minecraft also opens the pause menu by itself when its window loses focus, for example when you click the terminal. The mod tells the two apart: a focus-loss pause is reported as `focus_paused` rather than `pause_screen`, and the next input command brings the window back and closes that menu instead of failing. Only a pause menu the player opens with Escape stops the program.

Read-only commands such as `state()` remain useful for diagnosing what happened.

## What this project is not

- It is not a server plugin and does not expose a Minecraft server console.
- Navigation is based on repeated local block scans, not a persistent or
  unlimited world map.
- It is not designed for untrusted network access.
- It does not send OS-level mouse movement or keyboard events.
- `chat()` displays a local system message; it does not send a multiplayer chat message.

The primitives are intentionally small. Reliable behavior comes from combining observation, bounded actions, and verification.
