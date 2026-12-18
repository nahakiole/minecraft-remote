# Where am I? Coordinates and directions

Every block in a Minecraft world has an address. Your player has one too. This
page explains those addresses, the numbers for the direction you face, and the
names Minecraft gives to blocks and animals. You will see these numbers in
your programs, so it helps to know what they mean.

## Three numbers: x, y and z

A place in the world is described with three numbers called **coordinates**.

![One block with three arrows: x points east, y points up, z points south](../assets/images/concepts/xyz-axes.svg)

| Number | Direction | Gets bigger when you go | Gets smaller when you go |
| --- | --- | --- | --- |
| `x` | east and west | east | west |
| `y` | height | up | down |
| `z` | south and north | south | north |

The `z` direction surprises many people. In Minecraft, going **south** makes
`z` bigger and going **north** makes it smaller.

Numbers can be negative. A block at `x = -20` is 20 blocks west of the line
where `x` is 0.

### Block positions and player positions

A **block position** is always three whole numbers, such as `12, 64, -7`.
Each block fills exactly one space.

Your **player position** has decimals, such as `12.43, 64.0, -6.81`, because
you can stand anywhere inside a block space, not just in the middle.

### See your coordinates in the game

Press **F3** to open the debug screen. On some laptops you need to hold
**Fn** and press **F3**. Look on the left side for two lines:

- **XYZ** is your exact player position, with decimals.
- **Block** is the block position you are standing in.

Press F3 again to close the debug screen.

## Which way are you facing? Yaw and pitch

**Yaw** is the number for the direction you face, like a compass. Minecraft
measures it in degrees.

![A compass seen from above: south is yaw 0, west is 90, north is 180 or -180, east is -90](../assets/images/concepts/yaw-compass.svg)

| You face | Yaw | You move towards |
| --- | --- | --- |
| South | `0` | `+z` |
| West | `90` | `-x` |
| North | `180` or `-180` | `-z` |
| East | `-90` | `+x` |

Turning **right** makes yaw **bigger**. Turning **left** makes it
**smaller**. If you keep turning, yaw can go past 180. A yaw of `270` points
the same way as `-90`: east. The F3 screen shows it as **Facing**, always
between -180 and 180.

**Pitch** is how far up or down you look:

| You look | Pitch |
| --- | --- |
| Straight ahead, at the horizon | `0` |
| Straight up at the sky | `-90` |
| Straight down at your feet | `90` |

Yes, looking **up** is a **negative** number. That is simply how Minecraft
counts it.

### You rarely need these numbers

The SDK can do the maths for you. These commands turn and tilt without any
angles to work out:

| Command | What it does |
| --- | --- |
| `mc.turn_right()` | Turn a quarter turn to the right. |
| `mc.turn_left()` | Turn a quarter turn to the left. |
| `mc.turn_around()` | Face the opposite way. |
| `mc.look_up()` | Tilt your view up a little. |
| `mc.look_down()` | Tilt your view down a little. |
| `mc.look_straight()` | Look straight ahead at the horizon again. |
| `mc.look_at(block)` | Point the crosshair at a block or animal you found. |

You can give a different number of degrees, such as `mc.turn_right(45)` for an
eighth of a turn or `mc.look_down(90)` to look at your feet.

!!! tip "When you do want exact angles"

    `mc.set_look(0, 0)` faces exactly south and looks straight ahead.
    `mc.look(yaw=45)` turns 45 degrees to the right from where you face now.

### Example: say which way you face

This program turns right four times. After each turn it reads your yaw and
writes the direction in the chat. The function `direction_name()` turns a yaw
number into a word.

```python
from minecraft_remote.easy import mc

DIRECTIONS = ["south", "west", "north", "east"]


def direction_name(yaw: float) -> str:
    # % 360 turns any yaw, even -90 or 450, into a number from 0 to 359.
    quarter = round((yaw % 360) / 90) % 4
    return DIRECTIONS[quarter]


mc.resume_game()
for turn in range(4):
    yaw = mc.state()["yaw"]
    mc.chat(f"Yaw {round(yaw)} means I face {direction_name(yaw)}")
    mc.turn_right()
```

