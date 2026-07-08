import time

from minecraft_remote import MinecraftRemote


with MinecraftRemote() as mc:
    mc.chat("Python remote control test")
    mc.move_forward(seconds=1.0)
    mc.look(yaw=45)
    mc.jump()
    time.sleep(0.5)
    mc.release_all()
    print(mc.state())
