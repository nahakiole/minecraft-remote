from pprint import pprint

from minecraft_remote import MinecraftRemote


with MinecraftRemote() as mc:
    pprint(mc.container())
