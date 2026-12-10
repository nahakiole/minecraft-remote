from minecraft_remote.easy import mc

mc.resume_game()
mc.chat("Hello from Python!")

position = mc.player_position
print("You are standing at:")
print("x =", round(position.x))
print("y =", round(position.y))
print("z =", round(position.z))
