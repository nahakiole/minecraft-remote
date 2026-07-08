from minecraft_remote import MinecraftRemote


TARGETS = {
    "minecraft:oak_log",
    "minecraft:birch_log",
    "minecraft:spruce_log",
    "minecraft:diamond_ore",
    "minecraft:iron_ore",
    "minecraft:coal_ore",
}


with MinecraftRemote() as mc:
    blocks = mc.scan_blocks(radius=12)
    found = [block for block in blocks if block["id"] in TARGETS]
    found.sort(key=lambda block: block["distance"])
    for block in found[:30]:
        print(f'{block["id"]} at ({block["x"]}, {block["y"]}, {block["z"]}), distance {block["distance"]:.1f}')
