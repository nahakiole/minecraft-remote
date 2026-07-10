# Structuring a Python bot

A single script is ideal for learning. Once navigation, inventory rules, and configuration start competing for attention, split by responsibility rather than by script length.

## A practical layout

```text
my-minecraft-bot/
├── pyproject.toml
├── src/
│   └── my_bot/
│       ├── __init__.py
│       ├── main.py
│       ├── config.py
│       ├── navigation.py
│       ├── inventory.py
│       └── observations.py
└── tests/
    ├── test_navigation.py
    └── test_inventory.py
```

- `main.py` owns the client lifecycle and the high-level sequence.
- `observations.py` converts raw response dictionaries into small domain values.
- `navigation.py` contains movement decisions, not inventory logic.
- `inventory.py` contains item and container rules, not connection setup.
- `config.py` holds tunable values such as radii, timeouts, and target IDs.

Do not name your script `minecraft_remote.py`; that shadows the installed package and makes imports fail in a confusing way.

## Pass the client in

Create one client at the program boundary and pass it to functions. This keeps connection ownership obvious and makes functions testable.

```python
from minecraft_remote import MinecraftRemote


def nearest_block(mc: MinecraftRemote, block_id: str, radius: int = 6) -> dict | None:
    matches = [block for block in mc.scan_blocks(radius) if block["id"] == block_id]
    return min(matches, key=lambda block: block["distance"], default=None)


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        print(nearest_block(mc, "minecraft:oak_log"))
```

Avoid hiding a global client inside utility modules. Global connection state makes cleanup and testing harder.

## Separate decisions from effects

Pure functions are easy to test without Minecraft:

```python
def closest(blocks: list[dict], allowed_ids: set[str]) -> dict | None:
    candidates = [block for block in blocks if block["id"] in allowed_ids]
    return min(candidates, key=lambda block: block["distance"], default=None)
```

The game-facing layer can call `scan_blocks()`, feed its result to `closest()`, and then decide whether to move. Most bot logic can be tested with ordinary dictionaries.

## Keep the main sequence readable

Prefer a high-level `main()` that reads like the behavior you intend:

```python
def run(mc: MinecraftRemote) -> None:
    target = observe_target(mc)
    if target is None:
        return
    approach_target(mc, target)
    collect_target(mc, target)
```

Each effectful helper should document its timeout, expected starting state, and cleanup behavior.
