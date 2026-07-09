import sys

from minecraft_remote import MinecraftRemote


message = " ".join(sys.argv[1:]) or "Hello from minecraft_remote"

with MinecraftRemote() as mc:
    mc.resume_game()
    print(mc.chat(message))