Each message names the next direction to the right. If you start facing
south, you see south, west, north, and east. The F3 **Facing** line agrees
with each message.

## The spot in front of you

Building needs the block position of a spot near you. Working it out from yaw
and coordinates is fiddly, so `mc.position_ahead()` does it for you:

| Command | Gives the block position... |
| --- | --- |
| `mc.position_ahead()` | right in front of you, at the level of your feet. |
| `mc.position_ahead(2)` | two blocks in front of you. |
| `mc.position_ahead(1, 2)` | one block in front and two blocks up. |
| `mc.position_ahead(2, 0, 1)` | two blocks in front and one to your right. |
| `mc.position_ahead(2, 0, -1)` | two blocks in front and one to your left. |
| `mc.position_ahead(-1)` | one block behind you. |

The three numbers are `forward`, `up`, and `right`, in that order. `up=0` is
the level of your feet, so `up=1` is the level of your head. The answer is
three whole numbers, `(x, y, z)`.

The direction **snaps** to north, east, south, or west: whichever one you
face most. If you look a little to the left of north, "in front" still means
straight north. Turn with `mc.turn_right()` or `mc.turn_left()` to choose
another side.

You can pass the answer straight to `mc.place_block(...)` and
`mc.walk_to(...)`:

- `mc.place_block(mc.position_ahead(2), block="oak_planks")` builds there.
- `mc.walk_to(mc.position_ahead(5))` walks towards a spot five blocks ahead.

`mc.look_at(...)`, `mc.mine_block(...)`, `mc.block_at(...)` and
`mc.build([...])` take a spot the same way. If you want the three numbers
yourself, write `x, y, z = mc.position_ahead(2)`.

!!! tip "Not where you stand"

    You cannot place a block inside yourself. `mc.position_ahead(1)` is the
    block right next to you, so it works for a tower beside you, but a wall is
    easier two blocks ahead: `mc.position_ahead(2)`.

## Calculate with positions

A position you get from Minecraft Remote is three numbers, and it also knows
how to do sums. You never change a position: every calculation gives you a
new one.

| I want... | Write | Gives, for `spot = (10, 64, -3)` |
| --- | --- | --- |
| One number | `spot.x`, `spot.y`, `spot.z` | `10`, `64`, `-3` |
| Higher or lower | `spot.up(3)`, `spot.down()` | `(10, 67, -3)`, `(10, 63, -3)` |
| Along the compass | `spot.north(2)`, `spot.east()` | `(10, 64, -5)`, `(11, 64, -3)` |
| The way I face | `mc.offset(spot, forward=2, right=1)` | depends on where you look |
| Add two positions | `spot + (1, 0, 2)` | `(11, 64, -1)` |
| The difference | `other - spot` | how far apart in x, y and z |
| Stretch it | `spot * 2` | `(20, 128, -6)` |
| The distance | `spot.distance_to(other)` | a number of blocks, in a straight line |
| The block I stand in | `mc.player_position.block` | whole numbers, rounded down |

`up`, `down`, `north`, `south`, `east` and `west` move 1 block when you leave
the number out. They can be chained: `spot.up(2).east(1)`.

This example builds a small arch from one starting spot:

```python
from minecraft_remote.easy import mc

left = mc.position_ahead(2, right=-1)
right = mc.offset(left, right=2)

for height in range(3):
    mc.place_block(left.up(height), block="cobblestone")
    mc.place_block(right.up(height), block="cobblestone")

top = left.up(2)
mc.place_block(mc.offset(top, right=1), block="cobblestone")

gap = right - left
mc.chat("The arch is", int(gap.length) + 1, "blocks wide")
```

Blocks and animals you found have a position too: `block.position.up()` is
the spot on top of a block, and `mc.player_position.distance_to(cow.position)`
is how far away a cow is. To make a position from three numbers of your own,
write `Position(10, 64, -3)` after `from minecraft_remote import Position`.

