# Advancements with Python

Advancements are Minecraft's goals, such as "Stone Age" (mine stone with a
pickaxe) or "Sweet Dreams" (sleep in a bed). You see them in the
**Advancements** screen: press **L** in the game. After reading this page,
your program can list your advancements, check one, and print how far you
are. The second half is a big table: for every advancement, which Python
helpers get you there, and whether a program can earn it today.

## List your advancements

`mc.advancements()` gives a list of the advancements in your Advancements
screen, sorted by title. Each one has a `title`, a `description`, and
`done`, which is `True` when you have it.

```python
from minecraft_remote.easy import mc

for adv in mc.advancements():
    if adv.done:
        print("[x]", adv.title)
    else:
        print("[ ]", adv.title, "-", adv.description)
```

In a test world, this list had 81 advancements.

!!! info "Only what the Advancements screen shows"

    Minecraft tells your program only about the advancements you can see in
    the Advancements screen: the ones you have, and the next few after them.
    The list grows as you play.

Each advancement has these attributes:

| Attribute | Example | Meaning |
| --- | --- | --- |
| `adv.title` | `"Stone Age"` | The name shown in the game |
| `adv.description` | `"Mine Stone with your new Pickaxe"` | What to do |
| `adv.done` | `True` | Whether you have it |
| `adv.percent` | `0.25` | How much is done, from `0.0` to `1.0` |
| `adv.remaining` | `["desert", "jungle"]` | Steps still missing, for advancements with many steps |
| `adv.tab` | `"story"` | Its tab: `"story"` (the Minecraft tab), `"nether"`, `"end"`, `"adventure"`, or `"husbandry"` |
| `adv.kind` | `"task"` | `"task"`, `"goal"`, or `"challenge"` (the frame around its icon) |

## Check one advancement

`mc.advancement("Stone Age")` finds one advancement by its title.
`mc.has_advancement("Stone Age")` answers `True` or `False`.

```python
from minecraft_remote.easy import mc

if mc.has_advancement("Stone Age"):
    mc.chat("You have Stone Age")
else:
    adv = mc.advancement("Stone Age")
    mc.chat("Not yet:", adv.description)
```

- Capital letters and punctuation do not matter: `"isnt it iron pick"` finds
  "Isn't It Iron Pick".
- An advancement that is not in your Advancements screen yet still works:
  `has_advancement` gives `False`.
- A misspelled title stops the program with a message that suggests close
  names, such as
  `I do not know an advancement called "Stone Ag". Did you mean "Stone Age"? Try mc.advancements() to see the list.`

Advancements with many steps show what is left. "Adventuring Time" wants
you to visit many biomes:

```python
from minecraft_remote.easy import mc

adv = mc.advancement("Adventuring Time")
print(adv.title, "is", round(adv.percent * 100), "% done")
for biome in adv.remaining:
    print("Still to visit:", biome)
```

## Print your progress

`mc.advancements_left()` gives only the advancements you do not have yet.
This program prints how many you have, and what to do next:

```python
from minecraft_remote.easy import mc

shown = mc.advancements()
left = mc.advancements_left()
done = len(shown) - len(left)

print("You have", done, "of the", len(shown), "advancements on your screen.")
print("Up next:")
for adv in left:
    print(" -", adv.title + ":", adv.description)
```

