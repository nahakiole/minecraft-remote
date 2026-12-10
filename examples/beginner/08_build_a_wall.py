from minecraft_remote.easy import mc

WIDTH = 4
HEIGHT = 3
BLOCK = "cobblestone"

mc.resume_game()

needed = WIDTH * HEIGHT
if not mc.has(BLOCK, needed):
    mc.chat("This wall needs", needed, BLOCK, "but you have", mc.count(BLOCK))
else:
    mc.chat("Building a wall", WIDTH, "wide and", HEIGHT, "high")
    for row in range(HEIGHT):
        for column in range(WIDTH):
            spot = mc.position_ahead(2, up=row, right=column)
            mc.place_block(spot, block=BLOCK)
        print("Finished row", row + 1)
    mc.chat("The wall is finished")
