# WebSocket protocol

The Python SDK is the recommended interface. This reference documents the underlying JSON protocol for debugging, other languages, and new SDK implementations.

## Transport

- WebSocket URL: `ws://127.0.0.1:8765` by default
- Messages: UTF-8 JSON text objects
- Pattern: one request object followed by one response object
- Authentication: none; rely on loopback binding and local-client rejection

## Request and response envelopes

A request contains an ID, method, and parameter object:

```json
{"id": 1, "method": "state", "params": {}}
```

The successful response repeats the ID:

```json
{"id": 1, "result": {"ok": true}}
```

An error response contains a code and message:

```json
{
  "id": 1,
  "error": {
    "code": "command_failed",
    "message": "Open a single-player world before using this command"
  }
}
```

Use unique IDs per connection. The bundled SDK uses increasing integers and serializes request/response pairs.

## Error codes

| Code | Meaning |
| --- | --- |
| `invalid_json` | The text could not be parsed as JSON |
| `invalid_request` | The root was not an object, `method` was invalid, or `params` was not an object |
| `command_failed` | The method was unknown, parameters were invalid, required game state was missing, or Minecraft rejected the action |

Application-level failures still arrive as valid WebSocket messages. Transport failures such as a refused connection or socket timeout are not protocol error objects.

## Methods

### Connection and screen state

| Method | Parameters | Result |
| --- | --- | --- |
| `ping` | none | `{"ok": true}` |
| `focus` | none | `ok`, window `focused`, client `paused`, `pause_screen`, and optional screen fields |
| `state` | none | Full player, screen, and crosshair state |
| `chat` | `message: string` | `{"ok": true}` after showing a local system message |

`focus` can run before a world is open. `state` and `chat` require a player in an open world.

### Observation

| Method | Parameters | Result |
| --- | --- | --- |
| `scan_blocks` | `radius: integer = 4` | `blocks` array; radius clamped to `1..16` |
| `scan_entities` | `radius: number = 8` | `entities` array; radius clamped to `1..64` |
| `inventory` | none | Player `slots` and `selected_hotbar` |
| `container` | none | Current menu `container_id` and `slots` |

See [Data model](../concepts/data-model.md) for entry fields and examples.

### Input and movement

| Method | Parameters | Result |
| --- | --- | --- |
| `key` | `key`, `down = true`, `seconds = 0` | `{"ok": true}` |
| `release_all` | none | `{"ok": true}` |
| `look` | relative `yaw`, relative `pitch`, optional `seconds = 0` | State when accepted |
| `set_look` | absolute `yaw`, absolute `pitch`, optional `seconds = 0` | State when accepted |

With `seconds=0`, raw look commands change angles immediately. A positive
duration starts mod-side smooth interpolation along the shortest yaw path. The
Python `look()`, `set_look()`, and `look_at()` helpers send one timed target and
wait for it instead of generating many socket frames.

A raw key request:

```json
{
  "id": 2,
  "method": "key",
  "params": {"key": "forward", "down": true, "seconds": 0.5}
}
```

#### Key names

| Action | Accepted names |
| --- | --- |
| Forward | `forward`, `w` |
| Back | `back`, `backward`, `s` |
| Left | `left`, `a` |
| Right | `right`, `d` |
| Jump | `jump`, `space` |
| Sneak | `sneak`, `shift` |
| Sprint | `sprint`, `control`, `ctrl` |
| Attack | `attack`, `left_mouse` |
| Use | `use`, `right_mouse` |
| Drop | `drop`, `q` |
| Inventory | `inventory`, `e` |
| Pick block | `pick_item`, `middle_mouse` |
| Hotbar | `hotbar_1` through `hotbar_9` |

Use the action names rather than keyboard-letter aliases when possible. Minecraft's configured key mapping still determines the actual in-game binding.

### World interaction

| Method | Parameters | Result |
| --- | --- | --- |
| `attack` | none | Updated state after attacking the crosshair target |
| `use` | none | Updated state after using the selected item |
| `interact_block` | integer `x`, `y`, `z` | Updated state |
| `interact_entity` | integer `id` | Updated state |
| `select_hotbar` | integer `slot` | Inventory; slot clamped to `0..8` |

`attack` fails when no block or entity is under the crosshair. `interact_entity` fails when the runtime entity ID is no longer present.

### Container interaction

| Method | Parameters | Result |
| --- | --- | --- |
| `click_slot` | `slot`, `button = 0`, `click_type = "pickup"` | Updated container |
| `drag_slots` | `source`, `target`, `over = []`, `button = 0` | Updated container |

Accepted click types:

| Canonical value | Aliases |
| --- | --- |
| `pickup` | — |
| `quick_move` | `shift` |
| `swap` | — |
| `clone` | — |
| `throw` | `drop` |
| `quick_craft` | `drag` |
| `pickup_all` | — |

## Call a protocol method from Python

Use `mc.call()` when experimenting with a protocol method that does not have a
named helper yet. It still handles connection reuse, IDs, response matching,
error conversion, and cleanup:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        response = mc.call("ping")
        print(response)


if __name__ == "__main__":
    main()
```

The JSON request and response examples above remain useful when implementing a
client in another language.

## Pause behavior

When the single-player pause screen is open, these input-related methods release managed input and fail with `command_failed`:

- `key`
- `look`
- `set_look`
- `attack`
- `use`
- `interact_block`
- `interact_entity`
- `select_hotbar`

Observation methods remain available. `focus` explicitly closes an already-open pause screen and is what `resume_game()` uses at startup.
