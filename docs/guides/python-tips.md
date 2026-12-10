# Python tips and tricks

This page collects small Python habits that make Minecraft programs shorter
and easier to read. The first tips are the basics the tutorials use. Further
down, under "Going deeper", are tips for larger programs and for the
dictionaries Minecraft sends back.

The short scripts at the top use easy mode, so they fit in a few lines. They
work the same inside the full form's `main()`.

## Put numbers into chat messages

`mc.chat()` works like `print()`. Give it several values with commas in
between, and it joins them with spaces:

```python
from minecraft_remote.easy import mc

logs = mc.count("oak_log")
mc.chat("You have", logs, "oak logs.")
```

An **f-string** is a piece of text with an `f` before the opening quote.
Inside it, anything in `{curly brackets}` is replaced by its value. You choose
exactly where the spaces go:

```python
from minecraft_remote.easy import mc

logs = mc.count("oak_log")
mc.chat(f"You have {logs} oak logs.")
mc.chat(f"That is {logs // 4} groups of 4.")
```

`mc.chat("You have", logs, "oak logs.")` and
`mc.chat(f"You have {logs} oak logs.")` show the same message. Use commas for
quick messages, and an f-string when you want no space, as in `f"{logs}x"`, or
a calculation inside the text. (`//` divides and drops the remainder, so
`13 // 4` is `3`.)

## Repeat with `for` and `range()`

`for step in range(4):` runs the indented lines 4 times. `step` counts `0`,
`1`, `2`, `3`:

```python
from minecraft_remote.easy import mc

mc.resume_game()
for step in range(4):
    mc.chat("Side", step + 1)
    mc.walk_forward(3)
    mc.turn_right()
```

