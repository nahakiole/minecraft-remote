# Troubleshooting

Something went wrong? That happens to every programmer. This page helps you
find out what the problem is and what to try next.

1. Start with the doctor. It checks your setup for you.
2. Then find the message you see on this page. Each problem has three parts:
   **What you see**, **What it means**, and **What to try**.
3. Grown-ups and experienced programmers can find the technical details in
   [For advanced users](#for-advanced-users) at the end.

## First, ask the doctor

Open a terminal in your `minecraft-python` folder and run:

```sh
uv run minecraft-remote doctor
```

The doctor checks your setup step by step: Python, your Minecraft folder,
Fabric, the Minecraft Remote mod, the connection to the game, the open world,
and the pause menu. Each line starts with one of three words:

| Word | What it means |
| --- | --- |
| `OK` | This part works. |
| `PROBLEM` | This part needs fixing. The next line starts with `Try this:` and says what to do. |
| `SKIPPED` | The doctor could not check this part, because an earlier part has a problem. |

Here is what it can look like when Minecraft is not running yet:

```text
Checking your Minecraft Remote setup...
OK       Python SDK: version 0.9.3
OK       Minecraft folder: /Users/alex/Library/Application Support/minecraft
OK       Fabric: fabric-loader-0.19.3-26.2
OK       Minecraft Remote mod: minecraft-remote-0.9.3.jar
PROBLEM  Connection: Minecraft did not answer at ws://127.0.0.1:8765
         Try this: Start Minecraft with the Fabric profile and open a single-player world.
SKIPPED  World: no connection
SKIPPED  Game paused: no world

1 thing(s) to fix. Start with the first PROBLEM above.
```

Fix the **first** `PROBLEM`, then run the doctor again. Repeat until the last
line says `Everything looks good. Try: uv run main.py`.

!!! tip "The doctor cannot see everything"

    The doctor checks your setup, not your program. If it says everything
    looks good but your program still stops, look for your message below.

## How to read an error

When your program stops, the terminal shows a message. In
[easy mode](glossary.md#easy-mode) (programs that start with
`from minecraft_remote.easy import mc`) it is short and looks like this:

```text
Your program stopped. Here is what went wrong:
It happened at line 4 of main.py:
    mc.walk_forward(3)
MinecraftRemoteNavigationError: I only walked 1.2 of 3 blocks. oak_log is in the way.
```

The second and third lines tell you **which line of your program** was
running. The last line names the error and explains it.

Programs written in the [full form](glossary.md#frame) (with `def main()`)
show a longer report called a **traceback**. Read its **last line** first:
that is the line with the error name and the message.

## Problems connecting to Minecraft

### "I could not find Minecraft"

**What you see**

```text
MinecraftRemoteConnectionError: I could not find Minecraft at ws://127.0.0.1:8765.
Check these things, then run your program again:
  1. Is Minecraft open, started with the Fabric profile?
  2. Is a single-player world open? Open a world, not only the title screen.
  3. Did the chat show "Minecraft Remote v... loaded" when you entered the world?
     If not, run: uv run minecraft-remote install
(Technical detail: ConnectionRefusedError: [Errno 61] Connection refused)
```

The technical detail at the end can look different on your computer.

**What it means**

Python knocked on the door to Minecraft, but nobody answered. Usually the game
is not running, or it was started without the mod.

**What to try**

1. Start Minecraft from the launcher with the **Fabric** profile, not the
   normal one.
2. Open a single-player world and wait until you can see it.
3. Look in the chat for `Minecraft Remote v... loaded`. If it is not there,
   close Minecraft, run `uv run minecraft-remote install`, and start Minecraft
   again.
4. Run `uv run minecraft-remote doctor`.
5. Did you just close Minecraft and start it again? The mod keeps trying to
   open its connection for about a minute, until the old game has let go of
   it. Wait a minute, then run your program or the doctor again.

### "Minecraft did not answer"

**What you see**

```text
MinecraftRemoteTimeoutError: Minecraft did not answer at ws://127.0.0.1:8765 within 10 seconds.
Check these things, then run your program again:
  1. Is Minecraft open, started with the Fabric profile?
  ...
```

You may also see one of these:

```text
Minecraft took too long to answer (WebSocket receive timed out). Is the game still running and not frozen?
The connection to Minecraft was lost (WebSocket receive failed: ...). Did the game or the world close? Open the world again and rerun your program.
```

**What it means**

Python found something, but Minecraft did not reply in time. The game may be
busy loading, frozen, or it may have closed while your program was running.

**What to try**

1. Look at the Minecraft window. Is it still open and moving?
2. If a world is still loading, wait until it has finished, then run your
   program again.
3. If you left the world or Minecraft closed, open the world again.
4. If the game is frozen, close it and start it again with the **Fabric**
   profile.

### "Open a single-player world before using this command"

**What you see**

```text
MinecraftRemoteCommandError: Open a single-player world before using this command
```

**What it means**

Minecraft is running and the mod answered, but you are on the title screen or
in a menu. Most commands need a world, because there is no player to move
until a world is open.

**What to try**

1. In Minecraft, click **Singleplayer** and open a world.
2. Wait until you can see the world, then run your program again.

### "The mod in your game is too old"

**What you see**

```text
MinecraftRemoteCommandError: The Minecraft Remote mod in your game is too old to understand 'place_block'. Close Minecraft, run: uv run minecraft-remote install, then start Minecraft again.
```

The word in quotes is the command your program used.

**What it means**

Your Python side knows a newer command than the mod inside Minecraft. The two
halves of Minecraft Remote need to be the same version.

**What to try**

1. Close Minecraft completely.
2. In the terminal, run `uv run minecraft-remote install`.
3. Start Minecraft with the **Fabric** profile and open your world.
4. Check the chat message from the next section.

### The chat shows the wrong mod version

**What you see**

When you open a world, the chat shows a message like this, but with a
different number than you expected:

```text
Minecraft Remote v0.9.3 loaded
```

If there is no such message at all, the mod did not load.

**What it means**

The number comes from the mod file inside Minecraft's `mods` folder. If it
does not match the version you installed with `uv add`, Minecraft is using an
older copy of the mod.

**What to try**

1. Close Minecraft.
2. Run `uv run minecraft-remote install`. It removes old Minecraft Remote mod
   files and puts in the matching one.
3. Start Minecraft with the **Fabric** profile and open a world.
4. Run `uv run minecraft-remote doctor`. The `Minecraft Remote mod` line shows
   which file it found.

## Problems running your program

### `uv` is not recognised

**What you see**

=== "Windows PowerShell"

    ```text
    uv : The term 'uv' is not recognized as the name of a cmdlet, function, script file, or operable program.
    ```

=== "macOS or Linux"

    ```text
    zsh: command not found: uv
    ```

**What it means**

The terminal does not know where the `uv` program is. Either uv is not
installed yet, or the terminal was opened before uv was installed.

**What to try**

1. Close the terminal and open a new one. Then try `uv --version`.
2. If that still fails, install uv again, as shown in
   [Getting started](getting-started.md#2-install-uv).
3. Restart the computer if a new terminal still does not find it.

### `No module named 'minecraft_remote'`

**What you see**

```text
ModuleNotFoundError: No module named 'minecraft_remote'
```

**What it means**

Python cannot find the Minecraft Remote package. This happens when you start
your program with `python main.py` instead of `uv run main.py`, or when the
terminal is in a different folder from your project.

**What to try**

1. Run your program with `uv run main.py`, not `python main.py`. Only
   `uv run` uses your project's own Python with Minecraft Remote installed.
2. Check that the terminal is inside your `minecraft-python` folder. If not,
   move there with `cd minecraft-python`.
3. If it still happens, run `uv sync` in that folder, then try again.
4. Make sure no file or folder of yours is called `minecraft_remote.py` or
   `minecraft_remote`. Python would look at that instead of the real package.

### The pause menu stopped the program

**What you see**

In easy mode:

```text
Stopped: the pause menu is open in Minecraft.
```

In the full form, the last line of the traceback names
`MinecraftRemotePauseError`, with `Game is paused` or
`The game is still paused. Open Minecraft, close the pause menu, then run your program again.`.

**What it means**

The pause menu is your stop button. When it is open, the program is not
allowed to move your player, so it stops. You (or someone else) pressed
**Escape**. Clicking another window also pauses Minecraft, but that does not
stop the program with a newer mod.

**What to try**

1. If you pressed Escape on purpose, everything worked. Nothing needs fixing.
2. Make sure `mc.resume_game()` is near the top of your program. It closes the
   pause menu when the program starts.
3. Click **Back to Game** in Minecraft, then run the program again.
4. If the game keeps pausing on its own, read
   [The game pauses when I click another window](#the-game-pauses-when-i-click-another-window).

### The game pauses when I click another window

**What you see**

You click the terminal or your code editor while the program runs, and the
Minecraft pause menu opens.

**What it means**

Minecraft pauses itself when its window is no longer the one in front. The
mod can tell this apart from you pressing Escape, so your program does not
stop. While the game is paused nothing moves. The next command that moves the
player, looks around, or uses an item brings Minecraft back to the front and
closes the pause menu again. `mc.wait()` simply keeps waiting.

Only a pause menu that **you** opened with Escape stops the program.

**What to try**

1. If your program stops with the pause message although you never pressed
   Escape, the mod in your game is an older one. Update it with
   `uv run minecraft-remote install`.
2. If you want to watch the terminal, place the windows side by side before
   you start, so you do not have to click.
3. The Minecraft window jumps to the front whenever your program moves the
   player. That is normal. Press Escape in Minecraft to stop the program
   first if you want to work in another window.

### My player keeps walking after the program stopped

**What you see**

The program has ended, but your player is still walking, sneaking, or
holding a key.

**What it means**

A key was still held down when the program stopped. The mod lets go of keys
when Python disconnects or the game pauses, but something interrupted that.

**What to try**

1. Press **Escape** in Minecraft. The pause menu makes the mod let go of every
   key.
2. Click **Back to Game**. Press and release the key that seems stuck, such as
   **W**.
3. In your own programs, `mc.release_all()` lets go of every key. Easy mode
   does this for you when the program ends.

## Problems with walking

### "I only walked ... blocks"

**What you see**

```text
MinecraftRemoteNavigationError: I only walked 1.2 of 3 blocks. oak_log is in the way.
```

The numbers mean: you moved 1.2 blocks of the 3 blocks you asked for. The
second sentence names the block in front of you, or says
`Something is in the way.` when it cannot tell. If the walk was only very
slow, you see this instead:

```text
MinecraftRemoteTimeoutError: I only walked 1.2 of 3 blocks because it took too long. Something may be in the way.
```

**What it means**

`mc.walk_forward(...)` stopped moving. It hops up a single one-block step by
itself, but anything taller, such as a tree, a wall, or a fence, stops it.
Water, soul sand, or an animal can make the walk too slow.

**What to try**

1. Look at the Minecraft window. What is in front of your player?
2. Move to open, flat ground and run the program again.
3. Ask for a shorter distance, such as `mc.walk_forward(2)`.
4. Turn first, so the way ahead is clear.

### "I could not find a safe way to walk to ..."

**What you see**

```text
MinecraftRemoteNavigationError: I could not find a safe way to walk to (12, 64, -3). The way is blocked by water at 10, 63, -3. Try walking closer yourself first.
```

The middle sentence names what is in the way, such as `water`,
`a closed door (minecraft:oak_door)`, `a drop of 4 blocks`, or a block ID. When
it cannot name anything, it says
`It may be too far away, behind a wall, or across a cliff.` instead.

**What it means**

`mc.walk_to(...)` plans a safe path before it walks. It avoids deep drops,
water, lava, and other dangers, and it cannot open doors. Here it did not
find a safe way.

**What to try**

1. Check where the target is. Is it behind a wall, inside a hill, across water,
   or high up?
2. Open the door or gate yourself, if one is in the way. Open doors and gates
   can be walked through.
3. Walk around the obstacle yourself, closer to the target, and run the
   program again.
4. Pick a different target. Searches see through walls, so the nearest block
   is not always one you can walk to.
5. If you switched off `break_leaves`, `dig_earth` or `place_blocks`, the
   walker has fewer ways through. Try the walk with them on.

### It says I have no dirt or cobblestone to place

**What you see**

```text
MinecraftRemoteNavigationError: I could not find a safe way to walk to (12, 64, -3). It may be too far away, behind a wall, or across a cliff. I could build a way with a few blocks, but you have no dirt or cobblestone to place. Try walking closer yourself first.
```

Or, when you have some blocks but not enough:

```text
MinecraftRemoteNavigationError: I could not find a safe way to walk to (12, 64, -3). It may be too far away, behind a wall, or across a cliff. I could build a way with 5 blocks, but you only have 2. Try walking closer yourself first.
```

**What it means**

`mc.walk_to(...)` can place blocks to climb out of a pit, up a ledge, or over
a gap. Here a way exists only with blocks, and you do not carry enough of the
ones it uses (dirt, cobblestone, cobbled deepslate, netherrack, stone,
sandstone, or planks). If you gave `scaffold_blocks`, it names your first two
choices instead of dirt and cobblestone.

**What to try**

1. Collect some dirt or cobblestone. In a creative or cheat world:
   `mc.command("give @s dirt 16")`.
2. Walk the hard part yourself, then run the program again.

### "I tried to build a way" or "I tried to break a way"

**What you see**

```text
MinecraftRemoteNavigationError: I tried to build a way to (12, 64, -3), but it did not work. You have no blocks left to build with. Walk around it and try again.
```

**What it means**

The walker tried three times to place or break a block on the way, and it
failed each time. The middle sentence is the reason for the last try, such as
`I could not jump high enough to put a block under me.` or
`I could not stop at the right spot.`

**What to try**

1. Look at the Minecraft window. Is an animal standing where the block should
   go? Is the space too low to jump?
2. Walk past the hard part yourself, then run the program again.

### My walk broke or placed blocks I wanted to keep

**What it means**

By default `mc.walk_to(...)` may break leaves, dig through dirt and grass,
and place dirt or cobblestone from your inventory, when that is clearly
shorter than walking around. It never breaks stone, ores, wood, or blocks
that are not leaves or earth, but a dirt floor or a hedge you planted counts
as earth or leaves.

**What to try**

Switch the three parts off for that walk:

```python
from minecraft_remote.easy import mc

mc.resume_game()
spot = mc.position_ahead(6)
mc.walk_to(spot, break_leaves=False, dig_earth=False, place_blocks=False)
```

Do this inside your own builds, near a friend's house, and when you need
your blocks. `result["blocks_placed"]` and `result["blocks_broken"]` in the
result tell you what a walk did. See
[Smart walking](guides/movement-looking.md#smart-walking-break-dig-and-build-on-the-way).

### `walk_forward` is slower than before

**What it means**

Up to 8 blocks (3 when sprinting), `mc.walk_forward(...)` and
`mc.walk_back(...)` are now exact: one block moves 0.99 blocks, and the
player stands still when the call returns. To do that, each call holds the
key for an exact number of game ticks and then waits for the player to stop.
One call takes about 0.9 seconds for 1 block, 1.1 for 2 and 1.2 for 3.

**What to try**

Nothing is wrong. For long distances, walk them in one call, such as
`mc.walk_forward(20)`, instead of 20 calls of one block. Sprint with
`sprint=True` when speed matters more than the exact spot.

### "I got stuck on the way to ..."

**What you see**

```text
MinecraftRemoteNavigationError: I got stuck on the way to (12, 64, -3), blocked by oak_fence at 11, 64, -3. Walk around it and try again.
```

**What it means**

A route looked fine, but the player stopped moving three times without
getting closer. Each time, the planner tried another way.

**What to try**

1. Look at what the message names. Fences, walls, and animals often cause it.
2. Walk past it yourself, then run the program again.

### "I stopped ... blocks away from ..."

**What you see**

```text
MinecraftRemoteTimeoutError: I stopped 4.2 blocks away from (12, 64, -3) because it took too long. Something may be in the way.
```

**What it means**

`mc.walk_to(...)` ran out of time. A far target, a long detour, or water can
cause it. `walk_to` waits at most 20 seconds unless you give a `timeout`.

**What to try**

1. Walk closer first, then run the program again.
2. Give it more time: `mc.walk_to(block, timeout=40)`.

### The walk ended, but not next to the target

When a way exists, even one that needs digging or a few placed blocks,
`mc.walk_to(...)` ends at the target's height. It ends on a different level
only when no way exists, such as a target deep under stone, or when you
switched off digging and building. The result then has a `"navigation_note"`, such as
`"target is 6 blocks below"`. See
[Far above or below](guides/movement-looking.md#far-above-or-below-navigation_note).

### `walk_to() got None`

**What you see**

```text
TypeError: walk_to() got None instead of a block. A search such as nearest_block() returns None when it finds nothing, so check the result first.
```

**What it means**

A search such as `mc.nearest_block("oak_log")` found nothing, and gave you
[`None`](glossary.md#none). Then the program asked to walk to nothing.

**What to try**

1. Add a check before you walk: `if log is None:` then say so in the chat,
   `else:` walk to it.
2. Search further, for example `radius=64`. The biggest is 256.
3. Check the spelling of the name, such as `"oak_log"`.
4. Move somewhere with more of what you are looking for.

### `'NoneType' object has no attribute`

**What you see**

```text
AttributeError: 'NoneType' object has no attribute 'x'
```

The last word can be different, such as `'name'` or `'distance'`.

**What it means**

The same problem as above: a search found nothing and gave `None`, and then
the program tried to read `.x` (or another attribute) from it.

**What to try**

1. Check the result with `if block is None:` before you use it.
2. Search further, check the spelling, or move somewhere else, as above.

## Problems with mining

### "I could not aim at the block"

**What you see**

```text
MinecraftRemoteTargetError: I could not aim at the block at (12, 64, -3). Something is in front of it, or it is too far away. Walk closer first.
```

**What it means**

`mc.mine_block(...)` turned to look at the block, but the crosshair did not
land on it. Another block is in front of it, or it is too far away. You can
only reach blocks about 4 blocks away.

**What to try**

1. Walk closer first with `mc.walk_to(block)`.
2. Look at the Minecraft window: is something in between, such as a wall or
   another log? `mine_block(block)` breaks up to 4 leaves in front of the
   block by itself, but nothing else.
3. Pick a block you can see. Searches see through walls, so the nearest block
   can be hidden underground.

### Other mining messages

| What you see | What it means | What to try |
| --- | --- | --- |
| `You are not looking at a block. Look at a block first, or tell mine_block() which block to mine.` | You used `mc.mine_block()` with nothing in the brackets, and the crosshair was not on a block. | Look at a block first, or pass the block: `mc.mine_block(block)`. |
| `Breaking the block at (12, 64, -3) took too long. Try holding a better tool.` | The block took too long to break. | Hold a better tool, such as a pickaxe for stone. Some blocks, such as obsidian, take a very long time without the right tool. Bedrock cannot be broken at all. |

## Problems with building

`mc.place_block(...)` and `mc.build(...)` explain every problem in plain
words. All of these messages are `MinecraftRemoteTargetError`.

| What you see | What it means | What to try |
| --- | --- | --- |
| `You are not holding a block. Pick one with hold(), or pass block="oak_planks".` | Your hand is empty, or you hold something that is not a block, such as a sword. | Add `block="oak_planks"` to `place_block`, or call `mc.hold("oak_planks")` first. |
| `You have no oak_planks in your inventory.` | You asked for a block you do not carry. | Use a [creative mode](glossary.md#creative-mode) world, or collect some first. Check with `mc.has("oak_planks")`. |
| `There is already a block at (12, 64, -3): stone.` | The spot is not empty. | Pick an empty spot, or mine the block first. |
| `The position (12, 64, -3) is too far away. Walk closer first.` | The spot is too high, or your player found no way to walk closer. | Build lower, clear the way, or use `mc.position_ahead(2)` for a spot close in front of you. |
| `A new block at (12, 64, -3) would float. It must touch a block that is already there.` | Blocks cannot hang in the air. | Build from the bottom up. Place the lowest block first, then the next one on top of it. |
| `Minecraft did not place the block at (12, 64, -3). Is something standing there, maybe you?` | A player or an animal is in that spot. | Do not build where you stand. Use `mc.position_ahead(2)` instead of `1`, or wait for the animal to move. |
| `The block could not be placed at (12, 64, -3) (...)` | Another reason, named in the brackets. | Read the word in brackets and try a different spot. |
| `I placed 10 blocks, but 2 could not be placed. The first problem: ...` | `mc.build(...)` placed what it could. After the colon is one of the messages above, for the first spot that failed. | Fix that problem, then run the program again. `build` skips the blocks that are already there. |
| `I placed 7 blocks and then ran out. You are not holding a block. ...` | `mc.build(...)` used up every block of that kind. | Get more blocks, then run the program again. |
| `I could not find a free spot on the ground near you. Walk to a more open place and try again.` | `mc.place_nearby(...)` found no empty spot with ground under it close to you. | Walk to flatter, more open ground. |

A ladder or a torch that is not placed usually has nothing to hang on. Put
the spot right next to a wall (a ladder) or on a floor or next to a wall (a
torch). Check the result with `mc.block_at(spot).name`.

If you see "The Minecraft Remote mod in your game is too old to understand
'place_block'", update the mod as described in
["The mod in your game is too old"](#the-mod-in-your-game-is-too-old).

## Problems with the inventory

`mc.hold(...)` puts an item in your hand. These are its messages, all
`MinecraftRemoteTargetError`:

| What you see | What it means | What to try |
| --- | --- | --- |
| `You have no diamond_pickaxe in your inventory.` | You do not carry that item, or the name is spelled differently. | Check with `mc.has("diamond_pickaxe")`. Check the name with F3, as in [Block names](concepts/coordinates.md#block-names). A wildcard such as `"*_pickaxe"` takes your best pickaxe. |
| `You have nothing matching *_pickaxe in your inventory.` | A name with `*` matched nothing you carry. | Check with `mc.count("*_pickaxe")` first. |
| `Your diamond_pickaxe is in an armor or off-hand slot. Move it into your inventory first.` | You wear it or hold it in your other hand. | Open your inventory in Minecraft and drag it into a normal slot. |
| `Close the open screen before calling hold(). Your diamond_pickaxe is not on the hotbar.` | A chest or another screen is open. | Add `mc.close_screen()` before `hold`, or close the screen yourself. |

The chest helpers have their own messages, also `MinecraftRemoteTargetError`:

| What you see | What it means | What to try |
| --- | --- | --- |
| `There is no chest within 4 blocks. Walk to one first.` | `mc.open_chest()` found no chest or barrel close by. | Walk to the chest first, for example with `mc.walk_to(mc.nearest_block("chest"))`. |
| `The chest did not open. Stand closer, with nothing in between, and try again.` | The chest is close, but Minecraft did not open it. | Stand right next to it. A block on top of a chest also stops it from opening. |
| `No chest is open. Call mc.open_chest() first.` | `put_in_chest`, `take_from_chest`, or `chest_items` ran with no chest open. | Call `mc.open_chest()` first. |

If `put_in_chest` or `take_from_chest` moved fewer items than you expected,
the chest or your inventory is full.

## Problems with chat and commands

| What you see | What it means | What to try |
| --- | --- | --- |
| `mc.read_chat()` gives `[]` | The first call only starts listening. | Call it once at the start, then again later. |
| `mc.ask(...)` gives `None` | Nobody answered before the time ran out. | Press **T**, type the answer, and press **Enter**. Give more time with `timeout=120`. |
| `mc.command(...)` does nothing | Cheats are off, or the command is wrong. | Print `mc.command(...)["answer"]`: it holds Minecraft's answer, including its error message. Turn cheats on with **Open to LAN**, **Allow Cheats**. |
| `mc.is_raining` is still `False` right after `/weather rain` | The weather flags follow a change a few seconds late. | Wait a few seconds with `mc.wait(5)` and ask again. |

## Problems with crafting

`mc.craft(...)` checks your inventory before it clicks anything, and leaves
nothing behind in the crafting grid when it fails. These are its messages,
all `MinecraftRemoteTargetError`:

| What you see | What it means | What to try |
| --- | --- | --- |
| `I do not know a recipe for "stik". Did you mean "stick"? Try mc.recipes() to see what I can craft.` | The name is misspelled, or `craft` does not know that recipe. | Check the spelling. `print(mc.recipes())` lists every name. |
| `To craft stick you need 2 planks. You have 0.` | An ingredient is missing. With `count=`, the numbers are for all the crafts together. | Collect or craft the ingredient first, such as `mc.craft("planks")`. |
| `To craft stick you need 2 planks. You have 0. Try mc.craft("planks") first.` | An ingredient is missing, but you carry what it is made from. | Run the line from the tip first, then craft again. |
| `To craft iron_ingot ... Another recipe for iron_ingot uses 1 iron_block.` | The item has two recipes, and you have the ingredients for neither. | Get the ingredients for one of them. |
| `To craft stick you need 2 planks of one kind for each craft. Your planks are different kinds, and there are not enough of any one kind.` | One craft cannot mix oak and birch planks. | Craft more planks of one kind. |
| `Crafting chest needs a crafting table. Place one within 4 blocks and try again.` | Only small recipes, such as planks, sticks, crafting tables, and torches, can be crafted without a table. | Place a crafting table close by: `mc.craft("crafting_table")`, then `mc.place_block(mc.position_ahead(2), block="crafting_table")`. |
| `I could not open the crafting table. Walk a little closer to it and try again.` | The table is close, but Minecraft did not open it. | Stand right next to it and look at it. |
| `Close the open screen in Minecraft first, then try crafting again.` | A chest or other screen is open. | Add `mc.close_screen()` before `craft`. |
| `I do not understand the screen that is open in Minecraft. Close it and try crafting again.` | A screen is open that `craft` cannot use. | Add `mc.close_screen()` before `craft`. |
| `The crafting screen closed while I was crafting. Stay near the crafting table and try again.` | Something closed the crafting table, such as walking away. | Do not move while crafting. |
| `The crafting grid has items in it and your inventory has no room for them. Make some space in your inventory and try again.` | Leftover items are in the grid and there is nowhere to put them. | Make space in your inventory. |
| `I made stick, but it did not go into your inventory. Is your inventory full? Make some space and try again.` | The new item had nowhere to go. | Make space in your inventory. |
| `Minecraft did not make stick from the items in the crafting grid, so I took them out again.` | The recipe did not work in this game version. | Try another recipe, or craft it by hand. |

`mc.craft("stick", count=2)` crafts twice. If you see
`ValueError: count must be a whole number, 1 or more`, use a number such as
`1` or `2`.

## Problems with survival helpers

The helpers from [Survive: eat, sleep, smelt, fight, trade](guides/survival.md)
explain problems in plain words. These messages are all
`MinecraftRemoteTargetError` unless the table says otherwise. The survival
page has [the full list](guides/survival.md#what-the-message-means).

| What you see | What it means | What to try |
| --- | --- | --- |
| `You died. Call mc.respawn() to go on.` | Your player is dead. | Call `mc.respawn()`. In a practice world, `/gamerule keep_inventory true` keeps your things when you die. |
| `You are not hungry: your food bar is full (20 of 20). ...` | Minecraft only lets you eat when the food bar is not full. | Check `mc.is_hungry` first. On Peaceful the food bar fills itself again. |
| `In creative mode you never get hungry, so you do not need to eat.` | You are in creative mode. | Switch to survival mode to test eating. |
| `I held the bread to your mouth for 4 seconds, but nothing was eaten. ...` | A block or creature right in front of you took the right-click. (`MinecraftRemoteTimeoutError`) | Turn away from it, then eat. |
| `Close the open screen first, then eat. mc.close_screen() does that.` | A chest or other screen is open. | Add `mc.close_screen()` first. |
| `There is no furnace within 4 blocks, and you have none to place. ...` | `smelt` needs a furnace. | Craft one with `mc.craft("furnace")`, or walk to one. |
| `The furnace ran out of fuel. ...` | The fuel burned up. | Add more coal, planks, or logs. |
| `Smelting took too long. I smelted 0 of 2 dirt and took the rest back.` | Time ran out. A furnace that was still burning from earlier can hide the real reason: the item cannot be smelted. (`MinecraftRemoteTimeoutError`) | Check the item name. Raw iron, raw gold, sand, cobblestone, and raw meat smelt. |
| `You can only sleep at night or during a thunderstorm. It is 07:05 in the game now.` | It is day. | Wait with `mc.wait_until(lambda: mc.time_of_day >= 12600, timeout=600)`. |
| `You may not rest now, there are monsters nearby: zombie. ...` | A monster is close to the bed. | Deal with it first, or switch to Peaceful. |
| `The bed is too far away. Walk right next to it and try again.` | Minecraft only lets you use a bed you stand next to. | Walk right up to the bed. |
| `Your health got low, so I stopped. Eat something and rest.` | This is the `reason` that `fight` gives back when it stops early. It is not an error. | Eat, wait until your health is back up, and try again. |
| `The villager did not show its trades. ...` | The villager has no job, is a baby, or is too far away. | Stand right next to a villager with a job, with nothing in your hand. |
| `To buy emerald you need 20 wheat. You have 5.` | You cannot pay for the trade. | Collect more of the item first. |
| `Enchanting option 1 needs 1 lapis lazuli. You have 0.` | Enchanting costs lapis lazuli. | Get lapis lazuli, by mining or trading. |
| `Option 3 needs level 12. You have level 5. ...` | Not enough experience levels for that option. | Choose a lower option, or collect more experience. |
| `I could not aim at the block at (12, 64, -3). Something is in front of it, or it is too far away. Walk closer first.` | `use_on` could not aim at the target. | Walk closer, with nothing in between. |
| `got None instead of a creature. ...` | A search such as `nearest_entity` found nothing, and `fight` got `None`. (`TypeError`) | Check `if zombie is None:` before you fight. |

If the message says the mod is too old, update it as described in
["The mod in your game is too old"](#the-mod-in-your-game-is-too-old).

## Python mistakes

These errors come from Python itself, not from Minecraft. Python shows the
line number where it got confused. The real mistake is often on that line or
the line above it.

| What you see | What to try |
| --- | --- |
| `IndentationError` | The spaces at the start of a line are wrong. Line the code up with the lines around it, using four spaces for each step in. |
| `NameError: name 'lgo' is not defined` | Python does not know that name. Check the spelling, and that you created the variable on an earlier line. |
| `SyntaxError` | Python cannot read a line. Look for a missing bracket `)`, quote `"`, or colon `:` at the end of `if`, `for`, or `def` lines. |

More tips are in [Friendly Python tips](guides/python-tips.md).

## For advanced users

The rest of this page is for grown-ups, teachers, and experienced
programmers. It explains how to check the connection layer, how to trace what
the SDK sends, and how to fix build and documentation problems.

Work from the connection layer toward the game action. Start with `ping`, then
`state`, then the smallest command that reproduces the problem.

### See the full traceback in easy mode

Easy mode replaces tracebacks for `MinecraftRemoteError` with a short
message. Set `MINECRAFT_REMOTE_TRACEBACK=1` in the environment to see the full
traceback again. Other exceptions, such as `TypeError` and `NameError`, always
show the normal traceback.

In the full form, `MinecraftRemoteCommandError` messages start with the error
code from the mod, such as `command_failed: Open a single-player world before
using this command`. The client turns `Unknown method: ...` responses into a
`mod_too_old` error with the install hint.

### Connection refused

Typical symptoms include `ConnectionRefusedError` or a `websocket` connection
exception, wrapped in `MinecraftRemoteConnectionError`.

Check that:

1. Minecraft is running with the matching Fabric profile.
2. The Minecraft Remote mod jar is in that profile's `mods` directory.
3. The mod and Minecraft versions match `gradle.properties`.
4. `minecraft-remote.json` has `"enabled": true`.
5. The SDK URL uses the same host and port as the mod.
6. Another process is not already occupying the configured port.

Look in the Minecraft log for:

```text
Minecraft Remote WebSocket server listening on ws://127.0.0.1:8765
```

Then retry:

```sh
uv run python examples/commands/ping.py
```

`uv run minecraft-remote doctor --url ws://HOST:PORT` and
`--minecraft-dir PATH` check a non-default address or launcher folder. See the
[installer reference](reference/installer.md).

### The world must be open

The WebSocket server can be alive at the title screen, so `ping()` succeeds
there. Open a single-player world before calling `state()`, scans, inventory
methods, or interactions. Otherwise the mod answers with
`Open a single-player world before using this command`.

### Check which mod version Minecraft loaded

Every time you enter a world from the title screen, the mod shows
`Minecraft Remote v... loaded` in chat and writes the same message to the
Minecraft log. The displayed value is read from the installed JAR metadata.
If it is not the version you expected, close Minecraft and replace the older
Minecraft Remote JAR in the `mods` folder (`uv run minecraft-remote install`
does this).

### "Game is paused"

Opening the single-player pause menu is the automation stop signal.
Input-related commands release managed keys and fail rather than closing it.

The Python client raises `MinecraftRemotePauseError` for this condition. Do
not hide it inside a timeout retry:

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteTimeoutError


def main() -> None:
    with MinecraftRemote() as mc:
        try:
            mc.walk_forward(5, timeout=4)
        except MinecraftRemoteTimeoutError:
            print("Movement timed out")


if __name__ == "__main__":
    main()
```

Because the catch is narrow, pressing Escape still exits through the separate
pause exception. See [Catch only the errors you can handle](guides/safe-automation.md#catch-only-the-errors-you-can-handle).

- If you are intentionally starting a run, call `mc.resume_game()` once.
- If the menu was opened to stop a run, leave it open, let the script exit,
  and inspect the error.
- Do not repeatedly call `resume_game()` inside an automation loop; that would
  defeat the stop signal.

### A movement helper timed out

`walk_forward()`, `walk_to_block()`, and `navigate_to_block()` can time out
because of entities, knockback, changing blocks, unsuitable terrain, or an
unreachable target. The navigator also stops when its conservative scan finds
no route that satisfies the cliff, water, and hazard rules.

Try:

- reducing the requested distance;
- increasing the timeout modestly;
- using `state()["position"]` before and after the action;
- increasing `scan_radius` up to 16 for a wider detour;
- checking whether `max_drop`, water, hazard, or cave preferences rule out the
  only available route;
- using `pathfinding=False` only after you have independently checked an open
  direct route;
- using a larger `stop_distance` for solid target blocks;
- avoiding sprint in tight terrain.

Do not solve every timeout by making it unbounded. A timeout protects the
world and your program from unknown state.

### A movement call appears to block

Every SDK call is synchronous. The Python client sends one JSON request and
waits for the response with the same ID. The mod schedules that work on
Minecraft's client thread, so Python can appear stuck while Minecraft is
loading chunks, changing screens, lagging, or processing a large block scan.

Two timeout values are involved:

- `MinecraftRemote(timeout=10)` is the maximum wait for one socket operation;
- `walk_to_block(timeout=20)` is checked between socket operations and cannot
  interrupt a socket receive already in progress.

For diagnosis, use a shorter socket timeout and enable the JSON-lines trace:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote(timeout=3.0, debug=True) as mc:
        mc.resume_game()
        mc.walk_to_block(10, 64, -3, timeout=15)


if __name__ == "__main__":
    main()
```

Debug output goes to stderr and includes every outgoing and incoming WebSocket
message, request duration, route plan, waypoint, recovery jump, stall, replan,
and cleanup.
You can also enable it without changing code (this works for easy-mode
programs too):

=== "macOS or Linux"

    ```sh
    MINECRAFT_REMOTE_DEBUG=1 uv run python examples/commands/walk_to_block.py 10 64 -3
    ```

=== "Windows PowerShell"

    ```powershell
    $env:MINECRAFT_REMOTE_DEBUG = "1"
    ```

    ```powershell
    uv run python examples\commands\walk_to_block.py 10 64 -3
    ```

The walking examples also accept `--debug`.

#### Save a trace to a file

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with open("minecraft-remote-debug.jsonl", "w", encoding="utf-8") as trace:
        with MinecraftRemote(debug=True, debug_stream=trace, timeout=3.0) as mc:
            mc.resume_game()
            mc.navigate_to_block(10, 64, -3)


if __name__ == "__main__":
    main()
```

Large messages are shortened after 10,000 characters by default. Pass
`debug_max_length=0` to retain complete scan responses.

#### Read the last trace events

- `socket.send` with no later `socket.receive`: Minecraft did not answer before
  the socket timeout. Inspect the game window and Minecraft log.
- A slow `request.completed` for `nav_scan` (or `scan_blocks` with older
  mods): reduce `scan_radius`; radius 12 checks 15,625 positions and radius 16
  checks 35,937 on Minecraft's client thread.
- Repeated `navigation.segment_stalled`: the route exists in the block model,
  but the player is not moving. Look for an entity, unusual collision shape,
  closed door, knockback, or a screen stealing input.
- `navigation.aligning` or `navigation.corner_alignment`: the player was facing
  too far away from the route to move safely. A turn of 90 degrees or more
  uses sneak speed while the camera turns; a turn of 135 degrees or more lets
  go of forward first.
- `navigation.segment_deviated`: the player drifted more than 1.5 blocks
  sideways from the route. The navigator plans again from the current
  position instead of turning back.
- `navigation.segment_recovery`: progress along the route stopped, so the
  navigator tried its one hop for this walk.
- `navigation.segment_stalled` followed by `navigation.stalled`: the cell in
  front was marked blocked and a new route is planned. The third stall
  without getting closer raises `MinecraftRemoteNavigationError`, as does
  `navigation.no_route`.
- `navigation.completed` with `reason="closest_reachable"`: the target is
  above or below and no route reaches it; the result carries a
  `navigation_note`.
- `navigation.nav_scan_unusable`: the mod's `nav_scan` answer could not be
  read, so the navigator fell back to `scan_blocks` and block names.
- `request.rejected` with `Game is paused`: Escape correctly stopped the run.
- `response.ignored`: a response with another request ID was received. Avoid
  sharing one connection with code that bypasses the client's call lock.

The trace may contain coordinates, inventory contents, or chat text returned by
your local game. Review it before sharing it publicly.

### The camera points at the wrong block

`look_at()` aims geometrically; another block may obstruct the target. Aim,
then inspect `state()["looking_at"]`. If the coordinates differ, move to a
clearer position or handle the obstruction. `mine_block()` performs this check
and raises `MinecraftRemoteTargetError` when the target is not under the
crosshair.

For exact world-space points rather than block centers, pass `center=False`.

### Inventory clicks affect the wrong slot

The menu changed or the script reused stale slot indices.

1. Open the intended screen.
2. Call `state()` and confirm `screen`.
3. Call `container()` after the screen is open.
4. Print occupied slots and their indices.
5. Send one click.
6. Read `container()` again before continuing.

Remember that `inventory()` logical slots and `container()` menu slots serve
different purposes.

### A crafting output never appears

This section is about your own slot clicks. `mc.craft(...)` does these checks
itself; see [Problems with crafting](#problems-with-crafting) for its
messages. For hand-written crafting code, check that:

- the correct 2×2 or 3×3 screen is open;
- recipe slots contain the required item IDs and counts;
- the cursor is not holding an unexpected stack;
- the grid was empty before placement;
- you allowed a short polling interval for the output to update.

Run `examples/craft_planks.py --list` and test a simple recipe such as
`planks` first.

### "Unknown key" or "Unknown click_type"

Use the canonical values from the
[WebSocket protocol reference](reference/websocket.md#key-names) and
[inventory guide](guides/inventory-crafting.md#click-a-slot). Python passes
these strings to the mod; misspellings are reported as `command_failed`
errors.

### Import fails or imports the wrong file

Do not name your script `minecraft_remote.py` or create a folder with that
name beside it. Python may import your file instead of the installed package.

Confirm the active environment:

```sh
uv run python -c "import minecraft_remote; print(minecraft_remote.__file__)"
```

Reinstall the checkout if necessary:

```sh
uv sync
```

### Java build reports the wrong JDK

The required toolchain is `java_version` in `gradle.properties`. Install that
JDK and point `JAVA_HOME` at it:

```sh
JAVA_HOME=/path/to/required-jdk scripts/build.sh
```

Confirm what the shell sees with `java -version` and
`$JAVA_HOME/bin/java -version`.

### Documentation does not deploy

In GitHub repository settings, choose
**Pages → Build and deployment → Source → GitHub Actions**. Then inspect the
`Documentation` workflow.

Locally reproduce the same strict build:

```sh
uv sync --extra docs
```

```sh
uv run --extra docs mkdocs build --strict
```

A successful workflow on `main` deploys the `site` artifact. Pull requests
build the site but do not deploy it.

### Problems after a Minecraft update

Minecraft internal APIs and screen class names can change between releases.
Run `scripts/update_versions.py`, rebuild, and then verify:

1. the Java project compiles;
2. `ping()` and `state()` work;
3. scan response fields are present;
4. key input releases correctly;
5. inventory and crafting menu indices still match the examples.

Version metadata can update automatically; compatibility of Minecraft
internals still requires code review and testing.
