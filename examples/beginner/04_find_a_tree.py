from minecraft_remote.easy import mc

SEARCH_RADIUS = 12

mc.resume_game()
log = mc.nearest_block("*_log", radius=SEARCH_RADIUS)

if log is None:
    mc.chat("No tree nearby. Walk somewhere else and try again.")
else:
    print("Found", log)
    mc.chat("Found a tree", round(log.distance), "blocks away")
    mc.look_at(log)
    mc.walk_to(log)
    mc.chat("I am at the tree")