A `for` loop with `range()` always ends, which makes it safer than
`while True:`. See [Keep your programs safe](safe-automation.md#give-every-loop-a-limit).

## Check for "nothing found" with `is None`

Search commands such as `mc.nearest_block()` give back `None` when they find
nothing. `None` is Python's value for "no answer". Check for it before you use
the result:

```python
from minecraft_remote.easy import mc

log = mc.nearest_block("*_log", radius=8)
if log is None:
    mc.chat("No tree nearby.")
else:
    mc.chat("Nearest log is", round(log.distance), "blocks away.")
```

Write `is None`, not `== None`. Both usually work, but `is None` is the
normal Python way.

## Lists and `len()`

A **list** holds several values in order, inside square brackets. Some
commands give back a list, such as `mc.find_nearby_blocks()`:

```python
from minecraft_remote.easy import mc

logs = mc.find_nearby_blocks("*_log", radius=8)
mc.chat("Logs found:", len(logs))
if len(logs) > 0:
    nearest = logs[0]
    mc.chat("The nearest is", nearest.name, "at", nearest.x, nearest.y, nearest.z)
for log in logs[:3]:
    print(log)
```

- `len(logs)` is how many items the list holds.
- `logs[0]` is the first item. Lists count from 0. This list is sorted nearest
  first, so `logs[0]` is the nearest.
- `logs[:3]` is the first three items, or fewer if the list is shorter.
- `if logs:` is a short way to write `if len(logs) > 0:`.

## Round long numbers with `round()`

Your position has many digits after the decimal point. `round()` makes it a
whole number, and `round(number, 1)` keeps one digit:

```python
from minecraft_remote.easy import mc

position = mc.player_position
mc.chat("You are at", round(position.x), round(position.y), round(position.z))

log = mc.nearest_block("*_log", radius=8)
if log is not None:
    mc.chat("Distance:", round(log.distance, 1))
```

## Make a list of spots in one line

A **list comprehension** builds a list from a loop, inside square brackets.
This makes the spots for a row of 5 blocks, two blocks ahead of you:

```python
from minecraft_remote.easy import mc

mc.resume_game()
row = [mc.position_ahead(2, right=step) for step in range(5)]
mc.chat("The row starts at", row[0])
mc.build(row, block="oak_planks")
```

Read it as "a list of `mc.position_ahead(2, right=step)` for every `step` in
`range(5)`". Two `for` parts make a grid:
`[mc.position_ahead(2, up=row, right=column) for row in range(3) for column in range(4)]`
gives 12 spots for a wall 4 wide and 3 high.

## Slow down with `mc.wait()`

Programs run fast. `mc.wait(seconds)` makes the program wait, so you can
watch each step happen:

```python
from minecraft_remote.easy import mc

mc.resume_game()
for step in range(4):
    mc.look_up(20)
    mc.wait(1)
    mc.look_down(20)
    mc.wait(1)
```

`mc.wait(0.5)` waits half a second. Python's own `time.sleep(seconds)` waits
too, but `mc.wait` also stops the program when you press Escape in the game.
[Keep your programs safe](safe-automation.md#wait-with-mcwait-not-timesleep)
explains why that matters.

## Name your settings in CAPITALS at the top

A **constant** is a value that does not change while the program runs. Put
constants at the top of the file, with names in CAPITAL letters. Then you can
change the program's behavior in one place:

```python
from minecraft_remote.easy import mc

BLOCK_NAME = "*_log"
SEARCH_RADIUS = 8
MAX_STEPS = 5

mc.resume_game()
for step in range(MAX_STEPS):
    block = mc.nearest_block(BLOCK_NAME, radius=SEARCH_RADIUS)
    if block is None:
        mc.chat("Nothing left to find.")
        break
    mc.walk_to(block)
    mc.mine_block(block)
```

Python does not stop you from changing a constant. The capitals are a promise
to people reading the code.

## Tidy up typed answers

`mc.ask(...)` gives back exactly what the player typed, so `"Tower "` with a
capital letter and a space is not equal to `"tower"`. Two text helpers fix
that: `.strip()` removes spaces at the start and end, and `.lower()` turns
capital letters into small ones. Turning a typed number into a number works
with `int(...)`, but only when the text really is a number, so check with
`.isdigit()` first:

```python
from minecraft_remote.easy import mc

answer = mc.ask("How many blocks high? Type a number", timeout=60)
if answer is None:
    mc.chat("No answer")
elif answer.strip().isdigit():
    height = int(answer.strip())
    mc.chat("Building", height, "blocks high")
elif answer.strip().lower() == "tall":
    mc.chat("Building 4 blocks high")
else:
    mc.chat("I did not understand", answer)
```

Check for `None` first: `ask` gives `None` when nobody answered in time, and
`None` has no `.strip()`.

## Going deeper

The tips below work with the raw dictionaries that many commands return, and
with habits for bigger programs. Several of them now have a ready-made helper.
The tip says so, and is still useful when you need your own rule.

### Number a list with `enumerate()`

`enumerate()` gives you a counter next to each item:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        targets = sorted(mc.scan_entities(12), key=lambda entity: entity.distance)
        for number, entity in enumerate(targets, start=1):
            print(f"{number}: {entity.display_name} at {entity.distance:.1f} blocks")


if __name__ == "__main__":
    main()
```

`start=1` starts the counter at 1 instead of 0. In an f-string, `:.1f` shows
the number with one digit after the decimal point.

Watch out: on an entity, `entity.name` is the short type name (`"cow"`), but
`entity["name"]` is the name shown in the game (`"Cow"`, or a name from a name
tag), the same as `entity.display_name`.

### Use `get()` for values that might be missing

What the crosshair reports depends on what it points at: a block, a creature,
or nothing. A dictionary's `.get("key")` gives `None` instead of an error
when the key is missing:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        looking_at = mc.state().get("looking_at", {})
        if looking_at.get("type") == "block":
            print(looking_at["id"], looking_at["x"], looking_at["y"], looking_at["z"])


if __name__ == "__main__":
    main()
```

Use `[]` for keys you know are there, because you just checked the `type`.
Use `.get()` for keys that might be missing. `.get("key", {})` gives the
second value (here an empty dictionary) instead of `None`. `mc.looking_at` is
a shorter way to read the crosshair.

### Use sets to check "is it one of these?"

A **set** is a collection in curly brackets with no order and no repeats.
`in` checks quickly whether a value is in it:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        dangerous = {"minecraft:lava", "minecraft:fire"}
        hazards = [block for block in mc.scan_blocks(6) if block["id"] in dangerous]
        print(hazards)


if __name__ == "__main__":
    main()
```

A set shows readers that order does not matter, and checking `in` a set is
fast, even for many values.

Search commands also take a list of names: `mc.find_nearby_blocks(["lava",
"fire"], radius=6)`.

### Pass coordinates by name

Name each coordinate when you pass it on:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        target = min(mc.scan_blocks(4), key=lambda block: block["distance"])
        mc.look_at(target["x"], target["y"], target["z"])


if __name__ == "__main__":
    main()
```

Writing `target["x"], target["y"], target["z"]` is clearer than relying on
the order of the dictionary's keys. If you write a helper, make the order
x, y, z clear. The `*` in `look_at(*coordinates(target))` spreads the three
values out into three arguments (unpacking):

```python
from minecraft_remote import MinecraftRemote


def coordinates(block: dict) -> tuple[int, int, int]:
    return block["x"], block["y"], block["z"]


def main() -> None:
    with MinecraftRemote() as mc:
        blocks = mc.scan_blocks(radius=4)
        target = min(blocks, key=lambda block: block["distance"], default=None)
        if target is not None:
            mc.look_at(*coordinates(target))
        else:
            print("No nearby block found")


if __name__ == "__main__":
    main()
```

The first example stops with an error if `scan_blocks()` finds nothing. The
second one checks for that.

Blocks already have this helper: `block.position` is `(x, y, z)`. And
`mc.look_at(block)`, `mc.walk_to(block)`, and `mc.mine_block(block)` accept a
block directly. They also accept an `(x, y, z)` position, such as
`mc.look_at(block.position)` or `mc.mine_block(mc.position_ahead(1))`, so
`*` is only needed for functions that want three separate numbers.

### Let `min()` handle an empty search

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        nearest = min(
            (block for block in mc.scan_blocks(8) if block["id"] == "minecraft:oak_log"),
            key=lambda block: block["distance"],
            default=None,
        )
        print(nearest)


if __name__ == "__main__":
    main()
```

`key=` tells `min()` what to compare, here the distance. `default=None` is
the answer when there is nothing to compare, so you do not need a separate
check for an empty list. The round brackets around the `for` make a
generator: like a list, but it hands over one item at a time instead of
building the whole list first.

For the common case of one block name, `mc.nearest_block("oak_log", radius=8)`
does the same job in one call. Keep the `min()` pattern for custom rules, such
as the lowest block or the one closest to another point.

### Use `next()` for the first match

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        pickaxe = next(
            (
                slot
                for slot in mc.inventory()["slots"]
                if not slot["empty"] and slot["item"].endswith("_pickaxe")
            ),
            None,
        )
        print(pickaxe)


if __name__ == "__main__":
    main()
```

`next(generator, None)` means "the first match, or `None` if there is none".
It avoids the error you get from `[0]` on an empty list.

For items, `mc.find_inventory_item("*_pickaxe")` finds every matching stack,
and `mc.hold("*_pickaxe")` puts the best one in your hand. See
[Inventory and crafting](inventory-crafting.md).

### Use `any()` to check "is there at least one?"

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        hazard_ids = {"minecraft:lava", "minecraft:fire"}
        if any(block["id"] in hazard_ids for block in mc.scan_blocks(5)):
            mc.release_all()
            raise SystemExit("Hazard nearby")


if __name__ == "__main__":
    main()
```

`any()` stops at the first match. That is ideal when you only need a yes or
no answer. `raise SystemExit("text")` ends the program and prints the text.

### Use `Counter` to sum up the inventory

```python
from collections import Counter

from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        counts = Counter()
        for slot in mc.inventory()["slots"]:
            if not slot["empty"]:
                counts[slot["item"]] += slot["count"]

        for item_id, count in counts.most_common():
            print(f"{count:>4} {item_id}")


if __name__ == "__main__":
    main()
```

A `Counter` adds up stacks of the same item, and `most_common()` lists them
from most to fewest. In the f-string, `:>4` lines the numbers up on the right
in a column 4 characters wide.

For one item, `mc.count("oak_log")` gives the total directly.

### Use a `with` block and a main guard

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        print(mc.ping())


if __name__ == "__main__":
    main()
```

The `with` block (a context manager) closes the connection even when an error
happens. The main guard, `if __name__ == "__main__":`, stops the program from
running when another file, such as a test, imports it. Easy mode handles the
connection for you instead. See
[From easy mode to a real program](project-structure.md) for when to use which.

### Catch errors where you can do something useful

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteError


def main() -> None:
    try:
        with MinecraftRemote(timeout=5) as mc:
            mc.resume_game()
            mc.walk_forward(5)
    except MinecraftRemoteError as error:
        raise SystemExit(f"Minecraft automation stopped: {error}") from error


if __name__ == "__main__":
    main()
```

`MinecraftRemote(timeout=5)` waits at most 5 seconds for Minecraft to answer
(the default is 10). Catch errors where you can add a helpful message or stop
cleanly. Never write `except Exception: pass`. It hides every problem,
connection failures and mistakes in your own code alike. For the different
kinds of errors, see
[Keep your programs safe](safe-automation.md#catch-only-the-errors-you-can-handle).

### Use `time.monotonic()` for time limits

```python
import time

from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if mc.state()["on_ground"]:
                break
            time.sleep(0.05)
        else:
            raise TimeoutError("Player did not reach the ground")


if __name__ == "__main__":
    main()
```

The computer's clock (wall-clock time) can jump, for example when it is set
again. `time.monotonic()` only counts forward, so it is the right clock for
"how long has it been?". In your own loops, `mc.wait(0.05)` in place
of `time.sleep(0.05)` also lets Escape stop the program while it waits.

### Describe dictionary shapes with `TypedDict`

In a larger project, a `TypedDict` writes down which keys a dictionary has.
It only helps readers and code editors. It does not change how the program
runs:

```python
from typing import TypedDict

from minecraft_remote import MinecraftRemote


class Position(TypedDict):
    x: float
    y: float
    z: float


def horizontal_distance(a: Position, b: Position) -> float:
    return ((a["x"] - b["x"]) ** 2 + (a["z"] - b["z"]) ** 2) ** 0.5


def main() -> None:
    with MinecraftRemote() as mc:
        current: Position = mc.state()["position"]
        origin: Position = {"x": 0.0, "y": current["y"], "z": 0.0}
        print("Horizontal distance from world origin:", horizontal_distance(current, origin))


if __name__ == "__main__":
    main()
```

Use a dataclass instead when you also want checks, values that cannot change,
or your own methods (see
[From easy mode to a real program](project-structure.md#give-data-a-clear-shape)).
Leave the answer from Minecraft itself unchanged, so what you print while
debugging still matches what the mod sent.

## Next

- [From easy mode to a real program](project-structure.md): functions, files, and
  the full form.
- [Keep your programs safe](safe-automation.md): loop limits and checks.
- [Cheat sheet](../cheat-sheet.md): every command on one page.
