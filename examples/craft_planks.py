import time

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
CRAFTING_SLOTS = {CRAFTING_OUTPUT_SLOT, *CRAFTING_INPUT_SLOTS}


def open_inventory(mc: MinecraftRemote) -> None:
    if mc.state().get("screen") != "InventoryScreen":
        mc.press("inventory", seconds=0.2)


def find_slot(slots: list[dict], item_ids: set[str]) -> dict | None:
    for slot in slots:
        if slot["slot"] not in CRAFTING_SLOTS and slot.get("item") in item_ids:
            return slot
    return None


def slot(slots: list[dict], slot_number: int) -> dict:
    return next(item for item in slots if item["slot"] == slot_number)


def inventory_count(slots: list[dict], item_id: str) -> int:
    return sum(
        item.get("count", 0)
        for item in slots
        if item["slot"] not in CRAFTING_SLOTS and item.get("item") == item_id
    )


def wait_for_output(mc: MinecraftRemote, item_id: str, timeout: float = 1.5) -> tuple[dict, dict]:
    deadline = time.monotonic() + timeout
    container = mc.container()
    while time.monotonic() < deadline:
        output = slot(container["slots"], CRAFTING_OUTPUT_SLOT)
        if output.get("item") == item_id:
            return container, output
        time.sleep(0.05)
        container = mc.container()
    return container, slot(container["slots"], CRAFTING_OUTPUT_SLOT)


def shift_click_output(mc: MinecraftRemote, plank_item: str) -> int:
    container, output = wait_for_output(mc, plank_item)
    if output.get("item") != plank_item:
        print("Could not create planks in the crafting output slot.")
        raise SystemExit(1)

    before = inventory_count(container["slots"], plank_item)
    output_count = output["count"]
    mc.click_slot(CRAFTING_OUTPUT_SLOT, click_type="quick_move")

    deadline = time.monotonic() + 1.5
    container = mc.container()
    while time.monotonic() < deadline:
        crafted = inventory_count(container["slots"], plank_item) - before
        if crafted >= output_count:
            return crafted
        time.sleep(0.05)
        container = mc.container()

    crafted = inventory_count(container["slots"], plank_item) - before
    if crafted <= 0:
        print(f"Tried to craft {plank_item}, but no planks moved into inventory.")
        raise SystemExit(1)
    return crafted


with MinecraftRemote() as mc:
    mc.resume_game()
    open_inventory(mc)

    container = mc.container()
    crafting_slots = [slot(container["slots"], slot_number) for slot_number in CRAFTING_INPUT_SLOTS]
    input_logs = [item for item in crafting_slots if item.get("item") in LOG_TO_PLANKS]
    occupied_inputs = [item for item in crafting_slots if not item.get("empty")]

    if input_logs:
        plank_item = LOG_TO_PLANKS[input_logs[0]["item"]]
        crafted = shift_click_output(mc, plank_item)
        print(f"Crafted {crafted} {plank_item} from one {input_logs[0]['item']}.")
        raise SystemExit(0)

    if occupied_inputs:
        print("The 2x2 crafting grid contains a non-log item. Clear it first, then run this again.")
        raise SystemExit(1)

    log_slot = find_slot(container["slots"], set(LOG_TO_PLANKS))
    if log_slot is None:
        print("No log item found. Chop a tree first.")
        raise SystemExit(1)

    plank_item = LOG_TO_PLANKS[log_slot["item"]]
    input_slot = CRAFTING_INPUT_SLOTS[0]

    mc.click_slot(log_slot["slot"])
    mc.click_slot(input_slot, button=1)
    mc.click_slot(log_slot["slot"])

    crafted = shift_click_output(mc, plank_item)
    print(f"Crafted {crafted} {plank_item} from one {log_slot['item']}.")
