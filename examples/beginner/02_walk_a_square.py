from minecraft_remote.easy import mc

SIDE_LENGTH = 3
SIDES = 4

mc.resume_game()
mc.chat("Walking a square")

for side in range(SIDES):
    print("Walking side", side + 1)
    mc.walk_forward(SIDE_LENGTH)
    mc.turn_right(90)

mc.chat("Done walking")
