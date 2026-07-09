from minecraft_remote import MinecraftRemote


LOG_TO_PLANKS = {
    "minecraft:oak_log": "minecraft:oak_planks",
    "minecraft:birch_log": "minecraft:birch_planks",
    "minecraft:spruce_log": "minecraft:spruce_planks",
    "minecraft:jungle_log": "minecraft:jungle_planks",
    "minecraft:acacia_log": "minecraft:acacia_planks",
    "minecraft:dark_oak_log": "minecraft:dark_oak_planks",
    "minecraft:mangrove_log": "minecraft:mangrove_planks",
    "minecraft:cherry_log": "minecraft:cherry_planks",
    "minecraft:pale_oak_log": "minecraft:pale_oak_planks",
}

CRAFTING_OUTPUT_SLOT = 0
CRAFTING_INPUT_SLOTS = [1, 2, 3, 4]


def open_inventory(mc: MinecraftRemote) -> None:
    if mc.state().get("screen") != "InventoryScreen":
        mc.press("inventory", seconds=0.2)


def find_slot(slots: list[dict], item_ids: set[str]) -> dict | None:
    for slot in slots:
        if slot["slot"] not in CRAFTING_INPUT_SLOTS and slot.get("item") in item_ids:
            return slot
    return None


def slot(slots: list[dict], slot_number: int) -> dict:
    return next(item for item in slots if item["slot"] == slot_number)


def item_count(slots: list[dict], item_id: str) -> int:
    return sum(item.get("count", 0) for item in slots if item.get("item") == item_id)


with MinecraftRemote() as mc:
    mc.resume_game()
    open_inventory(mc)

    container = mc.container()
    crafting_slots = [slot(container["slots"], slot_number) for slot_number in CRAFTING_INPUT_SLOTS]
    if any(not item.get("empty") for item in crafting_slots):
        print("The 2x2 crafting grid is not empty. Clear it first, then run this again.")
        raise SystemExit(1)

    log_slot = find_slot(container["slots"], set(LOG_TO_PLANKS))
    if log_slot is None:
        print("No log item found. Chop a tree first.")
        raise SystemExit(1)

    plank_item = LOG_TO_PLANKS[log_slot["item"]]
    before = item_count(container["slots"], plank_item)
    input_slot = CRAFTING_INPUT_SLOTS[0]

    mc.click_slot(log_slot["slot"])
    mc.click_slot(input_slot, button=1)
    mc.click_slot(log_slot["slot"])

    container = mc.container()
    output = slot(container["slots"], CRAFTING_OUTPUT_SLOT)
    if output.get("item") != plank_item:
        print("Could not create planks in the crafting output slot.")
        raise SystemExit(1)

    mc.click_slot(CRAFTING_OUTPUT_SLOT, click_type="quick_move")
    container = mc.container()
    after = item_count(container["slots"], plank_item)
    crafted = after - before

    if crafted <= 0:
        print(f"Tried to craft {plank_item}, but no planks moved into inventory.")
        raise SystemExit(1)

    print(f"Crafted {crafted} {plank_item} from one {log_slot['item']}.")
