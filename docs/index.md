---
title: Minecraft Remote
hide:
  - navigation
  - toc
---

<div class="home-hero" markdown="0">
<p class="home-kicker">Minecraft Java Edition + Python</p>
<h1 class="home-title">Program Minecraft <span>with Python</span></h1>
<p class="home-lead">Write a few lines of Python and watch your player walk, mine and build
in your own single-player world.</p>
<p class="home-buttons">
<a class="md-button md-button--primary" href="getting-started/">Get started</a>
<a class="md-button" href="tutorials/">First adventures</a>
</p>
<img class="home-picture" src="assets/images/getting-started/hello-code-world.svg"
     alt="A program with four numbered commands, and a block island where the player walks 3 blocks, turns right, walks 2 blocks and says Hello">
</div>

## Your first program

This is a whole program. Every line that starts with `mc.` is one command for
your player:

```python
from minecraft_remote.easy import mc

mc.resume_game()
mc.chat("Hello from Python")
mc.walk_forward(3)
mc.turn_right()
print(mc.nearest_block("oak_log"))
```

It says hello in the chat, walks three blocks, turns right, and prints where
the nearest oak log is. [Getting started](getting-started.md) shows you how to
set everything up and run it.

## What your program can do

<div class="home-grid" markdown="0">
<a class="home-card" href="guides/movement-looking/"><span class="home-icon home-icon--blue">🧭</span>
<strong>Walk and look</strong><span>Walk, sprint, jump, turn, and find a safe way to any spot.</span></a>
<a class="home-card" href="guides/observing-world/"><span class="home-icon home-icon--green">🔎</span>
<strong>Find things</strong><span>Ask for the nearest tree, cow or diamond, up to 256 blocks away.</span></a>
<a class="home-card" href="guides/mining/"><span class="home-icon home-icon--grey">⛏️</span>
<strong>Mine and collect</strong><span>Chop trees, dig blocks and pick up what drops.</span></a>
<a class="home-card" href="guides/building/"><span class="home-icon home-icon--orange">🧱</span>
<strong>Build</strong><span>Place blocks by hand, or build towers, walls and whole castles.</span></a>
<a class="home-card" href="guides/inventory-crafting/"><span class="home-icon home-icon--purple">🎒</span>
<strong>Craft and store</strong><span>Count your items, craft tools and fill chests.</span></a>
<a class="home-card" href="guides/survival/"><span class="home-icon home-icon--red">❤️</span>
<strong>Survive</strong><span>Eat, sleep, smelt, fight monsters and trade with villagers.</span></a>
</div>

## Pick your path

<div class="home-grid home-grid--paths" markdown="0">
<div class="home-path home-path--green">
<h3>I am new to programming</h3>
<p>Start at the beginning. Each lesson is one small program.</p>
<ul>
<li><a href="getting-started/">Getting started</a></li>
<li><a href="tutorials/">First adventures: 10 lessons</a></li>
<li><a href="glossary/">Words to know</a></li>
</ul>
</div>
<div class="home-path home-path--orange">
<h3>I want to practise and play</h3>
<p>Games and puzzles that train your Python.</p>
<ul>
<li><a href="tutorials/practice/#quiz">Speed quiz</a></li>
<li><a href="tutorials/practice/#predict">Predict the blocks</a></li>
<li><a href="tutorials/practice/#walk">Walk to the gold block</a></li>
<li><a href="tutorials/maze/">Escape the maze</a></li>
<li><a href="tutorials/challenges/">Challenges</a></li>
</ul>
</div>
<div class="home-path home-path--blue">
<h3>I want to look something up</h3>
<p>Keep these open while you code.</p>
<ul>
<li><a href="cheat-sheet/">Cheat sheet</a> and <a href="print-cheat-sheet/">one to print</a></li>
<li><a href="block-names/">Block</a>, <a href="item-names/">item</a> and <a href="mob-names/">mob</a> names</li>
<li><a href="examples/">Example programs</a></li>
</ul>
</div>
<div class="home-path home-path--purple">
<h3>I already know Python</h3>
<p>How it works, and every command in detail.</p>
<ul>
<li><a href="concepts/how-it-works/">How the pieces fit together</a></li>
<li><a href="guides/safe-automation/">Keep your programs safe</a></li>
<li><a href="guides/advancements/">Advancements with Python</a></li>
<li><a href="reference/client/">Python API reference</a></li>
</ul>
</div>
</div>

