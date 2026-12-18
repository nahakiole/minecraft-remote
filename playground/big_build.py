"""Creative building demo: a glass ball and a pyramid appear in front of you.

Needs a world with cheats allowed (Game Menu, Open to LAN, Allow Commands: ON).
Run it again with CLEAN_UP = True to remove everything. Do not move or turn
in between: the spots are counted from where you stand and look.
"""

from minecraft_remote.easy import mc

CLEAN_UP = False

mc.resume_game()
ball = mc.sphere(mc.position_ahead(15, up=10), 6, hollow=True)
pyramid = mc.pyramid(mc.position_ahead(32), 8)

if CLEAN_UP:
    mc.remove_blocks(ball)
    mc.remove_blocks(pyramid)
    mc.chat("All gone")
else:
    mc.create_blocks(ball, "glass")
    mc.create_blocks(pyramid, "sandstone")
    mc.chat(f"Built {len(ball) + len(pyramid)} blocks")
