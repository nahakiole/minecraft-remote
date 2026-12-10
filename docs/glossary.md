# Words to know

New words, in alphabetical order. Each one is explained in plain language. If
a word is missing, ask someone, or look it up and add it to your own notes.

## Advancement

A goal in Minecraft, such as "Stone Age" (mine stone with a pickaxe). Press
**L** in the game to see them. `mc.advancements()` lists them, and
`mc.has_advancement("Stone Age")` checks one. See
[Advancements with Python](guides/advancements.md).

## Argument

A value you hand to a command inside its round brackets. In
`mc.walk_forward(3)`, the `3` is the argument: it tells the command how far
to walk.

## Attribute

A piece of information stored on a value, read with a dot. A block you found
has attributes such as `block.name` and `block.x`.

## Auto-Jump

A Minecraft option (Options, Controls) that makes your player jump up a step
by itself while walking. `mc.state()["auto_jump"]` tells a program whether it
is on. The walking helpers work with it on or off.

## Biome

A kind of landscape, such as plains, desert, forest, or ocean. Each biome
has its own plants, animals, and weather. `mc.biome` gives the biome at your
feet, such as `"plains"`.

## Block

One cube of the Minecraft world, such as stone, dirt, or a log. Even water and
lava count as blocks. Every block has a position made of three whole numbers.
`mc.block_at(spot)` tells you which block is at one spot, air included. See
[Coordinates and directions](concepts/coordinates.md).

## Block ID

