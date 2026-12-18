# Python API reference

This page is generated from the public type signatures and docstrings in `python/minecraft_remote/client.py`, `models.py`, `survival.py`, and `creative.py`. Updating the implementation updates this reference the next time MkDocs builds.

Use the task guides for behavior and examples:

- [Observe the world](../guides/observing-world.md): state, blocks, entities, selection patterns, time and weather (`time_of_day`, `clock`, `is_day`, `is_raining`, `is_thundering`, `is_sneaking`), and chat (`read_chat()`, `ask()`)
- [Movement and looking](../guides/movement-looking.md): blocking semantics, keys, angles, verification, exact short walks, and smart walking (`break_leaves`, `dig_earth`, `place_blocks`, `can_break`, `scaffold_blocks`, and the `blocks_placed` / `blocks_broken` result keys)
- [Mine blocks](../guides/mining.md): `mine_block()`, `pick_up_items()`, `place_block()` (including ladders and torches), `place_nearby()`, `pillar_up()`, and `build()`
- [Inventory and crafting](../guides/inventory-crafting.md): `craft()`, `recipes()`, chests (`open_chest()`, `chest_items()`, `put_in_chest()`, `take_from_chest()`), `close_screen()`, slots, and click types
- [Survive: eat, sleep, smelt, fight, trade](../guides/survival.md): `eat()`, `drop()`, `equip()`, `smelt()`, `open_furnace()`, `furnace_state()`, `sleep_in_bed()`, `wait_until()`, `fight()`, `attack_entity()`, `open_trades()`, `trade()`, `enchant()`, `use_on()`, `respawn()`, and the properties `health`, `food`, `is_hungry`, `is_alive`, `xp_level`, `dimension`, `biome`, `light`, `is_in_water`, `is_in_lava`, `is_on_fire`
- [Advancements with Python](../guides/advancements.md): `advancements()`, `advancement()`, `has_advancement()`, `advancements_left()`
- [Cheat sheet](../cheat-sheet.md): `command()` runs a Minecraft command in a world with cheats on; `result["answer"]` holds what Minecraft wrote to the chat
- [WebSocket protocol](websocket.md): raw command parameters and response envelopes

Block names, item names, and entity types can be written without the `minecraft:` prefix (`"oak_log"`), and `*` works as a wildcard (`"*_log"`). Methods that take `x, y, z` also accept a `Block`, an `Entity`, or an `(x, y, z)` position such as the result of `position_ahead()` in place of the three numbers.

All methods are synchronous Python methods. Parameters named `async_` are a non-blocking alias and do not return an awaitable.

## Easy mode

`from minecraft_remote.easy import mc` gives a shared `MinecraftRemote` client
for short beginner programs. It connects on first use, releases every key and
disconnects when the program ends, and prints a short message for
`MinecraftRemoteError` instead of a traceback. Set
`MINECRAFT_REMOTE_TRACEBACK=1` to see full tracebacks. See
[From easy mode to a real program](../guides/project-structure.md) for when
to move to the full form.

::: minecraft_remote.models
    options:
      members:
        - Position
        - Block
        - Entity
      show_source: true
      show_root_heading: false
      show_root_toc_entry: false
      show_symbol_type_heading: true
      show_symbol_type_toc: true

::: minecraft_remote.client
    options:
      members:
        - MinecraftRemoteError
        - MinecraftRemoteConnectionError
        - MinecraftRemoteTimeoutError
        - MinecraftRemoteProtocolError
        - MinecraftRemoteCommandError
        - MinecraftRemotePauseError
        - MinecraftRemoteNavigationError
        - MinecraftRemoteTargetError
        - PlayerPosition
        - MinecraftRemote
      show_source: true
      show_root_heading: false
      show_root_toc_entry: false
      show_symbol_type_heading: true
      show_symbol_type_toc: true

## Survival helpers

`MinecraftRemote` includes these methods from `SurvivalHelpers`, so call them
on `mc` like every other method: `mc.eat()`, `mc.smelt("raw_iron")`.

::: minecraft_remote.survival
    options:
      members:
        - SurvivalHelpers
        - Advancement
        - Trade
      show_source: true
      show_root_heading: false
      show_root_toc_entry: false
      show_symbol_type_heading: true
      show_symbol_type_toc: true

## Creative building helpers

`MinecraftRemote` includes these methods from `CreativeHelpers`:
`mc.fill(...)`, `mc.create_blocks(mc.sphere(center, 6), "glass")`. See
[Build: by hand and like in creative mode](../guides/building.md).

::: minecraft_remote.creative
    options:
      members:
        - CreativeHelpers
