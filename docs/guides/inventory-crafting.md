# Inventory and crafting

After reading this page, your program can count what you carry, check that you
have enough of something, put the right item in your hand, craft new
items, and move items in and out of a chest. The second half shows how to click inventory slots the way a player
does, which is how crafting works underneath.

## How many do I have?

`mc.count("name")` adds up every stack of an item in your inventory and gives
you one number.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        logs = mc.count("oak_log")
        mc.chat("You have", logs, "oak logs.")


if __name__ == "__main__":
    main()
```

Item names work like block names:

- `"oak_log"` and `"minecraft:oak_log"` mean the same thing. The `minecraft:`
  part is optional.
- A `*` matches anything. `mc.count("*_log")` counts the logs of every kind of
  tree together.
- A list counts several items together: `mc.count(["coal", "charcoal"])`.

If you have none, the answer is `0`.

## Do I have enough?

`mc.has("name", amount)` answers `True` or `False`. Use it in an `if` before
you start something that needs materials.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        if mc.has("oak_planks", 4):
            mc.chat("Enough planks for a crafting table.")
        else:
            mc.chat("You need 4 planks. You have", mc.count("oak_planks"))


if __name__ == "__main__":
    main()
```

Leave out the amount to ask "do I have at least one?": `mc.has("torch")`.

## Put it in my hand

`mc.hold("name")` finds the item and puts it in your hand.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        mc.hold("*_pickaxe")
        mc.chat("Pickaxe ready.")


if __name__ == "__main__":
    main()
```

What happens depends on where the item is:

- **On your hotbar** (the row of 9 slots at the bottom of the screen): that
  hotbar slot is selected.
- **Further back in your inventory**: the item swaps places with whatever is in
  the hotbar slot you are using now.

`"*_pickaxe"` takes any pickaxe: wooden, stone, iron, diamond, and so on. If
you have more than one, the best material wins: netherite, then diamond, iron,
stone, golden, and wooden last. If two are equally good, one already on your
hotbar wins.

### When you do not have it

If there is no matching item, `hold()` stops the program with a
`MinecraftRemoteTargetError` and a plain message such as:

```text
You have no diamond_pickaxe in your inventory.
```

With a `*` in the name the message is a little different:

```text
You have nothing matching *_pickaxe in your inventory.
```

To keep going instead, check with `mc.has()` first, or catch the error:

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteTargetError


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        try:
            mc.hold("diamond_pickaxe")
        except MinecraftRemoteTargetError as error:
            mc.chat("No luck:", error)
            mc.hold("*_pickaxe")


if __name__ == "__main__":
    main()
```

`hold()` also stops with a message in two less common cases:

- The item is only in an armor slot or the off-hand slot. Move it into your
  normal inventory first.
- A screen such as a chest is open and the item is not on the hotbar. Close the
  screen first.

## Find where an item is

`mc.find_inventory_item("name")` gives you a list with one entry for each
stack it finds. Each entry is a small dictionary (a set of named values, read
with `slot["count"]`).

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        stacks = mc.find_inventory_item("*_log")
        for stack in stacks:
            print("Slot", stack["slot"], "has", stack["count"], stack["name"])
        print("That is", len(stacks), "stack(s).")


if __name__ == "__main__":
    main()
```

Each entry has these values:

| Key | Example | Meaning |
| --- | --- | --- |
| `slot` | `3` | Which inventory slot it is in |
| `item` | `"minecraft:oak_log"` | The full item ID |
| `name` | `"Oak Log"` | The name you see in the game |
| `count` | `12` | How many are in this stack |
| `max_count` | `64` | How many fit in one stack of this item |
| `empty` | `False` | Always `False` here, because only filled slots are listed |

The list is empty when you have none, so `if not stacks:` checks for that.

## Slots and the hotbar

Your inventory is a grid of **slots**. Each slot holds one stack of the same
item. Programs count slots from 0, not from 1.

| Slot numbers | Where they are |
| --- | --- |
| 0 to 8 | The hotbar, from left to right |
| 9 to 35 | The three rows of storage above the hotbar |
| above 35 | Armor and the off-hand slot |

`mc.select_hotbar(number)` picks a hotbar slot, the same as pressing the keys
1 to 9. Slot `0` is the key 1, and slot `8` is the key 9.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        mc.select_hotbar(0)
        mc.chat("Now holding hotbar slot 1.")
        selected = mc.inventory()["selected_hotbar"]
        print("Selected hotbar slot number:", selected)


if __name__ == "__main__":
    main()
```

