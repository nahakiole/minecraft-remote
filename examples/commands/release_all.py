from minecraft_remote import MinecraftRemote


with MinecraftRemote() as mc:
    print(mc.release_all())