!!! warning "Made for your own single-player world"

    Minecraft Remote only listens on your own computer (`127.0.0.1`). Keep it
    that way unless you understand the security implications. It is made for
    programming experiments in a local single-player world, not for public
    multiplayer servers. Press **Escape** at any time to stop a program.

## For the curious

Minecraft Remote is a client-side Fabric mod and a synchronous Python SDK for
Minecraft Java Edition. The mod sends real key presses and clicks through the
game, so nothing moves your mouse or depends on your screen.

??? info "Everything the interface can do"

    | Area | Examples |
    | --- | --- |
    | Observe | player state, crosshair target, inventory, open containers, `time_of_day`, `clock`, `is_day`, `is_raining`, `is_thundering`, `is_sneaking`, `health`, `food`, `is_hungry`, `is_alive`, `xp_level`, `dimension`, `biome`, `light`, `is_in_water`, `is_in_lava`, `is_on_fire` |
    | Search | nearby non-air blocks and entities, the block at one exact spot with `block_at` (air, crop growth, door state) |
    | Move | timed keys, exact short walks (`walk_forward(1)` moves one block), sprinting (`sprint=True`), smooth local A* navigation in eight directions that can break leaves, dig earth and place blocks on the way (`blocks_placed`, `blocks_broken`) |
    | Look | relative turns, absolute angles, aim at a coordinate |
    | Act | mine blocks, `pick_up_items` afterwards, attack, use an item, interact with blocks and entities |
    | Build | place blocks with `place_block` (ladders and torches attach to walls), at spots such as `position_ahead(2)`, on a free spot with `place_nearby`, straight up under your feet with `pillar_up`, or many at once with `build` |
    | Inventory | `count` and `has` items, `hold` the best matching item, `craft` from about 400 recipes (armor, shields, bows, books, redstone parts and more), `recipes("iron_*")`, `craftable_now`, `drop` items, `equip` armor, `close_screen`, select hotbar slots, send container slot clicks |
    | Chests | `open_chest`, `chest_items`, `put_in_chest`, `take_from_chest` |
    | Chat | `chat` to the player, `read_chat` for new lines, `ask` for a typed answer, `command` to run a Minecraft command and read its answer (cheats on) |
    | Survive | `eat`, `smelt` in a furnace, blast furnace or smoker, `sleep_in_bed`, `use_on` an item on a block or creature (buckets, hoes, seeds, bone meal, shears, flint and steel), `respawn` after dying |
    | Fight | `fight` a creature until it is gone (stops on low health), `attack_entity` for one hit |
    | Villagers and enchanting | `open_trades`, `trade` by number or item name, `enchant` at an enchanting table |
    | Advancements | `advancements`, `advancement`, `has_advancement`, `advancements_left`, with progress and the steps still missing |
    | Wait | `wait(seconds)` pauses a program and still stops it when the pause menu opens; `wait_until(condition, timeout)` waits until something is true |
    | Animals | `find_animals` and `nearest_animal`, with `is_animal` and `is_monster` on every entity |

    The target-walking helper scans local terrain with real collision shapes
    (so open doors, gates and slabs are understood), avoids cliffs and common
    hazards, routes around obstacles, and steers continuously along its route. When
    it is clearly shorter or the only way, it breaks leaves, digs through dirt, and
    places cheap blocks from the inventory (a step, a pillar, a short bridge); each
    of these can be switched off. It replans local segments rather than building
    an unlimited map of the world.

??? info "Design goals"

    - **Local by default.** The server binds to loopback and rejects non-local clients unless explicitly configured otherwise.
    - **Minecraft-native input.** Key mappings and container clicks are sent through the game, avoiding OS-specific cursor coordinates.
    - **Small composable primitives.** The SDK exposes state and actions that ordinary Python functions can combine.
    - **Visible and interruptible.** Opening the pause menu stops input commands and releases held movement keys.
    - **Useful for learning.** Blocks and entities have friendly attributes such as `block.name` and `block.x`, and are still plain dictionaries, so programs can start simple and grow into typed, tested projects.

### A slightly larger example

Short programs can use easy mode, like the one at the top of this page;
larger ones use the full form with a `main()` function — see
[Project structure](guides/project-structure.md).

This program finds the nearest oak log in scan range, turns toward it, and approaches it:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        log = mc.nearest_block("oak_log", radius=10)

        if log is None:
            mc.chat("No oak log found")
        else:
            mc.chat(f"Found {log.name} {log.distance:.0f} blocks away")
            mc.look_at(log)
            mc.walk_to(log)


if __name__ == "__main__":
    main()
```

See [Find and approach a block](examples/find-block.md) for a version with filtering, error handling, and a command-line interface.
