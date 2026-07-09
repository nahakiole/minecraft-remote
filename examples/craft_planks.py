from minecraft_remote import MinecraftRemote


LOG_ITEMS = [
    "minecraft:oak_log",
    "minecraft:birch_log",
    "minecraft:spruce_log",
    "minecraft:jungle_log",
    "minecraft:acacia_log",
    "minecraft:dark_oak_log",
    "minecraft:mangrove_log",
    "minecraft:cherry_log",
]


def first_slot_with(mc: MinecraftRemote, item_ids: list[str]) -> int | None:
    for slot in mc.container()["slots"]:
        if slot.get("item") in item_ids:
            return slot["slot"]
    return None


with MinecraftRemote() as mc:
    mc.resume_game()
    mc.press("inventory", seconds=0.2)
    log_slot = first_slot_with(mc, LOG_ITEMS)
    if log_slot is None:
        print("No log item found. Chop a tree first.")
        raise SystemExit(1)

    container = mc.container()
    empty_slots = [slot["slot"] for slot in container["slots"] if slot.get("empty")]
    if not empty_slots:
        print("No empty slot found for the crafting output.")
        raise SystemExit(1)

    print(f"Found logs in container slot {log_slot}.")
    print("Move one log into the 2x2 crafting grid manually if slot numbers differ in this Minecraft version.")
    print("Current container slot snapshot:")
    for slot in container["slots"]:
        if not slot.get("empty"):
            print(slot)

    # Typical player inventory screen layouts expose crafting input/output slots,
    # but exact slot indexes can change across Minecraft versions and loaders.
    # Use inspect_state.py/container() to confirm slot numbers, then click:
    # mc.click_slot(log_slot)
    # mc.click_slot(<crafting_input_slot>)
    # mc.click_slot(<crafting_output_slot>, click_type="quick_move")
