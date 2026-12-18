# Observe the world

A good program looks before it acts. After reading this page you can ask
Minecraft where you are and how you are doing, find the nearest tree or ore, spot animals and
monsters, check what is under your crosshair, look up the block at one
exact spot, read the time and the weather, and read what the player types in
the chat. Every program that does
something useful starts with one of these questions.

This page assumes you have finished the [tutorials](../tutorials/index.md).
The first half shows the main helpers. The second half,
[Going deeper](#going-deeper), has the details for bigger programs.

## See where you are and how you are doing

`mc.player_position` tells you where you stand. `mc.state()` tells you much
more, such as your health and hunger.

```python
from minecraft_remote.easy import mc

position = mc.player_position
mc.chat("I am at", round(position.x), round(position.y), round(position.z))

state = mc.state()
mc.chat("Health:", state["health"], "Food:", state["food"])
```

This script uses easy mode, like the tutorials. The rest of this page uses the
full form with `def main()` and `with MinecraftRemote() as mc:`. Both forms
work with every command; [Structuring a Python bot](project-structure.md)
explains when the full form helps.

**Watch out:** health and food count in half hearts, so `20` means full.
Looking does not need `mc.resume_game()`, but a world must be open.

## Your health, food, and surroundings

Short helpers answer one question each, without the dictionary:

| Helper | Gives | Example |
| --- | --- | --- |
| `mc.health` | your health, `20` is full (ten hearts) | `18.0` |
| `mc.food` | your food bar, `20` is full | `15` |
| `mc.is_hungry` | `True` when the food bar is not full | `True` |
| `mc.is_alive` | `False` after you die, until you respawn | `True` |
| `mc.xp_level` | your experience level | `3` |
| `mc.dimension` | the world you are in: `"overworld"`, `"the_nether"`, or `"the_end"` | `"overworld"` |
| `mc.biome` | the biome at your feet | `"plains"` |
| `mc.light` | the light level at your feet, from `0` (dark) to `15` | `12` |
| `mc.is_in_water` | `True` while you touch water | `False` |
| `mc.is_in_lava` | `True` while you touch lava | `False` |
| `mc.is_on_fire` | `True` while you burn | `False` |

```python
from minecraft_remote.easy import mc

mc.chat("You are in the", mc.dimension, "in a", mc.biome, "biome")
mc.chat("Health:", mc.health, "Food:", mc.food)
if mc.light == 0:
    mc.chat("It is pitch dark here. Monsters can appear")
if mc.is_hungry:
    mc.chat("Time for a snack")
```

A **biome** is a kind of landscape, such as a desert, a forest, or the
ocean. In the Overworld, monsters can appear where the light level is `0`.
A torch makes the light around it brighter.

`mc.eat()`, `mc.sleep_in_bed()`, and the other helpers that act on these
values are in [Survive: eat, sleep, smelt, fight, trade](survival.md).

## Find the nearest tree

`nearest_block()` looks at the blocks around you and gives back the closest
one with that name. The `*` is a **wildcard**: it stands for "anything", so
`"*_log"` finds oak logs, birch logs, spruce logs and every other log.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        log = mc.nearest_block("*_log", radius=10)
        if log is None:
            mc.chat("No tree nearby")
        else:
            mc.chat("Nearest log:", log.name, "at", log.x, log.y, log.z)
            mc.look_at(log)


if __name__ == "__main__":
    main()
```

`log.name` is the short name, such as `oak_log`. `log.x`, `log.y` and `log.z`
are the block's [coordinates](../concepts/coordinates.md). `log.distance` is
how many blocks away it was.

**Watch out:**

- When nothing matches, the answer is `None` (Python's word for "nothing").
  Always check for `None` before you use the result.
- The search sees **through walls**. The log it finds can be behind a hill or
  inside leaves. Finding it does not mean you can reach it.
- `radius` is how far the search reaches in every direction. The biggest
  useful value is `16`.

## Find every block of a kind

`find_nearby_blocks()` gives you a **list** of every match, nearest first.
A `for` loop can go through them one by one.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        ores = mc.find_nearby_blocks("*_ore", radius=12)
        mc.chat("I found", len(ores), "ore blocks")
        for ore in ores[:5]:
            print(ore.name, "at", ore.x, ore.y, ore.z, "distance", round(ore.distance, 1))


if __name__ == "__main__":
    main()
```

`ores[:5]` means "the first five", so a big cave does not flood the terminal.

Names work the same way in every search. You can leave out the `minecraft:`
at the start, use `*` as a wildcard, or give a list of names:

| Call | Finds |
| --- | --- |
| `mc.nearest_block("oak_log")` | the closest oak log |
| `mc.nearest_block("*_log")` | the closest log of any tree |
| `mc.nearest_block(["diamond_ore", "deepslate_diamond_ore"])` | the closest diamond ore of either kind |
| `mc.find_nearby_blocks("*_ore", radius=12)` | every ore in range, nearest first |
| `mc.nearest_entity()` | the closest entity of any type |
| `mc.nearest_entity("cow")` | the closest cow |
| `mc.find_nearby_entities("sheep", radius=24)` | every sheep in range, nearest first |
| `mc.nearest_animal()` | the closest animal |
| `mc.find_animals(radius=20)` | every animal in range, nearest first |

## Find animals

`find_animals()` lists the animals around you: cows, sheep, pigs, chickens,
fish, bats and so on. It leaves out monsters, villagers, dropped items and
arrows. `nearest_animal()` gives just the closest one, or `None`.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        animals = mc.find_animals(radius=20)
        mc.chat("Animals nearby:", len(animals))
        for animal in animals:
            print(animal.display_name, round(animal.distance, 1), "blocks away")

        closest = mc.nearest_animal()
        if closest is not None:
            mc.look_at(closest)


if __name__ == "__main__":
    main()
```

A creature is called an **entity** in Minecraft. Entities have
`animal.name` (`cow`) and `animal.display_name` (`Cow`, or the name from a
name tag).

**Watch out:** animals walk around. The position you found a moment ago may
be out of date, so search again before you act.

## Animal or monster?

`find_nearby_entities()` with no name lists **everything** nearby, including
dropped items. Each entity can tell you what kind it is with `is_animal` and
`is_monster`:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        for entity in mc.find_nearby_entities(radius=24):
            if entity.is_monster:
                mc.chat("Careful:", entity.display_name, round(entity.distance), "blocks away")
            elif entity.is_animal:
                print("Animal:", entity.name)
            else:
                print("Something else:", entity.name)


if __name__ == "__main__":
    main()
```

Villagers, dropped items, arrows and boats are neither animals nor monsters.

!!! info "Needs a recent mod"

    `find_animals()`, `is_animal` and `is_monster` are most accurate with the
    newest mod release, which tells Python which group each creature belongs
    to. With an older mod, `is_animal` uses a built-in list of animal names,
    and `is_monster` is always false. Run `uv run minecraft-remote install` to
    update.

## Check what is under the crosshair

The **crosshair** is the small cross in the middle of the screen.
`mc.looking_at` tells you what it points at. Check `["type"]` first: it is
`"block"`, `"entity"`, or something else (such as `"miss"`) when nothing is
there. `["name"]` is the name shown in the game, for blocks and for
creatures.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        target = mc.looking_at
        if target["type"] == "block":
            mc.chat("You are looking at", target["name"], "at", target["x"], target["y"], target["z"])
        elif target["type"] == "entity":
            mc.chat("You are looking at a", target["name"])
        else:
            mc.chat("Nothing close enough under the crosshair")


if __name__ == "__main__":
    main()
```

**Watch out:** `looking_at` is a plain dictionary, so it uses square brackets
(`target["name"]`), not dots. A block's name here is the game name, such as
`Oak Log`. The crosshair only reaches a few blocks, the same distance you can
reach with your hand.

## Check one exact spot

`mc.block_at(spot)` tells you which block is at one exact position. Unlike a
search, it also gives you air, so you can ask "is this spot empty?". Pass a
position from `position_ahead()`, a block you found, or three numbers:
`mc.block_at(10, 64, -3)`.

```python
from minecraft_remote.easy import mc

spot = mc.position_ahead(1, up=-1)
ground = mc.block_at(spot)
if ground.is_air:
    mc.chat("There is a hole in front of you")
else:
    mc.chat("You are standing in front of", ground.name)
```

`position_ahead(1, up=-1)` is the block one step ahead, one below your feet:
the ground you would step on.

The block from `block_at` also carries **details**, called properties.
`block.properties` is a dictionary of text values. A wheat crop has an
`"age"` from `"0"` to `"7"`, and a door has `"open"` set to `"true"` or
`"false"`. For crops, `block.is_fully_grown` does the age check for you:

```python
from minecraft_remote.easy import mc

wheat = mc.find_nearby_blocks("wheat", radius=8)
ripe = 0
for crop in wheat:
    if mc.block_at(crop).is_fully_grown:
        ripe = ripe + 1
mc.chat(ripe, "of", len(wheat), "wheat plants are ready to harvest")
```

`is_fully_grown` works for wheat, carrots, potatoes, beetroots, nether wart,
sweet berry bushes, and cocoa. It is `False` for anything else.

**Watch out:** blocks from a search (`nearest_block`, `find_nearby_blocks`,
`scan_blocks`) have no details. Their `properties` is empty and
`is_fully_grown` is always `False`. Ask `mc.block_at(crop)` for each one, as
above.

## Time of day and weather

A Minecraft day lasts 20 minutes. Your program can read the time and the
weather:

| Helper | Gives | Example |
| --- | --- | --- |
| `mc.time_of_day` | the time as a number from 0 to 23999 | `6000` |
| `mc.clock` | the time as a clock | `"12:00"` |
| `mc.is_day` | `True` from sunrise until the evening | `True` |
| `mc.is_raining` | `True` while it rains or snows | `False` |
| `mc.is_thundering` | `True` during a thunderstorm | `False` |

The number goes round once a day: `0` is sunrise, `6000` is noon, `12000` is
sunset, and `18000` is midnight. `mc.is_day` turns `False` at about `12500`,
when monsters can start to appear outside.

```python
from minecraft_remote.easy import mc

mc.chat("It is", mc.clock)
if mc.is_day:
    mc.chat("The sun is up")
else:
    mc.chat("It is night. Watch out for monsters")
if mc.is_thundering:
    mc.chat("Thunderstorm")
elif mc.is_raining:
    mc.chat("It is raining")
```

**Watch out:** after the weather changes, `is_raining` and `is_thundering`
can take a few seconds to catch up. Each of these helpers asks Minecraft
again, so the answer is always fresh.

## Is the player sneaking?

`mc.is_sneaking` is `True` while the player holds the sneak key (usually
**Shift**). A program can use it as a signal: you sneak, and the program
does something.

```python
from minecraft_remote.easy import mc

mc.chat("Sneak within 10 seconds")
sneaked = False
for second in range(10):
    mc.wait(1)
    if mc.is_sneaking:
        sneaked = True
        break

if sneaked:
    mc.chat("I saw you sneak")
else:
    mc.chat("No sneaking")
```

The loop checks once a second, at most 10 times, so the program always ends.

## Read the chat

`mc.read_chat()` gives a list of the chat lines that are new since you last
called it. The **first** call gives an empty list and starts listening, so
call it once at the start.

```python
from minecraft_remote.easy import mc

mc.read_chat()
mc.chat("Type something in the chat. You have 20 seconds")
mc.wait(20)

for line in mc.read_chat():
    print(line)
```

Lines that a player typed look like `<Alex> hello`: the name in angle
brackets, then the text. Your program's own `mc.chat(...)` lines are in the
list too, and so are Minecraft's answers to commands.

## Ask the player a question

`mc.ask(...)` shows a question in the chat and waits for an answer. The
player presses **T**, types, and presses **Enter**. `ask` gives back the
typed text, or `None` when nobody answered in time.

```python
from minecraft_remote.easy import mc

answer = mc.ask("What should I build? tower or wall", timeout=60)
if answer is None:
    mc.chat("No answer. Maybe next time")
elif answer == "tower":
    mc.chat("A tower it is")
elif answer == "wall":
    mc.chat("A wall it is")
else:
    mc.chat("I do not know how to build", answer)
```

`timeout` is how many seconds to wait, here one minute. Pressing Escape
still stops the program while it waits.

**Watch out:** the answer is exactly what the player typed. `"Tower"` with a
capital T is not the same as `"tower"`. `answer.lower()` turns it into small
letters first.

## Count what you carry

Two short helpers read your inventory. `mc.count("oak_log")` gives a number.
`mc.has("oak_planks", 4)` answers `True` or `False`.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        logs = mc.count("*_log")
        mc.chat("I carry", logs, "logs")
        if mc.has("oak_planks", 4):
            mc.chat("Enough planks for a crafting table")


if __name__ == "__main__":
    main()
```

[Inventory and crafting](inventory-crafting.md) covers the inventory in
detail, and shows how `mc.craft("crafting_table")` turns those planks into a
crafting table.

## Going deeper

The rest of this page is for bigger programs. It explains every field, the
lower-level scans the helpers are built on, how often to ask, and how to keep
your decision code testable.

### Everything in `state()`

`mc.state()` returns one **snapshot**: a dictionary of values all taken at the
same moment. Print the whole thing to see every field:

```python
from pprint import pprint

from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        pprint(mc.state())


if __name__ == "__main__":
    main()
```

`pprint` ("pretty print") spreads a big dictionary over several lines.
Fields include `position`, `yaw`, `pitch`, `health`, `food`, `on_ground`,
`under_water`, `auto_jump` (whether Minecraft's Auto-Jump option is on),
`sneaking`, `sprinting`, `time_of_day`, `day` (how many Minecraft days have
passed), `raining`, `thundering`, `dimension`, `biome`, `light`, `alive`,
`in_water`, `in_lava`, `on_fire`, `air` (breath left under water, `300` is
full), `sleeping`, `riding` (`True` on a horse, boat, or minecart),
`game_mode` (`"survival"`, `"creative"`, `"adventure"`, or `"spectator"`),
`experience_level`, `selected_hotbar`, `pause_screen`, `screen` and
`looking_at`. The helpers above read their answers from these fields.
`dimension` and `biome` are full IDs here, such as `"minecraft:plains"`;
`mc.dimension` and `mc.biome` leave out the `minecraft:` part.
Some screen and target fields only appear when they apply.

`state()` only reads, so it does not need `resume_game()`. It does need an
open world. Use it for health checks, stop conditions, tracking your
position, and checking the crosshair.

A stop condition reads a value and ends the automation when it is out of
range:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        state = mc.state()
        if state["health"] <= 6:
            mc.chat("Low health: stopping automation")
            mc.release_all()


if __name__ == "__main__":
    main()
```

### Positions: one snapshot or several questions

`player_position` has named parts and can also be unpacked into three
variables:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        position = mc.player_position
        print(position.x, position.y, position.z)

        x, y, z = position  # unpacking also works
        print(mc.player_y)   # convenient for one coordinate


if __name__ == "__main__":
    main()
```

`player_position` asks Minecraft once. Each of `player_x`, `player_y` and
`player_z` asks again on its own, and you might move in between. When all
three numbers must describe the same instant, save one `player_position` and
read its parts.

### Crosshair fields

`mc.looking_at` is a fresh shortcut for `mc.state()["looking_at"]`. When the
same decision also needs health, position, the pause menu or the open screen,
call `state()` once instead, so every value comes from one snapshot.

| Field | Blocks | Entities |
| --- | --- | --- |
| `type` | `"block"` | `"entity"` |
| `name` | game name, `"Oak Log"` | game name, `"Cow"` (or name tag) |
| `id` | `"minecraft:oak_log"` | `"minecraft:cow"` (the type) |
| `x`, `y`, `z` | block coordinates | not present |
| `face` | the side you point at, such as `"up"` | not present |
| `properties` | block details as text, such as `{"open": "true", ...}` for a door | not present |
| `entity_type` | not present | `"minecraft:cow"` |
| `entity_id` | not present | the number Minecraft uses for this one creature |

!!! warning "`id` means different things"

    In `looking_at`, an entity's `id` is its **type** (`minecraft:cow`). In
    the results of `scan_entities()`, `entity["id"]` is the creature's
    **number**. The friendly attributes avoid the mix-up: use `entity.type`
    for the type and `entity.entity_id` for the number.

With an older mod, the crosshair reports only `entity_type` and
`entity_id` for creatures; Python fills in `id` and a readable `name` from the
type.

Here is the same check written with `match` (structural pattern matching),
which needs Python 3.10 or newer. The SDK already requires that.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        target = mc.looking_at
        match target.get("type"):
            case "block":
                print(f"Block: {target['id']} at {target['x']} {target['y']} {target['z']}")
            case "entity":
                print(f"Entity: {target['entity_type']} id={target['entity_id']}")
            case _:
                print("Nothing actionable under the crosshair")


if __name__ == "__main__":
    main()
```

`target.get("type")` returns `None` instead of failing when a key is missing.

### What a `Block` and an `Entity` contain

Search results are `Block` and `Entity` values. They are still ordinary
dictionaries, so `block["x"]` works, and they also have attributes, so
`block.x` works too. `print(block)` shows something like
`Block('oak_log' at 3, 64, -2)`.

| Attribute | `Block` | `Entity` |
| --- | --- | --- |
| `name` | `"oak_log"` | `"cow"` |
| `id` | `"minecraft:oak_log"` | not available as an attribute; use `type` |
| `type` | not available | `"minecraft:cow"` |
| `display_name` | not available | `"Cow"`, or the name-tag name |
| `x`, `y`, `z` | whole numbers | exact decimal numbers (feet position) |
| `position` | `(x, y, z)` | `(x, y, z)` |
| `distance` | blocks away at the moment of the scan | the same |
| `is_air` | `True` when nothing is there (from `block_at`) | not available |
| `properties` | block details as text; empty for scan results | not available |
| `is_fully_grown` | `True` for a ripe crop | not available |
| `entity_id` | not available | the creature's number |
| `category` | not available | Minecraft's group, such as `"creature"` or `"monster"` (empty with an older mod) |
| `is_animal`, `is_monster` | not available | `True` or `False` |

You can pass either value straight to `walk_to()`, `look_at()` and
`mine_block()`. [The data model](../concepts/data-model.md) lists the
dictionary fields.

### Scan every block

The helpers above are built on `scan_blocks(radius)`. It returns every
non-air block in a cube centred on the block you stand in. Minecraft keeps
the radius between `1` and `16` (it **clamps** it): a bigger number counts as
`16`. That limit is there because every single block is sent to Python.

`find_nearby_blocks()` and `nearest_block()` look for certain blocks only, so
they reach much further: up to `radius=256`. They only see the part of the
world your game has loaded, which is about your render distance (12 chunks
are 192 blocks). An older mod that cannot do this
search still stops at 16; update it with `uv run minecraft-remote install`.

This example uses the lower-level **dictionary style**, `block["id"]`, which
works on every result:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        TARGETS = {
            "minecraft:diamond_ore",
            "minecraft:deepslate_diamond_ore",
        }

        blocks = mc.scan_blocks(radius=8)
        diamonds = [block for block in blocks if block["id"] in TARGETS]
        diamonds.sort(key=lambda block: block["distance"])

        for block in diamonds:
            print(
                f"{block['id']} at ({block['x']}, {block['y']}, {block['z']}) "
                f"distance={block['distance']:.1f}"
            )


if __name__ == "__main__":
    main()
```

!!! note "A scan is not line of sight"

    Block scans include blocks behind walls and underground. Before you act
    on one, aim at it and check the crosshair (see
    [Verify an aim before acting](movement-looking.md#verify-an-aim-before-acting)),
    or move until it is reachable.

`find_nearby_blocks()` filters a scan for you. It also accepts a full ID with
the `minecraft:` prefix. Its list is already sorted nearest first, so `min()`
is not needed, but it does no harm:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        logs = mc.find_nearby_blocks("minecraft:oak_log", radius=10)
        nearest = min(logs, key=lambda block: block["distance"], default=None)
        print(nearest)


if __name__ == "__main__":
    main()
```

### Scan for entities

`scan_entities(radius)` searches a box around you and leaves out your own
player. Its radius is kept between `1` and `64`. The entity helpers
(`find_nearby_entities()`, `nearest_entity()`, `find_animals()`,
`nearest_animal()`) use it and default to radius `16`.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        animals = {
            "minecraft:cow",
            "minecraft:sheep",
            "minecraft:pig",
        }

        nearby = [entity for entity in mc.scan_entities(16) if entity["type"] in animals]
        for entity in sorted(nearby, key=lambda item: item["distance"]):
            print(f"{entity['name']}: {entity['distance']:.1f} blocks, id={entity['id']}")


if __name__ == "__main__":
    main()
```

In this dictionary style, `entity["name"]` is the game name (`Cow`) and
`entity["id"]` is the creature's number. That number is what
`interact_entity()` needs (you can also pass the whole entity):

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        nearest_cow = min(
            (entity for entity in mc.scan_entities(12) if entity["type"] == "minecraft:cow"),
            key=lambda entity: entity["distance"],
            default=None,
        )
        if nearest_cow and nearest_cow["distance"] <= 4:
            mc.interact_entity(nearest_cow["id"])


if __name__ == "__main__":
    main()
```

Check that the creature still exists right before you interact with it. Its
number can go **stale** (stop pointing at anything) when the creature
unloads, dies or the world changes.

### Ask often, but not too often

Checking the same thing again and again in a loop is called **polling**.
It is useful, but scans run on Minecraft's main game thread, so too many of
them can make the game stutter. Wait a little between checks and ask the
smallest question that answers what you need:

```python
import time

from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            state = mc.state()
            if state["under_water"]:
                print("Player entered water")
                break
            time.sleep(0.1)


if __name__ == "__main__":
    main()
```

`time.monotonic()` is a clock that only moves forward, which makes it good
for deadlines. `mc.wait(0.1)` can stand in for `time.sleep(0.1)`; it also
stops the program when the pause menu opens (see
[Keep your programs safe](safe-automation.md)). `state()` is cheap and can usually be checked more often than a
block scan. A practical program might check `state()` every `0.1` seconds and
scan blocks again only after moving to a new area.

### Keep decisions separate from the game

A **pure function** takes values in and gives a result back without talking to
Minecraft or changing anything. Keep your choosing logic in functions like
that and let a small part of the program do the live work:

```python
from collections.abc import Iterable

from minecraft_remote import MinecraftRemote


TARGETS = {
    "minecraft:diamond_ore",
    "minecraft:deepslate_diamond_ore",
}


def nearest_matching(blocks: Iterable[dict], ids: set[str]) -> dict | None:
    return min(
        (block for block in blocks if block["id"] in ids),
        key=lambda block: block["distance"],
        default=None,
    )


def main() -> None:
    with MinecraftRemote() as mc:
        target = nearest_matching(mc.scan_blocks(8), TARGETS)
        print(target or "No matching ore found")


if __name__ == "__main__":
    main()
```

You can test `nearest_matching()` with ordinary dictionaries, without
Minecraft running (this is called a **unit test**). Only `main()` needs the
live game. [Structuring a Python bot](project-structure.md#test-decisions-without-minecraft)
shows how.

## Next

- [Movement and looking](movement-looking.md): walk to what you found.
- [Mine blocks](mining.md): break it, or build with it.
- [Inventory and crafting](inventory-crafting.md): what you carry.
- [Survive](survival.md): eat, sleep, and fight when your health and food
  are low.
- [Coordinates and directions](../concepts/coordinates.md): what the numbers
  mean.
