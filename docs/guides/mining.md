# Mine blocks

Minecraft distinguishes between one attack click and holding the attack button. `attack()` performs one click; `mine_block()` keeps attacking until one specific block is gone.

!!! warning "Try automation in a test world first"

    Mining changes the world. Point away from valuable builds, keep the Minecraft window visible, and press **Escape** if the script should stop.

## Mine the block you can see

Place the crosshair on a block, then run:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        mc.mine_block()


if __name__ == "__main__":
    main()
```

The helper:

1. reads the block under the crosshair;
2. holds Minecraft's attack input;
3. checks the crosshair repeatedly;
4. returns after that exact coordinate is no longer a block target; and
5. releases managed input even if an error occurs.

If the crosshair points at empty space or an entity, `mine_block()` raises
`MinecraftRemoteTargetError` instead of guessing.

## See the target before mining

Use the `looking_at` property when a script only needs the current crosshair target:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        target = mc.looking_at

        if target.get("type") == "block":
            print(f"About to mine {target['id']}")
            print(f"Location: {target['x']}, {target['y']}, {target['z']}")
            mc.mine_block()
        else:
            print("Look at a block first")


if __name__ == "__main__":
    main()
```

`mc.looking_at` is shorthand for a fresh `mc.state()["looking_at"]` request. It is useful when the other player fields are not needed.

## Mine a block at known coordinates

Pass all three block coordinates to make the intent explicit:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.mine_block(x=12, y=64, z=-8)


if __name__ == "__main__":
    main()
```

The camera first aims at the block center. Mining begins only if the exact coordinate is under the crosshair. A wall or another block in front of the target therefore causes a clear error instead of mining the obstruction.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        from minecraft_remote import MinecraftRemoteTargetError


        try:
            mc.mine_block(12, 64, -8, timeout=15)
        except MinecraftRemoteTargetError as error:
            print(f"Could not reach the block: {error}")


if __name__ == "__main__":
    main()
```

All three coordinates must be supplied together. `mc.mine_block(12, 64)` is rejected because it is ambiguous.

## Find and mine the nearest matching block

Block scans can see through walls, so finding a block does not prove it is reachable. The mining helper performs the final line-of-sight check.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        logs = mc.find_nearby_blocks("minecraft:oak_log", radius=6)
        nearest = min(logs, key=lambda block: block["distance"], default=None)

        if nearest is None:
            print("No oak log nearby")
        else:
            mc.walk_to_block(nearest["x"], nearest["y"], nearest["z"])
            mc.mine_block(nearest["x"], nearest["y"], nearest["z"])


if __name__ == "__main__":
    main()
```

The nearest scan result may still be behind a wall, above the player, or hidden by leaves. A robust bot catches the reachability error, moves to another side, and tries again with a bounded retry count.

## Select a tool first

Hotbar slots use zero-based numbers: `0` is the first visible slot and `8` is the last.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        # Put a pickaxe in the first hotbar slot before running this.
        mc.select_hotbar(0)
        mc.mine_block(timeout=20)


if __name__ == "__main__":
    main()
```

You can find an exact tool before selecting it:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        pickaxes = mc.find_inventory_item("minecraft:iron_pickaxe")
        hotbar_pickaxes = [slot for slot in pickaxes if 0 <= slot["slot"] <= 8]

        if hotbar_pickaxes:
            mc.select_hotbar(hotbar_pickaxes[0]["slot"])
            mc.mine_block()
        else:
            print("Put an iron pickaxe in the hotbar")


if __name__ == "__main__":
    main()
```

The SDK deliberately does not guess the best tool. Tool rules vary with enchantments, game mode, modded blocks, durability, and what the script is trying to preserve.

## Use player coordinates in readable scripts

`player_position` returns one immutable snapshot with named fields:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        position = mc.player_position
        print(f"X={position.x:.1f}, Y={position.y:.1f}, Z={position.z:.1f}")


if __name__ == "__main__":
    main()
```

It can also be unpacked:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        x, y, z = mc.player_position
        print(x, y, z)


if __name__ == "__main__":
    main()
```

For a single coordinate, shorter properties are available:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        if mc.player_y < 0:
            print("We are very deep underground")


if __name__ == "__main__":
    main()
```

Each property is a fresh network request. If X, Y, and Z must describe the same instant, use one `player_position` snapshot rather than three calls:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        # One state request and a consistent snapshot
        position = mc.player_position
        print(position.x, position.y, position.z)

        # Three separate state requests; the player could move between them
        print(mc.player_x, mc.player_y, mc.player_z)


if __name__ == "__main__":
    main()
```

## Handle blocks that do not break

Unbreakable blocks, an unsuitable game mode, a slow tool, lag, or a changed target can prevent completion. Always keep a finite timeout:

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteTimeoutError


def main() -> None:
    with MinecraftRemote(debug=True) as mc:
        try:
            mc.resume_game()
            mc.mine_block(timeout=8)
        except MinecraftRemoteTimeoutError as error:
            print(f"The block did not break in time: {error}")


if __name__ == "__main__":
    main()
```

This deliberately does not catch `MinecraftRemotePauseError`, so opening the
Game Menu still stops the surrounding automation.

Debug mode records `mining.started`, `mining.completed`, `mining.timeout`, and cleanup events alongside the socket messages.

## Run the included command

Preview the current crosshair target without changing the world:

```sh
uv run python examples/commands/mine_block.py
```

Mine it after checking the preview:

```sh
uv run python examples/commands/mine_block.py --yes
```

Or target known coordinates:

```sh
uv run python examples/commands/mine_block.py 12 64 -8 --timeout 15 --yes
```