The name Minecraft uses for a kind of block, such as `minecraft:oak_log`. In
Python you can write just `"oak_log"`. See
[Block names](concepts/coordinates.md#block-names).

## Block properties

Extra details about one block, such as how far a crop has grown (`"age"`) or
whether a door is open (`"open"`). `mc.block_at(spot).properties` gives them
as a dictionary of text values. See
[Check one exact spot](guides/observing-world.md#check-one-exact-spot).

## Bug

A mistake in a program that makes it do the wrong thing. Every programmer
writes bugs. Finding and fixing them is a normal part of programming.

## Chat

The message area in the bottom left of the Minecraft screen. `mc.chat("Hi")`
shows a message there that only you can see. You open the chat to type with
**T**. `mc.read_chat()` gives the new lines in the chat, and `mc.ask(...)`
asks a question and waits for a typed answer. See
[Observe the world](guides/observing-world.md#read-the-chat).

## Cheats

A world setting that allows Minecraft commands such as `/give` and
`/time set`. You choose it when you create a world, or turn it on for an
open world with **Open to LAN** in the pause menu. `mc.command(...)` only
works with cheats on.

## Chest

A block that stores items. `mc.open_chest()` opens the nearest one,
`mc.put_in_chest(...)` and `mc.take_from_chest(...)` move items, and
`mc.close_screen()` closes it again. See
[Inventory and crafting](guides/inventory-crafting.md#use-a-chest).

## Command

An instruction. In your Python programs, a command is something like
`mc.jump()` that tells Minecraft what to do. In a [terminal](#terminal), a
command is a line you type, such as `uv run main.py`. Minecraft has its own
commands too, typed in the chat with a `/`, such as `/give @s torch 16`.
`mc.command("give @s torch 16")` runs one for you in a world with
[cheats](#cheats) on.

## Coordinates

Three numbers, `x`, `y`, and `z`, that say where something is in the world.
`x` is east and west, `y` is height, and `z` is south and north. See
[Coordinates and directions](concepts/coordinates.md).

## Crafting

Making a new item from other items, such as 4 planks from 1 log.
`mc.craft("oak_planks")` crafts for you. Small recipes use the 2×2 grid in
your inventory; bigger ones need a crafting table close by. A **recipe** is
the list of items a craft needs; `mc.recipes()` lists the ones `craft` knows.
See [Inventory and crafting](guides/inventory-crafting.md#craft-something).

## Creative mode

A game mode where you can fly, never get hurt, and take any block from the
creative inventory as often as you like. It is the best choice for a
[practice world](#practice-world), especially for building programs. Compare
[survival mode](#survival-mode).

## Crosshair

The small plus sign in the middle of the screen. It shows what you are
pointing at. `mc.looking_at` tells your program what is under it.

## Dictionary

A Python value that stores information under names, called keys. You read a
value with square brackets: `mc.state()["health"]` reads the value stored
under `"health"`.

## Difficulty

A game setting: Peaceful, Easy, Normal, or Hard. On **Peaceful** there are
no monsters and you never get hungry. From **Easy** on, monsters appear and
your food bar goes down. Change it in Options.

## Dimension

One of Minecraft's three worlds: the Overworld (where you start), the
Nether, and the End. You travel between them through portals. `mc.dimension`
gives `"overworld"`, `"the_nether"`, or `"the_end"`.

## Doctor

A helper that checks your setup for you. Run `uv run minecraft-remote doctor`
in the terminal. It prints one line for each piece, starting with `OK` or
`PROBLEM`, and says what to try. See [Troubleshooting](troubleshooting.md).

## Easy mode

The short way to write a program. The first line is
`from minecraft_remote.easy import mc`, and every command after it starts at
the left edge, with no `def main()`. Easy mode connects to Minecraft for you,
lets go of the keys when the program ends, and prints short error messages.
Compare [frame](#frame).

## Enchanting

Giving a tool, weapon, or piece of armor a special power, such as digging
faster. It happens at an enchanting table and costs lapis lazuli and
experience levels. `mc.enchant(1, "iron_pickaxe")` does it for you. See
[Survive](guides/survival.md#enchant).

## Entity

A thing in the world that is not a block, such as an animal, a monster, an
arrow, or a dropped item. Most entities can move. Cows and pigs are entities.

## Error (exception)

Python's way of saying "I cannot do this". The program stops and prints a
message that names the problem. A `MinecraftRemoteConnectionError`, for
example, means Python could not find the game. See
[Troubleshooting](troubleshooting.md).

## Fabric

A **mod loader**: a tool that lets Minecraft open mods. You install it once.
See [Getting started](getting-started.md).

## Frame

The longer form of a program, used for bigger projects. Your commands go
inside a function called `main()`, under the line
`with MinecraftRemote() as mc:`, and the last two lines run `main()`. See
[Project structure](guides/project-structure.md). Compare
[easy mode](#easy-mode).

## Function

A named group of instructions you can run whenever you need it. You make one
with `def`. Programs written in the [frame](#frame) form keep their commands
in a function called `main()`.

## Hand (held item)

The item your player is holding right now, shown in the bottom right of the
screen. It is the item in the selected [hotbar](#hotbar) slot.
`mc.hold("oak_planks")` puts oak planks in your hand. Building and mining use
whatever is in your hand.

## Hotbar

The row of nine item slots at the bottom of the screen. In Python, the slots
are numbered 0 to 8, so `mc.select_hotbar(0)` picks the first one.

## Import

A line that brings in code from somewhere else so your program can use it.
`from minecraft_remote.easy import mc` brings in `mc`, the connection that
talks to Minecraft.

## Inventory

Everything your player is carrying. `mc.inventory()` reads it. See
[Inventory and crafting](guides/inventory-crafting.md).

## Lambda

A tiny function written in one line, with no name:
`lambda: mc.is_hungry`. You hand it to another command, which calls it
whenever it wants an answer. `mc.wait_until(lambda: mc.is_hungry)` calls it
again and again until it gives `True`. See
[Wait for something](guides/survival.md#wait-for-something).

## Light level

How bright one spot is, from `0` (pitch dark) to `15` (full daylight or right
next to a torch). In the Overworld, monsters appear where the light level is
`0`. `mc.light` gives the light level at your feet.

## List

A Python value that holds several things in order, inside square brackets,
such as `["cow", "pig", "sheep"]`. `mc.find_nearby_blocks("stone")` gives you
a list of blocks, nearest first.

## Loop

Code that repeats. A `for` loop runs once for every item in a list, or a set
number of times with `range()`. A `while` loop repeats as long as something
is true.

## Mod

Short for **modification**: extra code that changes or adds to a game.
Minecraft Remote is a mod. See [How it works](concepts/how-it-works.md).

## None

Python's word for "nothing here". `mc.nearest_block("diamond_ore")` gives
`None` when there are no diamonds nearby, so check with `if block is None:`
before you use the result.

## Off-hand

The slot for the item in your other hand. A shield or a totem of undying
works there. `mc.equip("shield")` puts a shield into your off-hand.

## Pause menu

The menu that opens when you press **Escape**. While it is open, your program
cannot move the player. It is your stop button. `mc.wait(seconds)` also
notices it, so a program that is only waiting stops too.

## Pitch

The number for how far up or down you look. `0` is straight ahead, `-90` is
straight up, and `90` is straight down. See
[Coordinates and directions](concepts/coordinates.md#which-way-are-you-facing-yaw-and-pitch).

## Practice world

A single-player world made only for trying out programs, so mistakes do not
matter. A flat world in [creative mode](#creative-mode) works well: there is
lots of open space and you cannot get hurt.

## Program (script)

A file of instructions for the computer, such as `main.py`. A small program is
often called a script.

## Python

The programming language you use to write your programs. It is popular
because it is easy to read.

## Radius

How far a scan reaches from you in each direction, counted in blocks. Block
scans can reach up to 16 blocks.

## Reach

How far away your player can touch a block, to mine it or to place one.
It is about 4 blocks. Walk closer to anything further away, for example with
`mc.walk_to(block)`.

## Respawn

Coming back to life after your player dies. Minecraft shows a **Respawn**
button. `mc.respawn()` presses it, and you appear at your
[spawn point](#spawn-point). See
[When you die](guides/survival.md#when-you-die).

## Scan

A look around you for blocks or entities. Commands such as
`mc.nearest_block()` and `mc.nearest_entity()` scan. Scans see through walls.

## Scaffold block

A cheap block that `mc.walk_to()` places from your inventory to get
somewhere: a step up a ledge, a pillar out of a pit, or a short bridge over a
gap. By default it uses dirt first, then cobblestone and a few other common
blocks, never sand or gravel. `place_blocks=False` switches this off. See
[Smart walking](guides/movement-looking.md#smart-walking-break-dig-and-build-on-the-way).

## SDK

Short for **software development kit**: ready-made code that makes a job
easier. The Minecraft Remote Python SDK gives you commands like
`mc.walk_forward()`. See the [Python API reference](reference/client.md).

## Single-player world

A world that only you play in, on your own computer. Minecraft Remote works
in single-player worlds. Make a [practice world](#practice-world) where
mistakes do not matter.

## Slot

One space in your inventory or hotbar. A slot holds one stack of the same item.

## Smelting

Heating an item in a furnace to turn it into something else, such as raw
iron into an iron ingot, or raw beef into cooked beef. A furnace needs fuel,
such as coal or planks. `mc.smelt("raw_iron")` does every step. See
[Smelt and cook](guides/survival.md#smelt-and-cook).

## Sneak

Holding the sneak key (usually **Shift**) makes your player crouch and move
slowly, and stops you falling off edges. `mc.sneak(2)` sneaks for 2 seconds,
and `mc.is_sneaking` is `True` while the player sneaks.

## Spawn point

The place where you come back after you die: the bed you last slept in, or
the place where the world started.

## Sprint

Running fast. Sprinting uses up food more quickly.
`mc.walk_forward(5, sprint=True)` and `mc.walk_to(block, sprint=True)`
sprint.

## String

A piece of text in Python, written inside quotes, such as `"oak_log"` or
`"Hello from Python"`.

## Survival mode

The normal game mode, where you can get hurt, get hungry, and must collect
every block before you can place it. Each block you place uses up one from
your inventory. Compare [creative mode](#creative-mode).

## Terminal

A window where you type commands instead of clicking. On Windows it is often
called PowerShell. You use it to run your programs with `uv run main.py`.

## Time of day

Minecraft keeps its own clock. A full day and night lasts 20 minutes.
`mc.time_of_day` gives the time as a number from 0 to 23999: `0` is sunrise,
`6000` is noon, `12000` is sunset, and `18000` is midnight. `mc.clock` shows
it like a clock, such as `"07:00"`, and `mc.is_day` says whether the sun is
up. See [Observe the world](guides/observing-world.md#time-of-day-and-weather).

## Trade

Swapping items with a [villager](#villager), usually for emeralds.
`mc.open_trades()` shows what a villager offers, and `mc.trade("bread")`
buys. See [Trade with villagers](guides/survival.md#trade-with-villagers).

## uv

A tool that sets up Python and keeps the pieces of your project together. You
run your programs with `uv run`. See [Getting started](getting-started.md).

## Variable

A name that stores a value so you can use it later. In `log = mc.nearest_block("oak_log")`,
`log` is a variable.

## Villager

A person who lives in a village. Villagers with a job [trade](#trade) with
you. You can tell the job by their clothes: a farmer wears a straw hat.

## WebSocket

The kind of connection Python and the mod use to send messages to each other.
It stays on your own computer. See [How it works](concepts/how-it-works.md).

## Weather

Rain, snow, or a thunderstorm. `mc.is_raining` and `mc.is_thundering` tell a
program what the weather is.

## Wildcard

The star `*` in a name. It means "any letters here", so `"*_log"` finds every
kind of log.

## Yaw

The number for the direction you face, in degrees. `0` is south, `90` is west,
`180` or `-180` is north, and `-90` is east. Turning right makes it bigger.
See [Coordinates and directions](concepts/coordinates.md#which-way-are-you-facing-yaw-and-pitch).