[Challenge 65: Advancement report](../tutorials/challenges.md#65-advancement-report)
counts them for each tab.

## Which advancements can a program earn?

The rest of this page is the project's to-do list for earning every
advancement with a program. Each table has one tab of the Advancements
screen. The middle column names the helpers that get you there, and the last
column says whether it works today:

- **Works now:** the helpers are there. Some still need you to find things
  first, such as iron ore.
- **Works now, tested:** a program earned it in a real game.
- **Cheat world:** works when you `/give` yourself an item that is very hard
  to get, such as a nether star.
- **Maybe:** the helpers are there, but nobody has tried it in the game yet.
- **Partly:** some steps work. One step still needs doing by hand, or needs
  a helper that is not there yet.
- **Not yet:** needs a helper that is not there yet.

Many advancements are far away: in the Nether, in the End, or in places such
as jungles and villages. Programs can only see about 16 blocks around you,
and cannot plan long journeys yet. You can walk there yourself and let a
program do the rest.

### Minecraft

| Advancement | How a program gets there | Status |
| --- | --- | --- |
| Minecraft | `mc.craft("crafting_table")` | Works now |
| Stone Age | `mc.hold("*_pickaxe")`, then `mc.mine_block(stone)` | Works now |
| Getting an Upgrade | `mc.craft("stone_pickaxe")` | Works now, tested |
| Acquire Hardware | `mc.smelt("raw_iron")` | Works now |
| Suit Up | `mc.craft("iron_chestplate")`, or any other iron armor | Works now |
| Hot Stuff | `mc.use_on(mc.nearest_block("lava"), "bucket")` | Maybe: be careful near lava |
| Isn't It Iron Pick | `mc.craft("iron_pickaxe")` | Works now |
| Not Today, Thank You | `mc.craft("shield")`, `mc.equip("shield")`, then hold the shield up while a skeleton shoots | Not yet: no helper to hold up a shield |
| Ice Bucket Challenge | pour water on lava with `use_on(..., "water_bucket")`, then `mine_block(obsidian, timeout=15)` with a diamond pickaxe | Maybe |
| Diamonds! | `mc.nearest_block("diamond_ore", radius=16)`, `walk_to`, `mine_block` | Partly: diamonds are deep down, and there is no "dig down" helper |
| We Need to Go Deeper | `mc.build(...)` an obsidian frame, `use_on(frame, "flint_and_steel")`, step in | Partly: no helper to stand in the portal until `mc.dimension` changes |
| Cover Me with Diamonds | `mc.craft("diamond_chestplate")`, or any other diamond armor | Works now |
| Enchanter | `mc.craft("enchanting_table")`, `mc.enchant(1, "iron_pickaxe")` | Works now, tested |
| Zombie Doctor | a splash potion of weakness and a golden apple on a zombie villager | Not yet: no brewing helper |
| Eye Spy | follow an eye of ender to a stronghold | Not yet: long journeys |
| The End? | fill an End portal with `use_on(frame, "ender_eye")` and jump in | Not yet: finding the stronghold |

### Nether

| Advancement | How a program gets there | Status |
| --- | --- | --- |
| Nether | build and light a portal, as for We Need to Go Deeper | Partly |
| Return to Sender | hit a ghast's fireball back | Not yet: needs very fast reactions |
| Those Were the Days | enter a bastion | Not yet: finding places far away |
| Hidden in the Depths | `mc.nearest_block("ancient_debris")`, `mine_block` with a diamond pickaxe | Partly: no lava safety while mining |
| Subspace Bubble | travel 7 km in the Overworld through the Nether | Not yet: long journeys |
| A Terrible Fortress | enter a nether fortress | Not yet: finding places far away |
| Who is Cutting Onions? | `equip("golden_helmet")`, `drop("gold_ingot")` near a piglin, `pick_up_items()` | Maybe: once you are in the Nether |
| Oh Shiny | `drop("gold_ingot")` near a piglin | Maybe: once you are in the Nether |
| This Boat Has Legs | ride a strider with `craft("warped_fungus_on_a_stick")` | Not yet: riding and steering |
| Uneasy Alliance | bring a ghast to the Overworld and defeat it | Not yet |
| War Pigs | `open_chest()` in a bastion | Not yet: finding bastions |
| Country Lode, Take Me Home | `craft("lodestone")`, `craft("compass")`, `use_on(lodestone, "compass")` | Works now |
| Cover Me in Debris | full netherite armor | Not yet: no smithing table helper |
| Spooky Scary Skeleton | `fight(wither_skeleton)`, `pick_up_items()` | Partly: finding a fortress, and the skull is luck |
| Into Fire | `fight(blaze)` | Partly: blazes fly and shoot, and `fight` only hits up close |
| Not Quite "Nine" Lives | `craft("respawn_anchor")`, then `use_on(anchor, "glowstone")` four times | Works now, once you have crying obsidian |
| Feels Like Home | ride a strider on lava in the Overworld | Not yet: riding |
| Hot Tourist Destinations | visit all five Nether biomes; `mc.biome` and `adv.remaining` show progress | Not yet: long journeys |
| Withering Heights | `mc.build(...)` soul sand and three wither skulls | Cheat world, and then run: `fight` cannot beat the Wither |
| Local Brewery | brew a potion | Not yet: no brewing helper |
| Bring Home the Beacon | `craft("iron_block")`, `craft("beacon")`, `mc.build(...)` a pyramid | Cheat world: the nether star is very hard to get |
| A Furious Cocktail | have every potion effect at once | Not yet: brewing |
| Beaconator | a full beacon pyramid, 164 blocks | Not yet: `build` only reaches about 4 blocks from where you stand |
| How Did We Get Here? | have every effect at once | Not yet |

### The End

| Advancement | How a program gets there | Status |
| --- | --- | --- |
| The End | enter the End | Not yet: finding the stronghold |
| Free the End | defeat the ender dragon | Not yet: bows, flying enemies |
| The Next Generation | hold the dragon egg | Not yet |
| Remote Getaway | `use_on(gateway, "ender_pearl")` | Partly: reaching the gateway over the void |
| The End... Again... | `craft("end_crystal")`, `use_on(portal_edge, "end_crystal")` four times | Partly: you must reach the End first |
| You Need a Mint | `use_on(dragon_breath_cloud, "glass_bottle")` | Partly: nobody has tried the timing yet |
| The City at the End of the Game | enter an end city | Not yet |
| Sky's the Limit | find an elytra | Not yet |
| Great View From Up Here | float up 50 blocks after a shulker hits you | Not yet |

### Adventure

| Advancement | How a program gets there | Status |
| --- | --- | --- |
| Adventure | `mc.fight(...)` anything | Works now |
| Voluntary Exile | defeat a raid captain | Not yet: finding outposts, telling the captain apart |
| Is It a Bird? | `craft("spyglass")`, `use_on(parrot, "spyglass", seconds=2)` | Maybe: parrots live in jungles |
| Monster Hunter | `mc.fight(zombie)` | Works now (Easy difficulty or harder) |
| The Power of Books | a chiseled bookshelf with a comparator | Not yet: no control over which way a placed block faces |
| What a Deal! | `mc.trade(...)` | Works now, tested |
| Crafting a New Look | trim armor at a smithing table | Not yet: no smithing table helper |
| Sticky Situation | slide down a honey block | Not yet |
| Ol' Betsy | `craft("crossbow")`, then hold use to load and use again to shoot | Partly: no shooting helper |
| Surge Protector | lightning near a villager | Not yet: mostly luck |
| Caves & Cliffs | fall from the top of the world to the bottom | Not yet |
| Respecting the Remnants | brush a suspicious block | Not yet: finding ruins, brushing |
| Sneak 100 | sneak near a sculk sensor | Not yet: walking while sneaking |
| Sweet Dreams | `mc.sleep_in_bed()` | Works now, tested |
| Hero of the Village | win a raid | Not yet |
| Is It a Balloon? | `use_on(ghast, "spyglass", seconds=2)` | Partly: in the Nether |
| A Throwaway Joke | throw a trident | Partly: tridents only come from drowned |
| Take Aim | `craft("bow")`, `craft("arrow")`, hit something | Not yet: no bow helper |
| Monsters Hunted | defeat every kind of monster | Not yet |
| Postmortal | `mc.equip("totem_of_undying")`, then nearly die | Cheat world |
| Hired Help | `craft("iron_block")`, `mc.build(...)` four iron blocks, a carved pumpkin on top | Maybe: carve a pumpkin with `use_on(pumpkin, "shears")` |
| Star Trader | trade at the top of the world | Not yet |
| Smithing with Style | use the rare armor trims | Not yet |
| Two Birds, One Arrow | two phantoms with one arrow | Not yet |
| Who's the Pillager Now? | defeat a pillager with a crossbow | Not yet: no shooting helper |
| Arbalistic | five kinds of mob with one crossbow shot | Not yet |
| Careful Restoration | a decorated pot from four sherds | Not yet: `craft("decorated_pot")` uses bricks, not sherds |
| Adventuring Time | visit every Overworld biome; `adv.remaining` shows which | Not yet: long journeys |
| Sound of Music | `craft("jukebox")`, `use_on(jukebox, "music_disc_*")` in a meadow | Partly: finding a meadow |
| Light as a Rabbit | `craft("leather_boots")`, `equip(...)`, walk on powder snow | Partly: walking on powder snow is untested |
| Is It a Plane? | spyglass at the ender dragon | Not yet: the End |
| Very Very Frightening | lightning from a trident at a villager | Not yet |
| Sniper Duel | defeat a skeleton from 50 blocks with an arrow | Not yet |
| Bullseye | hit the middle of a target block from 30 blocks | Not yet |
| Minecraft: Trial(s) Edition | enter a trial chamber | Not yet: finding places far away |
| Under Lock and Key | `use_on(vault, "trial_key")` | Partly: finding a trial chamber |
| Revaulting | `use_on(vault, "ominous_trial_key")` | Partly: finding a trial chamber |
| Blowback | defeat a breeze with its own wind charge | Not yet |
| Who Needs Rockets? | `look_down(90)`, `jump()`, `use()` with a wind charge | Maybe |
| Crafters Crafting Crafters | a crafter crafting a crafter | Not yet |
| Lighten Up | `use_on(copper_bulb, "*_axe")` | Maybe: copper bulbs are not in `mc.recipes()` |
| Over-Overkill | a mace hit after a long fall | Not yet |
| It Spreads | `fight(...)` near a sculk catalyst | Partly: finding the deep dark |
| Heart Transplanter | place a creaking heart between pale oak logs | Maybe |

### Husbandry

| Advancement | How a program gets there | Status |
| --- | --- | --- |
| Husbandry | `mc.eat()` | Works now |
| Bee Our Guest | `craft("campfire")` under a hive, `use_on(beehive, "glass_bottle")` | Maybe |
| The Parrots and the Bats | `use_on(cow, "wheat")` on two cows | Works now |
| You've Got a Friend in Me | `use_on(allay, item)`, `drop(item)` | Partly: finding an allay |
| Whatever Floats Your Goat! | ride a boat with a goat | Not yet: boats and leads |
| Best Friends Forever | `use_on(wolf, "bone")` until it is tamed | Partly: no helper checks whether it is tamed |
| Glow and Behold! | `craft("oak_sign")`, place it, `use_on(sign, "glow_ink_sac")` | Maybe |
| Fishy Business | catch a fish with a fishing rod | Not yet: fishing |
| Total Beelocation | move a bee nest with Silk Touch | Not yet: a program cannot see enchantments |
| Bukkit Bukkit | `use_on(tadpole, "water_bucket")` | Partly: swimming |
| Smells Interesting | get a sniffer egg | Not yet |
| A Seedy Place | `use_on(ground, "*_hoe")`, then `use_on(ground, "wheat_seeds")` | Works now, tested |
| Wax On | `use_on(copper_block, "honeycomb")` | Works now |
| Wax Off | `use_on(waxed_copper, "*_axe")` | Works now |
| Two by Two | breed every kind of animal | Partly: finding them all |
| Birthday Song | an allay brings a cake to a note block | Not yet |
| A Complete Catalogue | tame every kind of cat | Not yet |
| Tactical Fishing | `use_on(cod, "water_bucket")` | Partly: swimming |
| When the Squad Hops into Town | put a lead on every kind of frog | Not yet: no lead recipe |
| Little Sniffs | feed a baby sniffer | Partly: a program cannot tell babies apart |
| A Balanced Diet | eat every food | Partly: getting 40 foods, and `eat` refuses on a full food bar |
| Serious Dedication | a netherite hoe | Not yet: no smithing table helper |
| The Cutest Predator | `use_on(axolotl, "water_bucket")` | Partly: finding a lush cave |
| With Our Powers Combined! | all three froglights | Not yet |
| Planting the Past | plant a sniffer seed on farmland | Partly: getting the seed |
| The Healing Power of Friendship! | fight together with an axolotl | Not yet |
| Good as New | `use_on(wolf, "armadillo_scute")` | Partly: needs a tamed wolf with damaged armor |
| Shear Brilliance | `use_on(wolf, "shears")` | Partly: needs a tamed wolf with armor |
| The Whole Pack | tame every kind of wolf | Not yet |
| Stay Hydrated! | place a dried ghast in water | Maybe |

A Minecraft update can add or rename advancements. `mc.advancements()`
always shows the game's own list.

## What is still missing

To earn every advancement with a program, these helpers are still missing:

- **Bows and shields:** aiming and shooting a bow or crossbow, and holding
  up a shield while something shoots at you.
- **Fishing:** casting, noticing a bite, and reeling in.
- **Brewing:** filling a brewing stand and making potions.
- **Taming and riding:** checking that an animal is tamed, riding horses,
  pigs, and striders, boats, and leads.
- **Long journeys:** finding villages, fortresses, and biomes far away, and
  walking there.
- **Swimming:** diving, coming up for air, and catching things in water.
- **Portals:** stepping into a Nether or End portal and waiting until you
  arrive.
- **Staying safe at night:** noticing monsters, dodging, and running away.
  `fight` only stops when your health is low.

## Next

- [Survive: eat, sleep, smelt, fight, trade](survival.md): the helpers in
  the tables above.
- [Project ideas: Advancement hunter](../tutorials/project-ideas.md#advancement-hunter):
  earn the first four advancements with one program.
