# Cheat sheet

Everything on one page. Print it and keep it next to your keyboard.

## The start of every program

Short programs use **easy mode**. Start with these lines, then add your own
commands underneath, one per line, with no spaces in front:

```python
from minecraft_remote.easy import mc

mc.resume_game()
mc.chat("Hello from Python!")
```

Run it in a terminal from your project folder with `uv run main.py`.
Larger programs use the full form with `def main()`; see
[Project structure](guides/project-structure.md).

In the tables below, `block` means a block you found with a search, such as
`block = mc.nearest_block("oak_log")`. `animal` means an entity you found, such
as `animal = mc.nearest_animal()`.

## Command-line helpers

Type these in the terminal, inside your project folder.

| I want to... | Command | Note |
| --- | --- | --- |
| Run my program | `uv run main.py` | Use `uv run`, not `python`. |
| Make a starter program | `uv run minecraft-remote new` | Creates `main.py`. Add a name for another file: `new hello.py`. |
| Check that everything is set up | `uv run minecraft-remote doctor` | Fix the first `PROBLEM` line, then run it again. |
| Install or update the mod | `uv run minecraft-remote install` | Close Minecraft first. |

## Talk and look around

| I want to... | Command | Note |
| --- | --- | --- |
| Close the pause menu | `mc.resume_game()` | Put it first in programs that move you. |
| Write in the chat | `mc.chat("Hi!")` | Only you can see it. |
| Write words and numbers in the chat | `mc.chat("I found", 3, "logs")` | Works like `print`: values are joined with spaces. |
| Check the game answers | `mc.ping()` | Gives `{'ok': True}`. |
| Know where I am | `mc.player_position` | Has `.x`, `.y`, and `.z`. |
| Know everything about me | `mc.state()` | A dictionary with `"position"`, `"yaw"`, `"pitch"`, `"health"`, `"food"`, and more. |
| Know my health | `mc.health` | 20 means full health (ten hearts). |
| Know my food bar | `mc.food` | 20 means full. `mc.is_hungry` is `True` when it is not full. |
| Know which world I am in | `mc.dimension` | `"overworld"`, `"the_nether"`, or `"the_end"`. |
| Know the biome | `mc.biome` | Such as `"plains"` or `"desert"`. |
| Know how bright it is | `mc.light` | 0 (dark) to 15. Monsters appear at 0. |
| Know what the crosshair points at | `mc.looking_at` | A dictionary. Check `["type"]` first: `"block"`, `"entity"`, or something else when nothing is there. |
| Know the block under the crosshair | `mc.looking_at["id"]` | Only when the type is `"block"`. Also has `"name"` (`"Oak Log"`), `"x"`, `"y"`, `"z"`. |
| Know the creature under the crosshair | `mc.looking_at["name"]` | When the type is `"entity"`, gives the name shown in the game, such as `"Cow"`. `["id"]` gives `"minecraft:cow"`. |
| Know if I am sneaking | `mc.is_sneaking` | `True` while the sneak key is held. |

## Talk with the player

| I want to... | Command | Note |
| --- | --- | --- |
| Ask a question and wait for the answer | `answer = mc.ask("tower or wall?", timeout=60)` | The player presses **T**, types, and presses **Enter**. Gives the typed text, or `None` when nobody answered in time. |
| Read what is new in the chat | `mc.read_chat()` | A list of lines since the last call. The first call gives `[]` and starts listening. |
| Know who said what | `"<Alex> hello"` | Lines a player typed start with the name in angle brackets. Your own `mc.chat` lines are in the list too. |
| Tidy up a typed answer | `answer.strip().lower()` | Removes spaces at the ends and makes capitals small. Check for `None` first. |

## Time and weather

| I want to... | Command | Note |
| --- | --- | --- |
| Know the time as a number | `mc.time_of_day` | 0 to 23999. `0` sunrise, `6000` noon, `12000` sunset, `18000` midnight. |
| Know the time as a clock | `mc.clock` | Text such as `"07:00"`. |
| Know if it is day | `mc.is_day` | `True` from sunrise until the evening. |
| Know if it rains | `mc.is_raining` | `True` while it rains or snows. A few seconds late after the weather changes. |
| Know if there is a thunderstorm | `mc.is_thundering` | `True` or `False`. |

