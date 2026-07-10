# Minecraft Remote

Minecraft Remote is a client-side Fabric mod and a small synchronous Python SDK for automating a local Minecraft Java Edition single-player world. The mod exposes player state, movement, looking, inventory actions, block and entity scans, and basic interactions over a loopback-only WebSocket server.

```python
from minecraft_remote import MinecraftRemote

with MinecraftRemote() as mc:
    mc.resume_game()
    mc.chat("Hello from Python")
    mc.walk_forward(3)
    print(mc.state()["looking_at"])
```

## Start here

- Follow [Getting started](getting-started.md) to build the mod, install the Python package, and run a first script.
- Read [Safe automation](guides/safe-automation.md) before writing loops that hold keys or modify the world.
- Use [Structuring a Python bot](guides/project-structure.md) when an experiment grows beyond one file.
- Browse the [Python API reference](reference/client.md), generated directly from the package's type signatures and docstrings.

!!! warning "Single-player automation"

    The default server only accepts connections through `127.0.0.1`. Keep it that way unless you understand the security implications. The project is intended for local single-player programming experiments, not public multiplayer automation.

## What the interface can do

| Area | Examples |
| --- | --- |
| Observe | player state, crosshair target, inventory, open containers |
| Search | nearby non-air blocks and entities |
| Move | timed keys, measured walking, lightweight target walking |
| Look | relative turns, absolute angles, aim at a coordinate |
| Act | attack, use an item, interact with blocks and entities |
| Inventory | select hotbar slots and send container slot clicks |

The target-walking helper makes small corrections when it gets stuck, but it is not a complete pathfinder. Design automation around short, observable steps.
