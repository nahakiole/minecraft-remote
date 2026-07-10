import argparse
import time

from minecraft_remote import MinecraftRemote


WOOD_TYPES = {
    "oak",
    "birch",
    "spruce",
    "jungle",
    "acacia",
    "dark_oak",
    "mangrove",
    "cherry",
    "pale_oak",
}

LOG_TO_PLANKS = {
    f"minecraft:{wood_type}_{suffix}": f"minecraft:{wood_type}_planks"
    for wood_type in WOOD_TYPES
    for suffix in ("log", "wood")
} | {
    f"minecraft:stripped_{wood_type}_{suffix}": f"minecraft:{wood_type}_planks"
    for wood_type in WOOD_TYPES
    for suffix in ("log", "wood")
} | {
    "minecraft:crimson_stem": "minecraft:crimson_planks",
    "minecraft:crimson_hyphae": "minecraft:crimson_planks",
    "minecraft:stripped_crimson_stem": "minecraft:crimson_planks",
    "minecraft:stripped_crimson_hyphae": "minecraft:crimson_planks",
    "minecraft:warped_stem": "minecraft:warped_planks",
    "minecraft:warped_hyphae": "minecraft:warped_planks",
    "minecraft:stripped_warped_stem": "minecraft:warped_planks",
    "minecraft:stripped_warped_hyphae": "minecraft:warped_planks",
}

PLANK_ITEMS = set(LOG_TO_PLANKS.values())
STICK_ITEMS = {"minecraft:stick"}
COAL_ITEMS = {"minecraft:coal", "minecraft:charcoal"}
STONE_ITEMS = {
    "minecraft:cobblestone",
    "minecraft:cobbled_deepslate",
    "minecraft:blackstone",
}

PLANK_TO_BUTTON = {item: item.replace("_planks", "_button") for item in PLANK_ITEMS}
PLANK_TO_PRESSURE_PLATE = {item: item.replace("_planks", "_pressure_plate") for item in PLANK_ITEMS}

AREAS = {
    "inventory": {
        "name": "2x2 inventory",
        "screen": "InventoryScreen",
        "output": 0,
        "inputs": [1, 2, 3, 4],
    },
    "table": {
        "name": "3x3 crafting table",
        "screen": "CraftingScreen",
        "output": 0,
        "inputs": [1, 2, 3, 4, 5, 6, 7, 8, 9],
    },
}

GROUPS = {
    "log": set(LOG_TO_PLANKS),
    "planks": PLANK_ITEMS,
    "sticks": STICK_ITEMS,
    "coal": COAL_ITEMS,
    "stone": STONE_ITEMS,
}