A Minecraft day lasts 20 minutes.

## Move

| I want to... | Command | Note |
| --- | --- | --- |
| Walk forward | `mc.walk_forward(3)` | The number is blocks. Up to 8 blocks it is exact: `walk_forward(1)` moves one block. |
| Sprint forward | `mc.walk_forward(5, sprint=True)` | Faster, uses more food. |
| Walk backward | `mc.walk_back(2)` | You keep facing the same way. |
| Jump | `mc.jump()` | One small jump. |
| Sneak | `mc.sneak(2)` | The number is seconds. |
| Walk to something I found | `mc.walk_to(block)` | Works with blocks and animals. Stops about 2 blocks in front and looks for a safe route. |
| Walk to a place | `mc.walk_to(10, 64, -3)` | Give x, y, and z. |
| Sprint to something | `mc.walk_to(block, sprint=True)` | Faster. Walking is safer near drops. |
| Walk without changing the world | `mc.walk_to(block, break_leaves=False, dig_earth=False, place_blocks=False)` | Normally `walk_to` may break leaves, dig dirt, and place dirt or cobblestone to get there. |
| Know what a walk built or broke | `result = mc.walk_to(block)` | `result["blocks_placed"]` and `result["blocks_broken"]` are numbers. |
| Know if Auto-Jump is on | `mc.state()["auto_jump"]` | `True` or `False`. Walking works either way. |
| Hold the forward key | `mc.move_forward(2)` | The number is seconds, not blocks. |

## Turn and look

| I want to... | Command | Note |
| --- | --- | --- |
| Turn right | `mc.turn_right()` | A quarter turn. |
| Turn right a little | `mc.turn_right(45)` | The number is degrees. |
| Turn left | `mc.turn_left()` | A quarter turn. |
| Turn around | `mc.turn_around()` | Face the other way. |
| Look up | `mc.look_up()` | 30 degrees, or give your own number. |
| Look down | `mc.look_down()` | `mc.look_down(90)` looks at your feet. |
| Look straight ahead | `mc.look_straight()` | Back to the horizon. |
| Look at something I found | `mc.look_at(block)` | Works with blocks and animals. |
| Look at a place | `mc.look_at(10, 64, -3)` | Give x, y, and z. |
| Look at the spot in front of me | `mc.look_at(mc.position_ahead(1, up=-1))` | Works with any `(x, y, z)` spot. This one is the ground in front of you. |
| Turn by an exact amount | `mc.look(yaw=45, pitch=10)` | Adds to where you face now. |
| Face an exact direction | `mc.set_look(0, 0)` | Yaw, then pitch. `0, 0` is south, straight ahead. |

Yaw: south `0`, west `90`, north `180`, east `-90`. Pitch: up is `-90`, down
is `90`. See [Coordinates and directions](concepts/coordinates.md).

## Find things

Need a name? Look it up in [Block names](block-names.md),
[Item names](item-names.md) or [Mob names](mob-names.md).

| I want to... | Command | Note |
| --- | --- | --- |
| Find the nearest block of a kind | `mc.nearest_block("oak_log")` | Gives a block, or `None` if there is none. Looks 8 blocks around you. |
| Search further | `mc.nearest_block("oak_log", radius=64)` | 256 is the most. It only sees as far as your render distance. |
| Find any kind of log | `mc.nearest_block("*_log")` | `*` means "any letters". |
| Find all blocks of a kind | `mc.find_nearby_blocks("coal_ore")` | A list, nearest first. |
| Find the nearest animal | `mc.nearest_animal()` | Gives an animal, or `None`. Looks 16 blocks around you. Only animals: no monsters, villagers, or dropped items. |
| Find all animals | `mc.find_animals()` | A list, nearest first. |
| Find the nearest cow | `mc.nearest_entity("cow")` | Gives an entity, or `None`. |
| Find all of one kind | `mc.find_nearby_entities("sheep")` | A list, nearest first. |
| Find the nearest entity of any kind | `mc.nearest_entity()` | Leave the name out. Includes monsters and dropped items. |
| See every block around me | `mc.scan_blocks()` | A long list. Skips air. |
| See every entity around me | `mc.scan_entities()` | A list. You are not in it. |
| Know which block is at a spot | `mc.block_at(spot)` | Gives a block, air included. Also `mc.block_at(10, 64, -3)`. |

