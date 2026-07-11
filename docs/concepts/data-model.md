# Data model

The SDK returns ordinary Python dictionaries and lists decoded from JSON. Field names are stable API surface, while values describe live Minecraft state.

## Coordinates

Minecraft Remote uses two related coordinate forms:

- `position` contains floating-point entity coordinates such as `{"x": 10.35, "y": 64.0, "z": -2.72}`.
- block coordinates such as `block_x`, `block_y`, and `block_z` are integers.

Methods that target blocks accept block coordinates. `look_at()` adds `0.5` to each coordinate by default so it aims at the block center. Pass `center=False` when supplying an exact world-space point.

## Angles

- `yaw` is horizontal rotation in degrees.
- `pitch` is vertical rotation in degrees and is clamped to `-90` through `90`.
- `look(yaw=..., pitch=...)` applies relative changes.
- `set_look(yaw=..., pitch=...)` uses absolute angles.

Both Python helpers animate the change when `seconds` is greater than zero.

## Player state

`state()` returns a dictionary with these core fields:

| Field | Type | Meaning |
| --- | --- | --- |
| `position` | object | Floating-point `x`, `y`, and `z` position |
| `block_x`, `block_y`, `block_z` | integer | Block containing the player |
| `yaw`, `pitch` | number | Current camera angles |
| `health`, `max_health` | number | Player health |
| `food`, `saturation` | number | Hunger state |
| `experience_level` | integer | Current XP level |
| `on_ground` | boolean | Whether the player is grounded |
| `under_water` | boolean | Whether the player is underwater |
| `selected_hotbar` | integer | Selected zero-based hotbar slot |
| `paused` | boolean | Whether the client is paused |
| `pause_screen` | boolean | Whether the open screen is a pause screen |
| `screen`, `screen_title` | string, optional | Open screen details |
| `looking_at` | object | Current block, entity, or miss target |

Example:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        state = mc.state()
        print(
            f"position=({state['position']['x']:.1f}, "
            f"{state['position']['y']:.1f}, {state['position']['z']:.1f}) "
            f"health={state['health']}/{state['max_health']}"
        )


if __name__ == "__main__":
    main()
```

## Crosshair targets

`state()["looking_at"]` always has a `type`. Its other fields depend on that type.

=== "Block"

    ```json
    {
      "type": "block",
      "position": {"x": 12.0, "y": 65.4, "z": -8.0},
      "x": 12,
      "y": 65,
      "z": -8,
      "id": "minecraft:oak_log",
      "name": "Oak Log",
      "face": "north"
    }
    ```

=== "Entity"

    ```json
    {
      "type": "entity",
      "position": {"x": 9.3, "y": 64.9, "z": -5.1},
      "entity_id": 42,
      "entity_type": "minecraft:cow"
    }
    ```

=== "Miss or none"

    ```json
    {
      "type": "miss",
      "position": {"x": 8.0, "y": 70.0, "z": -12.0}
    }
    ```

Always test `type` before reading type-specific fields.

## Block scan entries

Each result from `scan_blocks()` contains:

```json
{
  "id": "minecraft:stone",
  "x": 10,
  "y": 63,
  "z": -4,
  "distance": 3.7416573867739413
}
```

The distance is measured from the player's block position. The scan contains every non-air block in the cube, so filter early and use the smallest useful radius.

## Entity scan entries

Each result from `scan_entities()` contains:

```json
{
  "id": 42,
  "type": "minecraft:cow",
  "position": {"x": 14.2, "y": 64.0, "z": -1.8},
  "distance": 5.3,
  "name": "Cow"
}
```

The numeric `id` is the value accepted by `interact_entity()`. Entity IDs are live runtime identifiers; do not persist them between world loads.

## Item stacks and slots

An empty slot contains `empty` and its slot numbers:

```json
{"empty": true, "slot": 17}
```

An occupied inventory slot adds item details:

```json
{
  "empty": false,
  "item": "minecraft:oak_log",
  "count": 12,
  "max_count": 64,
  "name": "Oak Log",
  "slot": 17
}
```

Container slots also include `container_slot`, `x`, and `y`. See [Inventory and crafting](../guides/inventory-crafting.md) before sending clicks.
