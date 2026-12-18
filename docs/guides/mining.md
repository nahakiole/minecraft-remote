# Mine blocks

After reading this page you can break the block you are looking at, find a
block and mine it, pick the right tool, and place blocks to build. The second
half explains exactly how mining works and how to handle blocks that will not
break.

Minecraft has two ways to hit: one click, and holding the attack button down.
`attack()` is one click. `mine_block()` keeps attacking until one particular
block is gone.

!!! warning "Try automation in a test world first"

    Mining changes the world. Point away from builds you care about, keep the
    Minecraft window visible, and press **Escape** if the program should stop.

## Mine the block you are looking at

Put the crosshair on a block, then run:

```python
from minecraft_remote.easy import mc

mc.resume_game()
mc.mine_block()
```

This script uses easy mode, like the tutorials. The rest of this page uses the
full form with `def main()` and `with MinecraftRemote() as mc:`. Both forms
work with every command; [Structuring a Python bot](project-structure.md)
explains when the full form helps.

**Watch out:** if the crosshair points at the sky, the air or an animal,
`mine_block()` stops with an error instead of guessing what you meant.

## Mine a block you found

This is the most common mining program: search, walk there, mine.

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteTargetError


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        log = mc.nearest_block("*_log", radius=10)
        if log is None:
            mc.chat("No tree nearby")
            return
        mc.walk_to(log)
        try:
            mc.mine_block(log)
            mc.chat("Mined a", log.name)
        except MinecraftRemoteTargetError:
            mc.chat("I cannot reach that", log.name)


if __name__ == "__main__":
    main()
```

`mine_block(log)` first turns to face the log. It only starts hitting when
that exact block is under the crosshair.

**Watch out:**

- `nearest_block()` gives `None` when it finds nothing, so check first.
- Searches see through walls. A log inside a tree is often hidden by leaves.
  `mine_block(log)` breaks up to 4 leaves in front of it first, then mines
  the log. If something else is in front, such as another log, stone or dirt,
  or the log is too high, `mine_block()` raises `MinecraftRemoteTargetError`
  instead. `try`/`except` catches that error so your program can say
  something useful and carry on.
- `walk_to(log)` may also break leaves or place a block on the way. See
  [Smart walking](movement-looking.md#smart-walking-break-dig-and-build-on-the-way).
- The walk itself can also fail. See
  [Walk to something you found](movement-looking.md#walk-to-something-you-found).

## Pick up what you mined

A broken block drops as an item on the ground. You only collect it when you
stand close to it. `mc.pick_up_items()` walks to the items lying near you:

```python
from minecraft_remote.easy import mc

mc.resume_game()
log = mc.nearest_block("*_log", radius=6)

if log is None:
    mc.chat("No tree nearby")
else:
    mc.walk_to(log)
    mc.mine_block(log)
    mc.pick_up_items()
    mc.chat("I now have", mc.count("*_log"), "logs")
```

Give a name to pick up only that kind of item and leave the rest on the
ground. `*` means "any letters", and a list of names works too:

```python
from minecraft_remote.easy import mc

piles = mc.pick_up_items("*_log", radius=10)
mc.chat("Picked up", piles, "piles of logs")

for pile in mc.find_nearby_entities("item"):
    print("Still on the ground:", pile.count, pile.item)
```

Telling items apart needs a mod that reports them. If Python says the mod is
too old, update it with `uv run minecraft-remote install`.

## Hold the right tool

`mc.hold()` puts an item from your inventory in your hand. With a wildcard,
`"*_pickaxe"` takes your best pickaxe: netherite first, then diamond, iron,
stone, golden, and wooden.

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteTargetError


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        try:
            mc.hold("*_pickaxe")
        except MinecraftRemoteTargetError:
            mc.chat("I have no pickaxe")
            return
        stone = mc.nearest_block("stone", radius=6)
        if stone is not None:
            mc.walk_to(stone)
            mc.mine_block(stone)


if __name__ == "__main__":
    main()
```

**Watch out:** if the item is in your bag rather than the hotbar, `hold()`
swaps it into your hand, so close chests and other screens first.
`mc.close_screen()` closes them.

## Check before you mine

`mc.looking_at` tells you what the crosshair points at. Use it to mine only
the blocks you want:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        target = mc.looking_at
        if target["type"] == "block" and target["name"].endswith("Log"):
            mc.chat("Mining", target["name"])
            mc.mine_block()
        else:
            mc.chat("Look at a log first")


if __name__ == "__main__":
    main()
```

`target["name"]` is the game name, such as `Oak Log`. `.endswith("Log")`
checks the end of the text.

## Put blocks back: building

`mc.place_block()` puts a block from your hand into the world.
`mc.position_ahead()` works out the position in front of you, so you do not
need coordinates. This builds a pillar of three planks two blocks in front of
you, bottom first:

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteTargetError


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        try:
            for height in range(3):
                spot = mc.position_ahead(2, up=height)
                mc.place_block(spot, block="oak_planks")
        except MinecraftRemoteTargetError as error:
            mc.chat("I could not build:", error)


if __name__ == "__main__":
    main()
```

