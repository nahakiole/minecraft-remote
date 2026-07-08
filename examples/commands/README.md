# Command Examples

Each script in this directory demonstrates one `MinecraftRemote` command.

Run them from the project root with:

```sh
uv run python examples/commands/ping.py
scripts/run_example.sh commands/ping
```

Commands that can change the world or inventory print context or require explicit arguments before acting.

`look.py`, `set_look.py`, and `look_at.py` animate the camera by default. Pass `--seconds 0` for instant movement.
