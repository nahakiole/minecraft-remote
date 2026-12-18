# Minecraft Remote

Client-side Fabric mod for Minecraft Java Edition single-player automation experiments. It starts a local WebSocket server inside the Minecraft client and exposes a Python SDK for movement, looking, key input, inventory slot clicks, block/entity scans, and basic interactions.

Full documentation is available at [nahakiole.github.io/minecraft-remote](https://nahakiole.github.io/minecraft-remote/), including installation, architecture and response data, movement and inventory guides, complete example programs, troubleshooting, the raw WebSocket protocol, and a Python API reference generated from the code.

Current target, verified against Mojang/Fabric metadata on 2026-07-08:

- Minecraft Java Edition: `26.2`
- Fabric Loader: `0.19.3`
- Fabric Loom: `1.17.13`
- Gradle: `9.5.0` or newer
- Java toolchain: `25`

## Safety Model

The server binds to `127.0.0.1:8765` by default and rejects non-loopback clients. This is intended for single-player programming exercises, not for public multiplayer servers.

Minecraft creates this config on first launch:

```json
{
  "enabled": true,
  "host": "127.0.0.1",
  "port": 8765,
  "allowNonLocalClients": false
}
```

## Build

The repository includes an SDKMAN environment file that selects the required Temurin JDK for this folder:

```sh
sdk env install
```

```sh
sdk env
```

Alternatively, install the JDK version listed above and set `JAVA_HOME` to that installation. The project includes a Gradle wrapper pinned to Gradle `9.5.0`, so you do not need a compatible global Gradle install. Then run:

```sh
scripts/build.sh
```

On Windows PowerShell:

```powershell
scripts\build.ps1
```

The mod jar is written to `build/libs/`. Java mod jars are platform-independent, so the same jar works on Windows, macOS, and Linux. The GitHub Actions workflow also builds on all three operating systems.

If `scripts/build.sh` reports an older Java version, install the required JDK and rerun with `JAVA_HOME` pointing to it:

```sh
JAVA_HOME=/path/to/jdk scripts/build.sh
```

## Install

Install Fabric Loader for the Minecraft version listed above. Then add the
Python SDK to a uv project and let it download the matching prebuilt mod:

```sh
uv init --bare minecraft-python
```

```sh
cd minecraft-python
```

```sh
uv add "minecraft-remote @ https://github.com/nahakiole/minecraft-remote/archive/refs/tags/v0.9.2.zip"
```

```sh
uv run minecraft-remote install
```

The command uses the installed SDK version to find the matching GitHub release,
selects the correct operating-system ZIP, and copies its jar into the normal
Minecraft `mods` folder. Pass `--latest` to deliberately request the newest
release or `--minecraft-dir` for a custom launcher instance. Manual `.bat` and
`.sh` packages remain on the
[releases page](https://github.com/nahakiole/minecraft-remote/releases/latest).

See the illustrated [getting-started guide](https://nahakiole.github.io/minecraft-remote/getting-started/)
for beginner-friendly Fabric, uv, Python, and first-program instructions.

Developers working from this checkout can still build and install in one step:

```sh
uv run python scripts/install_mod.py
```

The installer detects the normal `.minecraft` folder for Windows, macOS, and Linux, builds the mod, and copies the jar to `mods/`.

Call `mc.resume_game()` before examples that send input. It focuses the Minecraft window and closes the single-player Game Menu if it is already open. After that, pressing Escape to open the Game Menu acts as a stop signal: input commands release held keys and return a `Game is paused` error instead of closing the menu again. A pause menu that Minecraft opens by itself because another window was clicked is not a stop signal; the next input command closes it and continues.

## Python Client

For local development, install [`uv`](https://docs.astral.sh/uv/getting-started/installation/),
then create the Python environment and install the SDK in editable mode:

```sh
uv sync
```

You can also install the Python SDK with pip from this checkout:

```sh
python -m pip install -e .
```

Or install directly from GitHub at a release tag:

```sh
python -m pip install "https://github.com/nahakiole/minecraft-remote/archive/refs/tags/v0.9.2.zip"
```

To preview the Material for MkDocs documentation locally:

```sh
uv sync --extra docs
```

```sh
uv run --extra docs mkdocs serve
```

Start Minecraft with the Fabric profile, open a single-player world, then run:

```sh
uv run python examples/inspect_state.py
```

```sh
uv run python examples/move_and_look.py
```

```sh
uv run python examples/search_blocks.py
```

```sh
uv run python examples/basic_mine.py
```

`examples/basic_mine.py --strip` builds a descending stair shaft, clearing two stair cells ahead so auto-jump does not skip the descent, branches toward same-height ores it finds while going down, then digs deterministic left and right two-block-high strip mine branches at each station. It requires a pickaxe and shovel in the hotbar by default, switches between them for stone/ore and soil blocks, scans nearby for ore blocks, stops for lava in scan range, and stops for water only when it is close.

One-command examples live in `examples/commands/`:

```sh
uv run python examples/commands/ping.py
```

```sh
uv run python examples/commands/click_slot.py
```

You can also use the helper scripts:

```sh
scripts/setup_python.sh
```

```sh
scripts/run_example.sh inspect_state
```

```sh
scripts/run_example.sh commands/ping
```

On Windows PowerShell:

```powershell
scripts\setup_python.ps1
```

```powershell
scripts\run_example.ps1 inspect_state
```

```powershell
scripts\run_example.ps1 commands/ping
```

## API Shape

All WebSocket messages are JSON objects:

```json
{"id": 1, "method": "state", "params": {}}
```

Responses are:

```json
{"id": 1, "result": {"ok": true}}
```

or:

```json
{"id": 1, "error": {"code": "command_failed", "message": "..."}}
```

Implemented methods:

- `ping`
- `focus`
- `chat`
- `state`
- `scan_blocks`
- `scan_entities`
- `block_at`
- `nav_scan`
- `inventory`
- `container`
- `click_slot`
- `drag_slots`
- `key`
- `release_all`
- `look`
- `set_look`
- `attack`
- `use`
- `interact_block`
- `place_block`
- `interact_entity`
- `select_hotbar`
- `close_screen`
- `command`
- `chat_log`
- `advancements`
- `respawn`
- `menu_button`
- `select_trade`

`state()` includes `paused`, `pause_screen`, `focus_paused`, `window_focused`, `auto_jump`, `sneaking`, `sprinting`, `time_of_day`, `day`, `raining`, `thundering`, `dimension`, `biome`, `light`, `alive`, `in_water`, `in_lava`, `on_fire`, `air`, `sleeping`, `riding`, `game_mode`, and the current `screen`/`screen_title` when a screen is open. `container()` reports the menu `kind`, villager `offers`, furnace `lit`/`cook_progress`/`fuel_left`, and enchanting `enchant_costs`. `state()["looking_at"]` reports the crosshair target. For block hits it includes `x`, `y`, `z`, `face`, `id`, display `name`, and block-state `properties`.

Python helper methods:

- `look_at`
- `walk_forward`
- `walk_to_block`
- `navigate_to_block`
- `mine_block`
- `find_inventory_item`
- `find_nearby_blocks`, `nearest_block`
- `find_nearby_entities`, `nearest_entity`, `find_animals`, `nearest_animal`
- `count`, `has`, `hold` (picks the best material for wildcards such as `"*_pickaxe"`)
- `craft` (about 400 recipes, including armor, shields, bows, and shapeless recipes), `recipes` (with a pattern such as `"iron_*"`), `craftable_now`, `close_screen`
- `pick_up_items`, `place_nearby`, `command` (returns Minecraft's chat `answer`)
- `place_block` (ladders and torches attach to walls), `build`, `position_ahead`, `block_at`
- `open_chest`, `chest_items`, `put_in_chest`, `take_from_chest`
- `read_chat`, `ask`
- `time_of_day`, `clock`, `is_day`, `is_raining`, `is_thundering`, `is_sneaking`
- `wait`, `wait_until`
- `eat`, `drop`, `equip`
- `smelt`, `open_furnace`, `furnace_state`
- `sleep_in_bed`, `respawn`
- `fight`, `attack_entity`
- `open_trades`, `trade`, `enchant`
- `use_on` (buckets, hoes, seeds, bone meal, shears, flint and steel, feeding animals)
- `advancements`, `advancement`, `has_advancement`, `advancements_left`
- `health`, `food`, `is_hungry`, `is_alive`, `xp_level`, `dimension`, `biome`, `light`, `is_in_water`, `is_in_lava`, `is_on_fire`
- `walk_to`, `walk_back` (`walk_to(..., sprint=True)` and `walk_forward(n, sprint=True)` sprint; `walk_to` may break leaves, dig earth and place blocks on the way unless switched off)
- `turn_left`, `turn_right`, `turn_around`
- `look_up`, `look_down`, `look_straight`
- `sneak`

Block, item, and entity names can be written without the `minecraft:` prefix, and `*` is a wildcard. Scans return `Block` and `Entity` values, which are dictionaries with attributes such as `block.name`, `block.x`, and `block.distance`. Helpers that take `x, y, z` also accept a `Block`, an `Entity`, or an `(x, y, z)` position:

```python
from minecraft_remote import MinecraftRemote

with MinecraftRemote() as mc:
    mc.resume_game()
    log = mc.nearest_block("*_log", radius=12)
    if log is not None:
        mc.walk_to(log)
        mc.mine_block(log)
    if mc.has("oak_planks"):
        mc.place_block(mc.position_ahead(2), block="oak_planks")
```

Short beginner programs can skip the `with` block:

```python
from minecraft_remote.easy import mc

mc.resume_game()
mc.chat("Hello from Python!")
mc.walk_forward(3)
```

The `minecraft-remote` command also offers `new` (create a starter `main.py`) and `doctor` (check the setup step by step).

Beginner scripts live in `examples/beginner/`, and the documentation has a step-by-step [First adventures](https://nahakiole.github.io/minecraft-remote/tutorials/) track.

Readable state properties fetch fresh snapshots without unpacking the full
state dictionary yourself:

```python
position = mc.player_position
print(position.x, position.y, position.z)
print(mc.player_x, mc.player_y, mc.player_z)
print(mc.looking_at)
```

Mine the current crosshair block until it is gone, or aim at a reachable block
coordinate first:

```python
mc.mine_block(timeout=10)
mc.mine_block(12, 64, -8, timeout=15)
```

See the [mining guide](https://nahakiole.github.io/minecraft-remote/guides/mining/)
for tool selection, target checks, find-and-mine automation, and failure handling.

Catch only the failures a step can recover from. All specialized exceptions
still inherit from `MinecraftRemoteError`:

```python
from minecraft_remote import MinecraftRemoteTimeoutError

try:
    mc.walk_forward(5, timeout=4)
except MinecraftRemoteTimeoutError:
    print("Movement timed out; trying another route")
```

Because this catches only timeouts, pressing Escape still raises
`MinecraftRemotePauseError` and stops the automation.

Timed Python helpers block by default. Pass `blocking=False` or `async_=True` to return as soon as the command has been sent while Minecraft continues the timed input:

```python
mc.key("forward", seconds=1.0)                   # waits about 1 second
mc.key("forward", seconds=1.0, blocking=False)   # returns immediately
mc.key("forward", seconds=1.0, async_=True)       # also returns immediately
```

Distance and target walking helpers use state polling:

```python
mc.walk_forward(5)
mc.walk_to_block(10, 64, -3)
```

Blocking `walk_to_block` uses local A* navigation by default. It reads the
terrain with the mod's `nav_scan` command (real collision shapes, so open doors,
gates and slabs are understood; older mods fall back to `scan_blocks`), plans
in eight directions over two-block-tall standing cells, steps down at most
`max_drop=2` blocks, avoids common hazards, water, and deep drops, and softly
prefers open terrain over cave-like routes. `navigate_to_block` exposes the
full planner controls. Forward stays held for the whole walk, including corners
and rescans; step-ups are jumped by the SDK, or left to Minecraft when
Auto-Jump is on. When clearly shorter, or the only way, the walk breaks leaves,
digs through dirt, and places cheap blocks from the inventory (a step, a pillar
out of a pit, a bridge of up to 3); pass `break_leaves=False, dig_earth=False,
place_blocks=False` to keep the world unchanged. The result reports
`blocks_placed` and `blocks_broken`, and gets a `navigation_note` only when no
way reaches the target's height.

`walk_forward` and `walk_back` up to 8 blocks (3 when sprinting) are exact: the key is held for a
counted number of game ticks, so `walk_forward(1)` moves 0.99 blocks and the
player is standing still when the call returns.

`walk_forward` hops a single one-block step and otherwise raises
`MinecraftRemoteNavigationError` ("I only walked 1.2 of 3 blocks. ... is in the
way."). After a stall, the navigator tries one hop per walk, then marks the
blocked cell, rescans, and replans; three stalls without progress raise
`MinecraftRemoteNavigationError`.

Timed camera targets are interpolated inside the mod at frame-like cadence
(`set_look` accepts `easing="smooth"` or `"linear"`), so walking turns no
longer depend on visibly discrete Python socket updates.

Use `mc.wait(seconds)` instead of `time.sleep()` in automation loops: it stops
with `MinecraftRemotePauseError` when the pause menu opens.

Enable socket and navigation tracing when diagnosing a slow or stuck action:

```python
with MinecraftRemote(timeout=3.0, debug=True) as mc:
    mc.resume_game()
    mc.walk_to_block(10, 64, -3)
```

The trace writes JSON lines to stderr with outgoing and incoming messages,
request durations, route plans, waypoints, stalls, and cleanup. Set
`MINECRAFT_REMOTE_DEBUG=1` to trace existing scripts without editing them.

Python example:

```python
from minecraft_remote import MinecraftRemote

with MinecraftRemote() as mc:
    mc.resume_game()
    print(mc.state())
    mc.move_forward(seconds=1.0)
    mc.walk_forward(3)
    mc.look(yaw=45, seconds=0.4)
    mc.look_at(10, 64, -3)
    mc.walk_to_block(10, 64, -3)
    print(mc.scan_blocks(radius=4))
```

## Inventory And Crafting

`mc.craft("oak_planks")`, `mc.craft("stick", count=2)` and 127 other recipes from `mc.recipes()` craft from the inventory. Small recipes use the inventory's 2x2 grid; others open the nearest crafting table within 4 blocks and close it again.

Inventory automation uses Minecraft container slot clicks rather than OS-level mouse movement. This is more reliable across Windows, macOS, and Linux because it talks to Minecraft's own inventory handler.

Use `mc.container()` to inspect slot numbers for the currently open screen, then use:

```python
mc.click_slot(slot=10)
mc.click_slot(slot=1)
mc.click_slot(slot=0, click_type="quick_move")
```

`examples/craft_planks.py` demonstrates visible crafting. It supports inventory 2x2 recipes such as planks, sticks, crafting tables, buttons, and pressure plates, plus crafting-table recipes such as chests, wooden tools, furnaces, and torches. For crafting-table recipes, look at a crafting table or open one first:

```sh
uv run python examples/craft_planks.py --list
```

```sh
uv run python examples/craft_planks.py --recipe sticks
```

```sh
uv run python examples/craft_planks.py --recipe chest
```

```sh
uv run python examples/craft_planks.py --recipe wooden_pickaxe
```

## Updating To New Minecraft Releases

Run:

```sh
uv run python scripts/update_versions.py
```

This updates `gradle.properties` from Mojang and Fabric metadata. If Minecraft internals changed, Java source changes may still be needed.

## Release Checklist

When creating a new git tag, keep both package versions in sync with the tag:

- `gradle.properties`: `mod_version`
- `pyproject.toml`: `[project].version`

For example, before tagging `v0.9.2`, set both versions to `0.9.2`, commit that change, push `main`, then push the tag:

```sh
git tag v0.9.2
```

```sh
git push origin main
```

```sh
git push origin v0.9.2
```