`block="oak_planks"` puts planks in your hand first. Leave it out to use the
block you already hold.

### Build many blocks at once

`mc.build(spots, block="cobblestone")` places a whole list of positions and
works out the order itself. You can list the spots in any order. Spots that
already hold a block are skipped, and `build` gives back how many blocks it
placed. This builds a wall 4 blocks wide and 3 high:

```python
from minecraft_remote.easy import mc

mc.resume_game()
wall = [mc.position_ahead(2, up=row, right=column) for row in range(3) for column in range(4)]
placed = mc.build(wall, block="cobblestone")
mc.chat("Placed", placed, "blocks")
```

The list is made with a list comprehension, a short way to build a list from
a loop. See [Python tips](python-tips.md#make-a-list-of-spots-in-one-line). Every spot must still be within
reach of where you stand. When some spots cannot be built, `build` places all
the others and then stops with a message such as:

```text
I placed 10 blocks, but 2 could not be placed. The first problem: The position (8, 67, -3) is too far away. Walk closer first.
```

### Ladders and torches

Some blocks hang on a wall instead of standing on the floor. `place_block`
works for them too: it tries every side of the spot until the block
attaches. A ladder in front of a wall hangs on the wall. A torch next to a
wall becomes a wall torch (`wall_torch`), and a torch on the floor stands up.

This builds a wall 3 blocks ahead, then a ladder up its front:

```python
from minecraft_remote.easy import mc

HEIGHT = 4

mc.resume_game()
wall = [mc.position_ahead(3, up=row, right=column) for row in range(HEIGHT) for column in range(-1, 2)]
mc.build(wall, block="cobblestone")

for row in range(HEIGHT):
    mc.place_block(mc.position_ahead(2, up=row), block="ladder")

mc.chat("Climb up")
```

The ladder spots are 2 ahead, right in front of the wall. Each ladder
touches the wall behind it. For a torch on the wall, place `block="torch"`
at a spot such as `mc.position_ahead(2, up=1, right=1)`, next to the wall.

### Place a block anywhere near you

Sometimes you do not care exactly where a block goes, as long as it is close.
`mc.place_nearby("crafting_table")` looks for a free spot on the ground next
to you, places the block there, and gives back the position:

```python
from minecraft_remote.easy import mc

mc.resume_game()
if mc.nearest_block("crafting_table", radius=4) is None:
    spot = mc.place_nearby("crafting_table")
    mc.chat("Crafting table at", spot)
mc.craft("chest")
```

This is handy on bumpy ground, where the spot right in front of you might
be taken. It looks up to 2 blocks away (`radius=3` looks a little further).
When there is no free spot, it stops with
`I could not find a free spot on the ground near you. Walk to a more open place and try again.`

### Check a spot before you build

`mc.block_at(spot)` tells you which block is at one exact spot, air included.
`.is_air` is `True` when the spot is empty:

```python
from minecraft_remote.easy import mc

mc.resume_game()
spot = mc.position_ahead(2)
if mc.block_at(spot).is_air:
    mc.place_block(spot, block="oak_planks")
else:
    mc.chat("Something is already there:", mc.block_at(spot).name)
```

**Watch out:**

- You need the blocks: creative mode, or a stack in your inventory. In
  survival mode each placed block uses one up.
- You cannot place a block where you stand. Build at least one block away.
- Each new block must touch a block that is already there, so build from the
  bottom up. A floating block is refused.
- Your reach ends around 4 blocks away, so a tower next to you stops at about
  `up=3`.
- If something goes wrong, the error message says why in plain words. The
  messages are listed under [When a block cannot be placed](#when-a-block-cannot-be-placed).

The [tutorials](../tutorials/index.md) have more building ideas.

## Going deeper

The rest of this page explains how `mine_block()` works step by step, mining
at known coordinates, choosing hotbar slots by number, position snapshots,
blocks that do not break, building errors, and a ready-made command.

### What `mine_block()` does

With no arguments, the helper:

1. reads the block under the crosshair;
2. holds Minecraft's attack button;
3. checks the crosshair again and again (every `poll_seconds`, `0.1` by
   default);
4. stops once that exact block position is no longer a block under the
   crosshair; and
5. lets go of the keys it pressed, even if an error happens.

If the crosshair points at empty space or an entity, it raises
`MinecraftRemoteTargetError` instead of guessing:

```text
You are not looking at a block. Look at a block first, or tell mine_block() which block to mine.
```

If the block has not broken after `timeout` seconds, it raises
`MinecraftRemoteTimeoutError`:

```text
Breaking the block at (12, 64, -8) took too long. Try holding a better tool.
```

### Read the target first (dictionary style)

`mc.looking_at` is a short way to make a fresh `mc.state()["looking_at"]`
request. It is useful when you do not need the other player fields. This
version uses `.get()`, which gives `None` instead of failing when a key is
missing:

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

`target["id"]` is the full ID, such as `minecraft:oak_log`.

### Mine a block at known coordinates

You can give all three block coordinates instead of a block:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.mine_block(x=12, y=64, z=-8)


if __name__ == "__main__":
    main()
```

The camera first aims at the middle of the block. Mining only begins if that
exact position is under the crosshair. A wall or another block in front of
the target therefore causes a clear error instead of mining the block in the
way:

```text
I could not aim at the block at (12, 64, -8). Something is in front of it, or it is too far away. Walk closer first.
```

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteTargetError


def main() -> None:
    with MinecraftRemote() as mc:
        try:
            mc.mine_block(12, 64, -8, timeout=15)
        except MinecraftRemoteTargetError as error:
            print(f"Could not reach the block: {error}")


if __name__ == "__main__":
    main()
```

All three coordinates must be given together. `mc.mine_block(12, 64)` is
refused because Python cannot tell which block you mean. A position from
`position_ahead()` is one value and can be passed as it is:
`mc.mine_block(mc.position_ahead(1))`.

Other options: `timeout` (seconds to wait for the block to break, `10` by
default), `poll_seconds` (time between crosshair checks) and `look_seconds`
(how long the turn to the block takes, `0.2` by default).

### Find and mine with scan results

This is the "Mine a block you found" program written in the lower-level
dictionary style. Block scans can see through walls, so finding a block does
not prove you can reach it. `mine_block()` makes the final line-of-sight
check.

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

The nearest result may still be behind a wall or above you. Leaves in front
of it are cleared by `mine_block()` (up to 4), but nothing else is. A sturdy
bot catches the reachability error, moves to another side,
and tries again, with a limit on how many times it retries.

### Choose a hotbar slot by number

The **hotbar** is the row of nine slots at the bottom of the screen. Its
slots are numbered from zero: `0` is the first slot and `8` is the last.
`hold()` picks the slot for you; `select_hotbar()` lets you choose by number.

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

`find_inventory_item()` lists the slots that hold an item, so you can choose
an exact tool yourself:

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

`mc.hold("*_pickaxe")` only compares materials. It does not look at
enchantments, how worn a tool is, or tools added by other mods. When those
matter, choose the slot yourself as in the example above.
[Inventory and crafting](inventory-crafting.md) explains slot numbers in
more detail.

### Use your position in readable scripts

`player_position` gives one snapshot of where you are, with named parts. A
snapshot does not change after you read it. You can also unpack it into three
variables, or ask for one coordinate:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        position = mc.player_position
        print(f"X={position.x:.1f}, Y={position.y:.1f}, Z={position.z:.1f}")

        x, y, z = mc.player_position
        print(x, y, z)

        if mc.player_y < 0:
            print("We are very deep underground")


if __name__ == "__main__":
    main()
```

Each of these properties asks Minecraft afresh over the network. If X, Y and
Z must describe the same moment, read one `player_position` snapshot instead
of three separate properties:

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

### Handle blocks that do not break

Unbreakable blocks, the wrong game mode, a slow tool, lag, or a target that
changed can all stop a block from breaking. Always keep a time limit
(`timeout`):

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

This example deliberately does not catch `MinecraftRemotePauseError`, so
opening the Game Menu with Escape still stops the whole program.

`debug=True` turns on debug mode. It records `mining.started`,
`mining.completed`, `mining.timeout` and `mining.cleanup` events next to the
messages sent to and from the mod.

### When a block cannot be placed

`place_block()` also accepts three numbers, `mc.place_block(10, 64, -3)`,
which uses the block already in your hand. When placing fails it raises
`MinecraftRemoteTargetError` with one of these messages:

| Message | What to do |
| --- | --- |
| `You are not holding a block. Pick one with hold(), or pass block="oak_planks".` | `hold()` one first, or pass `block="oak_planks"` |
| `There is already a block at (x, y, z): stone.` | pick an empty spot, or mine it first |
| `The position (x, y, z) is too far away. Walk closer first.` | walk closer first |
| `A new block at (x, y, z) would float. It must touch a block that is already there.` | build from the ground up, touching an existing block |
| `Minecraft did not place the block at (x, y, z). Is something standing there, maybe you?` | move, or build farther ahead |

`mc.build()` uses the same messages after `The first problem:`. When the
blocks in your hand run out and there are no more in your inventory, it stops
with `I placed 7 blocks and then ran out.` followed by the "not holding a
block" message.

`place_block()` needs the newest mod release. An older mod answers with a
clear "The Minecraft Remote mod in your game is too old ..." message; run `uv run minecraft-remote install` to
update.

### Run the included command

The project includes a ready-made command. Preview the current crosshair
target without changing the world:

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

## Next

- [Observe the world](observing-world.md): find blocks worth mining.
- [Movement and looking](movement-looking.md): get close enough to reach them.
- [Inventory and crafting](inventory-crafting.md): see what you collected.
- [Find diamonds](../examples/find-diamonds.md): a complete mining example.
