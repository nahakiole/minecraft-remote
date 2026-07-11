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


if __name__ == "__main__":
    main()
```

Avoid hiding a global client inside utility modules. Global connection state makes cleanup and testing harder.

## Separate decisions from effects

Pure functions are easy to test without Minecraft:

```python
from minecraft_remote import MinecraftRemote


def closest(blocks: list[dict], allowed_ids: set[str]) -> dict | None:
    candidates = [block for block in blocks if block["id"] in allowed_ids]
    return min(candidates, key=lambda block: block["distance"], default=None)


def main() -> None:
    with MinecraftRemote() as mc:
        blocks = mc.scan_blocks(radius=6)
        print(closest(blocks, {"minecraft:oak_log", "minecraft:birch_log"}))


if __name__ == "__main__":
    main()
```

The game-facing layer can call `scan_blocks()`, feed its result to `closest()`, and then decide whether to move. Most bot logic can be tested with ordinary dictionaries.

## Keep the main sequence readable

Prefer a high-level `main()` that reads like the behavior you intend:

```python
from minecraft_remote import MinecraftRemote


def observe_target(mc: MinecraftRemote) -> dict | None:
    logs = mc.find_nearby_blocks("minecraft:oak_log", radius=6)
    return min(logs, key=lambda block: block["distance"], default=None)


def approach_target(mc: MinecraftRemote, target: dict) -> None:
    mc.walk_to_block(target["x"], target["y"], target["z"], stop_distance=2.5)


def collect_target(mc: MinecraftRemote, target: dict) -> None:
    mc.look_at(target["x"], target["y"], target["z"])
    print("Ready to collect:", target["id"])


def run(mc: MinecraftRemote) -> None:
    target = observe_target(mc)
    if target is None:
        print("No oak log found")
        return
    approach_target(mc, target)
    collect_target(mc, target)


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        run(mc)


if __name__ == "__main__":
    main()
```

Each effectful helper should document its timeout, expected starting state, and cleanup behavior.

## Add a project file

A small bot can depend on the SDK directly from GitHub or a local checkout:

```toml
[project]
name = "my-minecraft-bot"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
    "minecraft-remote @ https://github.com/nahakiole/minecraft-remote/archive/refs/tags/v0.7.3.zip",
]

[project.scripts]
my-bot = "my_bot.main:main"

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"
```

With the `src/my_bot/main.py` layout, `uv run my-bot` can launch the program after installation.

Pin a tag or commit for repeatable behavior. Update deliberately after testing against a matching mod version.

## Use small domain types at module boundaries

Raw dictionaries are convenient at the SDK boundary. Internal code becomes easier to understand with a dataclass:

```python
from dataclasses import dataclass

from minecraft_remote import MinecraftRemote


@dataclass(frozen=True, slots=True)
class BlockTarget:
    id: str
    x: int
    y: int
    z: int
    distance: float


def as_target(block: dict) -> BlockTarget:
    return BlockTarget(
        id=block["id"],
        x=int(block["x"]),
        y=int(block["y"]),
        z=int(block["z"]),
        distance=float(block["distance"]),
    )


def main() -> None:
    with MinecraftRemote() as mc:
        blocks = mc.scan_blocks(radius=4)
        if blocks:
            print(as_target(min(blocks, key=lambda block: block["distance"])))
        else:
            print("No blocks found")


if __name__ == "__main__":
    main()
```

Convert once after observation instead of scattering casts and string keys throughout navigation logic.

## Test decisions without Minecraft

```python
import unittest

from minecraft_remote import MinecraftRemote


def closest(blocks: list[dict], allowed_ids: set[str]) -> dict | None:
    candidates = [block for block in blocks if block["id"] in allowed_ids]
    return min(candidates, key=lambda block: block["distance"], default=None)


class ClosestTests(unittest.TestCase):
    def test_returns_nearest_allowed_block(self) -> None:
        blocks = [
            {"id": "minecraft:stone", "distance": 1.0},
            {"id": "minecraft:oak_log", "distance": 4.0},
            {"id": "minecraft:oak_log", "distance": 2.0},
        ]

        result = closest(blocks, {"minecraft:oak_log"})

        self.assertIsNotNone(result)
        self.assertEqual(result["distance"], 2.0)


def main() -> None:
    with MinecraftRemote() as mc:
        print("Minecraft connection:", mc.ping())
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ClosestTests)
    unittest.TextTestRunner(verbosity=2).run(suite)


if __name__ == "__main__":
    main()
```

Mock the client only for thin game-facing functions. Keep most selection, geometry, recipe, and stop-policy code pure.

## Centralize policy

Put tunable safety values together:

```python
from dataclasses import dataclass

from minecraft_remote import MinecraftRemote


@dataclass(frozen=True)
class BotConfig:
    scan_radius: int = 8
    movement_timeout: float = 10.0
    minimum_health: float = 8.0
    maximum_targets: int = 20


def main() -> None:
    with MinecraftRemote() as mc:
        config = BotConfig()
        blocks = mc.scan_blocks(config.scan_radius)
        print(f"Observed {len(blocks)} blocks with {config=}")


if __name__ == "__main__":
    main()
```

Passing a configuration object makes test scenarios explicit and prevents magic numbers from drifting across modules.
