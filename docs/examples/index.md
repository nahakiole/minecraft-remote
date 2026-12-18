# Example programs

The repository includes one-command demonstrations and larger automation examples. Run commands from the repository root after Minecraft is open in a single-player world.

## Start with the beginner scripts

New to Python? The scripts under `examples/beginner/` are short, have no
command-line options, and match the [First adventures](../tutorials/index.md)
lessons one by one:

```sh
uv run python examples/beginner/01_say_hello.py
```

```sh
uv run python examples/beginner/02_walk_a_square.py
```

## Learn one command at a time

Scripts under `examples/commands/` expose one API operation with command-line arguments:

```sh
uv run python examples/commands/ping.py
```

```sh
uv run python examples/commands/state.py
```

```sh
uv run python examples/commands/scan_blocks.py --radius 6
```

```sh
uv run python examples/commands/look.py --yaw 45 --seconds 0.5
```

```sh
uv run python examples/commands/walk_forward.py 3
```

```sh
uv run python examples/commands/navigate_to_block.py 10 64 -3 --max-drop 0
```

```sh
uv run python examples/commands/mine_block.py --yes
```

Commands that mutate the world require explicit arguments or a `--yes` flag. See the [included scripts reference](../reference/example-scripts.md) for the full catalog.

## Included larger examples

| Script | Purpose | Good source for |
| --- | --- | --- |
| `inspect_state.py` | Print state, blocks, entities, inventory | Learning response shapes |
| `move_and_look.py` | Timed movement and camera changes | Basic input sequencing |
| `search_blocks.py` | Filter nearby block scans | Selection and sorting |
| `find_inventory_item.py` | Find exact item IDs | Inventory filtering |
| `craft_planks.py` | Craft several 2×2 and 3×3 recipes | Container clicks and verification |
| `basic_mine.py` | Mine a crosshair block or strip-mine | Tool selection, hazards, movement |
| `tree_chopper.py` | Find and chop connected wood clusters | Larger observe/act loops |
| `find_diamonds.py` | Find, approach, verify, and optionally mine diamond ore | Safe destructive flags, block verification |
| `hunt_cows.py` | Reacquire, approach, verify, and optionally attack a cow | Moving entities, runtime IDs, bounded loops |

Inspect their options with `--help`:

```sh
uv run python examples/search_blocks.py --help
```

```sh
uv run python examples/basic_mine.py --help
```

```sh
uv run python examples/tree_chopper.py --help
```

```sh
uv run python examples/find_diamonds.py --help
```

```sh
uv run python examples/hunt_cows.py --help
```

## Documentation examples

- [Find and approach a block](find-block.md) builds a reusable command-line block finder.
- [Find nearby diamonds](find-diamonds.md) demonstrates scan, approach, exact verification, and opt-in mining.
- [Find and hit a cow](hunt-cows.md) tracks a moving entity without attacking the wrong target.
- [Build a safe patrol](patrol.md) demonstrates bounded loops, hazard checks, cleanup, and summary reporting.
- [Mine blocks](../guides/mining.md) progresses from one crosshair block to find-and-mine automation.

## A useful development progression

1. Run `ping.py` to verify the connection.
2. Run `state.py` and identify stable versus optional fields.
3. Modify `scan_blocks.py` to filter one block ID.
4. Aim at a chosen result with `look_at()`.
5. Approach it with a conservative `stop_distance`.
6. Add an explicit verification before any interaction.
7. Add timeouts, pause handling, and `release_all()` cleanup.
8. Move selection logic into pure functions and test them without Minecraft.

!!! tip "Copy ideas, not hidden assumptions"

    Larger examples make assumptions about hotbar tools, visible screens, reachable terrain, and target blocks. Read their flags and safety checks before adapting them to another world.
