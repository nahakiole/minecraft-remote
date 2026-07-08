from minecraft_remote import MinecraftRemote


with MinecraftRemote() as mc:
    for slot in mc.find_inventory_item("minecraft:spruce_log"):
        print(slot)