Scans see through walls. A block you find may be hidden or out of reach.

## Blocks and animals you found

| I want to know... | For a block | For an animal |
| --- | --- | --- |
| Its short name | `block.name` gives `"oak_log"` | `animal.name` gives `"cow"` |
| Its full ID | `block.id` gives `"minecraft:oak_log"` | `animal.type` gives `"minecraft:cow"` |
| The name shown in the game | | `animal.display_name` gives `"Cow"` or its name tag |
| Where it is | `block.x`, `block.y`, `block.z` (whole numbers) | `animal.x`, `animal.y`, `animal.z` (with decimals) |
| All three at once | `block.position` | `animal.position` |
| How far away it was | `block.distance` | `animal.distance` |
| Is the spot empty? | `mc.block_at(spot).is_air` gives `True` or `False` | |
| Is the crop ready? | `mc.block_at(crop).is_fully_grown` gives `True` or `False` | |
| Its details | `mc.block_at(door).properties` gives a dictionary such as `{"open": "true", ...}` | |
| Its number in the game | | `animal.entity_id` |
| Is it an animal? | | `animal.is_animal` gives `True` or `False` |
| Is it a monster? | | `animal.is_monster` gives `True` or `False` |

Animals move. Search again when you need a fresh position. Blocks from a
search have no details: `properties` is empty and `is_fully_grown` is `False`.
Ask `mc.block_at(block)` to get them.

## Build

| I want to... | Command | Note |
| --- | --- | --- |
| Place a block in front of me | `mc.place_block(mc.position_ahead(2), block="oak_planks")` | Holds the planks, then places one. |
| Place the block in my hand | `mc.place_block(10, 64, -3)` | Give x, y, and z. |
| Place a block on any free spot near me | `mc.place_nearby("crafting_table")` | Good on bumpy ground. Gives back the position. |
| Build a pillar under myself | `mc.pillar_up(5, block="cobblestone")` | Jumps and places a block under your feet, 5 times. Needs free air above you. |
| Get the spot in front of me | `mc.position_ahead(2)` | Two blocks ahead, at your feet. Gives `(x, y, z)`. |
| Get a spot ahead, higher, or to the side | `mc.position_ahead(forward, up, right)` | `mc.position_ahead(1, 2, 0)` is one ahead and two up. Negative `right` is left. |
| Move a spot up, down or along the compass | `spot.up(2)`, `spot.north(1)` | Also `down`, `south`, `east`, `west`. Gives a new spot. |
| Move a spot the way I face | `mc.offset(spot, forward=2, right=1)` | Like `position_ahead`, but starting from `spot`. |
| Add or subtract spots | `spot + (1, 0, 2)`, `other - spot` | The difference says how far apart they are in x, y and z. |
| Measure between two spots | `spot.distance_to(other)` | Blocks, in a straight line. |
| Place many blocks at once | `mc.build(spots, block="cobblestone")` | `spots` is a list of positions in any order. Works out the order, skips full spots, and gives back how many it placed. |
| Check a spot is empty first | `if mc.block_at(spot).is_air:` | `True` when nothing is there. |
| Replace a block that is in the way | `mc.place_block(spot, block="cobblestone", replace=True)` | Mines the old block first. Also works with `mc.build(...)`. |
| Place slower, faster, or instantly | `mc.place_seconds = 0.6` | The player turns to each spot. `0` is instant and does not turn. |
| Make a block appear (creative) | `mc.create_block(spot, block="glowstone")` | Needs cheats. Costs nothing, can float. See [Build](guides/building.md). |
| Fill a whole area (creative) | `mc.fill(corner, other_corner, "stone", hollow=True)` | Needs cheats. `hollow=True` leaves air inside. |
| Build a shape (creative) | `mc.create_blocks(mc.sphere(center, 6), "glass")` | Shapes: `box`, `line`, `sphere`, `dome`, `circle`, `cylinder`, `pyramid`. |
| Clear a whole area (creative) | `mc.clear_area(corner, other_corner)` | Everything in the box becomes air. |
| Swap one kind of block (creative) | `mc.replace_blocks(corner, other_corner, "grass_block", "sand")` | Other blocks stay. |

