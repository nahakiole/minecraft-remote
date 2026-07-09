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

`walk_forward.py` walks a measured number of blocks. `walk_to_block.py` walks toward a target block and tries small offset/jump corrections when direct movement stops improving.
