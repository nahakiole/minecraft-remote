# Command Examples

Each script in this directory demonstrates one `MinecraftRemote` command.

Run them from the project root with:

```sh
uv run python examples/commands/ping.py
scripts/run_example.sh commands/ping
```

Commands that can change the world or inventory print context or require explicit arguments before acting.

Examples that send input call `mc.resume_game()` first, so they focus Minecraft and close the single-player Game Menu before running.

`look.py`, `set_look.py`, and `look_at.py` animate the camera by default. Pass `--seconds 0` for instant movement.

Timed movement commands block by default. Pass `--async` to return immediately while Minecraft continues the timed input.

`walk_forward.py` walks a measured number of blocks. `walk_to_block.py` uses
safe local pathfinding by default and has `--direct` for smooth direct steering.
`navigate_to_block.py` exposes the full cliff, water, hazard, cave, and scan
controls. Both scripts accept `--debug` to trace socket messages, request
timings, route plans, waypoints, stalls, and cleanup to stderr.

`attack.py` performs one attack click. `mine_block.py` holds attack until the
block under the crosshair—or an explicit reachable `X Y Z` block—is gone. It
previews the target and requires `--yes` before changing the world.