Building rules:

- The spot must be empty and touch a block that is already there. Build from
  the bottom up.
- Your reach is about 4 blocks. When a spot is further away, your player walks
  closer first. `position_ahead` keeps counting from where you started.
- You cannot place a block where you stand. Use `position_ahead(2)` for walls.
- `mc.build` sorts the order for you.
- Use a [creative mode](glossary.md#creative-mode) world, or carry the blocks.
  In survival mode each block uses up one from your inventory.
- Ladders and torches work too. A ladder needs a wall right behind its spot.
  A torch next to a wall hangs on the wall; on the floor it stands up.
- Directions snap to north, east, south, or west. See
  [The spot in front of you](concepts/coordinates.md#the-spot-in-front-of-you).

## Inventory

| I want to... | Command | Note |
| --- | --- | --- |
| Count an item | `mc.count("oak_log")` | Gives a number. `0` if you have none. |
| Check I have enough | `mc.has("oak_planks", 4)` | Gives `True` or `False`. Leave the number out to check for at least one. |
| Hold an item in my hand | `mc.hold("diamond_pickaxe")` | `mc.hold("*_pickaxe")` takes your best pickaxe. Stops with an error if you have none. |
| Pick a hotbar slot | `mc.select_hotbar(0)` | 0 is the first slot, 8 is the last. |
| Find an item I carry | `mc.find_inventory_item("oak_log")` | A list of slots. Each slot has `["count"]`. |
| See my whole inventory | `mc.inventory()` | A dictionary with `"slots"`. |
| Craft something | `mc.craft("oak_planks")` | Uses what is in your inventory. |
| Craft more than once | `mc.craft("stick", count=2)` | `count` is how many times to craft: 2 crafts give 8 sticks. |
| See what I can craft | `mc.recipes()` | A list of nearly 400 names, such as `"chest"` and `"wooden_pickaxe"`. |
| See only some recipes | `mc.recipes("iron_*")` | Every iron item `craft` knows. `*` means "any letters". |
| See what I can craft right now | `mc.craftable_now()` | Only what your inventory has the ingredients for. |
| Close a chest or crafting table | `mc.close_screen()` | Never closes the pause menu. |
| Run a Minecraft command | `mc.command("give @s oak_planks 64")` | Like typing `/give ...` in the chat. Only works in worlds with cheats on. |
| Read Minecraft's answer to a command | `mc.command("weather clear")["answer"]` | The text Minecraft wrote in the chat, or its error message for a wrong command. |

Small recipes, such as planks, sticks, a crafting table, and torches, craft
without a table. Anything bigger needs a crafting table within 4 blocks.
`mc.craft` opens it and closes it again for you. When an ingredient is
missing but you can make it, the message ends with a tip such as
`Try mc.craft("planks") first.`

## Chests

| I want to... | Command | Note |
| --- | --- | --- |
| Open the nearest chest | `mc.open_chest()` | Within 4 blocks. Gives a list of the stacks inside. Barrels work too. |
| Open a chest I found | `mc.open_chest(chest)` | Also takes a position. |
| See what is in the open chest | `mc.chest_items()` | Each stack has `["item"]`, `["name"]`, and `["count"]`. |
| Put items in | `mc.put_in_chest("cobblestone")` | Gives back how many moved. `"*_log"` works too. |
| Put everything in | `mc.put_in_chest()` | Everything you carry, tools too. |
| Take items out | `mc.take_from_chest("*_log")` | Gives back how many moved. Leave the name out to take everything. |
| Close the chest | `mc.close_screen()` | Do this when you are done. |

## Survive

More in [Survive: eat, sleep, smelt, fight, trade](guides/survival.md).

| I want to... | Command | Note |
| --- | --- | --- |
| Eat | `mc.eat()` | Eats the best food you carry. Only works when `mc.is_hungry` is `True`. |
| Eat one kind of food | `mc.eat("bread")` | Gives back `{"item": ..., "food": ..., "health": ...}`. |
| Throw items away | `mc.drop("dirt", 5)` | Gives back how many. `mc.drop("dirt", "all")` drops every one. |
| Put on armor | `mc.equip("iron_helmet")` | `"*_chestplate"` takes your best one. A shield goes into your off-hand. |
| Sleep until morning | `mc.sleep_in_bed()` | Needs a bed within 4 blocks, and night or a thunderstorm. |
| Wait until something is true | `mc.wait_until(lambda: mc.is_hungry, timeout=60)` | Gives back `False` when the time runs out first. |
| Use an item on a block or animal | `mc.use_on(spot, "bone_meal")` | Also hoes, seeds, buckets, shears, flint and steel, and wheat for cows. |
| Know if I am alive | `mc.is_alive` | `False` after you die. |
| Come back after dying | `mc.respawn()` | Presses **Respawn**. |

## Fight

| I want to... | Command | Note |
| --- | --- | --- |
| Fight a creature | `mc.fight(zombie)` | Holds your best sword or axe and hits until it is gone. Gives back `{"won": ..., "swings": ..., "health": ..., "reason": ...}`. |
| Stop earlier | `mc.fight(zombie, min_health=10)` | Stops when your health drops to 10. The default is 6. |
| Hit once | `mc.attack_entity(cow)` | Walks closer, aims, hits, and waits until the weapon is ready. |

`fight` does not dodge or run away, and cannot use a bow. Fight one monster at
a time, with full health.

## Furnace

| I want to... | Command | Note |
| --- | --- | --- |
| Smelt or cook | `mc.smelt("raw_iron", 3)` | Uses a furnace within 4 blocks, or places the one you carry. Picks the fuel. Gives back how many results you got. |
| Choose the fuel | `mc.smelt("beef", 2, fuel="oak_planks")` | Coal, charcoal, planks, logs, and sticks burn. |
| Use a smoker or blast furnace | `mc.smelt("beef", 2, furnace="smoker")` | Twice as fast. A smoker only cooks food. |
| Look inside a furnace | `mc.open_furnace()`, then `mc.furnace_state()` | Close it with `mc.close_screen()`. |

A furnace needs about 10 seconds per item.

## Villagers and enchanting

| I want to... | Command | Note |
| --- | --- | --- |
| See a villager's trades | `mc.open_trades()` | A list. `print(trade)` shows `Trade(0: 20 wheat -> 1 emerald)`. |
| Buy something | `mc.trade("bread")` | Gives back how many items you got. |
| Do trade number 0 twice | `mc.trade(0, 2)` | Opens the nearest villager if no trading screen is open. |
| Enchant an item | `mc.enchant(1, "iron_pickaxe")` | Option 1, 2, or 3. Needs an enchanting table within 4 blocks, lapis lazuli, and levels. |
| Know my level | `mc.xp_level` | The green number above the hotbar. |

## Advancements

More in [Advancements with Python](guides/advancements.md).

| I want to... | Command | Note |
| --- | --- | --- |
| List my advancements | `mc.advancements()` | Each has `.title`, `.description`, `.done`, `.percent`, and `.tab`. |
| Check one | `mc.has_advancement("Stone Age")` | `True` or `False`. |
| Look at one | `mc.advancement("Adventuring Time")` | `.remaining` lists the steps still missing. |
| See what is left | `mc.advancements_left()` | Only the ones you do not have yet. |

The list only has what the Advancements screen (**L**) shows.

## Do things

| I want to... | Command | Note |
| --- | --- | --- |
| Mine a block I found | `mc.mine_block(block)` | Aims, then waits until the block breaks. |
| Mine the block under the crosshair | `mc.mine_block()` | Look at a block first. |
| Pick up what I mined | `mc.pick_up_items()` | Walks to the items lying on the ground near you. |
| Pick up only one kind | `mc.pick_up_items("diamond")` | Leaves everything else. `"*_log"` and a list of names work too. |
| See what lies on the ground | `mc.find_nearby_entities("item")` | A list. Each one has `.item` (`"oak_log"`) and `.count`. |
| Hit | `mc.attack()` | Like a left click. |
| Use the item in my hand | `mc.use()` | Like a right click. |
| Use my item on a block | `mc.interact_block(block)` | Like right-clicking it, for example to open a door. For chests, `mc.open_chest()` is easier. |
| Use my item on an animal | `mc.interact_entity(animal)` | Like right-clicking it. |

## Wait

| I want to... | Command | Note |
| --- | --- | --- |
| Wait a moment | `mc.wait(2)` | The number is seconds. Escape still stops the program while it waits. Use it instead of `time.sleep`. |

## Stop safely

| I want to... | What to do | Note |
| --- | --- | --- |
| Stop right now | Press **Escape** | The pause menu opens and the program stops controlling you. Clicking another window does not stop it. |
| Stop the Python program | Press **Ctrl+C** in the terminal | Only needed when Escape does not work, for example in a program that does not use `mc` while it waits. The mod lets go of the keys when Python disconnects. |
| Let go of every key | `mc.release_all()` | Use it at the end of your own stop checks. |
| Avoid a crash after a search | `if block is None:` | Check before you use what a search gave you. |
| Stop a loop that might run forever | `for step in range(10):` | Prefer a loop with a fixed number of steps. |

## When Python complains

When something goes wrong, the program stops and prints a message. In easy
mode it is short:

```text
Your program stopped. Here is what went wrong:
It happened at line 4 of main.py:
    mc.craft("stick")
MinecraftRemoteTargetError: To craft stick you need 2 planks. You have 0.
```

In the full form, read the **last line** first.

First try: `uv run minecraft-remote doctor`.

| You see | What it means | What to try |
| --- | --- | --- |
| `Stopped: the pause menu is open in Minecraft.` | You pressed Escape. In the full form: `MinecraftRemotePauseError`. | Keep `mc.resume_game()` at the start. Clicking another window does not stop the program. |
| `I could not find Minecraft at ...` | Python cannot find the game. (`MinecraftRemoteConnectionError`) | Start Minecraft with the **Fabric** profile and open a single-player world. |
| `Minecraft did not answer ...` | The game is busy, frozen, or closed. | Check the game window, then run it again. |
| `Open a single-player world before using this command` | You are on the title screen. | Open a world first. |
| `The Minecraft Remote mod in your game is too old ...` | The mod and Python are different versions. | Close Minecraft, run `uv run minecraft-remote install`, start it again. |
| `The game is still paused. ...` | `mc.resume_game()` could not close the pause menu. | Click into Minecraft, close the menu, run the program again. |
| `I only walked 1.2 of 3 blocks. ... is in the way.` | `walk_forward` was blocked. (`MinecraftRemoteNavigationError`) | Clear the way, turn, or walk a shorter distance. |
| `I only walked ... because it took too long. ...` | Walking was too slow. (`MinecraftRemoteTimeoutError`) | Clear the way or try a shorter distance. |
| `I could not find a safe way to walk to (x, y, z). ...` | `walk_to` found no safe route. (`MinecraftRemoteNavigationError`) | Walk around the obstacle yourself, or start from open ground. |
| `... I could build a way with a few blocks, but you have no dirt or cobblestone to place. ...` | `walk_to` needs blocks to climb or bridge, and you carry none. | Get some dirt or cobblestone, or walk closer yourself. |
| `... I could build a way with 5 blocks, but you only have 2. ...` | You carry too few blocks for the way. | Get more dirt or cobblestone. |
| `I tried to build a way to (x, y, z), but it did not work. ...` | Placing blocks on the way failed three times. | Read the reason in the middle. Walk around it and try again. |
| `I tried to break a way to (x, y, z), but it did not work. ...` | Breaking leaves or dirt on the way failed three times. | Read the reason in the middle. Walk around it and try again. |
| `I got stuck on the way to (x, y, z), ...` | Something stopped `walk_to` three times. | Walk around it and try again. |
| `I stopped ... blocks away from (x, y, z) because it took too long. ...` | `walk_to` ran out of time. (`MinecraftRemoteTimeoutError`) | Walk closer first, or pass `timeout=60`. |
| `I could not aim at the block at (x, y, z). ...` | The block is hidden or too far. (`MinecraftRemoteTargetError`) | `mc.walk_to(block)` first, and check nothing is in the way. |
| `You are not looking at a block. ...` | `mc.mine_block()` with nothing under the crosshair. | Look at a block, or pass the block: `mc.mine_block(block)`. |
| `Breaking the block at (x, y, z) took too long. ...` | Mining took more than 10 seconds. | `mc.hold("*_pickaxe")` first. |
| `You are not holding a block ...` | `place_block` needs a block in your hand. | Add `block="oak_planks"`. |
| `... would float ...` | A new block must touch an existing one. | Build from the bottom up. |
| `There is already a block at ...` | The spot is not empty. | Pick an empty spot. |
| `... is too far away. Walk closer first.` | The spot is too high, or your player found no way to walk closer. | Build lower, or clear the way. |
| `Is something standing there, maybe you?` | You or an animal is in the spot. | Do not build where you stand. |
| `You have no ... in your inventory.` | `hold` or `place_block` found none. | Use a creative world, or check with `mc.has(...)`. |
| `You have nothing matching *_pickaxe in your inventory.` | A name with `*` matched nothing you carry. | Check with `mc.count("*_pickaxe")` first. |
| `I placed 5 blocks, but 2 could not be placed. The first problem: ...` | `mc.build` could not reach or attach some spots. | Read the problem after the colon. Stand closer, or add a block for them to touch. |
| `To craft stick you need 2 planks. You have 0.` | `mc.craft` is missing an ingredient. | Get or craft the ingredient first. |
| `Crafting chest needs a crafting table. ...` | Big recipes need a crafting table. | Place one within 4 blocks. |
| `To craft stick you need 2 planks. You have 0. Try mc.craft("planks") first.` | You can make the missing ingredient. | Run the line in the tip first. |
| `You died. Call mc.respawn() to go on.` | Your player died. | Call `mc.respawn()`. |
| `You are not hungry: your food bar is full (20 of 20). ...` | You cannot eat with a full food bar. | Check `mc.is_hungry` first. |
| `You can only sleep at night or during a thunderstorm. ...` | It is day. | Wait for night. |
| `To buy emerald you need 20 wheat. You have 5.` | You cannot pay for the trade. | Collect more first. |
| `Enchanting option 1 needs 1 lapis lazuli. You have 0.` | No lapis lazuli. | Get some lapis first. |
| `There is no chest within 4 blocks. ...` | `mc.open_chest()` found no chest. | Walk to the chest first. |
| `No chest is open. ...` | `put_in_chest` or `take_from_chest` with no chest open. | Call `mc.open_chest()` first. |
| `I do not know a recipe for "stik". Did you mean "stick"? ...` | The name is misspelled, or `craft` does not know it. | Check the spelling, or print `mc.recipes()`. |
| `walk_to() got None instead of a block` | A search found nothing. | Add an `if block is None:` check. |
| `AttributeError: 'NoneType' object has no attribute ...` | A search found nothing, and you used the result anyway. | Add an `if block is None:` check. |
| `ModuleNotFoundError: No module named 'minecraft_remote'` | You used `python main.py`, or are in the wrong folder. | Use `uv run main.py` inside your project folder. |
| `NameError` | Python does not know a name. | Check the spelling, and that you made the variable first. |
| `IndentationError` | The spaces at the start of a line are wrong. | Line the code up with the lines around it. |
| `SyntaxError` | Python cannot read a line. | Look for a missing bracket, quote, or colon. |

All the `MinecraftRemote...` errors can be caught together with
`MinecraftRemoteError`. More help is in [Troubleshooting](troubleshooting.md)
and [Words to know](glossary.md).