`mc.inventory()["selected_hotbar"]` tells you which hotbar slot is selected
right now. Usually `mc.hold()` is the better choice, because it finds the item
for you.

## Craft something

`mc.craft("name")` crafts an item from what is in your inventory. This
program turns one log into planks, then planks into sticks:

```python
from minecraft_remote.easy import mc

mc.resume_game()
mc.craft("oak_planks")
result = mc.craft("stick", count=2)
mc.chat("You have", result["count"], "sticks now.")
```

- `count` is how many times to craft, not how many items you get. One stick
  craft makes 4 sticks, so `count=2` makes 8.
- `mc.craft("planks")` makes planks from whatever logs you have.
- `craft` gives back a dictionary: `"item"` is what was made
  (`"minecraft:stick"`), `"crafted"` is how many crafts worked, and `"count"`
  is how many of that item you have now.

### Which recipes need a crafting table?

Small recipes fit in the 2×2 grid of your own inventory: planks, sticks, a
crafting table, torches, buttons, flint and steel, a book, shears, and more.
`craft` uses that grid without opening any screen.

Everything else needs a **crafting table within 4 blocks** of you. `craft`
opens the nearest one, crafts, and closes it again. If a crafting table is
already open, it uses that one.

```python
from minecraft_remote.easy import mc

mc.resume_game()
if mc.nearest_block("crafting_table", radius=4) is None:
    mc.craft("crafting_table")
    mc.place_block(mc.position_ahead(2), block="crafting_table")
mc.craft("wooden_pickaxe")
mc.hold("wooden_pickaxe")
```

The pickaxe needs 3 planks and 2 sticks. The crafting table takes 4 planks.

### What can it craft?

`mc.recipes()` gives a sorted list of every name `craft` knows. There are
nearly 400:

```python
from minecraft_remote.easy import mc

names = mc.recipes()
print(len(names), "recipes")
for name in names:
    print(name)
```

The list has the wooden blocks for every kind of wood (planks, doors,
fences, slabs, stairs, signs, boats), tools and weapons from wood to
diamond, iron, golden, diamond, and leather armor, a shield, bow, crossbow,
arrows, fishing rod, flint and steel, bucket, shears, compass, spyglass,
book, bookshelf, enchanting table, anvil, brewing stand, furnace, blast
furnace, smoker, campfire, lantern, beds and carpets in every colour,
redstone parts such as pistons, hoppers, and rails, food such as bread,
cake, and golden apples, and blocks of iron, gold, diamond, and more.

Give a pattern to see only some of them. `*` means "any letters":

```python
from minecraft_remote.easy import mc

print(mc.recipes("iron_*"))
print(mc.recipes("*_boat"))
```

`mc.recipes("iron_*")` gives `iron_axe`, `iron_bars`, `iron_block`,
`iron_boots`, `iron_chestplate`, and so on.

`mc.craftable_now()` lists only what you could craft right now, with the
items you carry:

```python
from minecraft_remote.easy import mc

for name in mc.craftable_now():
    print("I can craft", name)
```

It only checks the ingredients. Recipes that need a crafting table are in the
list even when no table is near.

A few things to know about the names:

- `"planks"` makes planks from any log, and `"bed"` makes a bed from any
  wool: white wool makes a `white_bed`, lime wool a `lime_bed`.
- Some items have two recipes. `mc.craft("iron_ingot")` uses 9 iron nuggets,
  or one block of iron when you have no nuggets.
- For some recipes the places in the grid do not matter, such as a book
  (paper and leather) or flint and steel. Minecraft calls them shapeless.
  `craft` handles both kinds the same way.
- `"eye_of_ender"` works as well as Minecraft's own name `"ender_eye"`.

