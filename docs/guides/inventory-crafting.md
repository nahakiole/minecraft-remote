# Inventory and crafting

Inventory automation uses Minecraft's container menu and click handling. It does not move the OS cursor, so it works consistently across display sizes and operating systems.

## Player inventory versus an open container

`inventory()` reads the player's logical inventory:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        inventory = mc.inventory()
        print("selected hotbar slot:", inventory["selected_hotbar"])
        for slot in inventory["slots"]:
            if not slot["empty"]:
                print(slot["slot"], slot["item"], slot["count"])


if __name__ == "__main__":
    main()
```

`container()` reads the currently active Minecraft menu. With no container screen open, this is the player's current menu; with a chest or crafting table open, the slots and indices follow that screen.

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        menu = mc.container()
        print("container id:", menu["container_id"])
        for slot in menu["slots"]:
            print(slot["slot"], slot["container_slot"], slot["x"], slot["y"])


if __name__ == "__main__":
    main()
```

!!! danger "Read slots after opening the screen"

    Slot numbers are menu indices, not universal item locations. Never reuse a slot number from a different screen without calling `container()` again.

## Find items

Use the exact namespaced item ID:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        logs = mc.find_inventory_item("minecraft:spruce_log")
        total = sum(slot["count"] for slot in logs)
        print(f"Found {total} spruce log(s) in {len(logs)} stack(s)")


if __name__ == "__main__":
    main()
```

For more control, filter the full inventory:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        tools = [
            slot
            for slot in mc.inventory()["slots"]
            if not slot["empty"] and slot["item"].endswith("_pickaxe")
        ]


if __name__ == "__main__":
    main()
```

## Select the hotbar

Hotbar indices are zero-based:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.select_hotbar(0)  # first visible hotbar slot
        mc.select_hotbar(8)  # ninth visible hotbar slot


if __name__ == "__main__":
    main()
```

The server clamps the value to `0..8`. Prefer validating the intended item before selecting:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        hotbar = {
            slot["slot"]: slot
            for slot in mc.inventory()["slots"]
            if 0 <= slot["slot"] <= 8 and not slot["empty"]
        }
        pickaxe_slot = next(
            (number for number, slot in hotbar.items() if slot["item"].endswith("_pickaxe")),
            None,
        )
        if pickaxe_slot is not None:
            mc.select_hotbar(pickaxe_slot)


if __name__ == "__main__":
    main()
```

## Click a slot

`click_slot()` uses the current menu index:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.click_slot(slot=10)                              # normal left pickup
        mc.click_slot(slot=10, button=1)                    # right click
        mc.click_slot(slot=10, click_type="quick_move")    # shift-click


if __name__ == "__main__":
    main()
```

Supported `click_type` values are:

| Value | Aliases | Meaning |
| --- | --- | --- |
| `pickup` | — | Pick up or place the cursor stack |
| `quick_move` | `shift` | Shift-click between inventory regions |
| `swap` | — | Swap with a hotbar slot selected by `button` |
| `clone` | — | Clone in modes where Minecraft allows it |
| `throw` | `drop` | Drop from a slot |
| `quick_craft` | `drag` | Minecraft quick-craft input |
| `pickup_all` | — | Collect matching stacks to the cursor |

The method returns a fresh `container()` snapshot, but screen animations or recipe updates may take another tick. Poll briefly when you depend on an output slot changing.

## Move through several slots

`drag_slots(source, target, over=...)` sends pickup operations through the requested sequence:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.drag_slots(source=10, over=[11, 12], target=13)


if __name__ == "__main__":
    main()
```

This is a low-level cursor-stack sequence, not a high-level “distribute evenly” guarantee. Inspect the resulting menu before continuing.

## Open the inventory

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        if mc.state().get("screen") != "InventoryScreen":
            mc.press("inventory", seconds=0.2)


if __name__ == "__main__":
    main()
```

Screen class names are implementation details from Minecraft and may change with game versions. After version upgrades, verify them with `state()`.

## Crafting pattern

Visible crafting usually follows this loop:

1. Open the inventory or crafting table.
2. Read `container()` and identify the grid slots.
3. Verify the grid is empty or already contains the intended recipe.
4. Pick up an ingredient stack.
5. Right-click recipe slots to place one item in each.
6. Wait for the output slot.
7. Quick-move the output into inventory.
8. Verify the expected item count changed.

The included [`craft_planks.py`](https://github.com/nahakiole/minecraft-remote/blob/main/examples/craft_planks.py) implements this for multiple 2×2 and 3×3 recipes:

```sh
uv run python examples/craft_planks.py --list
uv run python examples/craft_planks.py --recipe planks
uv run python examples/craft_planks.py --recipe chest
uv run python examples/craft_planks.py --recipe wooden_pickaxe
```

For table recipes, look at a crafting table or open one before running the command.

## Verify every mutation

Inventory state can differ from assumptions because the screen changed, the recipe was invalid, or the cursor already held a stack. Build checks around each mutation:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        before = sum(
            slot.get("count", 0)
            for slot in mc.container()["slots"]
            if slot.get("item") == "minecraft:oak_planks"
        )

        mc.click_slot(0, click_type="quick_move")

        after = sum(
            slot.get("count", 0)
            for slot in mc.container()["slots"]
            if slot.get("item") == "minecraft:oak_planks"
        )
        print("plank count changed by", after - before)


if __name__ == "__main__":
    main()
```
