# Find and hit a cow

This example combines entity scanning, safe movement, moving-target reacquisition, aiming, verification, bounded attacks, typed errors, and Escape-to-stop behavior.

!!! warning "Use a test world"

    Attacking changes the world and can kill animals. The script is a dry run
    unless `--attack` is supplied. Keep the Minecraft window visible and press
    **Escape** to stop managed input.

## Run the example

First locate and aim at a cow without attacking:

```sh
uv run python examples/hunt_cows.py
```

After checking the behavior in your world, permit at most six hits:

```sh
uv run python examples/hunt_cows.py --attack --max-hits 6
```

Search farther or shorten the overall deadline:

```sh
uv run python examples/hunt_cows.py --radius 24 --timeout 20
```

## Complete script

Copy this whole program into `hunt_cows.py`, or run the included file directly:

```python
--8<-- "examples/hunt_cows.py"
```

## Why the script reacquires the cow

An entity scan is a snapshot. A cow can move after its coordinates are read.
The script therefore remembers the cow's runtime ID, walks only toward its last
known position, scans again, and aims at the new position. A timeout while
approaching a stale position is treated as partial progress: the script scans
for the same runtime ID and continues until the overall hunt deadline.

The surface route permits only one-block downhill steps with `max_drop=1`
(the navigator's default is 2) while cliff avoidance remains enabled. Setting `max_drop=0` would prevent all
downhill steps, not only dangerous drops.

Before attacking, it requires:

- `looking_at["type"] == "entity"`; and
- `looking_at["entity_id"]` to equal the tracked cow ID.

If a wall blocks the view or the cow moves again, the loop waits briefly and
retries until the deadline or hit limit. It does not attack a different entity.

## Reuse the selection function

Because the connection is opened only from `main()`, importing the script does
not start the hunt. This complete program reuses its read-only cow selector:

```python
from examples.hunt_cows import cows_nearby
from minecraft_remote import MinecraftRemote


def print_cows(mc: MinecraftRemote) -> None:
    for cow in cows_nearby(mc, radius=20):
        print(f"{cow['name']}: {cow['distance']:.1f} blocks away")


def main() -> None:
    with MinecraftRemote() as mc:
        print_cows(mc)


if __name__ == "__main__":
    main()
```

Runtime entity IDs are temporary. Always reacquire an entity immediately
before aiming, attacking, or interacting with it.
