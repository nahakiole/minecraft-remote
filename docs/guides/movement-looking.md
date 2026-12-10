# Movement and looking

After reading this page you can walk a set distance, turn, look around, and
walk to a tree or an animal your program found. The second half explains the
finer controls: holding keys, moving while Python keeps working, and how the
safe route planner can be tuned.

This page assumes you have finished the [tutorials](../tutorials/index.md).
For what the numbers behind directions mean, read
[Coordinates and directions](../concepts/coordinates.md).

## Walk and turn

`walk_forward()` walks a number of blocks. `turn_right()` and `turn_left()`
make a quarter turn unless you give a different number of degrees.

```python
from minecraft_remote.easy import mc

mc.resume_game()
mc.walk_forward(3)
mc.turn_right()
mc.walk_forward(3)
mc.turn_around()
```

This script uses easy mode, like the tutorials. The rest of this page uses the
full form with `def main()` and `with MinecraftRemote() as mc:`. Both forms
work with every command; [Structuring a Python bot](project-structure.md)
explains when the full form helps.

**Watch out:**

- Start every program that moves with `mc.resume_game()`. It closes the pause
  menu so the game can react. Pressing **Escape** in the game opens the pause
  menu again, which stops the program's control.
- To go faster, sprint: `mc.walk_forward(5, sprint=True)`. Sprinting uses up
  food more quickly.
- `walk_forward()` hops up a single one-block step in the way. If something
  taller stops you, the program stops with a
  `MinecraftRemoteNavigationError` that says how far you got and what is in
  the way:

```text
I only walked 1.3 of 3 blocks. oak_log is in the way.
```

## Turn and look around

For everyday turning you do not need angles:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        mc.turn_right()       # quarter turn to the right
        mc.turn_left(45)      # 45 degrees to the left
        mc.turn_around()      # face the other way
        mc.look_up(20)
        mc.look_down(40)
        mc.look_straight()    # level the camera again
        mc.walk_back(2)       # step backward without turning


if __name__ == "__main__":
    main()
```

A full circle is 360 degrees, so 90 is a quarter turn and 180 is half.
`look_up()` and `look_down()` tilt by 30 degrees if you give no number, and
stop at straight up or straight down. `look_straight()` keeps the direction
you face and only levels the camera.

## Walk to something you found

`walk_to()` takes a block or an animal from a search and walks there. It stops
about 2 blocks in front, so the target stays within reach of your hand. On the
way it plans a safe route around walls, water and drops.

```python
from minecraft_remote import (
    MinecraftRemote,
    MinecraftRemoteNavigationError,
    MinecraftRemoteTimeoutError,
)


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        log = mc.nearest_block("*_log", radius=12)
        if log is None:
            mc.chat("No tree nearby")
            return
        try:
            mc.walk_to(log)
        except MinecraftRemoteNavigationError:
            mc.chat("I could not find a safe way there")
        except MinecraftRemoteTimeoutError:
            mc.chat("That took too long, so I stopped")
        else:
            mc.look_at(log)
            mc.chat("Arrived at the", log.name)


if __name__ == "__main__":
    main()
```

`return` ends `main()` early, so nothing after it runs when there is no tree.
The `else:` part of a `try` runs only when no error happened.

**Watch out:**

- Check for `None` first. `walk_to(None)` stops with an error that reminds
  you to check.
- The search sees through walls. The tree might be on the other side of a
  cliff, and then `walk_to()` raises `MinecraftRemoteNavigationError`.
- You can also give three numbers: `mc.walk_to(10, 64, -3)`.
- To stop closer or farther away, add `stop_distance`, for example
  `mc.walk_to(log, stop_distance=3)`.
- `mc.walk_to(log, sprint=True)` sprints along the route. Walking is safer
  near tight corners and drops.
- The route can go diagonally, climb one block at a time, step down up to 2
  blocks, and pass through open doors and gates. Closed doors count as walls.
  It can also break leaves, dig dirt and place blocks on the way; see
  [Smart walking](#smart-walking-break-dig-and-build-on-the-way) below.
- When a way exists, `walk_to()` ends at the target's height. It does not
  stop on top of a wall next to a target that is down on the ground.
- If no way up or down exists, for example the target is deep under solid
  stone, `walk_to()` ends as close as it can, on a different level. The
  result then has a `"navigation_note"`, such as `"target is 6 blocks below"`:

```python
from minecraft_remote.easy import mc