RECIPES = {
    "planks": {
        "area": "inventory",
        "slots": {1: "log"},
        "output": lambda chosen: LOG_TO_PLANKS[chosen["log"]],
        "description": "2x2: 1 log or stem -> 4 planks",
    },
    "sticks": {
        "area": "inventory",
        "slots": {1: "planks", 3: "planks"},
        "output": lambda chosen: "minecraft:stick",
        "description": "2x2: 2 planks vertically -> 4 sticks",
    },
    "crafting_table": {
        "area": "inventory",
        "slots": {1: "planks", 2: "planks", 3: "planks", 4: "planks"},
        "output": lambda chosen: "minecraft:crafting_table",
        "description": "2x2: 4 planks in a square -> 1 crafting table",
    },
    "button": {
        "area": "inventory",
        "slots": {1: "planks"},
        "output": lambda chosen: PLANK_TO_BUTTON[chosen["planks"]],
        "description": "2x2: 1 plank -> 1 matching button",
    },
    "pressure_plate": {
        "area": "inventory",
        "slots": {1: "planks", 2: "planks"},
        "output": lambda chosen: PLANK_TO_PRESSURE_PLATE[chosen["planks"]],
        "description": "2x2: 2 planks horizontally -> 1 matching pressure plate",
    },
    "chest": {
        "area": "table",
        "slots": {1: "planks", 2: "planks", 3: "planks", 4: "planks", 6: "planks", 7: "planks", 8: "planks", 9: "planks"},
        "output": lambda chosen: "minecraft:chest",
        "description": "crafting table: 8 planks around the edge -> 1 chest",
    },
    "wooden_pickaxe": {
        "area": "table",
        "slots": {1: "planks", 2: "planks", 3: "planks", 5: "sticks", 8: "sticks"},
        "output": lambda chosen: "minecraft:wooden_pickaxe",
        "description": "crafting table: 3 planks over 2 sticks -> 1 wooden pickaxe",
    },
    "wooden_axe": {
        "area": "table",
        "slots": {1: "planks", 2: "planks", 4: "planks", 5: "sticks", 8: "sticks"},
        "output": lambda chosen: "minecraft:wooden_axe",
        "description": "crafting table: 3 planks and 2 sticks -> 1 wooden axe",
    },
    "wooden_shovel": {
        "area": "table",
        "slots": {2: "planks", 5: "sticks", 8: "sticks"},
        "output": lambda chosen: "minecraft:wooden_shovel",
        "description": "crafting table: 1 plank over 2 sticks -> 1 wooden shovel",
    },
    "wooden_sword": {
        "area": "table",
        "slots": {2: "planks", 5: "planks", 8: "sticks"},
        "output": lambda chosen: "minecraft:wooden_sword",
        "description": "crafting table: 2 planks over 1 stick -> 1 wooden sword",
    },
    "furnace": {
        "area": "table",
        "slots": {1: "stone", 2: "stone", 3: "stone", 4: "stone", 6: "stone", 7: "stone", 8: "stone", 9: "stone"},
        "output": lambda chosen: "minecraft:furnace",
        "description": "crafting table: 8 cobblestone, cobbled deepslate, or blackstone -> 1 furnace",
    },
    "torch": {
        "area": "table",
        "slots": {2: "coal", 5: "sticks"},
        "output": lambda chosen: "minecraft:torch",
        "description": "crafting table: coal or charcoal over a stick -> 4 torches",
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--recipe", choices=RECIPES, default="planks")
    parser.add_argument("--delay", type=float, default=0.1, help="Seconds to pause after each visible step.")
    parser.add_argument("--list", action="store_true", help="Show the supported recipes.")
    return parser.parse_args()


def show(message: str, delay: float) -> None:
    print(message, flush=True)
    time.sleep(delay)


def slot(slots: list[dict], slot_number: int) -> dict:
    return next(item for item in slots if item["slot"] == slot_number)


def crafting_slots(area: dict) -> set[int]:
    return {area["output"], *area["inputs"]}


def crafting_inputs(slots: list[dict], area: dict) -> list[dict]:
    return [slot(slots, slot_number) for slot_number in area["inputs"]]


def inventory_count(slots: list[dict], area: dict, item_id: str) -> int:
    ignored_slots = crafting_slots(area)
    return sum(
        item.get("count", 0)
        for item in slots
        if item["slot"] not in ignored_slots and item.get("item") == item_id
    )


def open_crafting_area(mc: MinecraftRemote, area: dict, delay: float) -> None:
    state = mc.state()
    if state.get("screen") == area["screen"]:
        return

    if area["screen"] == "InventoryScreen":
        show("Open inventory", delay)
        mc.press("inventory", seconds=0.2)
        time.sleep(delay)
        return

    target = state.get("looking_at", {})
    if target.get("id") != "minecraft:crafting_table":
        print("Look at a crafting table, or open one, then run this table recipe again.")
        raise SystemExit(1)

    show("Open crafting table", delay)
    mc.interact_block(target["x"], target["y"], target["z"])
    deadline = time.monotonic() + 2.0
    while time.monotonic() < deadline:
        if mc.state().get("screen") == area["screen"]:
            time.sleep(delay)
            return
        time.sleep(0.05)

    print("Could not open the crafting table.")
    raise SystemExit(1)


def required_counts(recipe: dict) -> dict[str, int]:
    counts = {}
    for group in recipe["slots"].values():
        counts[group] = counts.get(group, 0) + 1
    return counts


def choose_ingredients(slots: list[dict], area: dict, recipe: dict) -> dict[str, dict] | None:
    ignored_slots = crafting_slots(area)
    chosen = {}
    for group, count in required_counts(recipe).items():
        for item in slots:
            if item["slot"] in ignored_slots:
                continue
            if item.get("item") in GROUPS[group] and item.get("count", 0) >= count:
                chosen[group] = item
                break
        else:
            return None
    return chosen


def output_for(recipe: dict, chosen: dict[str, dict]) -> str:
    return recipe["output"]({group: item["item"] for group, item in chosen.items()})


def existing_output_item(container: dict, area: dict, recipe: dict) -> str | None:
    occupied = {item["slot"]: item for item in crafting_inputs(container["slots"], area) if not item.get("empty")}
    if set(occupied) != set(recipe["slots"]):
        return None

    chosen = {}
    for slot_number, group in recipe["slots"].items():
        item_id = occupied[slot_number].get("item")
        if item_id not in GROUPS[group]:
            return None
        chosen.setdefault(group, occupied[slot_number])

    return output_for(recipe, chosen)


def wait_for_output(mc: MinecraftRemote, area: dict, item_id: str, timeout: float = 2.0) -> tuple[dict, dict]:
    deadline = time.monotonic() + timeout
    container = mc.container()
    while time.monotonic() < deadline:
        output = slot(container["slots"], area["output"])
        if output.get("item") == item_id:
            return container, output
        time.sleep(0.05)
        container = mc.container()
    return container, slot(container["slots"], area["output"])


def shift_click_output(mc: MinecraftRemote, area: dict, output_item: str, delay: float) -> int:
    container, output = wait_for_output(mc, area, output_item)
    if output.get("item") != output_item:
        print("Could not create the expected item in the crafting output slot.")
        raise SystemExit(1)

    before = inventory_count(container["slots"], area, output_item)
    output_count = output["count"]
    show(f"Output is {output_count} {output_item}; shift-click it into inventory", delay)
    mc.click_slot(area["output"], click_type="quick_move")
    time.sleep(delay)

    deadline = time.monotonic() + 2.0
    container = mc.container()
    while time.monotonic() < deadline:
        crafted = inventory_count(container["slots"], area, output_item) - before
        if crafted >= output_count:
            return crafted
        time.sleep(0.05)
        container = mc.container()

    crafted = inventory_count(container["slots"], area, output_item) - before
    if crafted <= 0:
        print(f"Tried to craft {output_item}, but it did not move into inventory.")
        raise SystemExit(1)
    return crafted


def place_ingredients(mc: MinecraftRemote, chosen: dict[str, dict], recipe: dict, delay: float) -> str:
    for group, source in chosen.items():
        show(f"Pick up {source['item']} from slot {source['slot']}", delay)
        mc.click_slot(source["slot"])
        time.sleep(delay)

        for input_slot, slot_group in recipe["slots"].items():
            if slot_group != group:
                continue
            show(f"Place one {source['item']} in crafting slot {input_slot}", delay)
            mc.click_slot(input_slot, button=1)
            time.sleep(delay)

        show(f"Put the remaining {source['item']} stack back in slot {source['slot']}", delay)
        mc.click_slot(source["slot"])
        time.sleep(delay)

    return output_for(recipe, chosen)


def print_recipes() -> None:
    for name, recipe in RECIPES.items():
        area = AREAS[recipe["area"]]
        print(f"{name}: {recipe['description']} ({area['name']})")


args = parse_args()
if args.list:
    print_recipes()
    raise SystemExit(0)

recipe = RECIPES[args.recipe]
area = AREAS[recipe["area"]]

with MinecraftRemote() as mc:
    mc.resume_game()
    open_crafting_area(mc, area, args.delay)

    container = mc.container()
    output_item = existing_output_item(container, area, recipe)
    if output_item is not None:
        crafted = shift_click_output(mc, area, output_item, args.delay)
        print(f"Crafted {crafted} {output_item}.")
        raise SystemExit(0)

    if any(not item.get("empty") for item in crafting_inputs(container["slots"], area)):
        print(f"The {area['name']} grid contains items for a different recipe. Clear it first.")
        raise SystemExit(1)

    chosen = choose_ingredients(container["slots"], area, recipe)
    if chosen is None:
        print(f"Missing ingredients for recipe: {args.recipe}")
        print(recipe["description"])
        raise SystemExit(1)

    output_item = place_ingredients(mc, chosen, recipe, args.delay)
    crafted = shift_click_output(mc, area, output_item, args.delay)
    print(f"Crafted {crafted} {output_item}.")
