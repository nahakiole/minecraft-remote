# Minecraft Remote

Minecraft Remote is a client-side Fabric mod and synchronous Python SDK for programming a local Minecraft Java Edition single-player world. Observe the player and nearby world, move and look, interact with blocks and entities, and automate inventory screens without desktop mouse automation.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        mc.chat("Hello from Python")
        mc.walk_forward(3)
        print(mc.state()["looking_at"])


if __name__ == "__main__":
    main()
```

[Get started](getting-started.md){ .md-button .md-button--primary }
[Browse the API](reference/client.md){ .md-button }

## Start here

- **New to the project?** Follow [Getting started](getting-started.md), then learn [how the pieces fit together](concepts/how-it-works.md).
- **Building an automation?** Start with [observing the world](guides/observing-world.md), [movement and looking](guides/movement-looking.md), and [safe automation](guides/safe-automation.md).
- **Working with items?** Read [inventory and crafting](guides/inventory-crafting.md), including slot and click semantics.
- **Looking for complete code?** Browse the [example programs](examples/index.md).
- **Looking up a method?** The [Python API reference](reference/client.md) is generated directly from the package's signatures and docstrings.

!!! warning "Single-player automation"

    The default server only accepts connections through `127.0.0.1`. Keep it that way unless you understand the security implications. The project is intended for local single-player programming experiments, not public multiplayer automation.

## What the interface can do

| Area | Examples |
| --- | --- |
| Observe | player state, crosshair target, inventory, open containers |
| Search | nearby non-air blocks and entities |
| Move | timed keys, measured walking, smooth local A* navigation |
| Look | relative turns, absolute angles, aim at a coordinate |
| Act | attack, use an item, interact with blocks and entities |
| Inventory | select hotbar slots and send container slot clicks |

The target-walking helper scans local terrain, avoids cliffs and common
hazards, routes around obstacles, and steers continuously through its
waypoints. It replans local segments rather than building an unlimited map of
the world.

## Design goals

- **Local by default.** The server binds to loopback and rejects non-local clients unless explicitly configured otherwise.
- **Minecraft-native input.** Key mappings and container clicks are sent through the game, avoiding OS-specific cursor coordinates.
- **Small composable primitives.** The SDK exposes state and actions that ordinary Python functions can combine.
- **Visible and interruptible.** Opening the pause menu stops input commands and releases held movement keys.
- **Useful for learning.** Responses are plain dictionaries and lists, so programs can start simple and grow into typed, tested projects.

## A slightly larger example

This program finds the nearest oak log in scan range, turns toward it, and approaches it:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        logs = mc.find_nearby_blocks("minecraft:oak_log", radius=10)
        nearest = min(logs, key=lambda block: block["distance"], default=None)

        if nearest is None:
            mc.chat("No oak log found")
        else:
            mc.look_at(nearest["x"], nearest["y"], nearest["z"])
            mc.walk_to_block(
                nearest["x"],
                nearest["y"],
                nearest["z"],
                stop_distance=2.5,
            )


if __name__ == "__main__":
    main()
```

See [Find and approach a block](examples/find-block.md) for a version with filtering, error handling, and a command-line interface.
