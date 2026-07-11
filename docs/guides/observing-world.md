# Observe the world

Reliable automation starts by reading live state and reducing it to a small decision.

## Inspect player state

```python
from pprint import pprint

from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        pprint(mc.state())


if __name__ == "__main__":
    main()
```

`state()` is read-only and does not require `resume_game()`. It does require an open world. Use it for health checks, stop conditions, position tracking, and crosshair targeting.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        state = mc.state()
        if state["health"] <= 6:
            mc.chat("Low health: stopping automation")
            mc.release_all()


if __name__ == "__main__":
    main()
```

When a script only needs coordinates, use the named convenience properties:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        position = mc.player_position
        print(position.x, position.y, position.z)

        x, y, z = position  # unpacking also works
        print(mc.player_y)   # convenient for one coordinate


if __name__ == "__main__":
    main()
```

`player_position` makes one state request. Each of `player_x`, `player_y`, and
`player_z` makes its own fresh request, so save one position snapshot when the
three coordinates must describe the same instant.

## Inspect the crosshair

Check the target type before using block or entity fields:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        target = mc.looking_at
        match target.get("type"):
            case "block":
                print(f"Block: {target['id']} at {target['x']} {target['y']} {target['z']}")
            case "entity":
                print(f"Entity: {target['entity_type']} id={target['entity_id']}")
            case _:
                print("Nothing actionable under the crosshair")


if __name__ == "__main__":
    main()
```

This example uses structural pattern matching, available because the SDK requires Python 3.10 or newer.

`looking_at` is a fresh shortcut for `state()["looking_at"]`. Use `state()`
instead when the same decision also needs health, position, pause, or screen
information, so all values come from one snapshot.

## Scan for blocks

`scan_blocks(radius)` returns non-air blocks in a cube centered on the player's block position. The server clamps the radius to `1..16`.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        TARGETS = {
            "minecraft:diamond_ore",
            "minecraft:deepslate_diamond_ore",
        }

        blocks = mc.scan_blocks(radius=8)
        diamonds = [block for block in blocks if block["id"] in TARGETS]
        diamonds.sort(key=lambda block: block["distance"])

        for block in diamonds:
            print(
                f"{block['id']} at ({block['x']}, {block['y']}, {block['z']}) "
                f"distance={block['distance']:.1f}"
            )


if __name__ == "__main__":
    main()
```

!!! note "A scan is not line-of-sight"

    Block scans include blocks behind walls and underground. Before interacting, aim at the block and verify the crosshair target, or move until it is reachable.

For a single exact block ID, `find_nearby_blocks()` is a convenient filter:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        logs = mc.find_nearby_blocks("minecraft:oak_log", radius=10)
        nearest = min(logs, key=lambda block: block["distance"], default=None)


if __name__ == "__main__":
    main()
```

## Scan for entities

`scan_entities(radius)` searches an inflated box around the player and excludes the local player. The radius is clamped to `1..64`.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        animals = {
            "minecraft:cow",
            "minecraft:sheep",
            "minecraft:pig",
        }

        nearby = [entity for entity in mc.scan_entities(16) if entity["type"] in animals]
        for entity in sorted(nearby, key=lambda item: item["distance"]):
            print(f"{entity['name']}: {entity['distance']:.1f} blocks, id={entity['id']}")


if __name__ == "__main__":
    main()
```

Use the numeric runtime `id` with `interact_entity()`:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        nearest_cow = min(
            (entity for entity in mc.scan_entities(12) if entity["type"] == "minecraft:cow"),
            key=lambda entity: entity["distance"],
            default=None,
        )
        if nearest_cow and nearest_cow["distance"] <= 4:
            mc.interact_entity(nearest_cow["id"])


if __name__ == "__main__":
    main()
```

Verify the entity still exists immediately before interaction. IDs can become stale when entities unload or the world changes.

## Poll without overwhelming the client

Polling is useful, but scans execute on Minecraft's client thread. Use a delay and the smallest useful query:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        import time

        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            state = mc.state()
            if state["under_water"]:
                print("Player entered water")
                break
            time.sleep(0.1)


if __name__ == "__main__":
    main()
```

State checks can usually be more frequent than block scans. A practical automation might check `state()` every `0.1` seconds and rescan blocks only after moving to a new area.

## Turn observations into pure data

Keep selection logic separate from the live client:

```python
from collections.abc import Iterable

from minecraft_remote import MinecraftRemote


TARGETS = {
    "minecraft:diamond_ore",
    "minecraft:deepslate_diamond_ore",
}


def nearest_matching(blocks: Iterable[dict], ids: set[str]) -> dict | None:
    return min(
        (block for block in blocks if block["id"] in ids),
        key=lambda block: block["distance"],
        default=None,
    )


def main() -> None:
    with MinecraftRemote() as mc:
        target = nearest_matching(mc.scan_blocks(8), TARGETS)
        print(target or "No matching ore found")


if __name__ == "__main__":
    main()
```

The function can be unit-tested with ordinary dictionaries, while the small calling layer owns the live Minecraft interaction.
