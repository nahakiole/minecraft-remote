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
| `auto_jump` | boolean, newer mods | Whether Minecraft's Auto-Jump option is on |
| `focus_paused` | boolean, newer mods | The pause menu is open only because the Minecraft window lost focus. `pause_screen` stays false in that case |
| `window_focused` | boolean, newer mods | Whether the Minecraft window has keyboard focus |
| `under_water` | boolean | Whether the player is underwater |
| `sneaking` | boolean, newer mods | Whether the player holds the sneak key. Read by `is_sneaking` |
| `sprinting` | boolean, newer mods | Whether the player is sprinting |
| `time_of_day` | integer, newer mods | Overworld time within the current day, `0..23999`: `0` sunrise, `6000` noon, `12000` sunset, `18000` midnight. Read by `time_of_day`, `clock`, and `is_day` (true below `12500`) |
| `day` | integer, newer mods | Number of whole Minecraft days since the world began |
| `raining` | boolean, newer mods | Whether it rains or snows. Read by `is_raining`; follows a weather change a few seconds late |
| `thundering` | boolean, newer mods | Whether there is a thunderstorm. Read by `is_thundering`; follows a weather change a few seconds late |
| `dimension` | string, newer mods | Dimension ID, such as `minecraft:overworld`, `minecraft:the_nether`, or `minecraft:the_end`. `dimension` returns it without the namespace |
| `biome` | string, newer mods | Biome ID at the player's block, such as `minecraft:plains`. `biome` returns it without the namespace |
| `light` | integer, newer mods | Light level at the player's block, `0..15`: the higher of block light and sky light, where sky light is lower at night. Read by `light` |
| `alive` | boolean, newer mods | `false` from death until respawn. Read by `is_alive`; survival helpers raise `You died. Call mc.respawn() to go on.` when it is false |
| `in_water`, `in_lava`, `on_fire` | boolean, newer mods | Read by `is_in_water`, `is_in_lava`, and `is_on_fire` |
| `air` | integer, newer mods | Remaining breath, `300` when full; goes down under water |
| `sleeping` | boolean, newer mods | Whether the player lies in a bed |
| `riding` | boolean, newer mods | Whether the player rides an entity (boat, minecart, horse, strider) |
| `game_mode` | string, newer mods | `survival`, `creative`, `adventure`, or `spectator`; absent while Minecraft has no game mode |
| `selected_hotbar` | integer | Selected zero-based hotbar slot |
| `paused` | boolean | Whether the client is paused |
| `pause_screen` | boolean | Whether a pause screen is open that the player opened (with Escape). A pause caused by focus loss is reported as `focus_paused` instead |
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
      "face": "north",
      "properties": {"axis": "y"}
    }
    ```

=== "Entity"

    ```json
    {
      "type": "entity",
      "position": {"x": 9.3, "y": 64.9, "z": -5.1},
      "entity_id": 42,
      "entity_type": "minecraft:cow",
      "id": "minecraft:cow",
      "name": "Cow",
      "category": "creature"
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

`scan_blocks()`, `find_nearby_blocks()`, and `nearest_block()` return these entries as `Block` values: the same dictionary, plus the attributes `name` (`"stone"`), `id`, `x`, `y`, `z`, `position`, and `distance`.

The distance is measured from the player's block position. The scan contains every non-air block in the cube, so filter early and use the smallest useful radius.

## Single block entries

`block_at()` returns one block for an exact position, including air:

```json
{
  "id": "minecraft:wheat",
  "name": "Wheat Crops",
  "x": 4,
  "y": 64,
  "z": -9,
  "air": false,
  "loaded": true,
  "properties": {"age": "7"}
}
```

That entry has no `distance`; instead it adds `air`, `loaded` (whether the chunk is loaded), the display `name`, and `properties`, the block's state values as strings, such as `{"age": "7"}` for grown wheat or `{"open": "true", ...}` for a door. `Block.is_air`, `Block.properties`, and `Block.is_fully_grown` read them. `is_fully_grown` knows the full age of wheat, carrots, potatoes, beetroots, nether wart, sweet berry bushes, cocoa, torchflower crops and pitcher crops. A crosshair block also carries `properties`. Scan entries do not, to keep scans small, so their `properties` is empty; call `block_at(block)` for details.

With a mod that has no `block_at` command, the SDK looks the position up in a `scan_blocks()` result instead (positions up to 16 blocks away). The result then has no `properties`.

## Walk results

`walk_to()`, `walk_to_block()`, and `navigate_to_block()` return the player state on arrival. When the target is 3 or more blocks above or below the end point, or the planner could only get close from the side, the result also has `navigation_note`, such as `"target is 6 blocks below"`. See [Movement and looking](../guides/movement-looking.md#far-above-or-below-navigation_note).

## Craft results

`craft()` returns `{"item": "minecraft:stick", "crafted": 2, "count": 8}`: the full ID of what was made, how many crafts worked, and how many of that item the inventory holds now. `recipes()` returns a sorted list of short recipe names.

## Container menus

`container()` describes the menu that is open now, with `container_id`, `slots` (see [Item stacks and slots](#item-stacks-and-slots)), and, with newer mods, a `kind` taken from the menu class name in snake case: `inventory` (no screen, or the player's inventory), `crafting`, `chest` (chests and barrels), `furnace`, `blast_furnace`, `smoker`, `merchant`, `enchantment`, `brewing_stand`, and so on. Some kinds add fields:

| Kind | Field | Meaning |
| --- | --- | --- |
| `furnace`, `blast_furnace`, `smoker` | `lit` | Whether the fuel is burning |
| | `cook_progress` | Progress of the item being cooked, `0.0..1.0` |
| | `fuel_left` | Burn time left of the current fuel piece, `0.0..1.0` |
| `merchant` | `offers` | Array of `{"index", "cost", "cost_2", "result", "out_of_stock"}`; `cost`, `cost_2`, and `result` are item stacks, `cost_2` is an empty stack when the trade takes one item |
| `enchantment` | `enchant_costs` | Three integers: the experience level each option needs, `0` when there is no option |

Menu slots of a furnace are `0` (input), `1` (fuel), and `2` (output); of a merchant `0` and `1` (payment) and `2` (result); of an enchanting table `0` (item) and `1` (lapis lazuli). The player's 36 inventory slots are always the last 36 of a menu. Survival helpers that need `kind` raise `MinecraftRemoteCommandError` with code `mod_too_old` when the mod does not send it.

## Advancement entries

The `advancements` method returns `{"advancements": [...], "done": 12, "total": 81}`. Each entry:

```json
{
  "id": "minecraft:story/mine_stone",
  "title": "Stone Age",
  "description": "Mine Stone with your new Pickaxe",
  "kind": "task",
  "parent": "minecraft:story/root",
  "done": true,
  "percent": 1.0,
  "remaining": [],
  "completed": ["get_stone"]
}
```

Only advancements that the client knows about are listed: those the Advancements screen shows (completed ones and up to two levels after them). Recipe-unlock advancements, which have no display, are left out. `kind` is `task`, `goal`, or `challenge`; `parent` is absent for a tab's root. `remaining` and `completed` hold criterion names, such as biome IDs for Adventuring Time.

`advancements()` wraps each entry in an `Advancement`, a dictionary with the attributes `id`, `name` (`"story/mine_stone"`), `title`, `description`, `kind`, `tab` (`"story"`, `"nether"`, `"end"`, `"adventure"`, or `"husbandry"`), `done`, `percent`, `remaining`, and `completed`, sorted by title. `advancement(name)` also knows the titles of vanilla advancements that are not shown yet and returns them with `done` false and `visible` false.

## Survival helper results

| Helper | Returns |
| --- | --- |
| `eat()` | `{"item": "bread", "food": 17, "health": 20.0}` after eating |
| `drop()` | number of items dropped |
| `equip()` | `{"item": "iron_helmet", "slot": "head"}`; slot is `head`, `chest`, `legs`, `feet`, or `off-hand` |
| `smelt()` | number of results moved into the inventory |
| `furnace_state()`, `open_furnace()` | `{"kind", "input", "fuel", "output", "lit", "progress"}`; the three stacks are `{"item": short name, "count"}` or `None` |
| `sleep_in_bed()` | `{"slept": true, "clock": "06:00", "morning": true}` |
| `respawn()` | `True` when the player was dead and came back, `False` when alive |
| `attack_entity()` | `{"hit": true, "gone": false}` |
| `fight()` | `{"won": true, "swings": 3, "health": 18.0, "reason": "The cow is gone."}` |
| `open_trades()` | list of `Trade` dictionaries with `index`, `cost`, `cost_count`, `cost_2`, `cost_2_count`, `result`, `result_count` (short names), and `out_of_stock` |
| `trade()` | number of result items received |
| `enchant()` | `{"item": "iron_pickaxe", "option": 1, "level": 4}`; `level` is the experience level afterwards |
| `use_on()` | the player state after the right-click |
| `wait_until()` | the condition's first true value, or `False` on timeout |

## Entity scan entries

Each result from `scan_entities()` contains:

```json
{
  "id": 42,
  "type": "minecraft:cow",
  "position": {"x": 14.2, "y": 64.0, "z": -1.8},
  "distance": 5.3,
  "name": "Cow",
  "category": "creature",
  "living": true
}
```

`scan_entities()`, `find_nearby_entities()`, and `nearest_entity()` return these entries as `Entity` values: the same dictionary, plus the attributes `name` (`"cow"`), `type`, `display_name` (`"Cow"`), `entity_id`, `x`, `y`, `z`, `position`, and `distance`.

`category` is Minecraft's spawn group: `creature`, `monster`, `ambient`, `water_creature`, `water_ambient`, `axolotls`, `underground_water_creature`, or `misc` (dropped items, arrows, boats, villagers). `Entity.is_animal` is true for every group except `monster` and `misc`, and `find_animals()` uses it. `living` is false for items, arrows, and other objects. Mods older than the release that added these fields omit them; the SDK then recognises common animals by name, and fills in a crosshair `name` from the type ID.

The numeric `id` is the value accepted by `interact_entity()`, which also accepts the `Entity` itself. Entity IDs are live runtime identifiers; do not persist them between world loads.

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

`open_chest()` and `chest_items()` return the occupied slots of the open chest's own part of the menu (every slot before the last 36, which are the player's inventory), in this container-slot form. `put_in_chest()` and `take_from_chest()` shift-click matching stacks and return the number of items that moved.

## Chat lines

The `chat_log` method returns the chat lines that the chat HUD holds, each with an increasing `id`:

```json
{
  "messages": [
    {"id": 41, "text": "<Alex> tower"},
    {"id": 42, "text": "Set the time to 1000"}
  ],
  "last_id": 42
}
```

`messages` holds only lines with an `id` greater than the request's `since`, oldest first; `last_id` is the newest `id` handed out so far. `read_chat()` remembers `last_id` between calls and returns only the `text` values. Its first call stores the current `last_id` and returns `[]`. Lines typed by a player have the form `<Name> text`; local `chat()` messages and command answers appear as plain text.

## Command results

`command()` returns `{"ok": true, "answer": "..."}`. `answer` joins the chat lines that appeared within `answer_seconds` (default `0.6`) after the command was sent, one per line, or is `""` when nothing appeared. A rejected command puts Minecraft's error text there.

## Time and weather helpers

`time_of_day`, `clock`, `is_day`, `is_raining`, `is_thundering`, and `is_sneaking` each call `state()` once and read one field (see [Player state](#player-state)). So do `health`, `food`, `is_hungry`, `xp_level`, `dimension`, `biome`, `light`, `is_alive`, `is_in_water`, `is_in_lava`, and `is_on_fire`. `clock` converts `time_of_day` to a 24-hour `"HH:MM"` string where `0` is `"06:00"`. With a mod that does not send these fields, they raise `MinecraftRemoteCommandError` with code `mod_too_old`.
