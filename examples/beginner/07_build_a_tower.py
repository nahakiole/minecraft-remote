from minecraft_remote.easy import mc

HEIGHT = 4
BLOCK = "oak_planks"

mc.resume_game()

if not mc.has(BLOCK, HEIGHT):
    mc.chat("I need", HEIGHT, BLOCK, "but you have", mc.count(BLOCK))
    mc.chat("Get more from the creative inventory, or type /give @s oak_planks 64")
else:
    mc.chat("Building a tower", HEIGHT, "blocks high")
    for level in range(HEIGHT):
        spot = mc.position_ahead(1, up=level)
        print("Placing block", level + 1, "at", spot)
        mc.place_block(spot, block=BLOCK)
    mc.chat("The tower is finished")
