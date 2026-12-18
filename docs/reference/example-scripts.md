# Included scripts

All commands below assume the repository environment is ready:

```sh
uv sync
```

Run from the repository root. The shell helpers also accept names without `.py`:

```sh
scripts/run_example.sh inspect_state
```

```sh
scripts/run_example.sh commands/ping
```

On Windows, use `scripts\run_example.ps1`.

## Beginner scripts

These short scripts have no command-line options. Open one, read it, change a
value, and run it again. Each one belongs to a lesson in
[First adventures](../tutorials/index.md).

| Script | Example | Purpose |
| --- | --- | --- |
| `beginner/01_say_hello.py` | `uv run python examples/beginner/01_say_hello.py` | Send a chat message and print your position |
| `beginner/02_walk_a_square.py` | `uv run python examples/beginner/02_walk_a_square.py` | Walk and turn in a loop |
| `beginner/03_what_am_i_looking_at.py` | `uv run python examples/beginner/03_what_am_i_looking_at.py` | Name the block or creature under the crosshair |
| `beginner/04_find_a_tree.py` | `uv run python examples/beginner/04_find_a_tree.py` | Find the nearest log and walk to it |
| `beginner/05_chop_a_tree.py` | `uv run python examples/beginner/05_chop_a_tree.py` | Mine a few logs from the nearest tree |
| `beginner/06_animal_spotter.py` | `uv run python examples/beginner/06_animal_spotter.py` | Count the animals around you |
| `beginner/07_build_a_tower.py` | `uv run python examples/beginner/07_build_a_tower.py` | Stack blocks in front of you |
| `beginner/08_build_a_wall.py` | `uv run python examples/beginner/08_build_a_wall.py` | Build a wall with two loops |
| `beginner/09_what_do_i_have.py` | `uv run python examples/beginner/09_what_do_i_have.py` | Count items and hold a tool |

## Inspection and search

| Script | Example | Purpose |
| --- | --- | --- |
| `inspect_state.py` | `uv run python examples/inspect_state.py` | Print player state, nearby blocks/entities, and inventory |
| `search_blocks.py` | `uv run python examples/search_blocks.py --radius 10` | Search common wood blocks or custom targets |
| `find_inventory_item.py` | `uv run python examples/find_inventory_item.py` | Find spruce logs by exact item ID |

## Movement and automation

| Script | Example | Purpose |
| --- | --- | --- |
| `move_and_look.py` | `uv run python examples/move_and_look.py` | Demonstrate focus, movement, chat, and camera control |
| `basic_mine.py` | `uv run python examples/basic_mine.py` | Mine the block under the crosshair |
| `basic_mine.py --strip` | `uv run python examples/basic_mine.py --strip --steps 6` | Build stairs and deterministic strip branches with tool/hazard checks |
| `tree_chopper.py` | `uv run python examples/tree_chopper.py --help` | Find connected wood, clear obstructing leaves, chop, and collect drops |
| `find_diamonds.py` | `uv run python examples/find_diamonds.py --help` | Find diamond ore, verify access, and optionally mine it |
| `hunt_cows.py` | `uv run python examples/hunt_cows.py --help` | Track and optionally attack one moving cow with bounded retries |

Run `--help` before the larger automations. Start in a controlled test world and understand their assumptions.

## Crafting

For your own programs, `mc.craft("oak_planks")` and the other recipes in
`mc.recipes()` are the short way; see
[Inventory and crafting](../guides/inventory-crafting.md#craft-something).
`craft_planks.py` shows the same work as visible, step-by-step slot clicks. It
supports several recipes:

```sh
uv run python examples/craft_planks.py --list
```

```sh
uv run python examples/craft_planks.py --recipe planks
```

```sh
uv run python examples/craft_planks.py --recipe sticks
```

```sh
uv run python examples/craft_planks.py --recipe crafting_table
```

```sh
uv run python examples/craft_planks.py --recipe chest
```

```sh
uv run python examples/craft_planks.py --recipe wooden_pickaxe
```

```sh
uv run python examples/craft_planks.py --recipe furnace
```

```sh
uv run python examples/craft_planks.py --recipe torch
```

Inventory 2×2 recipes open the player inventory. Crafting-table recipes require a crafting table under the crosshair or an already-open crafting screen.

## One-command examples

### Read-only and setup

| Script | Typical command |
| --- | --- |
| Ping | `uv run python examples/commands/ping.py` |
| Focus | `uv run python examples/commands/focus.py` |
| State | `uv run python examples/commands/state.py` |
| Blocks | `uv run python examples/commands/scan_blocks.py --radius 6` |
| Entities | `uv run python examples/commands/scan_entities.py --radius 16` |
| Inventory | `uv run python examples/commands/inventory.py` |
| Container | `uv run python examples/commands/container.py` |
| Release input | `uv run python examples/commands/release_all.py` |

### Looking and movement

| Script | Typical command |
| --- | --- |
| Relative look | `uv run python examples/commands/look.py --yaw 45 --pitch -10` |
| Absolute look | `uv run python examples/commands/set_look.py 180 0` |
| Look at block | `uv run python examples/commands/look_at.py 10 64 -3` |
| Timed key | `uv run python examples/commands/key.py forward --seconds 1` |
| Walk distance | `uv run python examples/commands/walk_forward.py 5` |
| Walk to block | `uv run python examples/commands/walk_to_block.py 10 64 -3` |
| Configure safe navigation | `uv run python examples/commands/navigate_to_block.py 10 64 -3 --max-drop 0` |
| Select hotbar | `uv run python examples/commands/select_hotbar.py 0` |

Look and movement scripts call `resume_game()`. Use their `--async` flags only when you understand the difference between a timed estimate and measured blocking movement.

### Interaction and containers

| Script | Typical command |
| --- | --- |
| Local chat message | `uv run python examples/commands/chat.py "Hello"` |
| Attack target | `uv run python examples/commands/attack.py --yes` |
| Mine one block | `uv run python examples/commands/mine_block.py --yes` |
| Use item | `uv run python examples/commands/use.py --yes` |
| Interact block | `uv run python examples/commands/interact_block.py 10 64 -3` |
| Interact entity | `uv run python examples/commands/interact_entity.py 42` |
| Click slot | `uv run python examples/commands/click_slot.py 10` |
| Drag slots | `uv run python examples/commands/drag_slots.py 10 13 --over 11,12` |

The attack, mine, and use examples require `--yes` so exploratory runs do not mutate the world accidentally. `mine_block.py` also accepts reachable `X Y Z` coordinates and `--timeout`.
