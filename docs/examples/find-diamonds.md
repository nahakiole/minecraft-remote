# Find nearby diamonds

This example scans for normal and deepslate diamond ore, sorts results by distance, optionally approaches the nearest result, verifies exact line of sight, and mines only after explicit confirmation.

!!! warning "Block scans can see through walls"

    `scan_blocks()` is not a visibility query. It can report underground ore
    behind solid blocks. Use this only where that behavior is acceptable, such
    as your own test world. The script never mines during its default run.

## Run the read-only scan

```sh
uv run python examples/find_diamonds.py
```

The default scan radius is 12 blocks. Minecraft Remote caps block scans at 16:

```sh
uv run python examples/find_diamonds.py --radius 16
```

## Approach without mining

```sh
uv run python examples/find_diamonds.py --approach
```

The safe navigator tries to move near the closest result. The script then aims
at the coordinate and checks that the same X, Y, and Z are under the crosshair.
It reports an obstruction instead of mining the block in front.

## Mine with an explicit tool slot

Put a suitable pickaxe in the chosen zero-based hotbar slot. For example, slot
`0` is the first visible slot:

```sh
uv run python examples/find_diamonds.py --mine --hotbar-slot 0
```

Requiring both `--mine` and `--hotbar-slot` makes accidental destructive runs
less likely. The SDK cannot know whether a tool is suitable, enchanted, nearly
broken, or valuable to preserve.

## Complete script

```python
--8<-- "examples/find_diamonds.py"
```

## Reuse the scanner

The selection and reporting functions can be imported without running
`main()` or opening a connection:

```python
from examples.find_diamonds import nearby_diamonds, report_diamonds
from minecraft_remote import MinecraftRemote


def show_results(mc: MinecraftRemote) -> None:
    diamonds = nearby_diamonds(mc, radius=8)
    report_diamonds(diamonds)


def main() -> None:
    with MinecraftRemote() as mc:
        show_results(mc)


if __name__ == "__main__":
    main()
```

For a larger search, move to another safe area and scan again. Repeated radius
16 scans are much cheaper and easier to stop than trying to model an unlimited
world search in one call.
