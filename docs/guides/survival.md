# Survive: eat, sleep, smelt, fight, trade

After reading this page, your program can look after your player in
[survival mode](../glossary.md#survival-mode): eat when hungry, throw away
junk, put on armor, smelt iron, sleep through the night, fight, trade with
villagers, enchant tools, and use items on blocks and animals. It also shows
what happens when your player dies, and how a program can bring them back.

Every script on this page uses easy mode, like the
[lessons](../tutorials/index.md). Each helper waits for Minecraft to finish
before your program goes on, and each one has a time limit, so your program
never hangs for ever.

!!! warning "Practice world first"

    Try these helpers in a single-player practice world, not in a world you
    care about. Fighting, lava, and fire can hurt you, and you can lose your
    things when you die. Press **Escape** in Minecraft to stop a program at
    any time.

## Which difficulty?

The difficulty (Options, **Difficulty**) changes what you can test:

| Difficulty | Good for | Watch out |
| --- | --- | --- |
| **Peaceful** | Smelting, sleeping, trading, enchanting, farming, fighting animals | No monsters at all. Your food bar never goes down, so `mc.eat()` usually says you are not hungry. |
| **Easy** | Eating, fighting monsters, the advancement Monster Hunter | Monsters hit you. Night is dangerous. Start the fight helpers with full health. |

Creative mode is good for building, but not for this page: you never get
hungry and cannot be hurt, so `mc.eat()` refuses with a message.

## How are you doing?

These short helpers ask Minecraft about your player. Each one asks again, so
the answer is always fresh.

| Helper | Gives | Example |
| --- | --- | --- |
| `mc.health` | Your health. `20` is full (ten hearts), `0` is dead. | `17.0` |
| `mc.food` | Your food bar. `20` is full. | `14` |
| `mc.is_hungry` | `True` when the food bar is not full, so you can eat. | `True` |
| `mc.is_alive` | `False` after you die, until you respawn. | `True` |
| `mc.xp_level` | Your experience level, the green number above the hotbar. | `5` |
| `mc.is_in_water`, `mc.is_in_lava`, `mc.is_on_fire` | `True` or `False`. | `False` |
| `mc.dimension` | `"overworld"`, `"the_nether"`, or `"the_end"`. | `"overworld"` |

```python
from minecraft_remote.easy import mc

mc.chat("Health:", mc.health, "Food:", mc.food, "Level:", mc.xp_level)
if mc.is_on_fire:
    mc.chat("You are burning. Find water")
```

[Observe the world](observing-world.md#your-health-food-and-surroundings)
has more of these, such as the biome and the light level.

## Eat

`mc.eat()` eats the best food you carry. `mc.eat("bread")` eats bread.

```python
from minecraft_remote.easy import mc

mc.resume_game()
if mc.is_hungry:
    result = mc.eat()
    mc.chat("I ate", result["item"], "- my food bar is now", result["food"])
else:
    mc.chat("Not hungry. Food bar:", mc.food)
```

- `eat` gives back a dictionary: `"item"` is what you ate, `"food"` your
  food bar afterwards, and `"health"` your health.
- Without a name, it picks the smallest food that fills your bar, so nothing
  is wasted. It leaves risky food alone (rotten flesh, spider eyes, raw
  chicken, poisonous potatoes) and precious food (golden apples, golden
  carrots). To eat those anyway, name them: `mc.eat("rotten_flesh")`.
- Minecraft only lets you eat when your food bar is not full. A full bar
  stops the program with a message. Check `mc.is_hungry` first, as above.
- Do not stand right in front of a block or an animal while you eat. A
  right-click on them can open or use them instead.

In the game, cooked beef raised the food bar from 0 to 8, and bread from 8
to 13.

## Throw things away

`mc.drop("name", count)` throws items out of your inventory onto the ground.
It gives back how many it dropped.

```python
from minecraft_remote.easy import mc

JUNK = ["dirt", "gravel", "rotten_flesh"]

mc.resume_game()
for item in JUNK:
    if mc.has(item):
        dropped = mc.drop(item, "all")
        mc.chat("Dropped", dropped, item)
```

- `mc.drop("cobblestone")` drops one, `mc.drop("cobblestone", 2)` drops two,
  and `mc.drop("cobblestone", "all")` drops every one you have.
- `*` works here too: `mc.drop("*_seeds", "all")`.
- The items land in front of you. If you walk over them, you pick them up
  again.

## Put on armor

`mc.equip("name")` puts on a helmet, chestplate, leggings, boots, an elytra,
a carved pumpkin, a shield, or a totem of undying.

```python
from minecraft_remote.easy import mc

ARMOR = ["*_helmet", "*_chestplate", "*_leggings", "*_boots", "shield"]

mc.resume_game()
for piece in ARMOR:
    if mc.has(piece):
        result = mc.equip(piece)
        mc.chat("Wearing", result["item"], "on", result["slot"])
```

- `equip` gives back the item and where it went: `"head"`, `"chest"`,
  `"legs"`, `"feet"`, or `"off-hand"`. A shield and a totem go into your
  off-hand, the slot for your other hand.
- `"*_chestplate"` picks the best chestplate you carry, like `hold` does.
- Something you already wear in that spot goes back into your inventory.

You can craft armor with `mc.craft(...)`: try `print(mc.recipes("iron_*"))`.

## Smelt and cook

A furnace turns raw iron into iron ingots, raw beef into cooked beef, and
sand into glass. `mc.smelt("name", count)` does every step: it finds a
furnace, puts in the items and the fuel, waits, and takes the results.

```python
from minecraft_remote.easy import mc

mc.resume_game()
got = mc.smelt("raw_iron", 2)
mc.chat("Smelted", got, "iron ingots")
```

- It uses the nearest furnace, blast furnace, or smoker within 4 blocks.
  With none close by, it places the one you carry next to you. Craft one
  with `mc.craft("furnace")` (8 cobblestone and a crafting table).
- It picks the fuel itself: coal or charcoal first, then planks, logs, and
  sticks. To choose, add `fuel="oak_planks"`.
- A furnace needs about 10 seconds for each item. A blast furnace (ores and
  metal) and a smoker (food) need about 5. Choose one with
  `furnace="smoker"`.
- It gives back how many results went into your inventory.

In the game, `mc.smelt("raw_iron", 2)` placed a furnace from the inventory,
used coal, took 21 seconds, and gave back `2`.

To look inside a furnace yourself:

```python
from minecraft_remote.easy import mc

mc.resume_game()
mc.open_furnace()
print(mc.furnace_state())
mc.close_screen()
```

`furnace_state()` gives a dictionary such as
`{"kind": "furnace", "input": {"item": "raw_iron", "count": 3}, "fuel": {...}, "output": None, "lit": True, "progress": 0.4}`.
`progress` goes from `0.0` to `1.0` while one item cooks.

## Sleep through the night

`mc.sleep_in_bed()` lies down in the nearest bed within 4 blocks and waits
until morning. Sleeping also makes that bed your new spawn point, the place
where you come back after you die.

```python
from minecraft_remote.easy import mc

mc.resume_game()
if mc.is_day:
    mc.chat("It is", mc.clock, "- too early for bed")
else:
    result = mc.sleep_in_bed()
    mc.chat("Good morning. It is", result["clock"])
```

- Minecraft only lets you sleep at night (from about 18:30) or during a
  thunderstorm. By day the program stops with a message that says the time.
- Monsters close by stop you from sleeping, and the message names them.
- Never sleep in the Nether or the End: beds explode there. `sleep_in_bed`
  refuses to try.
- It gives back `{"slept": True, "clock": "06:00", "morning": True}`.

## Wait for something

`mc.wait_until(...)` waits until something becomes true, but never longer
than `timeout` seconds. It checks again and again, every half second.

```python
from minecraft_remote.easy import mc

mc.resume_game()
mc.chat("Waiting for night...")
night = mc.wait_until(lambda: mc.time_of_day >= 12600, timeout=600, every=5)
if night:
    mc.chat("Night is here. It is", mc.clock)
else:
    mc.chat("Still day after 10 minutes. I stopped waiting")
```

`lambda: mc.time_of_day >= 12600` is a tiny function written in one line. A
[lambda](../glossary.md#lambda) has no name. `wait_until` calls it every
time it checks. When it gives `True`, `wait_until` gives that back. When the
time runs out first, it gives back `False`. Like `mc.wait`, it stops your
program when you press Escape.

Other things to wait for: `lambda: mc.is_hungry`,
`lambda: mc.health >= 20`, `lambda: mc.block_at(crop).is_fully_grown`.

## Fight

`mc.fight(creature)` holds your best sword or axe and keeps hitting the
creature until it is gone. It walks closer when it needs to.

```python
from minecraft_remote.easy import mc

mc.resume_game()
zombie = mc.nearest_entity("zombie", radius=16)
if zombie is None:
    mc.chat("No zombie nearby")
else:
    result = mc.fight(zombie)
    if result["won"]:
        mc.chat("Won in", result["swings"], "swings")
    else:
        mc.chat(result["reason"])
```

- `fight` gives back a dictionary: `"won"` is `True` when the creature is
  gone, `"swings"` counts the hits, `"health"` is your health afterwards, and
  `"reason"` says why it stopped.
- It stops early when your health drops to 6 (three hearts), with the reason
  `Your health got low, so I stopped. Eat something and rest.` Choose your
  own limit with `min_health=10`.
- It gives up after 30 seconds. Change that with `timeout=60`.
- `mc.attack_entity(creature)` hits only once, and waits until your weapon
  is ready again.

In the game, `mc.fight(cow)` gave back `{'won': True, 'swings': 3, ...}`.

!!! warning "What fight cannot do yet"

    `fight` only hits up close. It does not dodge, block with a shield, or
    run away, except when your health gets low. It cannot shoot a bow.
    Skeletons and other monsters that shoot from far away are hard for it.
    Fight one monster at a time, with full health and a sword, and keep
    some food in your inventory.

On **Peaceful** there are no monsters, so try `fight` on an animal. In a
world with cheats on, you can bring a monster with
`mc.command("summon zombie ~3 ~ ~")`. On Peaceful it vanishes at once.

## Trade with villagers

Villagers swap items for emeralds. `mc.open_trades()` opens the trading
screen of the nearest villager within 8 blocks and gives back a list of its
trades.

```python
from minecraft_remote.easy import mc

mc.resume_game()
for trade in mc.open_trades():
    print(trade)
mc.close_screen()
```

Each trade prints like `Trade(0: 20 wheat -> 1 emerald)`: trade number 0
takes 20 wheat and gives 1 emerald. A trade can read `trade.cost`,
`trade.cost_count`, `trade.result`, `trade.result_count`, and
`trade.out_of_stock`.

`mc.trade(...)` buys. Give the trade number, or the name of what you want:

```python
from minecraft_remote.easy import mc

mc.resume_game()
got = mc.trade("bread")
mc.chat("Bought", got, "bread")
got = mc.trade(0, 2)
mc.chat("Trade 0, twice, gave", got, "items")
```

- `mc.trade(0, 2)` does trade number 0 two times. It gives back how many
  items you received.
- When no trading screen is open, `trade` opens the nearest villager itself
  and closes the screen again at the end.
- Villagers without a job, and baby villagers, do not trade. A farmer (with
  a straw hat) sells bread and buys wheat.
- Stand close to the villager. `open_trades` tries to walk to a villager up
  to 8 blocks away, but trading works best when you already stand within
  about 3 blocks.

In the game, `mc.trade(0, 2)` gave back `2`, and `mc.trade("bread")` gave
back `6`.

## Enchant

`mc.enchant(option, "item")` puts an item on the nearest enchanting table
within 4 blocks and picks option 1, 2, or 3.

```python
from minecraft_remote.easy import mc

mc.resume_game()
result = mc.enchant(1, "iron_pickaxe")
mc.chat("Enchanted the", result["item"], "- my level is now", result["level"])
```

- Option 1 is the cheapest: 1 lapis lazuli and at least 1 experience level.
  Option 3 is the strongest: 3 lapis and 3 levels, and often needs many more
  levels. Bookshelves around the table make the options better.
- Leave out the item to enchant what is in your hand: `mc.enchant()`.
- You need lapis lazuli in your inventory. Without it, the message is
  `Enchanting option 1 needs 1 lapis lazuli. You have 0.`

## Use an item on a block or an animal

`mc.use_on(target, "item")` holds the item, aims at the target, and
right-clicks. The target can be a block or creature you found, or a spot
such as `mc.position_ahead(2)`.

```python
from minecraft_remote.easy import mc

mc.resume_game()
ground = mc.position_ahead(2, up=-1)
mc.use_on(ground, "water_bucket")
mc.wait(1)
mc.use_on(mc.position_ahead(2), "bucket")
mc.chat("Water poured and scooped up again")
```

The first `use_on` pours water on top of the ground block 2 ahead. The
second one aims at the water and fills the empty bucket again.

These all worked in the game:

| Item | Target | What happens |
| --- | --- | --- |
| `"water_bucket"` | the ground or a hole | pours water |
| `"bucket"` | water or lava | fills the bucket |
| `"*_hoe"` | grass or dirt | turns it into farmland |
| `"wheat_seeds"` | farmland | plants wheat |
| `"bone_meal"` | a young crop | makes it grow faster |
| `"flint_and_steel"` | obsidian, or the top of any block | lights a fire |
| `"wheat"` | a cow or a sheep | feeds it. Two fed cows next to each other make a calf. |
| `"shears"` | a sheep | shears its wool |

!!! warning "Fire, water, and lava"

    Fire spreads to wood and grass. Lava burns you and your things. Try these
    on stone, far from your builds, and keep a water bucket ready.

## When you die

When your health reaches 0, your player dies. Minecraft shows the death
screen. Your items fall on the ground where you died, and you lose your
experience.

- The new helpers on this page notice it and stop with the message
  `You died. Call mc.respawn() to go on.`
- `mc.respawn()` presses the **Respawn** button. You come back at your
  spawn point: the bed you last slept in, or the place where the world
  started.
- `mc.is_alive` is `False` while you are dead.

```python
from minecraft_remote.easy import mc

if not mc.is_alive:
    mc.respawn()
    mc.chat("Back again. Health:", mc.health)
else:
    mc.chat("You are alive. Health:", mc.health)
```

Your dropped items stay on the ground for 5 minutes. Walk back quickly to
pick them up.

!!! tip "Keep your things in a practice world"

    In a world with cheats on, type `/gamerule keep_inventory true` in the
    chat, or run `mc.command("gamerule keep_inventory true")`. Then you keep
    your items and experience when you die. This is a good setting while you
    test fighting programs.

!!! warning "Walking and mining do not notice"

    `walk_to`, `walk_forward`, and `mine_block` do not notice yet that you
    died. They may keep trying until their time runs out, then stop with a
    message about walking or mining. If a program stops strangely, check
    `mc.is_alive`.

## What the message means

All of these stop the program with a `MinecraftRemoteTargetError`, unless
the table says otherwise. Catch them with `try`/`except`, as in
[Mine blocks](mining.md#mine-a-block-you-found).

| Message | What it means | What to try |
| --- | --- | --- |
| `You died. Call mc.respawn() to go on.` | Your player is dead. | Call `mc.respawn()`, then start again. |
| `You are not hungry: your food bar is full (20 of 20). ...` | Minecraft does not let you eat now. | Check `mc.is_hungry` first. |
| `You have no food in your inventory. ...` | `eat()` found nothing to eat. | Collect or cook food first. |
| `You only have food that is risky or precious: rotten_flesh. ...` | `eat()` without a name skips that food. | Eat it by name, `mc.eat("rotten_flesh")`, if you really want to. |
| `In creative mode you never get hungry, so you do not need to eat.` | Creative mode has no hunger. | Test in survival mode. |
| `I held the bread to your mouth for 4 seconds, but nothing was eaten. ...` | Something was in front of you. (`MinecraftRemoteTimeoutError`) | Turn away from blocks and animals, then eat. |
| `You want to drop 10 dirt, but you have only 3.` | `drop()` was asked for more than you carry. | Use `"all"`, or check `mc.count("dirt")` first. |
| `You have no dirt in your inventory.` | You carry none of that item. | Check the name, or `mc.has("dirt")` first. |
| `stick is not something you can wear. ...` | `equip()` only takes armor, an elytra, a carved pumpkin, a shield, or a totem. | Use `mc.hold("stick")` to hold it instead. |
| `There is no furnace within 4 blocks, and you have none to place. ...` | `smelt()` needs a furnace. | `mc.craft("furnace")`, or walk to one. |
| `You have no fuel. ...` | Nothing in your inventory burns. | Get coal, planks, logs, or sticks. |
| `To smelt 20 items you need 3 coal. You have 2.` | Not enough of the fuel you chose. | Get more, or leave out `fuel=` so `smelt` picks. |
| `The furnace ran out of fuel. I smelted 1 of 3, and took the rest back.` | The fuel burned up too early. | Add more fuel and smelt the rest. |
| `The furnace does not burn: Minecraft cannot smelt dirt. ...` | That item cannot be smelted. | Check the name. |
| `Smelting took too long. I smelted 1 of 3 raw_iron and took the rest back.` | Time ran out. (`MinecraftRemoteTimeoutError`) | See the note below the table. |
| `You can only sleep at night or during a thunderstorm. It is 07:05 in the game now.` | It is day. | Wait for night with `wait_until`. |
| `There is no bed within 4 blocks. ...` | `sleep_in_bed()` found no bed. | Walk to a bed, or place one. |
| `You may not rest now, there are monsters nearby: zombie. ...` | A monster is close. | Fight it, or sleep somewhere safe. |
| `Beds explode in the Nether. Only sleep in the Overworld.` | You are in the Nether or the End. | Go back to the Overworld. |
| `The zombie is gone. It may have walked away or died.` | The creature is not there any more. | Search again. |
| `I could not aim at the cow. Something is in the way.` | A block is between you and it. | Walk somewhere with a clear view. |
| `There is no villager within 8 blocks. ...` | `open_trades()` found no villager. | Walk to a village first. |
| `The villager did not show its trades. ...` | It has no job, it is a baby, or it is too far. | Stand right next to a villager with a job, with nothing in your hand. |
| `To buy emerald you need 20 wheat. You have 5.` | You cannot pay. | Collect more first. |
| `This villager does not sell "cake". It sells: bread, emerald.` | No trade gives that item. | Pick one of the names in the message. |
| `This villager is sold out of bread for now. Come back later.` | The trade is used up. | Wait until the villager has worked again. |
| `Enchanting option 1 needs 1 lapis lazuli. You have 0.` | No lapis in your inventory. | Mine or trade for lapis lazuli. |
| `Enchanting option 3 needs at least 3 experience levels. You have 1.` | Not enough levels. | Choose a lower option, or collect more experience. |
| `There is no enchanting table within 4 blocks. Walk to one first.` | `enchant()` found no table. | Walk to one, or place one. |
| `The enchanting table offers nothing for stick. ...` | That item cannot be enchanted, or is already enchanted. | Use a tool, a weapon, armor, or a book. |
| `The block at (12, 64, -3) is too far away to reach. Walk closer first.` | `use_on()` can only reach about 4 blocks. | Walk closer first. |
| `Close the open screen first (mc.close_screen()), then drop items.` | A chest or other screen is open. | Add `mc.close_screen()` first. |

!!! info "A slow message for a furnace that cannot smelt"

    A furnace that is still burning from earlier keeps burning for a while.
    Then `smelt` cannot tell that your item does not smelt, and you see
    `Smelting took too long...` after a long wait, instead of the quick
    `Minecraft cannot smelt ...`. Check the item name first.

## What is not there yet

These helpers are new, and some things are still missing:

- `fight` does not dodge, block, or retreat, except on low health.
- `trade` and `enchant` need the villager or the table within reach.
- Walking and mining do not notice when you die.
- There are no helpers yet for bows, fishing, brewing potions, taming, or
  riding.

[Advancements with Python](advancements.md) has the full list of what a
program can earn today, and what is still missing.

## Next

- [Advancements with Python](advancements.md): check your progress and earn
  advancements with a program.
- [Challenges](../tutorials/challenges.md#survival-challenges): eight
  survival challenges with solutions.
- [Inventory and crafting](inventory-crafting.md): craft the armor, tools,
  and furnace this page uses.
- [Observe the world](observing-world.md): health, food, light, and where
  you are.