!!! tip "Work out the spots first"

    Ask `mc.position_ahead(...)` once, before your loop, and calculate the
    other spots from that answer. Then nothing changes if you walk or turn
    while the program builds.

## Block names

Every kind of block has an **ID**, a name that Minecraft uses inside the game.
IDs look like `minecraft:oak_log`: the word `minecraft`, a colon, and the name
in lowercase with underscores instead of spaces.

You can leave out the `minecraft:` part. These all mean the same block:

- `"minecraft:oak_log"`
- `"oak_log"`
- `"Oak Log"`

A star `*` is a **wildcard**. It stands for "any letters here". So `"*_log"`
matches `oak_log`, `birch_log`, `spruce_log`, and every other log, and
`"*_ore"` matches every ore.

!!! tip "Find the name of any block"

    Open the F3 screen and point your crosshair at a block. On the right side,
    look for **Targeted Block**. The line under it shows the full ID, such as
    `minecraft:oak_planks`.

### Common blocks

| Name in Python | What it is |
| --- | --- |
| `"stone"` | Plain grey stone. |
| `"dirt"` | Brown dirt. |
| `"grass_block"` | Dirt with grass on top. |
| `"oak_log"` | The trunk of an oak tree. |
| `"oak_planks"` | Wooden planks made from oak logs. |
| `"sand"` | Sand, found on beaches and in deserts. |
| `"water"` | Water. |
| `"coal_ore"` | Stone with black coal spots. |
| `"iron_ore"` | Stone with orange-brown iron spots. |
| `"diamond_ore"` | Stone with light blue diamond spots. Deep underground. |
| `"crafting_table"` | The table you craft on. |
| `"chest"` | A storage chest. |

### Common animals

Animals, monsters, and dropped items are called **entities**. They have names
too. `mc.find_animals()` lists only the animals around you, nearest first, and
`mc.nearest_animal()` gives the closest one. To look for one kind, give its
name: `mc.nearest_entity("cow")`.

| Name in Python | Animal |
| --- | --- |
| `"cow"` | Cow |
| `"pig"` | Pig |
| `"sheep"` | Sheep |
| `"chicken"` | Chicken |
| `"horse"` | Horse |
| `"wolf"` | Wolf |

## How far can a scan see?

Commands such as `mc.nearest_block("oak_log")` **scan** the world around you.
A scan for blocks looks inside a cube with you in the middle. The **radius**
is how many blocks the cube reaches in each direction: up, down, north, south,
east, and west.

- The normal radius for blocks is 8. The biggest is 256, but the game only
  knows the world as far as your render distance.
- Animals can be found further away. The normal radius is 16 and the biggest
  is 64.
- Bigger scans take longer, so only ask for what you need.

!!! info "Scans see through walls"

    A scan finds blocks even if they are behind other blocks or deep
    underground. Finding a diamond does not mean you can walk to it or reach
    it. The block `distance` is how far away it is in a straight line, not how
    far you would have to walk.

### Example: find the nearest tree

This program looks for the closest log of any kind, says where it is, and
turns to look at it.

```python
from minecraft_remote.easy import mc

mc.resume_game()
me = mc.player_position
mc.chat(f"I am at x={me.x:.1f} y={me.y:.1f} z={me.z:.1f}")

log = mc.nearest_block("*_log", radius=16)
if log is None:
    mc.chat("No tree within 16 blocks")
else:
    mc.chat(f"Found {log.name} at {log.x}, {log.y}, {log.z}")
    mc.chat(f"It is {log.distance:.1f} blocks away")
    mc.look_at(log)
```

`:.1f` inside the curly brackets means "show one number after the decimal
point", so `12.4318` becomes `12.4`.

Compare the log's numbers with your own. If the log's `x` is bigger than
yours, the tree is to the east. If its `z` is smaller, it is to the north.

## What to read next

- [Words to know](../glossary.md) explains the other new words.
- The [cheat sheet](../cheat-sheet.md) lists the commands on one page.
- [How it works](how-it-works.md) explains how Python talks to Minecraft.
