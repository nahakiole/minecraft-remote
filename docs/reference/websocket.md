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
| `chat_log` | `since: integer = -1` | `messages` array of `{"id", "text"}` newer than `since`, oldest first, and `last_id` |
| `advancements` | none | `advancements` array, plus `done` and `total` counts |
| `respawn` | none | `{"ok": true, "respawned": boolean}`; `respawned` is `false` when the player was alive |

`focus` can run before a world is open. `state`, `chat`, and `chat_log` require a player in an open world.

`state` includes, besides position, camera, health, and screen fields, `sneaking`, `sprinting`, `time_of_day` (`0..23999`), `day`, `raining`, `thundering`, `dimension`, `biome`, `light`, `alive`, `in_water`, `in_lava`, `on_fire`, `air`, `sleeping`, `riding`, `game_mode`, `experience_level`, `pause_screen` (a pause menu the player opened), `focus_paused` (a pause menu Minecraft opened because its window lost focus), and `window_focused`. See [Data model](../concepts/data-model.md#player-state) for every field.

`advancements` lists the advancements the client knows about, which are the ones the Advancements screen shows; entries without a display (recipe unlocks) are skipped. Each entry has `id`, `title`, `description`, `kind`, an optional `parent`, `done`, `percent`, `remaining`, and `completed`; see [Advancement entries](../concepts/data-model.md#advancement-entries). The command fails with `This Minecraft version does not let the mod read advancements` if the client's progress map cannot be read.

`respawn` calls the client's respawn request and closes the death screen when the player is dead. It returns at once; the Python `respawn()` helper then polls `state` until `alive` is true.

`chat_log` reads the lines held by the chat HUD: what players typed (`<Name> text`), command answers, and local `chat` messages. Each line gets an increasing `id` the first time it is seen. Send the previous `last_id` as `since` to receive only newer lines. A very large `since` returns no messages and only the current `last_id`, which is how `read_chat()` starts listening:

```json
{"id": 7, "method": "chat_log", "params": {"since": 41}}
```

```json
{"id": 7, "result": {"messages": [{"id": 42, "text": "<Alex> tower"}], "last_id": 42}}
```

### Observation

| Method | Parameters | Result |
| --- | --- | --- |
| `scan_blocks` | `radius: integer = 4` | `blocks` array; radius clamped to `1..16` |
| `find_blocks` | `ids: string[]`, `radius: integer = 8`, `limit: integer = 4096` | Only the blocks whose ID matches one of `ids` (`*` and `?` are wildcards), nearest first, with `matches` and `truncated`; radius clamped to `1..256`, limit to `1..20000`. Chunks not loaded on the client are skipped |
| `scan_entities` | `radius: number = 8` | `entities` array; radius clamped to `1..64`. A dropped item also has `item` (its ID) and `count` |
| `block_at` | integer `x`, `y`, `z` | One block: `id`, display `name`, coordinates, `air`, `loaded`, and its state `properties` as strings |
| `nav_scan` | `radius: integer = 8` | Compact terrain map with collision shapes for the navigator; radius clamped to `1..16` (see below) |
| `inventory` | none | Player `slots` and `selected_hotbar` |
| `container` | none | Current menu `container_id`, `kind`, and `slots`, plus `offers` (villager), `lit` / `cook_progress` / `fuel_left` (furnaces), or `enchant_costs` (enchanting table) |

See [Data model](../concepts/data-model.md) for entry fields and examples.

#### `nav_scan`

`nav_scan` covers the same cube as `scan_blocks`, centred on the block the
player stands in, but sends one small number per block instead of one object.
The Python navigator (`navigate_to_block()`) uses it; with an older mod that
answers `Unknown method: nav_scan`, the navigator falls back to `scan_blocks`.

```json
{
  "origin": {"x": -8, "y": 56, "z": -12},
  "size": 17,
  "palette": [
    {"id": "minecraft:air", "top": 0.0, "collides": false, "fluid": "", "boxes": []},
    {"id": "minecraft:grass_block", "top": 1.0, "collides": true, "fluid": "", "boxes": [[0.0, 0.0, 0.0, 1.0, 1.0, 1.0]]},
    {"id": "minecraft:water", "top": 0.0, "collides": false, "fluid": "water", "boxes": []}
  ],
  "cells": [0, 0, 1, 2]
}
```

- `origin` is the lowest corner of the cube: the player's block position minus
  `radius` on every axis.
- `size` is `2 * radius + 1`, the edge length of the cube.
- `cells` holds `size * size * size` palette indices, x fastest, then z, then
  y. The block at `(x, y, z)` is
  `cells[((y - oy) * size + (z - oz)) * size + (x - ox)]`, where `ox`, `oy`,
  `oz` come from `origin`.
- `palette` has one entry per distinct block state in the cube. Index `0` is
  always air (air with no fluid). Each entry has:

| Field | Meaning |
| --- | --- |
| `id` | Block ID, such as `minecraft:oak_door` |
| `top` | Highest point of the collision shape, in blocks (`0.0` when nothing collides; can be above `1.0` for fences and walls) |
| `collides` | `true` when the block has a collision shape |
| `fluid` | `"water"`, `"lava"`, or `""` |
| `boxes` | Collision boxes as `[minX, minY, minZ, maxX, maxY, maxZ]`, relative to the block corner, rounded to 4 decimals |

Entries are per block state, because the shape of a door, gate, slab or snow
layer depends on its state. An open door therefore has different `boxes` from
a closed one, which is how the navigator knows it can walk through.

### Input and movement

| Method | Parameters | Result |
| --- | --- | --- |
| `key` | `key`, `down = true`, `seconds = 0` | `{"ok": true}` |
| `release_all` | none | `{"ok": true}` |
| `look` | relative `yaw`, relative `pitch`, optional `seconds = 0` | State when accepted |
| `set_look` | absolute `yaw`, absolute `pitch`, optional `seconds = 0`, optional `easing = "smooth"` | State when accepted |

With `seconds=0`, raw look commands change angles immediately. A positive
duration starts mod-side interpolation along the shortest yaw path. For
`set_look`, `easing` picks the curve: `"smooth"` (the default) starts and ends
slowly, and `"linear"` turns at a steady rate. `look` always uses the smooth
curve. The Python `look()`, `set_look()`, and `look_at()` helpers send one
timed target and wait for it instead of generating many socket frames. The
navigator sends `easing: "linear"` for its steering steps, so consecutive
targets join into one steady turn; older mods ignore the parameter.

A `key` request with `down = true` and a positive `seconds` is released
after `round(seconds * 20)` game ticks (at least one), counted just before
Minecraft reads the movement keys. A timed press therefore moves the player
the same distance at any frame rate. A wall-clock timer of `seconds` plus 1.5
seconds stays as a backstop, so the key is still let go when ticks stand
still, for example in a paused game. The Python `walk_forward()` helper uses
these tick-counted presses for its exact short walks.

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
| `place_block` | integer `x`, `y`, `z` | `placed` boolean, plus the new block `id` or a failure `reason` |
| `jump_place` | integer `x`, `y`, `z` | Like `place_block`, plus `ticks`; `reason` can also be `no_jump` |
| `interact_entity` | integer `id` | Updated state |
| `select_hotbar` | integer `slot` | Inventory; slot clamped to `0..8` |
| `close_screen` | none | State after closing an open container or inventory screen; the pause menu is left open |
| `command` | string `command`, with or without a leading `/` | `{ "ok": true }` after sending the command to the game as the player; the game answers in chat, and the world must allow commands |

`command` does not wait for the game's answer. The Python `command()` helper reads new `chat_log` lines for a short time afterwards and returns them as `result["answer"]`, including Minecraft's error text for a command it rejects.

`place_block` places the held block item at an empty position by clicking the touching face of a neighboring block, preferring the block below, then the sides, then the block above. If the block does not appear after one click, the next touching neighbor is tried, so blocks that only attach to some faces work: a ladder attaches to a wall, and a torch becomes a `wall_torch` against a wall or a standing `torch` on a floor. Neighbors that would open a screen, such as chests, are skipped. It does not raise for ordinary failures; instead `placed` is `false` and `reason` is one of `not_holding_block`, `occupied` (with the existing block `id`), `too_far`, `no_support` (no solid neighbor at all), or `blocked` (every neighbor was tried and nothing was placed, for example because an entity is in the way). The Python `place_block()` helper turns those reasons into `MinecraftRemoteTargetError`.

`jump_place` makes the player jump and places the held block at the given position as soon as the feet are one block above it. Give it the cell the feet stand in to build a pillar. The mod checks the height on every game tick and answers only when the block is placed or the jump is over, which takes up to 1.5 seconds. `reason` is `no_jump` when the player never got high enough, for example under a ceiling. The Python `pillar_up()` helper uses it.

Every command counts as player activity. Minecraft's "Reduce FPS when: AFK" setting therefore does not slow the game down while a program is sending commands. This matters because each command is answered on the next frame.

`attack` fails when no block or entity is under the crosshair. `interact_entity` fails when the runtime entity ID is no longer present.

### Container interaction

| Method | Parameters | Result |
| --- | --- | --- |
| `click_slot` | `slot`, `button = 0`, `click_type = "pickup"` | Updated container |
| `drag_slots` | `source`, `target`, `over = []`, `button = 0` | Updated container |
| `menu_button` | `button: integer = 0` | Updated container after pressing a menu button, such as enchanting option `0`, `1`, or `2` |
| `select_trade` | `index: integer = 0` | Updated container after choosing a villager trade |

`menu_button` sends Minecraft's menu-button click for the open menu; the enchanting table uses buttons `0` to `2` for its three options. `select_trade` needs an open villager trading screen (otherwise it fails with `No villager trading screen is open`) and a valid index (otherwise `This villager has no trade number N`). It selects the trade, moves the payment from the inventory into the payment slots as the game's own trade list does, and tells the server, so the result appears in slot `2`. The Python `trade()` helper then clicks the result into the inventory. See [Container menus](../concepts/data-model.md#container-menus) for `kind` and the extra fields.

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
- `place_block`
- `jump_place`
- `interact_entity`
- `select_hotbar`

A pause menu that Minecraft opened by itself because its window lost focus is not a stop signal. Before running `chat`, `click_slot`, `drag_slots`, or any of the methods above, the mod brings its window to the front, closes such a focus-loss pause menu, and waits briefly for focus to return. Only a pause menu the player opened (reported as `pause_screen: true`) makes these methods fail.

Observation methods remain available. `focus` explicitly closes an already-open pause screen and is what `resume_game()` uses at startup.