Recipes that are not in the list need the slot clicks under
[Going deeper](#going-deeper).

### When crafting fails

`craft` checks your inventory before it clicks anything. When something is
missing, it stops with a `MinecraftRemoteTargetError` and a plain message.
Nothing is left behind in the crafting grid.

| Message | What to do |
| --- | --- |
| `To craft stick you need 2 planks. You have 0. Try mc.craft("planks") first.` | You carry a log, so `craft` tells you how to make the planks. Run that line first. |
| `To craft bucket you need 3 iron_ingot. You have 0.` | Collect or smelt the ingredient first. With nothing to make it from, there is no tip at the end. |
| `Crafting chest needs a crafting table. Place one within 4 blocks and try again.` | Place a crafting table close by, or stand closer to one. |
| `I do not know a recipe for "stik". Did you mean "stick"? Try mc.recipes() to see what I can craft.` | Check the spelling. |
| `... Another recipe for iron_ingot uses 1 iron_block.` | Neither recipe works. The message names what each one needs. |
| `I could not open the crafting table. Walk a little closer to it and try again.` | Stand right next to the table. |
| `Close the open screen in Minecraft first, then try crafting again.` | A chest or other screen is open. `mc.close_screen()` closes it. |
| `I made stick, but it did not go into your inventory. Is your inventory full? Make some space and try again.` | Make space in your inventory. |

To keep going after a failed craft, catch the error:

```python
from minecraft_remote import MinecraftRemoteTargetError
from minecraft_remote.easy import mc

mc.resume_game()
try:
    mc.craft("chest")
    mc.chat("Made a chest.")
except MinecraftRemoteTargetError as error:
    mc.chat("No chest:", error)
```

### Close a screen

`mc.close_screen()` closes an open chest, crafting table, or inventory screen.
It never closes the pause menu, because the pause menu is how you stop a
program.

## Use a chest

A chest keeps your things safe. Your program can open one, see what is
inside, and move items in and out.

```python
from minecraft_remote.easy import mc

mc.resume_game()
stacks = mc.open_chest()
mc.chat("The chest has", len(stacks), "stacks")

moved = mc.put_in_chest("cobblestone")
mc.chat("Put in", moved, "cobblestone")

taken = mc.take_from_chest("*_log")
mc.chat("Took out", taken, "logs")

mc.close_screen()
```

| Helper | What it does |
| --- | --- |
| `mc.open_chest()` | Opens the nearest chest or barrel within 4 blocks and gives a list of the stacks inside. |
| `mc.open_chest(chest)` | Opens the chest you found with a search, or the one at a position. |
| `mc.chest_items()` | The stacks in the open chest, read again. |
| `mc.put_in_chest("cobblestone")` | Moves all your cobblestone into the open chest. Gives back how many items moved. |
| `mc.put_in_chest()` | Moves **everything** you carry into the chest. |
| `mc.take_from_chest("*_log")` | Moves every log from the chest into your inventory. Gives back how many items moved. |
| `mc.take_from_chest()` | Empties the whole chest into your inventory. |
| `mc.close_screen()` | Closes the chest again. |

Each stack in the list is a small dictionary, like the ones from
`find_inventory_item`: `stack["item"]` is the full ID, such as
`"minecraft:cobblestone"`, `stack["name"]` is the name shown in the game,
and `stack["count"]` is how many.

```python
from minecraft_remote.easy import mc

mc.resume_game()
for stack in mc.open_chest():
    mc.chat(stack["count"], stack["name"])
mc.close_screen()
```

Names work like everywhere else: `"*_log"` means every log, and a list
such as `["coal", "charcoal"]` means both.

**Watch out:**

- Put and take only work while the chest is open. Call `mc.open_chest()`
  first, and `mc.close_screen()` when you are done.
- If fewer items moved than you expected, the chest (or your inventory) is
  full.
- `mc.put_in_chest()` with no name really moves everything, your tools too.
  Give a name when you only want to store one thing.
- Stand within 4 blocks of the chest, with nothing in between. If the chest
  does not open, the program stops with
  `The chest did not open. Stand closer, with nothing in between, and try again.`
  With no chest close by, the message is
  `There is no chest within 4 blocks. Walk to one first.`

## Going deeper

The rest of this page is for other screens and how crafting works
underneath. It uses lower-level commands that click slots one at a time. You
need them for recipes `craft` does not know.

These commands use Minecraft's own menu and click handling. They do not move
your computer's mouse pointer, so they work the same on any screen size and
operating system.

### Read your whole inventory

`mc.inventory()` returns every slot of your inventory, including empty ones,
plus the selected hotbar slot:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        inventory = mc.inventory()
        print("selected hotbar slot:", inventory["selected_hotbar"])
        for slot in inventory["slots"]:
            if not slot["empty"]:
                print(slot["slot"], slot["item"], slot["count"])


if __name__ == "__main__":
    main()
```

Empty slots have only `slot` and `empty` (set to `True`). Check `empty` before
you read `item` or `count`.

To choose your own rule, filter the list yourself. This finds every pickaxe
(a list comprehension: a short way to build a list from another list):

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        tools = [
            slot
            for slot in mc.inventory()["slots"]
            if not slot["empty"] and slot["item"].endswith("_pickaxe")
        ]
        print(tools)


if __name__ == "__main__":
    main()
```

### Choose a hotbar slot by what is in it

`select_hotbar()` counts from zero. The mod limits the number to `0` to `8`
(it clamps it: `-3` becomes `0` and `12` becomes `8`), so a wrong number
selects the nearest end slot instead of failing. Check which item is there
before you select:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        hotbar = {
            slot["slot"]: slot
            for slot in mc.inventory()["slots"]
            if 0 <= slot["slot"] <= 8 and not slot["empty"]
        }
        pickaxe_slot = next(
            (number for number, slot in hotbar.items() if slot["item"].endswith("_pickaxe")),
            None,
        )
        if pickaxe_slot is not None:
            mc.select_hotbar(pickaxe_slot)


if __name__ == "__main__":
    main()
```

`mc.hold("*_pickaxe")` does this for you, and also reaches items that are not
on the hotbar. Write it yourself when you need a rule `hold()` does not have.

### Your inventory versus an open screen

There are two different ways to look at slots:

- `inventory()` reads **your inventory**. Slot numbers are always the same:
  0 to 8 is the hotbar, and so on.
- `container()` reads **the screen that is open right now** (Minecraft calls
  it the menu). With no chest or crafting table open, that is your own
  inventory screen. With a chest or crafting table open, the slots and their
  numbers follow that screen.

The numbers are not the same. In `container()`, a slot's number is its place
in the current screen (the menu index). The same item can have a different
number on a different screen.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        menu = mc.container()
        print("container id:", menu["container_id"])
        for slot in menu["slots"]:
            print(slot["slot"], slot["container_slot"], slot["x"], slot["y"])


if __name__ == "__main__":
    main()
```

Each slot from `container()` has:

| Key | Meaning |
| --- | --- |
| `slot` | The menu index. This is the number you pass to `click_slot()`. |
| `container_slot` | The slot's number inside the storage it belongs to (for example, inside your inventory or inside the chest) |
| `x`, `y` | Where the slot is drawn on the screen |
| `empty`, `item`, `count`, `max_count`, `name` | The item in it, the same as in `inventory()` |

`container_id` is a number Minecraft gives the open screen.

!!! danger "Read slots after opening the screen"

    Slot numbers from `container()` are menu indices, not fixed places where
    an item lives. Never reuse a slot number from a different screen. Call
    `container()` again every time a screen opens or changes.

### Open the inventory

`mc.press("inventory")` presses the inventory key (normally E). Check the
screen first, because pressing it again closes the inventory:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        if mc.state().get("screen") != "InventoryScreen":
            mc.press("inventory", seconds=0.2)


if __name__ == "__main__":
    main()
```

`mc.state()["screen"]` holds the name of the open screen, such as
`"InventoryScreen"` for your inventory or `"CraftingScreen"` for a crafting
table. These names come from inside Minecraft and may change between game
versions. After you update Minecraft, check them again with `state()`.

### Click a slot

`mc.click_slot(slot)` clicks a slot in the open screen. `slot` is the menu
index from `container()`.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.click_slot(slot=10)                              # normal left click: pick up
        mc.click_slot(slot=10, button=1)                    # right click
        mc.click_slot(slot=10, click_type="quick_move")    # shift-click


if __name__ == "__main__":
    main()
```

`button` is the mouse button: `0` for left (the default) and `1` for right.
For a `swap` click it means a hotbar slot instead.

`click_type` says what kind of click it is. The default is `pickup`.

| Value | Also accepted | What it does |
| --- | --- | --- |
| `pickup` | — | Pick up the stack, or put down the stack you are carrying on the mouse pointer |
| `quick_move` | `shift` | Shift-click: move the stack to the other part of the screen |
| `swap` | — | Swap with the hotbar slot given by `button` (like pressing 1 to 9 over a slot) |
| `clone` | — | Copy a stack, in game modes where Minecraft allows it (creative) |
| `throw` | `drop` | Drop items from the slot |
| `quick_craft` | `drag` | Minecraft's own drag-to-spread input |
| `pickup_all` | — | Collect every matching stack onto the mouse pointer (like a double-click) |

`click_slot()` returns a fresh `container()` reading. The screen can take
another game tick (one twentieth of a second) to update, for example when a
recipe result appears. If you need to see an output slot change, check it a
few times with a short pause.

### Move a stack through several slots

`mc.drag_slots(source, target, over=[...])` picks up the stack in `source`,
clicks each slot in `over` in order, and then clicks `target`:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.drag_slots(source=10, over=[11, 12], target=13)


if __name__ == "__main__":
    main()
```

It also takes `button` (default `0`). This is a low-level series of clicks
with the stack on the mouse pointer. It does not promise to share the items
out evenly. Read the screen with `container()` afterwards before you continue.

### How crafting works underneath

`mc.craft` follows the same steps a player takes. Write them yourself for a
recipe `craft` does not know:

1. Open the inventory (for 2×2 recipes) or a crafting table (for 3×3 recipes).
   With no screen open, the active menu already is your inventory, so the
   2×2 grid can be clicked without opening it.
2. Read `container()` and find the grid slots.
3. Check that the grid is empty, or already holds the recipe you want.
4. Pick up a stack of an ingredient.
5. Right-click each recipe slot to put one item in it.
6. Wait for the result to appear in the output slot.
7. Shift-click (`quick_move`) the output into your inventory.
8. Check that the number of the item you made went up.

In the screens used by the example below, the output slot is menu index `0`.
The 2×2 grid in your inventory is `1` to `4`, and the 3×3 grid of a crafting
table is `1` to `9`, counted left to right, top to bottom. Read `container()`
to confirm them in your game version.

The included
[`craft_planks.py`](https://github.com/nahakiole/minecraft-remote/blob/main/examples/craft_planks.py)
example does all of this for several 2×2 and 3×3 recipes:

```sh
uv run python examples/craft_planks.py --list
```

```sh
uv run python examples/craft_planks.py --recipe planks
```

```sh
uv run python examples/craft_planks.py --recipe chest
```

```sh
uv run python examples/craft_planks.py --recipe wooden_pickaxe
```

`--list` shows every recipe it knows. For crafting table recipes, look at a
crafting table or open one before you run the command.

### Check every change

Your inventory might not be what your program expects. The screen might have
changed, the recipe might be wrong, or the mouse pointer might already carry a
stack. After every click that changes something, read again and compare:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        before = sum(
            slot.get("count", 0)
            for slot in mc.container()["slots"]
            if slot.get("item") == "minecraft:oak_planks"
        )

        mc.click_slot(0, click_type="quick_move")

        after = sum(
            slot.get("count", 0)
            for slot in mc.container()["slots"]
            if slot.get("item") == "minecraft:oak_planks"
        )
        print("plank count changed by", after - before)


if __name__ == "__main__":
    main()
```

For your own inventory, `mc.count("oak_planks")` before and after does the
same job in fewer lines.

## Next

- [Mine blocks](mining.md): `hold()` the right tool before you mine.
- [Survive](survival.md): smelt iron, put on the armor you crafted, eat,
  and drop what you do not need.
- [Challenges](../tutorials/challenges.md): "From tree to tool" chops a tree
  and crafts a pickaxe.
- [Keep your programs safe](safe-automation.md): check before you click.
- [Python tips](python-tips.md): `next()`, `sum()`, and other helpers used on
  this page.
