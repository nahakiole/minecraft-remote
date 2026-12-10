# Project ideas

These are bigger projects than the [challenges](challenges.md). There is no
solution to copy. Each idea tells you what the program could do, which pieces
you need, a small first step, and ways to make it better when the first
version works.

Big programs are built in small steps. Get the first step working, run it,
then add one thing at a time.

!!! warning "Practice world and the stop button"

    Try every project in a single-player practice world. Press **Escape** in
    Minecraft to stop a program. Wait with `mc.wait(...)` rather than
    `time.sleep(...)`, so Escape also stops a program that is only waiting.
    Give every loop a limit, such as `range(20)`, so your program always
    ends.

!!! info "What Minecraft Remote cannot do (yet)"

    Some ideas run into things the Python commands cannot do. There is no
    command for reading signs, shooting a bow, fishing, brewing, taming, or
    riding, and programs cannot plan long journeys. Plan around these, or do
    that part by hand.

    Many things do work: crafting with `mc.craft(...)`, chests with
    `mc.open_chest()`, eating with `mc.eat()`, dropping items with
    `mc.drop(...)`, armor with `mc.equip(...)`, smelting, sleeping,
    fighting, trading, and enchanting (see
    [Survive](../guides/survival.md)), checking advancements, reading the
    time and the weather (`mc.clock`, `mc.is_day`, `mc.is_raining`),
    noticing when you sneak (`mc.is_sneaking`), reading the chat with
    `mc.read_chat()`, asking a question with `mc.ask(...)`, and reading
    Minecraft's answer to a command in `mc.command(...)["answer"]`.

## Lumberjack helper

Your player finds the nearest tree, chops every log it can reach, picks up
the logs, and moves on to the next tree. At the end it reports how many logs
it collected.

**Pieces you need:**

- Finding and walking: [lesson 4](04-find-a-tree.md)
- Chopping with `try`/`except`: [lesson 5](05-chop-a-tree.md)
- Counting what you have: [lesson 9](09-what-do-i-have.md)
- [Mine blocks](../guides/mining.md)

**Start small:** chop one whole tree, then chat
`mc.count("*_log")` before and after.

**Make it better:**

- Hold the best axe you have before chopping: `mc.hold("*_axe")` picks it.
- At the end, turn the logs into planks with `mc.craft("planks", count=...)`.
- Visit up to three trees, using a list of logs that are far apart.
- Stop when you have collected a target number, such as 20 logs.
- Logs high up are out of reach. Place a block to stand on, or skip them.

## House builder

The program builds a small house in front of you: a floor, four walls, and a
gap for a doorway.

**Pieces you need:**

