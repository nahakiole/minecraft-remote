import time

from minecraft_remote import MinecraftRemote


with MinecraftRemote() as mc:
    mc.resume_game()
    mc.chat("Mining the block under the crosshair for two seconds")
    mc.key("attack", True, seconds=2.0)
    time.sleep(2.1)
    mc.release_all()
    print(mc.state()["looking_at"])