mc.resume_game()
ore = mc.nearest_block("*_ore", radius=12)
if ore is not None:
    result = mc.walk_to(ore)
    if "navigation_note" in result:
        mc.chat("I got as close as I could:", result["navigation_note"])
```

## Smart walking: break, dig and build on the way

`walk_to()` does more than walk around things. When it is clearly shorter
than going around, or the only way, it changes the world a little to get
through:

| What is in the way | What the walker does | What it costs |
| --- | --- | --- |
| A hedge of leaves | Breaks the leaves in front of it | Nothing. A hedge 2 leaves thick took 4 broken leaves. |
| A ledge 2 blocks high | Places one block as a step, then climbs | 1 block |
| A pit you are standing in | Builds a pillar under itself, jumping and placing, up to 6 blocks high | In a pit 3 deep: 2 blocks |
| A gap 1 to 3 blocks wide | Builds a bridge, all of it before stepping on | 1 block per block of gap: a gap 2 wide took 2 blocks |
| A wall of stone | Builds up, walks over the top, and comes down the other side | A wall 3 high took 3 blocks |
| A cliff down | Places landing blocks so each step down is safe, or digs stairs into dirt | Blocks for landings; stairs cost nothing |
| A bank of dirt or grass | Digs a short tunnel through it | Nothing |

Breaking leaves and digging earth cost nothing but a moment. Placing blocks
uses up blocks from your inventory. The walker uses cheap blocks only: dirt
first, then cobblestone, cobbled deepslate, netherrack, stone, sandstone, and
any kind of planks. It never places sand or gravel, because they fall.

The walker is careful about what it breaks:

- **Earth** means dirt, grass blocks, coarse dirt, rooted dirt, podzol,
  mycelium, mud, dirt paths, farmland, snow blocks and clay.
- It never breaks stone, ores, wood, or anything else not in that list, such
  as a block a player built.
- It never digs straight down, the block you stand on, a block next to water
  or lava, or a block with sand or gravel on top.
- It never uses more blocks than you carry. A shovel in your inventory makes
  digging faster.

The result tells you what the walk did. `result["blocks_placed"]` and
`result["blocks_broken"]` are numbers for this walk:

```python
from minecraft_remote.easy import mc

mc.resume_game()
log = mc.nearest_block("*_log", radius=12)
if log is None:
    mc.chat("No tree nearby")
else:
    result = mc.walk_to(log)
    mc.chat("I placed", result["blocks_placed"], "blocks")
    mc.chat("I broke", result["blocks_broken"], "blocks")
```

### Switch it off

A walk can now change the world and use up your blocks. Switch the three
parts off when that would be a problem:

- inside your own build, so the walker does not dig into your floor;
- near a friend's house or garden;
- when you need your dirt or cobblestone for something else.

```python
from minecraft_remote.easy import mc

mc.resume_game()
spot = mc.position_ahead(8)
mc.walk_to(spot, break_leaves=False, dig_earth=False, place_blocks=False)
```

Each switch works on its own. `place_blocks=False` keeps your blocks but
still lets the walker break leaves and dig earth.

When the walk needs blocks and you have none, it stops with a
`MinecraftRemoteNavigationError` that says so:

```text
I could not find a safe way to walk to (10, 64, -3). It may be too far away, behind a wall, or across a cliff. I could build a way with a few blocks, but you have no dirt or cobblestone to place. Try walking closer yourself first.
```

## Look at something you found

`look_at()` turns your camera to face a block or a creature. A block is aimed
at its middle, and a creature at its body.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        cow = mc.nearest_entity("cow")
        if cow is None:
            mc.chat("No cow nearby")
        else:
            mc.look_at(cow)
            mc.chat("Hello,", cow.display_name)


if __name__ == "__main__":
    main()
```