- Placing blocks and the placing rules: [lesson 7](07-build-a-tower.md)
- Walls with nested loops: [lesson 8](08-build-a-wall.md)
- The 5 by 5 floor: [challenge 13](challenges.md#13-a-5-by-5-floor)

**Start small:** build one wall with a two-block gap in the middle for the
door. Use an `if` inside the loop to skip the door spots.

**Make it better:**

- Work out all the positions first, then walk around the house to build
  each wall, because one spot cannot reach every wall. `mc.build(spots,
  block=...)` builds one wall's list of spots in one go.
- Use a different block for the corners.
- Leave gaps for windows and fill them with glass.
- A roof is the hardest part: every roof block must touch another block.
  `mc.build` works out the order for you, but every roof spot still has to
  be within reach.
- Add a door: craft one with `mc.craft("oak_door")` and place it in the
  doorway.

## Garden fence builder

The program builds a fence around a rectangle of any size, with a gate gap,
so animals cannot wander off.

**Pieces you need:**

- [Challenge 12: Fence around you](challenges.md#12-fence-around-you)
- [Lesson 8](08-build-a-wall.md) for constants such as `WIDTH` and `LENGTH`
- [Movement and looking](../guides/movement-looking.md)

**Start small:** build one straight line of 6 fence posts beside you, then
walk along it and build 6 more.

**Make it better:**

- Ask for `WIDTH` and `LENGTH` at the top, and check you have enough fence
  with `mc.has(...)`.
- Walk around the rectangle, turning right at each corner, building one side
  at a time.
- Put a fence gate in the gap.

## Mine-shaft digger

The program digs a tunnel 2 blocks high, many blocks long, and chats when it
finds ore on the way.

**Pieces you need:**

- [Challenge 18: Tunnel entrance](challenges.md#18-tunnel-entrance)
- [Challenge 19: Ore radar](challenges.md#19-ore-radar)
- [Mine blocks](../guides/mining.md)
- [Keep your programs safe](../guides/safe-automation.md)

**Start small:** a tunnel 5 blocks long. Stop if a block will not break.

**Make it better:**

- Hold your best pickaxe with `mc.hold("*_pickaxe")`, and stop when you run
  out of pickaxes.
- After every few steps, search for ore within 4 blocks and chat about it.
- Torches are blocks too. `mc.place_block(spot, block="torch")` on the
  tunnel floor makes a standing torch, and at a spot next to the tunnel wall
  a wall torch. Check with `mc.block_at(spot).name`. If you mined coal, make
  more with `mc.craft("torch")`.
- Stop if your health drops, using the [health
  watcher](challenges.md#24-health-watcher) idea.

!!! warning "Digging is risky"

    Digging can open into lava, water, or a big drop. Never dig straight
    down. Keep the tunnel short and watch the game while it runs.

## Treasure radar

The program scans for valuable blocks, such as diamond or gold ore, and keeps
telling you which way to walk and how far it is, until you are standing next
to it.

**Pieces you need:**

- [Challenge 19: Ore radar](challenges.md#19-ore-radar)
- [Challenge 20: Hot and cold](challenges.md#20-hot-and-cold)
- [Observe the world](../guides/observing-world.md)
- [Find diamonds example](../examples/find-diamonds.md)

**Start small:** search once for `"diamond_ore"` within 16 blocks and chat
the direction.

**Make it better:**

- Check again every two seconds with `mc.wait(2)`, for at most a minute.
- Search for a list of treasures and say which one was found.
- Say "above you" or "below you" when the difference in Y is large.

## Shepherd

The program counts the sheep nearby, walks to each one in turn, and reports
how many it visited.

**Pieces you need:**

- Counting animals: [lesson 6](06-animal-spotter.md)
- [Challenge 22: Follow the sheep](challenges.md#22-follow-the-sheep)
- [Hunt cows example](../examples/hunt-cows.md)

**Start small:** count the sheep and walk to the nearest one.

**Make it better:**

- Visit up to five sheep. Search again before each visit, because sheep
  move.
- Hold wheat, so the sheep follow you, then walk back to where you started.
- Count sheep inside your garden fence and outside it, using their X and Z.

## Pixel-art printer

The program reads a picture made of strings, such as a heart or a creeper
face, and builds it on a wall using a dictionary of letters to blocks.

**Pieces you need:**

- [Challenge 15: Pixel-art smiley](challenges.md#15-pixel-art-smiley)
- [Challenge 16: Your initials](challenges.md#16-your-initials-in-blocks)
- Dictionaries: [lesson 6](06-animal-spotter.md)

**Start small:** a 5 by 5 picture with two colors.

**Make it better:**

- More colors: add more letters to the dictionary.
- Count how many of each block the picture needs, and check with
  `mc.has(...)` before building.
- Pictures wider than about 7 blocks are out of reach. Build them in strips,
  walking sideways between strips, and work out all positions first.
- Let a space in the picture mean "no block". Remember that a block above a
  gap must still touch something.

## Maze walker

Build a small maze by hand. The program walks through it by checking what is
in front of it and turning when a wall is in the way.

**Pieces you need:**

- Turning and walking: [lesson 2](02-walk-a-square.md)
- What is in front: [lesson 3](03-what-am-i-looking-at.md)
- [Movement and looking](../guides/movement-looking.md)

**Start small:** check whether the spot in front of you is free.
`mc.block_at(mc.position_ahead(1)).is_air` is `True` when nothing is there.
If it is `False`, there is a wall ahead, so turn right. Otherwise walk
forward one block. Do at most 20 steps.

**Make it better:**

- The "right-hand rule": keep a wall on your right, and you will get out of
  many mazes. Check the spot to your right with
  `mc.position_ahead(0, right=1)`.
- `mc.walk_forward(1)` moves exactly one block, so paths one block wide
  work. Paths two blocks wide are more forgiving while you test.
- Put a gold block at the exit, and stop when you find it.

## Bridge builder

The program builds a bridge across a gap, such as a river or a ravine, one
block at a time, walking onto each new block.

**Pieces you need:**

- [Challenge 17: Gap-filling path](challenges.md#17-gap-filling-path)
- Placing rules: [lesson 7](07-build-a-tower.md)
- [Keep your programs safe](../guides/safe-automation.md)

**Start small:** a bridge 5 blocks long over a shallow ditch.

`mc.walk_to(...)` builds a bridge over a gap of up to 3 blocks by itself
(see [Smart walking](../guides/movement-looking.md#smart-walking-break-dig-and-build-on-the-way)).
This project builds longer bridges, with your own block choice and your own
rules.

**Make it better:**

- Add railings: a block on each side of every bridge block, one level up.
- Stop when there is ground ahead again: `mc.block_at(spot).is_air` is
  `False` for the spot one ahead and one down.
- Check you have enough blocks before you start.

!!! warning "Falling"

    A small step too far, or a push from an animal, and the player falls off
    the edge. Practice over water or a shallow ditch, never over lava.

## Simon says

The program chats an instruction, such as "Simon says: look at a tree" or
"Simon says: walk 5 blocks north". After a few seconds it checks whether you
did it, using your position or what you are looking at, and keeps score.

**Pieces you need:**

- Reading the crosshair: [lesson 3](03-what-am-i-looking-at.md)
- Lists: [lesson 9](09-what-do-i-have.md)
- `random` and `time`: [challenge 20](challenges.md#20-hot-and-cold)

**Start small:** one round. Chat "Look at some grass", wait 5 seconds with
`mc.wait(5)`, then check `mc.looking_at["name"]`.

**Make it better:**

- A list of instructions, picked with `random.choice(...)`.
- Instructions that check position, such as "move 5 blocks away".
- Sometimes leave out "Simon says", and check that the player did **not**
  move.
- Add a round where the player must type the answer:
  `mc.ask("Simon says: what is 7 times 6?")`, and compare it with `"42"`.

## Tour guide

You save a few places in your world as coordinates. The program walks you
from one to the next and chats a fact about each place when it arrives.

**Pieces you need:**

- [Coordinates](../concepts/coordinates.md)
- `walk_to(x, y, z)`: [lesson 4](04-find-a-tree.md)
- Lists and dictionaries: [lesson 6](06-animal-spotter.md),
  [lesson 9](09-what-do-i-have.md)
- [Patrol example](../examples/patrol.md)

**Start small:** two places, stored as `(x, y, z)` numbers. Walk to the first
and chat its name.

**Make it better:**

- A list of dictionaries, each with a name, a position, and a fact.
- Look around at each stop with `turn_right`.
- Catch navigation errors, so a blocked path skips to the next stop.
- Places far apart can take a long time or fail. Keep stops within about 30
  blocks of each other.

## Speed builder

The program builds something, such as a wall or a tower, and times itself.
Then you build the same thing by hand and compare.

**Pieces you need:**

- [Lesson 7](07-build-a-tower.md) and [lesson 8](08-build-a-wall.md)
- `time.monotonic()`: [challenge 22](challenges.md#22-follow-the-sheep)

**Start small:** store `start = time.monotonic()` before building and chat
`round(time.monotonic() - start, 1)` seconds afterward.

**Make it better:**

- Time each row and print the times.
- Try building with different orders, such as row by row or column by
  column. Which is faster? Then try `mc.build(spots, block=...)` with the
  same spots.
- Keep a best time in a variable and chat "new record" when it is beaten.
  Remember that the variable starts fresh each time the program runs.

## Night watch

The program stands guard. For a few minutes it scans for monsters, and when
one comes close it chats a warning with the monster's name and direction.

**Pieces you need:**

- [Challenge 21: Creature census](challenges.md#21-creature-census)
- [Challenge 19: Ore radar](challenges.md#19-ore-radar) for the direction
- [Observe the world](../guides/observing-world.md)

**Start small:** scan once and chat the name of the nearest monster, if
there is one.

**Make it better:**

- Check every 2 seconds with `mc.wait(2)`, for at most 5 minutes.
- Turn to look at the monster with `mc.look_at(...)`.
- Only warn about the same monster once.
- Start the watch when night falls: wait in a loop with a limit until
  `mc.is_day` is `False`, then chat "The night watch begins". End the watch
  when `mc.is_day` is `True` again, or after a time limit.

## Farm inspector

The program walks along a field, counts the crops it can find, and tells you
how many of each kind there are.

**Pieces you need:**

- Finding blocks: [lesson 4](04-find-a-tree.md)
- [Observe the world](../guides/observing-world.md)
- Counting with dictionaries: [lesson 6](06-animal-spotter.md)

**Start small:** count the `"wheat"` blocks within 8 blocks.

**Make it better:**

- Count several crops, such as wheat, carrots, and potatoes, with a list of
  names.
- A search gives block names only. Ask `mc.block_at(crop).is_fully_grown`
  for each crop to tell ripe wheat from young wheat, like
  [challenge 30](challenges.md#30-harvest-checker).
- Break only the ripe crops with `mine_block` and count the wheat you picked
  up with `mc.count("wheat")`.
- Turn the wheat into bread with `mc.craft("bread")`. It needs a crafting
  table close by.
- Replanting needs `interact_block` with seeds in your hand. Try it on one
  block first.

## Toolsmith

The program checks what you carry and crafts the best set of tools it can: a
pickaxe, an axe, a shovel, and a sword, from diamond if you have enough, then
iron, then stone, then wood.

**Pieces you need:**

- `mc.craft` and `mc.recipes`: [Inventory and crafting](../guides/inventory-crafting.md#craft-something)
- [Challenge 29: From tree to tool](challenges.md#29-from-tree-to-tool)
- `if`/`elif`: [lesson 9](09-what-do-i-have.md)

**Start small:** craft sticks, then one wooden pickaxe next to a crafting
table, and hold it.

**Make it better:**

- Count the materials first with `mc.count(...)`: a pickaxe needs 3 of the
  material and 2 sticks, a sword needs 2 and 1 stick.
- Use a list of materials, best first, and a loop with `break` to pick the
  first one you have enough of. Remember the recipes name them `"iron"`,
  `"stone"`, and `"wooden"` (`"iron_pickaxe"`), while the items you count
  are `"iron_ingot"`, `"cobblestone"`, and `"*_planks"`.
- Catch `MinecraftRemoteTargetError` so one missing ingredient does not stop
  the whole program, and chat what was missing.
- Finish with `mc.hold("*_pickaxe")`, which picks the best pickaxe you have.

## Tree farm round

Plant a row of saplings with gaps between them. When the trees have grown,
the program visits each one: it chops the logs it can reach, collects what
fell, and plants a new sapling where the tree stood.

**Pieces you need:**

- [Challenge 34: Whole-tree lumberjack](challenges.md#34-whole-tree-lumberjack)
- Helpers: `mc.nearest_block`, `mc.mine_block`, `mc.pick_up_items`,
  `mc.block_at`, `mc.place_block`
- [Mine blocks](../guides/mining.md)

**Start small:** chop one tree and remember the position of its lowest log
before you mine it. When the log is gone, `mc.block_at(spot).is_air` is
`True`, and `mc.place_block(spot, block="oak_sapling")` plants a sapling
there. Try this on one tree first, and check it with `mc.block_at(spot).name`.

**Make it better:**

- Keep a list of tree spots, and visit them in order.
- Saplings only drop from leaves sometimes, and leaves disappear slowly
  after the logs are gone. Wait a little, run `mc.pick_up_items()` again,
  and count your saplings with `mc.count("*_sapling")` before planting.
- Leaves often hide the top logs. Skip them and count how many logs you
  left behind.

**Stretch:** hold bone meal and use it on the new sapling with
`mc.interact_block(spot)`, which uses the item in your hand on a block, like
a right-click. Count how many tries it takes until `mc.block_at(spot).name`
ends with `"_log"`.

## Blueprint builder

You draw a house from above as a list of strings, like a map. `#` is a wall,
`.` is floor, and `D` is a doorway. The program turns the map into
positions and builds the walls a few blocks high.

**Pieces you need:**

- [Challenge 15: Pixel-art smiley](challenges.md#15-pixel-art-smiley) for
  reading a list of strings
- [Challenge 38: Tiny hut](challenges.md#38-tiny-hut)
- Helpers: `mc.position_ahead`, `mc.build`, `mc.has`

**Start small:** a 5 by 5 map with a door. Each row of the map is a number of
blocks ahead, and each letter is a number of blocks to the right. Make a list
of positions for every `#`, for `up` 0, 1, and 2, then call `mc.build` once.

**Make it better:**

- Count the `#` letters first and check you have enough blocks.
- Add `W` for a window: glass at `up=1`, wall blocks above and below.
- Bigger maps are out of reach from one spot. Work out all positions first,
  then build them in strips and walk between strips, like
  [challenge 13](challenges.md#13-a-5-by-5-floor).

**Stretch:** a list of maps, one per floor, so the program can build a house
with two floors. In a world with cheats on,
`mc.command("setblock " + str(x) + " " + str(y) + " " + str(z) + " stone")`
places a block at any position without a reach limit, so large blueprints
work too. It replaces whatever was there.

## Checkpoint treasure hunt

You set up a treasure hunt for a friend. Place a few gold blocks around your
world by hand. The program finds them and guides your friend, playing at
your computer, from one gold block to the next with "warmer" and "colder".

**Pieces you need:**

- [Challenge 20: Hot and cold](challenges.md#20-hot-and-cold)
- [Challenge 19: Ore radar](challenges.md#19-ore-radar) for directions
- Helpers: `mc.find_nearby_blocks`, `mc.player_position`, `mc.wait`

**Start small:** find the gold blocks within 16 blocks with
`mc.find_nearby_blocks("gold_block", radius=16)` and chat how many there are.
Then guide the player to the nearest one, checking once a second for at most
two minutes.

**Make it better:**

- Visit the gold blocks one after another. Save the list at the start, and
  count a checkpoint as found when the player is within 2 blocks of it.
- Chat "above you" or "below you" when the checkpoint is at another height.
- Time the whole hunt with `time.monotonic()`.

**Stretch:** let a different block mark the finish, such as a diamond block,
and only reveal it after every gold block was found.

## Obstacle course timer

Build a parkour or obstacle course by hand, with a gold block at the start and
a diamond block at the finish. The program times your run.

**Pieces you need:**

- [Challenge 33: Walk or sprint?](challenges.md#33-walk-or-sprint) for
  `time.monotonic()`
- [Speed builder](#speed-builder) for keeping a best time
- Helpers: `mc.block_at`, `mc.position_ahead`, `mc.wait`

**Start small:** check once every half second what you are standing on:
`mc.block_at(mc.position_ahead(0, up=-1)).name`. Start the clock when you
step off the gold block, and stop it when you stand on the diamond block.
Give up after three minutes.

**Make it better:**

- Add checkpoints made of a third block, and chat the time at each one.
- Chat "Fell off" when your Y drops below the course, and start again.
- Let the program run several attempts in a row and keep the best time.

**Stretch:** save the best times in a text file with Python's `open(...)`,
so the record is still there the next time you run the program.

## Robot butler

You write a shopping list in your program, such as 2 torches, a chest, and
a stone pickaxe. The butler checks what it can make, crafts it, and reports
what was missing.

**Pieces you need:**

- [Challenge 40: Wooden toolkit](challenges.md#40-wooden-toolkit)
- [Challenge 36: Instant camp](challenges.md#36-instant-camp)
- Helpers: `mc.craft`, `mc.recipes`, `mc.count`, `mc.place_nearby`
- [Inventory and crafting](../guides/inventory-crafting.md#craft-something)

**Start small:** a dictionary of orders, such as `{"torch": 1, "chest": 1}`,
where each number is how many times to craft. Loop over it, call
`mc.craft(item, count=...)` inside `try`/`except
MinecraftRemoteTargetError`, and chat each result.

**Make it better:**

- Check every order is in `mc.recipes()` before crafting, and chat a polite
  "I do not know how to make that".
- If no crafting table is within 4 blocks, craft one and place it with
  `mc.place_nearby("crafting_table")`.
- When an order fails because planks or sticks are missing, craft those
  first and try again once.

**Stretch:** take orders in the chat. `mc.ask("What should I make?")` gives
back what you typed, such as `"torch"`. Ask in a loop with a limit, such as
five orders, and stop early when the answer is `"done"` or `None`. Check each
answer is in `mc.recipes()` before you craft it.

## Animal survey

The program watches the animals around you for ten minutes and writes what
it sees into a CSV file, a simple table that any spreadsheet program can
open.

**Pieces you need:**

- [Challenge 41: Zoo keeper](challenges.md#41-zoo-keeper)
- Helpers: `mc.find_animals`, `mc.wait`
- Python's `csv` module, which writes tables

**Start small:** once, write one row per animal with its name, X, Y, Z, and
distance. `import csv`, then open the file with
`open("animals.csv", "w", newline="")`, make a writer with
`csv.writer(file)`, and add rows with `writer.writerow([...])`. Open the
file in a spreadsheet program to check it.

**Make it better:**

- Survey once a minute, for ten minutes, and add a column with the minute.
- Write a first row with the column names.
- After the survey, count each kind of animal per minute.

**Stretch:** make a chart of the counts in your spreadsheet program. Which
animal is most common? Do the animals wander away from you over time?

## Maze maker

The [maze walker](#maze-walker) needs a maze. This program builds one from a
map made of strings, so you can change the maze by changing the text.

**Pieces you need:**

- [Blueprint builder](#blueprint-builder)
- [Challenge 37: Checkerboard rug](challenges.md#37-checkerboard-rug) for
  rows and columns
- Helpers: `mc.position_ahead`, `mc.build`, `mc.command` (cheats only)

**Start small:** a tiny maze, 5 by 5, with walls 2 blocks high. Work out
all the positions before building, and build it in parts if it is out of
reach.

**Make it better:**

- Paths one block wide work with `mc.walk_forward(1)`; two blocks wide is
  more forgiving while you test.
- Put a gold block at the exit, so the maze walker knows when it is done.
- Pick the maze at random from a list of maps.

**Stretch:** in a world with cheats on, build a big maze with `setblock`
commands through `mc.command(...)`, which have no reach limit, and let the
maze walker try to solve it.

## Day-and-night routine

Your player has a daily routine: work in the morning, walk home in the
evening, and stay inside at night. The program reads Minecraft's clock to
know what to do.

**Pieces you need:**

- [Challenge 50: Sunset alarm](challenges.md#50-sunset-alarm) for waiting
  on the time
- [Tour guide](#tour-guide) for walking between saved places
- Helpers: `mc.time_of_day`, `mc.clock`, `mc.is_day`, `mc.walk_to`,
  `mc.wait`

**Start small:** check the time once a minute with `mc.wait(60)`, for at
most 20 minutes, which is one Minecraft day. Chat `mc.clock` each time.
Chat "Good morning" when `mc.time_of_day` is below 1000, "Lunch time" when it
is between 5000 and 7000, and "Time to go home" when it is between 11000 and
12000.

**Make it better:**

- Save two places, work and home, and walk between them at the right times.
- Do a job at work, such as checking the wheat with
  [challenge 43](challenges.md#43-the-ripest-wheat).
- Check the weather too: stay home when `mc.is_thundering` is `True`.
- In a world with cheats on, start with `mc.command("time set 0")`, which is
  sunrise, so you do not have to wait for morning.

**Stretch:** at night, stand next to a bed and call `mc.sleep_in_bed()`.
It sleeps until morning. When sleeping is not allowed, for example when
monsters are close, it stops with a message that says why. Catch that with
`try`/`except` and walk home instead. See
[challenge 62: Good night](challenges.md#62-good-night).

## Quiz show

The program asks you questions in the chat, you type the answers, and it
keeps score. The questions can be about Minecraft, maths, or your own world.

**Pieces you need:**

- [Challenge 49: Quiz master](challenges.md#49-quiz-master)
- Lists and dictionaries: [lesson 6](06-animal-spotter.md),
  [lesson 9](09-what-do-i-have.md)
- Helpers: `mc.ask`, `mc.chat`, `mc.looking_at`

**Start small:** one question with `mc.ask(...)`. Compare the answer with
the right one, after `.strip().lower()`, and chat "Right" or "Wrong".

**Make it better:**

- A list of questions, asked in a random order with `random.shuffle(...)`.
- Questions about the world around you: "How many cows are near you?" and
  check the answer against `len(mc.find_nearby_entities("cow"))`.
- A prize: in a world with cheats on, give a diamond for every right answer
  with `mc.command("give @s diamond 1")`.

## Path recorder

You walk a path by hand and sneak at the spots you want to remember. The
program records those spots, and afterwards walks the path back by itself.

**Pieces you need:**

- [Challenge 53: Sneak detector](challenges.md#53-sneak-detector)
- [Tour guide](#tour-guide) for walking to saved places
- Helpers: `mc.is_sneaking`, `mc.position_ahead`, `mc.walk_to`, `mc.wait`

**Start small:** for 30 seconds, check `mc.is_sneaking` twice a second. When
you sneak, save `mc.position_ahead(0)`, the block you stand in, and chat
"Saved". Do not save the same spot twice in a row.

**Make it better:**

- After recording, walk to every saved spot in order with `mc.walk_to(...)`.
- Walk the path backwards with `reversed(spots)`.
- Save the spots in a text file with `open(...)`, so the path is still there
  the next time.

## Storage keeper

The program empties your pockets into a chest after a mining or chopping
trip, keeps your tools, and reports what it stored.

**Pieces you need:**

- [Challenge 51: Treasure chest](challenges.md#51-treasure-chest)
- [Inventory and crafting](../guides/inventory-crafting.md#use-a-chest)
- Helpers: `mc.open_chest`, `mc.put_in_chest`, `mc.chest_items`,
  `mc.close_screen`

**Start small:** open the nearest chest, put all your cobblestone in, and
chat how many moved.

**Make it better:**

- A list of things to store, such as `["cobblestone", "dirt", "*_log"]`, and
  a count for each.
- Count every kind of item in the chest afterwards with `mc.chest_items()`
  and a dictionary.
- Use two chests a few blocks apart, one for blocks and one for everything
  else. Find them with `mc.find_nearby_blocks("chest")`, and walk between
  them. (Two chests right next to each other join into one big chest.)

## Advancement hunter

Your program earns three advancements in a row, from a fresh start with an
empty inventory: **Stone Age** (mine stone with a pickaxe), **Getting an
Upgrade** (craft a stone pickaxe), and **Acquire Hardware** (smelt an iron
ingot). After each step it prints what it has earned so far.

**Pieces you need:**

- [Challenge 40: Wooden toolkit](challenges.md#40-wooden-toolkit) for
  crafting the first tools
- [Lumberjack helper](#lumberjack-helper) for collecting logs
- [Mine blocks](../guides/mining.md) and
  [Smelt and cook](../guides/survival.md#smelt-and-cook)
- [Advancements with Python](../guides/advancements.md)
- Helpers: `mc.craft`, `mc.nearest_block`, `mc.walk_to`, `mc.mine_block`,
  `mc.pick_up_items`, `mc.place_nearby`, `mc.smelt`, `mc.has_advancement`

**Start small:** a program that only prints your progress. Run it before and
after each step you do by hand:

```python
from minecraft_remote.easy import mc

GOALS = ["Minecraft", "Stone Age", "Getting an Upgrade", "Acquire Hardware"]

for goal in GOALS:
    if mc.has_advancement(goal):
        print("[x]", goal)
    else:
        print("[ ]", goal, "-", mc.advancement(goal).description)
```

Then add the steps one at a time, and run the program after each one:

1. Chop a few logs and craft planks, sticks, a crafting table, and a wooden
   pickaxe. The crafting table earns "Minecraft".
2. Find stone with `mc.nearest_block("stone")`, walk there, hold the
   pickaxe, and mine it. Mine at least 11 stone: 3 for the stone pickaxe
   and 8 for a furnace. Collect it with `mc.pick_up_items()`.
3. Craft a stone pickaxe and a furnace.
4. Find iron ore with `mc.nearest_block("iron_ore")`, mine it with the
   stone pickaxe, and pick up the raw iron.
5. `mc.smelt("raw_iron")`. It places your furnace and burns planks when you
   have no coal.

**Make it better:**

- Skip steps you have already done: `if not mc.has_advancement("Stone Age"):`.
- Print the time each step took, with `time.monotonic()`.
- When there is no iron ore within 16 blocks, say so and stop, instead of
  failing.
- Keep going: craft a bucket and an iron pickaxe ("Isn't It Iron Pick"),
  then iron armor ("Suit Up").

**Stretch:** pick the next goal from the
[advancement tables](../guides/advancements.md#which-advancements-can-a-program-earn)
and add it to `GOALS`. "Sweet Dreams", "What a Deal!", and "Enchanter" all
worked in a real game with a program.
