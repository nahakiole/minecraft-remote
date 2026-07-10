# Python tips and tricks

These patterns are especially useful when working with Minecraft Remote's dictionary-shaped responses.

## Use `get()` for optional response fields

The crosshair target changes shape depending on whether it points at a block, entity, or nothing:

```python
looking_at = mc.state().get("looking_at", {})
if looking_at.get("type") == "block":
    print(looking_at["id"], looking_at["x"], looking_at["y"], looking_at["z"])
```

Use `[]` for fields guaranteed by the state you just checked, and `.get()` for optional fields.

## Let `min()` handle an empty search

```python
nearest = min(
    (block for block in mc.scan_blocks(8) if block["id"] == "minecraft:oak_log"),
    key=lambda block: block["distance"],
    default=None,
)
```

The generator avoids building an intermediate list, and `default=None` avoids a separate empty-list check.

## Use sets for membership tests

```python
dangerous = {"minecraft:lava", "minecraft:fire"}
hazards = [block for block in mc.scan_blocks(6) if block["id"] in dangerous]
```

Sets communicate that order does not matter and make membership checks efficient.

## Unpack coordinates carefully

```python
target = min(mc.scan_blocks(4), key=lambda block: block["distance"])
mc.look_at(target["x"], target["y"], target["z"])
```

Passing named dictionary fields is clearer than relying on dictionary iteration order. If you use a helper, make the coordinate order explicit:

```python
def coordinates(block: dict) -> tuple[int, int, int]:
    return block["x"], block["y"], block["z"]


mc.look_at(*coordinates(target))
```

## Prefer `enumerate()` for progress

```python
targets = sorted(mc.scan_entities(12), key=lambda entity: entity["distance"])
for number, entity in enumerate(targets, start=1):
    print(f"{number}: {entity['name']} at {entity['distance']:.1f} blocks")
```

## Use a context manager and a main guard

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        print(mc.ping())


if __name__ == "__main__":
    main()
```

The context manager closes the connection even when an exception occurs. The main guard prevents actions from running when a test imports the module.

## Catch the SDK exception at the boundary

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteError


try:
    with MinecraftRemote(timeout=5) as mc:
        mc.resume_game()
        mc.walk_forward(5)
except MinecraftRemoteError as error:
    raise SystemExit(f"Minecraft automation stopped: {error}") from error
```

Catch errors where you can add useful context or stop cleanly. Avoid broad `except Exception: pass`, which hides connection failures and programming errors alike.

## Use `next()` for one matching slot

```python
pickaxe = next(
    (
        slot
        for slot in mc.inventory()["slots"]
        if not slot["empty"] and slot["item"].endswith("_pickaxe")
    ),
    None,
)
```

`next(iterator, None)` expresses “the first match, if any” without indexing an empty list.

## Use `any()` for stop conditions

```python
hazard_ids = {"minecraft:lava", "minecraft:fire"}
if any(block["id"] in hazard_ids for block in mc.scan_blocks(5)):
    mc.release_all()
    raise SystemExit("Hazard nearby")
```

The generator stops at the first match, which is ideal when only the boolean answer matters.

## Use `Counter` for inventory summaries

```python
from collections import Counter


counts = Counter()
for slot in mc.inventory()["slots"]:
    if not slot["empty"]:
        counts[slot["item"]] += slot["count"]

for item_id, count in counts.most_common():
    print(f"{count:>4} {item_id}")
```

`Counter` combines stacks of the same item and provides useful ordering helpers.

## Prefer `time.monotonic()` for deadlines

```python
import time

deadline = time.monotonic() + 5
while time.monotonic() < deadline:
    if mc.state()["on_ground"]:
        break
    time.sleep(0.05)
else:
    raise TimeoutError("Player did not reach the ground")
```

Wall-clock time can jump when the system clock changes. Monotonic time is designed for elapsed durations.

## Adapt raw dictionaries at the boundary

For a larger project, `TypedDict` documents expected response fields without changing runtime behavior:

```python
from typing import TypedDict


class Position(TypedDict):
    x: float
    y: float
    z: float


def horizontal_distance(a: Position, b: Position) -> float:
    return ((a["x"] - b["x"]) ** 2 + (a["z"] - b["z"]) ** 2) ** 0.5
```

Use dataclasses when you also want validation, immutability, or domain methods. Keep the SDK response itself unchanged so debugging output still matches the protocol.
