from pprint import pprint

from minecraft_remote import MinecraftRemote


with MinecraftRemote() as mc:
    pprint(mc.state())
    print()
    print("Nearby non-air blocks:")
    pprint(mc.scan_blocks(radius=3)[:25])
    print()
    print("Inventory:")
    pprint([slot for slot in mc.inventory()["slots"] if not slot["empty"]])
