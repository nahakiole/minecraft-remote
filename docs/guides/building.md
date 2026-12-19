# Build: by hand and like in creative mode

After reading this page, your program can build in two ways:

- **By hand**, like a player: it takes blocks from your inventory, turns to
  each spot, and places one block after the other.
- **Like in creative mode**: blocks appear at once, cost nothing, and can be
  far away or float in the air. This is how you make large things such as a
  glass ball or a pyramid with a few lines of code.

Every script on this page uses easy mode, like the
[lessons](../tutorials/index.md).

## Build by hand

`place_block` places one block from your inventory. The player first turns to
look at the spot, places the block, and then faces the same way as before, so
you can watch it happen and "in front of you" stays the same for the next
block:

```python
from minecraft_remote.easy import mc

mc.place_block(mc.position_ahead(2), block="oak_planks")
```

`build` places many blocks. Give it the positions in any order:

```python
from minecraft_remote.easy import mc

wall = [mc.position_ahead(2, up=row, right=column)
        for row in range(3) for column in range(4)]
placed = mc.build(wall, block="cobblestone")
mc.chat(f"I placed {placed} blocks")
```

Rules for building by hand:

- Your reach is about 4 blocks. When the spot is further away, your player
  walks closer first. `position_ahead` still counts from where you started,
  until you walk or turn yourself.
- A new block must touch a block that is already there.
- In [survival mode](../glossary.md#survival-mode) each block is taken from
  your inventory.

### Replace a block that is in the way

Normally a spot that already holds a block is an error for `place_block`, and
`build` skips it. With `replace=True` the program mines the old block first
and then places yours:

```python
from minecraft_remote.easy import mc

spot = mc.position_ahead(2, up=-1)          # the ground two blocks ahead
mc.place_block(spot, block="cobblestone", replace=True)
```

A block that is already the right kind stays where it is.

### Faster or slower

One block takes about a quarter of a second. Change `mc.place_seconds` to
make it slower, faster, or instant:

```python
from minecraft_remote.easy import mc

mc.place_seconds = 0.6     # slow, nice to watch
mc.place_block(mc.position_ahead(2), block="oak_planks")

mc.place_seconds = 0       # instant, and the player does not turn
mc.place_block(mc.position_ahead(3), block="oak_planks")
```

### Go straight up

`mc.pillar_up()` does the trick players use to get up high: jump, and place a
block under your feet while you are in the air. Then again, as often as you
ask:

```python
from minecraft_remote.easy import mc

placed = mc.pillar_up(5, block="cobblestone")
mc.chat("I stand", placed, "blocks higher now")
```

- Leave `block` out to use dirt, cobblestone, stone or planks from your
  inventory. Sand and gravel are never used, because they fall.
- You need free air above your head. Under a roof, Python stops and tells you
  how many blocks it placed.
- Each step uses up one block in survival mode.
- Getting down again is your job: mine the blocks under you, or build next to
  water. A fall from more than 3 blocks hurts.

## Build like in creative mode

These helpers use Minecraft's own `/setblock` and `/fill` commands.

!!! warning "Needs cheats, and it is instant"

    Creative building only works in a world where cheats are allowed. In
    the Game Menu choose **Open to LAN**, set **Allow Commands** to ON, and
    start. The blocks appear at once and replace what was there, so try it in
    a practice world first.

### One block, or a whole box

```python
from minecraft_remote.easy import mc

mc.create_block(mc.position_ahead(3, up=2), block="glowstone")

a = mc.position_ahead(5)
b = mc.position_ahead(14, up=5, right=9)
mc.fill(a, b, "stone_bricks", hollow=True)      # an empty hall
```

`fill` takes two opposite corners. `hollow=True` builds only the outside and
leaves air inside.

### Shapes

The shape helpers give you a list of positions. Hand the list to
`create_blocks`:

```python
from minecraft_remote.easy import mc

center = mc.position_ahead(15, up=10)
mc.create_blocks(mc.sphere(center, 6, hollow=True), "glass")
mc.create_blocks(mc.pyramid(mc.position_ahead(30), 8), "sandstone")
```

| Shape | Command | What you get |
| --- | --- | --- |
| Box | `mc.box(corner, other_corner)` | A filled box. `hollow=True` gives only the outside. |
| Line | `mc.line(start, end)` | A straight line of blocks, also diagonal. |
| Ball | `mc.sphere(center, radius)` | `hollow=True` gives only the shell. |
| Dome | `mc.dome(center, radius)` | The top half of a ball. |
| Flat circle | `mc.circle(center, radius)` | `hollow=True` gives a ring. |
| Round tower | `mc.cylinder(center, radius, height)` | Circles stacked upward. |
| Pyramid | `mc.pyramid(center, height)` | `center` is under the tip. |

A shape is only a list of `(x, y, z)` positions, so you can also make your
own list with a loop, or hand a small shape to `mc.build(...)` to place it by
hand.

### Remove, clear and replace

```python
from minecraft_remote.easy import mc

a = mc.position_ahead(2, right=-5)
b = mc.position_ahead(12, up=6, right=5)

mc.clear_area(a, b)                                  # everything in the box becomes air
mc.replace_blocks(a, b, "grass_block", "sand")       # only swap one kind of block
mc.remove_block(mc.position_ahead(1))                # one block disappears
mc.remove_blocks(mc.sphere(mc.position_ahead(6), 3)) # a whole shape disappears
```

| I want to... | Command |
| --- | --- |
| Clear a whole area | `mc.clear_area(corner, other_corner)` |
| Set a whole area to one block | `mc.fill(corner, other_corner, "stone")` |
| Swap one kind of block in an area | `mc.replace_blocks(corner, other_corner, "dirt", "sand")` |
| Remove one block | `mc.remove_block(position)` |
| Remove many blocks | `mc.remove_blocks(positions)` |

### Keep what is already there

`create_block`, `create_blocks` and `fill` replace existing blocks. Pass
`replace=False` to fill only the empty spots:

```python
from minecraft_remote.easy import mc

a = mc.position_ahead(3, up=-1, right=-3)
b = mc.position_ahead(9, up=-1, right=3)
mc.fill(a, b, "oak_planks", replace=False)     # only fills holes in the floor
```

### You are moved out of the way

When blocks are about to appear where your player stands, the player first
walks to the nearest free spot, so you do not get stuck inside a wall. If
walking is not possible, the player is moved there with a command. Blocks you
can stand in, such as torches, ladders and carpets, do not count.

```python
from minecraft_remote.easy import mc

here = mc.position_ahead(0)
mc.create_blocks(mc.cylinder(here, 2, 4), "stone")   # you step aside first

mc.step_aside = False     # switch it off if you really want to stay put
```

This only looks at the blocks of one command. A hollow shape can still close
around you: leave a door, or build it somewhere else.

### Limits

- The place must be loaded, so not thousands of blocks away. Go closer first.
- More than 200,000 blocks at once is refused with a clear message. Pass a
  bigger `limit=` if you really want that.
- Creative building has no undo. `clear_area` removes everything in the box,
  also things you did not build.