`mc.look_at(log)` is the short way to write
`mc.look_at(log["x"], log["y"], log["z"])`. Both work.

**Watch out:** pointing at something does not mean you can see it. A wall or
leaves can be in the way. [Verify an aim before acting](#verify-an-aim-before-acting)
shows how to check.

## Find the spot in front of you

`position_ahead()` gives the block position a few steps in front of you as
three numbers `(x, y, z)`. `up=0` is the level of your feet, `up=1` is one
higher, and `right=1` is one block to your right. The direction is rounded to
the nearest of north, east, south or west.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        spot = mc.position_ahead(6)
        mc.chat("Six blocks ahead is", spot)
        mc.walk_to(spot, stop_distance=1)

        ground = mc.position_ahead(2, up=-1)   # the ground two blocks ahead
        mc.look_at(ground)


if __name__ == "__main__":
    main()
```

You can hand the spot straight to `walk_to()`, `look_at()`, `place_block()`,
`build()`, `block_at()`, and `mine_block()`. Unpack it with `x, y, z = spot`
only when you want the three numbers yourself.
[Mine blocks](mining.md#put-blocks-back-building) uses `position_ahead()` to
build.

## Going deeper

The rest of this page explains how each kind of movement works, every option
the route planner has, and how to keep a long program safe.

### Why `resume_game()` comes first

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        mc.walk_forward(3)


if __name__ == "__main__":
    main()
```

`resume_game()` brings the Minecraft window to the front and closes a
single-player pause menu that is already open. If the pause menu opens again
later, movement commands treat it as an emergency stop and raise
`MinecraftRemotePauseError`.

### Directions as numbers: yaw and pitch

**Yaw** is the compass direction you face, and **pitch** is how far up or
down you look, both in degrees. A **positive yaw turns right**, a negative
yaw turns left. A **positive pitch looks down**, a negative pitch looks up.
[Coordinates and directions](../concepts/coordinates.md#which-way-are-you-facing-yaw-and-pitch)
has a compass picture and tables.

`look()` turns **relative** to where you face now (the simple turns above use
it):

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.look(yaw=90)    # positive yaw turns right, negative turns left
        mc.look(pitch=20)  # positive pitch looks down, negative looks up


if __name__ == "__main__":
    main()
```

`set_look()` sets an **absolute** direction, no matter where you faced
before:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.set_look(yaw=0, pitch=0, seconds=0.3)


if __name__ == "__main__":
    main()
```

`look()`, `set_look()` and `look_at()` turn the camera smoothly inside the
mod and take the shorter way round. The turn starts slowly, speeds up, and
slows down again at the end. `seconds` sets how long the turn takes.
Set `seconds=0` to snap at once. The older `steps` argument still works so old
scripts run, but it no longer changes how the turn is animated:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.set_look(180, 0, seconds=0)


if __name__ == "__main__":
    main()
```

`look_at()` is handy when coordinates mean more to you than angles. With
three numbers it aims at the middle of that block. With `center=False` it
aims at the exact point you give:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.look_at(x=12, y=65, z=-8)  # aims at block center
        mc.look_at(x=12.2, y=65.9, z=-8.1, center=False)


if __name__ == "__main__":
    main()
```

### Hold and release keys

`key()` presses or releases a Minecraft control by a friendly name, such as
`"forward"`, `"jump"` or `"sneak"`. `seconds` makes the mod let go again after
that time. `press()` is a short way to press for a moment:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.key("forward", True, seconds=0.5)
        mc.press("jump", seconds=0.2)
        mc.release("forward")
        mc.release_all()


if __name__ == "__main__":
    main()
```

A key pressed with no `seconds` (zero seconds) **stays held** until you
release it. Put `release_all()` in a `finally:` block so it runs even when an
error happens:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        try:
            mc.key("sneak", True)
            mc.walk_forward(2)
        finally:
            mc.release_all()


if __name__ == "__main__":
    main()
```

All key names and their other spellings are listed in the
[WebSocket protocol reference](../reference/websocket.md#key-names).

### Waiting or not waiting (blocking and non-blocking)

A timed key command normally **waits**: Python does not go on to the next
line until the time is up. This is called **blocking**.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.move_forward(seconds=2)  # Python waits


if __name__ == "__main__":
    main()
```

With `blocking=False`, Python goes on at once while the player keeps walking.
This is **non-blocking**, useful when your program has other work to do in the
meantime:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.move_forward(seconds=2, blocking=False)
        for check in range(10):
            state = mc.wait(0.2)
            print(state["position"])


if __name__ == "__main__":
    main()
```

`mc.wait(0.2)` waits and then gives back a fresh `state()`. It stops the
program if the pause menu opens. The mod still lets go of the key after two
seconds. `async_=True` does the same
as `blocking=False`. Despite the name, it has nothing to do with Python's
`asyncio`.

`move_forward(seconds)` walks for a **time**. `walk_forward(blocks)` walks a
**distance**. Prefer `walk_forward()` when the distance matters.

### How `walk_forward()` measures

`walk_forward()` keeps checking your position instead of trusting a fixed
time:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.walk_forward(5)
        mc.walk_forward(-2)  # walk backward
        mc.walk_forward(8, sprint=True, tolerance=0.25, timeout=10)


if __name__ == "__main__":
    main()
```

For walks of up to 8 blocks (up to 3 when sprinting), it does not watch the
clock at all. It asks the mod to hold the key for an exact number of **game
ticks** (Minecraft runs 20 ticks a second), then waits until the player
stands still and measures what is left. A walk of 1 block moves 0.99 blocks,
every time, and there is no slide after the call returns. Each call takes
about 0.9 seconds for 1 block, 1.1 seconds for 2 and 1.2 seconds for 3. That
makes stepping cell by cell in a loop reliable:

```python
from minecraft_remote.easy import mc

mc.resume_game()
start = mc.player_position
for side in range(4):
    for step in range(3):
        mc.walk_forward(1)
    mc.turn_right()
end = mc.player_position
mc.chat("Moved", round(abs(end.x - start.x) + abs(end.z - start.z), 2), "blocks from the start")
```

This needs the current mod, which counts ticks for timed key presses. With an
older mod, run `uv run minecraft-remote install`.

For longer walks, and sprints over 3 blocks, it:

1. remembers where you started;
2. holds forward, or back for a negative number;
3. checks how far you have moved across the ground, about ten times a second,
   and measures your speed;
4. lets go a little **before** the target distance, because the player keeps
   sliding for a moment after the key is released. You end up within
   `tolerance` of the distance you asked for.

Sprinting reaches about 5.7 blocks a second at full speed. A 60-block sprint
takes about 14 seconds.

If you stop moving, it looks at the block in front of you.
A single one-block step with room above it is hopped once. Anything else ends
the walk with `MinecraftRemoteNavigationError`:

```text
I only walked 1.3 of 3 blocks. oak_log is in the way.
```

When it cannot name the block, the second sentence is `Something is in the
way.` If `timeout` seconds pass first, it raises `MinecraftRemoteTimeoutError`:

```text
I only walked 2.1 of 5 blocks because it took too long. Something may be in the way.
```

Without `timeout`, it picks a time limit from the distance. Opening the pause
menu while walking raises `MinecraftRemotePauseError`.

It measures how far you ended up from the start in a straight line, not the
length of the path you walked. Being knocked back, water and sliding sideways
can change the result. `walk_back(2)` is the same as `walk_forward(-2)`.

### `walk_to()`, `walk_to_block()` and `navigate_to_block()`

These three walk to a target, from simplest to most adjustable:

| Helper | What it is for | Stops this far from the target |
| --- | --- | --- |
| `walk_to(target)` | everyday use; a block, an entity or three numbers | 2 blocks |
| `walk_to_block(x, y, z, ...)` | the same walk with every option | 1.25 blocks |
| `navigate_to_block(x, y, z, ...)` | the route planner itself, with its tuning options | 1.25 blocks |

`walk_to()` passes any extra option on to `walk_to_block()`, so
`mc.walk_to(log, sprint=True, timeout=10)` works. The walk ends within about
0.2 blocks of `stop_distance`.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.walk_to_block(10, 64, -3, stop_distance=1.5, timeout=15)


if __name__ == "__main__":
    main()
```

### How the safe route is chosen

When it waits for the walk to finish, `walk_to_block()` uses safe local
navigation by default. It asks the mod for a map of the blocks nearby (the
`nav_scan` command), works out every place where a player two blocks tall can
stand, and uses route planning (A* pathfinding) to choose a way there.

The map holds the real shape of every block, so slabs, stairs, paths, snow
layers, and **open doors and gates** are understood: an open door can be
walked through, a closed one is a wall. With an older mod that has no
`nav_scan`, the planner guesses shapes from block names instead; run
`uv run minecraft-remote install` to update.

The default route:

- moves in eight directions, diagonals included, where a player fits;
- walks around solid obstacles, and steps or jumps up one block at a time;
- steps down at most 2 blocks at a time (`max_drop`);
- keeps one block of safety space from drops deeper than 3 blocks, and from
  drops into lava or fire;
- avoids water, lava, fire, cactus, magma, powder snow, berry bushes, wither
  roses and campfires; and
- prefers open ground over routes under natural rock, which may be a cave.

The walker avoids drops of more than 2 blocks. At the edge of a step it has
just dug, a fall of up to 3 blocks can still happen. A 3-block fall does no
damage.

If the target is a block nobody can stand on or in, such as a tree trunk, the
walk ends next to it. Arriving means being at the target's height when some
way (walking, digging or building) gets there; the walker does not stop on
top of a wall next to a target below it.

### Smart walking options

The planner treats breaking and building as extra kinds of steps, each with a
cost in time. It only uses them when they are clearly shorter than walking
around, or when there is no other way. Placing blocks only pays off when it
saves more than about 8 blocks of walking.

| Option | Default | What it changes |
| --- | --- | --- |
| `break_leaves` | `True` | break leaves in the way (about 0.3 seconds each) |
| `dig_earth` | `True` | dig dirt, grass, mud, clay and snow blocks: a short tunnel, a step cut into a 2-high ledge, steps out of a pit, or stairs down a cliff |
| `place_blocks` | `True` | place blocks from your inventory: a step block, a pillar of up to 6, a bridge over a gap of 1 to 3, or landing blocks down a cliff |
| `can_break` | not set | exactly which blocks may be broken, with `*` wildcards, such as `["*_leaves", "dirt"]`; replaces `break_leaves` and `dig_earth`; an empty list breaks nothing |
| `scaffold_blocks` | dirt, cobblestone, cobbled_deepslate, netherrack, stone, sandstone, `*_planks` | which blocks may be placed, in the order they are used; sand and gravel are never used |

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        result = mc.walk_to(
            10,
            64,
            -3,
            can_break=["*_leaves"],
            scaffold_blocks=["cobblestone"],
        )
        print("placed", result["blocks_placed"], "broke", result["blocks_broken"])


if __name__ == "__main__":
    main()
```

This walk may break leaves but no earth, and only places cobblestone.

When the walk needs more blocks than you carry, the error says how many:

```text
I could not find a safe way to walk to (10, 64, -3). It may be too far away, behind a wall, or across a cliff. I could build a way with 5 blocks, but you only have 2. Try walking closer yourself first.
```

When placing or breaking keeps failing (three times), the walk stops with
`MinecraftRemoteNavigationError`. The middle sentence is the reason for the
last failure, such as `You have no blocks left to build with.`:

```text
I tried to build a way to (10, 64, -3), but it did not work. You have no blocks left to build with. Walk around it and try again.
```

The same message starts with `I tried to break a way` when breaking failed.

Forward stays held for the whole walk, including corners and new scans. The
player steers toward a point a little ahead on the route instead of aiming at
one corner after another, and on open, level ground it heads straight for the
target. Before it starts walking, the navigator finishes any big camera turn.
For a turn of more than a right angle it sneaks for a moment while turning,
and for a turn close to a U-turn it lets go of forward until it faces the new
way. Near the end it lets go of forward early, so the slide ends at
`stop_distance`.

Where the route climbs, the navigator jumps at the step. If Minecraft's
**Auto-Jump** option is on (`mc.state()["auto_jump"]` is `True`), it leaves
the step-ups to Minecraft instead.

To notice when it is stuck, the navigator checks that the player keeps making
progress along the route. Sliding sideways along a wall does not count. The
first time progress stops, it tries one short hop. After that, it marks the
spot it could not enter as blocked, scans again and plans a new route. After
three times stuck without getting closer, it gives up with a
`MinecraftRemoteNavigationError`.

The smooth camera turns run inside the mod at roughly one update per frame
drawn on screen. Python sends one timed direction target per steering step
(with `easing="linear"`, so the steps join into one steady turn), and each new
target starts from wherever the camera is at that moment.

### Far above or below: `navigation_note`

Usually the walk ends at the target's height. Only when no way up or down
exists, not even by digging or building, can it end on another level. Then
the result of `walk_to()`, `walk_to_block()` and `navigate_to_block()` has an
extra key, `"navigation_note"`, such as `"target is 6 blocks below"`. The note
appears when the target is 3 or more blocks above or below the end, or when
the planner found no way up or down to a target at least 2 blocks above or
below you but you were already close to it from the side; the walk then ends
there without an error. Check for the key before you mine or build, because
the target may be out of reach.

### Tune the route planner

Call `navigate_to_block()` yourself when you want to change those choices:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.navigate_to_block(
            10,
            64,
            -3,
            stop_distance=1.5,
            scan_radius=14,
            max_drop=0,
            avoid_cliffs=True,
            avoid_water=True,
            avoid_hazards=True,
            avoid_caves=True,
            cave_penalty=6.0,
            timeout=30,
        )


if __name__ == "__main__":
    main()
```

| Option | What it changes |
| --- | --- |
| `stop_distance` | how far from the target to stop |
| `scan_radius` | how far each ground scan reaches (kept between 2 and 16) |
| `max_drop` | the deepest step down allowed; `2` by default |
| `avoid_cliffs` | keep a safety space from drops deeper than 3 blocks and from drops into lava or fire |
| `avoid_water` | treat water as a wall |
| `avoid_hazards` | stay away from lava, fire, cactus and the other dangerous blocks listed above |
| `avoid_caves` | prefer open routes over covered ones (see below) |
| `cave_penalty` | how strongly covered places are avoided (`4.0` by default) |
| `stuck_seconds` | how long without progress before it plans a new route (`1.5` by default); pressing against a wall is noticed sooner |
| `sprint` | sprint along the route; walking is safer near tight corners and drops |
| `timeout` | the most seconds the whole walk may take |

`max_drop=0` only allows level ground and steps up. The default of `2`
allows a step down of up to two blocks. Turning off `avoid_cliffs` removes
the safety space, but steps deeper than `max_drop` are still never planned.

For normal travel above ground, keep the default. Use `max_drop=1` to stay on
gentle slopes, and `0` only when the program must never step downhill; on
hilly ground it can make an easy destination impossible to reach.

When no safe route can be seen, the walk raises
`MinecraftRemoteNavigationError`. The message names what is in the way when
it can:

```text
I could not find a safe way to walk to (10, 64, -3). The way is blocked by water at 8, 63, -3. Try walking closer yourself first.
```

When it cannot name anything, the middle sentence is `It may be too far away,
behind a wall, or across a cliff.` After getting stuck three times, the
message is:

```text
I got stuck on the way to (10, 64, -3), blocked by oak_fence at 9, 64, -3. Walk around it and try again.
```

When the time runs out, it raises `MinecraftRemoteTimeoutError`:

```text
I stopped 4.2 blocks away from (10, 64, -3) because it took too long. Something may be in the way.
```

### How cave avoidance works

The block scan cannot tell the planner "this is a cave". Instead the planner
makes a guess: a standing place costs more when natural rock (stone, dirt,
deepslate, ores and similar) forms a roof a few blocks above it, or when the
route goes lower than where planning started. It takes
an open detour when the extra length is worth it, but it can still use a
covered route when there is no open one.

Set `avoid_caves=False` to choose mainly by how short the route is:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.navigate_to_block(10, 64, -3, avoid_caves=False)


if __name__ == "__main__":
    main()
```

### Walk straight without planning (direct steering)

In an open area you have already checked, you can skip route planning but
keep smooth walking and live steering:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.walk_to_block(10, 64, -3, pathfinding=False)


if __name__ == "__main__":
    main()
```

Direct mode holds forward, smoothly corrects the direction, and when it gets
stuck it tries turning a little to the side and jumping now and then. It does
**not** look at the ground ahead, so it can walk off an edge.

`walk_to_block(..., blocking=False)` also walks directly: it aims once and
walks for an estimated time. Safe navigation needs repeated scans and checks,
which only work when Python waits.

!!! warning "The planner only sees what is nearby"

    Each scan reaches at most 16 blocks. A far target is reached in local
    stretches. The navigator scans again while still walking, and may stop
    for a moment at the end of a short stretch to look again. The planner does
    not predict moving creatures, blocks that change, knockback, or every
    unusual block shape. It plans again after getting stuck, but important
    programs should still use timeouts, a practice world, and Escape to stop.

If movement seems to freeze, turn on the
[socket and navigation debug trace](../troubleshooting.md#a-movement-call-appears-to-block)
to tell apart a slow scan, a missing answer, a refused command and a player
who is physically stuck.

### Stop farther away (dictionary style)

To keep the target block in front of you, stop farther away. This example is
written in the lower-level dictionary style (`log["x"]`) that every search
result also supports:

```python
from minecraft_remote import MinecraftRemote


def nearest_log(mc: MinecraftRemote) -> dict | None:
    logs = mc.find_nearby_blocks("minecraft:oak_log", radius=8)
    return min(logs, key=lambda block: block["distance"], default=None)


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        log = nearest_log(mc)
        if log is None:
            print("No oak log found")
            return
        mc.walk_to_block(log["x"], log["y"], log["z"], stop_distance=2.5)
        mc.look_at(log["x"], log["y"], log["z"])


if __name__ == "__main__":
    main()
```

With the friendly helpers this is `mc.walk_to(log, stop_distance=2.5)` and
`mc.look_at(log)`.

### Verify an aim before acting

`look_at()` points toward a position, but another block may be in the way.
Read the crosshair afterwards and act only if it shows the block you meant:

```python
from minecraft_remote import MinecraftRemote


def nearest_log(mc: MinecraftRemote) -> dict | None:
    logs = mc.find_nearby_blocks("minecraft:oak_log", radius=8)
    return min(logs, key=lambda block: block["distance"], default=None)


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        target = nearest_log(mc)
        if target is None:
            print("No oak log found")
            return
        mc.look_at(target["x"], target["y"], target["z"])
        visible = mc.state()["looking_at"]

        if (
            visible.get("type") == "block"
            and visible.get("x") == target["x"]
            and visible.get("y") == target["y"]
            and visible.get("z") == target["z"]
        ):
            mc.attack()
        else:
            print("Target is not under the crosshair")


if __name__ == "__main__":
    main()
```

This "look, then check, then act" habit prevents many accidents.
`mine_block()` does this check for you.

### Clean up on errors

The measured movement helpers let go of their own keys when they finish or
fail. A longer program should still clean up once at the top, so no key stays
held if something goes wrong in between:

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteError


def main() -> None:
    with MinecraftRemote() as mc:
        try:
            mc.resume_game()
            mc.walk_forward(5)
            mc.look(yaw=90)
            mc.walk_forward(2)
        except MinecraftRemoteError as error:
            print(f"Stopped: {error}")
        finally:
            mc.release_all()


if __name__ == "__main__":
    main()
```

`MinecraftRemoteError` catches every Minecraft Remote error. Easy mode does
this cleanup for you when the program ends.

## Next

- [Mine blocks](mining.md): break what you walked to, or build.
- [Observe the world](observing-world.md): find things to walk to.
- [Safe automation](safe-automation.md): habits for longer programs.
- [Coordinates and directions](../concepts/coordinates.md): yaw, pitch and
  positions.
