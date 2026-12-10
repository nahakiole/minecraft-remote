from minecraft_remote.easy import mc

ITEMS = ["oak_log", "oak_planks", "cobblestone", "torch", "wheat_seeds"]

mc.resume_game()

mc.chat("Checking your inventory")
for item in ITEMS:
    number = mc.count(item)
    mc.chat(item, number)

if mc.has("diamond_pickaxe"):
    mc.hold("diamond_pickaxe")
    mc.chat("Holding a diamond pickaxe")
elif mc.has("iron_pickaxe"):
    mc.hold("iron_pickaxe")
    mc.chat("Holding an iron pickaxe")
elif mc.has("stone_pickaxe"):
    mc.hold("stone_pickaxe")
    mc.chat("Holding a stone pickaxe")
elif mc.has("wooden_pickaxe"):
    mc.hold("wooden_pickaxe")
    mc.chat("Holding a wooden pickaxe")
else:
    mc.chat("You have no pickaxe yet")
