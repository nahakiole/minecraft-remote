# Minecraft Remote

Minecraft Remote is a client-side Fabric mod and synchronous Python SDK for programming a local Minecraft Java Edition single-player world. Observe the player and nearby world, move and look, interact with blocks and entities, and automate inventory screens without desktop mouse automation.

```python
from minecraft_remote.easy import mc

mc.resume_game()
mc.chat("Hello from Python")
mc.walk_forward(3)
mc.turn_right()
print(mc.nearest_block("oak_log"))
```

[Get started](getting-started.md){ .md-button .md-button--primary }
[Browse the API](reference/client.md){ .md-button }

## Start here

- **New to programming?** Follow [Getting started](getting-started.md), then work through the [First adventures](tutorials/index.md) lessons. Keep the [cheat sheet](cheat-sheet.md) and the [words to know](glossary.md) open while you code.
- **New to the project?** Follow [Getting started](getting-started.md), then learn [how the pieces fit together](concepts/how-it-works.md).
- **Building an automation?** Start with [observing the world](guides/observing-world.md), [movement and looking](guides/movement-looking.md), and [safe automation](guides/safe-automation.md).
- **Working with items?** Read [inventory and crafting](guides/inventory-crafting.md): `craft` and `recipes`, then slot and click semantics.
- **Playing survival?** [Survive: eat, sleep, smelt, fight, trade](guides/survival.md) looks after your player, and [Advancements with Python](guides/advancements.md) shows which advancements a program can earn.
- **Looking for complete code?** Browse the [example programs](examples/index.md).
- **Looking up a method?** The [Python API reference](reference/client.md) is generated directly from the package's signatures and docstrings.

!!! warning "Single-player automation"

    The default server only accepts connections through `127.0.0.1`. Keep it that way unless you understand the security implications. The project is intended for local single-player programming experiments, not public multiplayer automation.

## What the interface can do

| Area | Examples |
| --- | --- |
| Observe | player state, crosshair target, inventory, open containers, `time_of_day`, `clock`, `is_day`, `is_raining`, `is_thundering`, `is_sneaking`, `health`, `food`, `is_hungry`, `is_alive`, `xp_level`, `dimension`, `biome`, `light`, `is_in_water`, `is_in_lava`, `is_on_fire` |
| Search | nearby non-air blocks and entities, the block at one exact spot with `block_at` (air, crop growth, door state) |
| Move | timed keys, exact short walks (`walk_forward(1)` moves one block), sprinting (`sprint=True`), smooth local A* navigation in eight directions that can break leaves, dig earth and place blocks on the way (`blocks_placed`, `blocks_broken`) |
| Look | relative turns, absolute angles, aim at a coordinate |
| Act | mine blocks, `pick_up_items` afterwards, attack, use an item, interact with blocks and entities |
| Build | place blocks with `place_block` (ladders and torches attach to walls), at spots such as `position_ahead(2)`, on a free spot with `place_nearby`, straight up under your feet with `pillar_up`, or many at once with `build` |
| Inventory | `count` and `has` items, `hold` the best matching item, `craft` from about 400 recipes (armor, shields, bows, books, redstone parts and more), `recipes("iron_*")`, `craftable_now`, `drop` items, `equip` armor, `close_screen`, select hotbar slots, send container slot clicks |
| Chests | `open_chest`, `chest_items`, `put_in_chest`, `take_from_chest` |
| Chat | `chat` to the player, `read_chat` for new lines, `ask` for a typed answer, `command` to run a Minecraft command and read its answer (cheats on) |
| Survive | `eat`, `smelt` in a furnace, blast furnace or smoker, `sleep_in_bed`, `use_on` an item on a block or creature (buckets, hoes, seeds, bone meal, shears, flint and steel), `respawn` after dying |
| Fight | `fight` a creature until it is gone (stops on low health), `attack_entity` for one hit |
| Villagers and enchanting | `open_trades`, `trade` by number or item name, `enchant` at an enchanting table |
| Advancements | `advancements`, `advancement`, `has_advancement`, `advancements_left`, with progress and the steps still missing |
| Wait | `wait(seconds)` pauses a program and still stops it when the pause menu opens; `wait_until(condition, timeout)` waits until something is true |
| Animals | `find_animals` and `nearest_animal`, with `is_animal` and `is_monster` on every entity |

The target-walking helper scans local terrain with real collision shapes
(so open doors, gates and slabs are understood), avoids cliffs and common
hazards, routes around obstacles, and steers continuously along its route. When
it is clearly shorter or the only way, it breaks leaves, digs through dirt, and
places cheap blocks from the inventory (a step, a pillar, a short bridge); each
of these can be switched off. It replans local segments rather than building
an unlimited map of the world.

## Design goals

- **Local by default.** The server binds to loopback and rejects non-local clients unless explicitly configured otherwise.
- **Minecraft-native input.** Key mappings and container clicks are sent through the game, avoiding OS-specific cursor coordinates.
- **Small composable primitives.** The SDK exposes state and actions that ordinary Python functions can combine.
- **Visible and interruptible.** Opening the pause menu stops input commands and releases held movement keys.
- **Useful for learning.** Blocks and entities have friendly attributes such as `block.name` and `block.x`, and are still plain dictionaries, so programs can start simple and grow into typed, tested projects.

## A slightly larger example

Short programs can use easy mode, like the one at the top of this page;
larger ones use the full form with a `main()` function — see
[Project structure](guides/project-structure.md).

This program finds the nearest oak log in scan range, turns toward it, and approaches it:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        log = mc.nearest_block("oak_log", radius=10)

        if log is None:
            mc.chat("No oak log found")
        else:
            mc.chat(f"Found {log.name} {log.distance:.0f} blocks away")
            mc.look_at(log)
            mc.walk_to(log)


if __name__ == "__main__":
    main()
```

See [Find and approach a block](examples/find-block.md) for a version with filtering, error handling, and a command-line interface.
