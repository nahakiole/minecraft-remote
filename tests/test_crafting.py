from __future__ import annotations

import re
import unittest
from unittest.mock import patch

from minecraft_remote import MinecraftRemote, MinecraftRemotePauseError, MinecraftRemoteTargetError
from minecraft_remote import crafting
from minecraft_remote.models import Block


def _id(name: str) -> str:
    return name if ":" in name else f"minecraft:{name}"


# The fake game's own recipes, independent of crafting.RECIPES: shape rows
# (trimmed to their used area) and the item for each letter.
PLANKS = [f"minecraft:{wood}_planks" for wood in ("oak", "birch")]
FAKE_RECIPES = [
    (("L",), {"L": {"minecraft:oak_log"}}, "minecraft:oak_planks", 4),
    (("L",), {"L": {"minecraft:birch_log"}}, "minecraft:birch_planks", 4),
    (("P", "P"), {"P": set(PLANKS)}, "minecraft:stick", 4),
    (("PP", "PP"), {"P": set(PLANKS)}, "minecraft:crafting_table", 1),
    (("PPP", "P P", "PPP"), {"P": set(PLANKS)}, "minecraft:chest", 1),
    (("MMM", " S ", " S "), {"M": set(PLANKS), "S": {"minecraft:stick"}}, "minecraft:wooden_pickaxe", 1),
    (("MMM", " S ", " S "), {"M": {"minecraft:iron_ingot"}, "S": {"minecraft:stick"}}, "minecraft:iron_pickaxe", 1),
    (("III", "I I"), {"I": {"minecraft:iron_ingot"}}, "minecraft:iron_helmet", 1),
    (("I I", " I "), {"I": {"minecraft:iron_ingot"}}, "minecraft:bucket", 1),
    (("PIP", "PPP", " P "), {"P": set(PLANKS), "I": {"minecraft:iron_ingot"}}, "minecraft:shield", 1),
    (("PPP", "PPP"), {"P": {"minecraft:spruce_planks"}}, "minecraft:spruce_trapdoor", 2),
    (("HH", "HH"), {"H": {"minecraft:honey_bottle"}}, "minecraft:honey_block", 1),
    (("NNN", "NNN", "NNN"), {"N": {"minecraft:iron_nugget"}}, "minecraft:iron_ingot", 1),
] + [
    (("WWW", "PPP"), {"W": {f"minecraft:{color}_wool"}, "P": set(PLANKS)}, f"minecraft:{color}_bed", 1)
    for color in ("lime", "red")
]
# Shapeless recipes: the ingredients in any cells, one item per cell.
FAKE_SHAPELESS = [
    (["minecraft:iron_ingot", "minecraft:flint"], "minecraft:flint_and_steel", 1),
    (["minecraft:iron_block"], "minecraft:iron_ingot", 9),
    (["minecraft:paper", "minecraft:paper", "minecraft:paper", "minecraft:leather"], "minecraft:book", 1),
]
# What an ingredient leaves in the grid after a craft.
REMAINDERS = {"minecraft:honey_bottle": "minecraft:glass_bottle", "minecraft:milk_bucket": "minecraft:bucket"}


# Ingredients that no recipe in the table makes: mined, smelted, dropped or found.
# A typo in an ingredient name fails the table test instead of the game.
RAW_ITEMS = {f"minecraft:{name}" for name in """
    amethyst_shard apple armadillo_scute baked_potato bamboo beetroot blackstone blaze_rod bone brick
    brown_mushroom carrot carved_pumpkin charcoal cobbled_deepslate cobblestone cocoa_beans cooked_rabbit
    crying_obsidian echo_shard egg ender_pearl feather flint ghast_tear glass glowstone_dust gunpowder
    heart_of_the_sea honey_bottle honeycomb ink_sac melon_slice milk_bucket nautilus_shell nether_star
    netherite_scrap obsidian pumpkin quartz rabbit_hide red_mushroom red_sand sand shulker_shell smooth_stone
    snowball soul_sand soul_soil spider_eye stone string sugar_cane turtle_scute warped_fungus
""".split()}
RAW_ITEMS |= set(crafting.LOG_TO_PLANKS)
RAW_ITEMS |= {f"minecraft:{color}_wool" for color in crafting.COLORS}


class FakeGame:
    """A small model of Minecraft's inventory and crafting menus.

    Logical inventory: 0-8 hotbar, 9-35 main, 36-39 armor, 40 off-hand.
    Inventory menu: 0 result, 1-4 grid, 5-8 armor, 9-35 main, 36-44 hotbar, 45 off-hand.
    Table menu: 0 result, 1-9 grid, 10-36 main, 37-45 hotbar.
    """

    def __init__(self, items: dict[int, tuple[str, int]] | None = None) -> None:
        self.inv: list[list | None] = [None] * 41
        for slot, (item, count) in (items or {}).items():
            self.inv[slot] = [_id(item), count]
        self.inv_grid: list[list | None] = [None] * 4
        self.table_grid: list[list | None] = [None] * 9
        self.menu = "inventory"
        self.container_id = 0
        self.next_id = 1
        self.screen: str | None = None
        self.paused = False
        self.cursor: list | None = None
        self.tables: list[tuple[int, int, int]] = []
        self.refuse_results = False
        self.clicks: list[tuple[int, int, str]] = []
        self.chats: list[str] = []
        self.key_closes_screen = True

    # -- menu mapping -------------------------------------------------
    def _grid(self) -> list:
        return self.inv_grid if self.menu == "inventory" else self.table_grid

    def _width(self) -> int:
        return 2 if self.menu == "inventory" else 3

    def _menu_slots(self) -> list[tuple[str, int, int]]:
        """(where, index, container_slot) for every menu slot, in order."""

        slots = [("result", 0, 0)]
        if self.menu == "inventory":
            slots += [("grid", i, i) for i in range(4)]
            slots += [("inv", 39 - i, 39 - i) for i in range(4)]
            slots += [("inv", i, i) for i in range(9, 36)]
            slots += [("inv", i, i) for i in range(9)]
            slots += [("inv", 40, 40)]
        else:
            slots += [("grid", i, i) for i in range(9)]
            slots += [("inv", i, i) for i in range(9, 36)]
            slots += [("inv", i, i) for i in range(9)]
        return slots

    def _storage_order(self) -> list[int]:
        return list(range(9, 36)) + list(range(9)) + ([40] if self.menu == "inventory" else [])

    def _get(self, where: str, index: int):
        if where == "result":
            return self._result()
        if where == "grid":
            return self._grid()[index]
        return self.inv[index]

    def _set(self, where: str, index: int, stack) -> None:
        if where == "grid":
            self._grid()[index] = stack
        else:
            self.inv[index] = stack

    # -- recipes ------------------------------------------------------
    def _result(self):
        if self.refuse_results:
            return None
        grid, width = self._grid(), self._width()
        cells = [(i // width, i % width, stack[0]) for i, stack in enumerate(grid) if stack]
        if not cells:
            return None
        top = min(r for r, _, _ in cells)
        left = min(c for _, c, _ in cells)
        placed = {(r - top, c - left): item for r, c, item in cells}
        for rows, keys, output, makes in FAKE_RECIPES:
            wanted = {
                (r, c): keys[char]
                for r, row in enumerate(rows)
                for c, char in enumerate(row)
                if char != " "
            }
            if set(wanted) == set(placed) and all(placed[pos] in wanted[pos] for pos in wanted):
                return [output, makes]
        for items, output, makes in FAKE_SHAPELESS:
            if sorted(placed.values()) == sorted(items):
                return [output, makes]
        return None

    def _consume_grid(self) -> None:
        grid = self._grid()
        for i, stack in enumerate(grid):
            if stack:
                stack[1] -= 1
                if stack[1] == 0:
                    grid[i] = [REMAINDERS[stack[0]], 1] if stack[0] in REMAINDERS else None

    def _move_to_storage(self, stack: list) -> None:
        for index in self._storage_order():
            other = self.inv[index]
            if other and other[0] == stack[0] and other[1] < 64:
                moved = min(64 - other[1], stack[1])
                other[1] += moved
                stack[1] -= moved
                if stack[1] == 0:
                    return
        for index in self._storage_order():
            if self.inv[index] is None:
                self.inv[index] = [stack[0], stack[1]]
                stack[1] = 0
                return

    # -- client API used by crafting.py ---------------------------------
    def state(self) -> dict:
        state = {"pause_screen": self.paused, "selected_hotbar": 0}
        if self.screen:
            state["screen"] = self.screen
        return state

    def inventory(self) -> dict:
        return {
            "slots": [
                {"slot": i, "empty": True} if stack is None else
                {"slot": i, "empty": False, "item": stack[0], "count": stack[1]}
                for i, stack in enumerate(self.inv)
            ],
            "selected_hotbar": 0,
        }

    def container(self) -> dict:
        slots = []
        for number, (where, index, container_slot) in enumerate(self._menu_slots()):
            stack = self._get(where, index)
            slot = {"slot": number, "container_slot": container_slot, "empty": stack is None}
            if stack:
                slot.update(item=stack[0], count=stack[1])
            slots.append(slot)
        return {"container_id": self.container_id, "slots": slots}

    def click_slot(self, slot: int, button: int = 0, click_type: str = "pickup") -> dict:
        self.clicks.append((slot, button, click_type))
        where, index, _ = self._menu_slots()[slot]
        if where == "result":
            result = self._result()
            if result is not None:
                if click_type == "quick_move":
                    stack = list(result)
                    self._move_to_storage(stack)
                    if stack[1] == 0:
                        self._consume_grid()
                elif self.cursor is None:
                    self.cursor = list(result)
                    self._consume_grid()
            return self.container()
        stack = self._get(where, index)
        if click_type == "quick_move":
            if stack and where == "grid":
                self._move_to_storage(stack)
                if stack[1] == 0:
                    self._set(where, index, None)
            return self.container()
        if button == 0:
            if self.cursor is None:
                self.cursor, stack = stack, None
                self._set(where, index, None)
            elif stack is None:
                self._set(where, index, self.cursor)
                self.cursor = None
            elif stack[0] == self.cursor[0]:
                stack[1] += self.cursor[1]
                self.cursor = None
            else:
                self._set(where, index, self.cursor)
                self.cursor = stack
        else:
            if self.cursor is None:
                if stack:
                    half = (stack[1] + 1) // 2
                    self.cursor = [stack[0], half]
                    stack[1] -= half
                    if stack[1] == 0:
                        self._set(where, index, None)
            elif stack is None or stack[0] == self.cursor[0]:
                if stack is None:
                    self._set(where, index, [self.cursor[0], 1])
                else:
                    stack[1] += 1
                self.cursor[1] -= 1
                if self.cursor[1] == 0:
                    self.cursor = None
        return self.container()

    def find_nearby_blocks(self, block_id: str, radius: int = 8) -> list[Block]:
        assert block_id == "crafting_table"
        return [
            Block({"id": "minecraft:crafting_table", "x": x, "y": y, "z": z, "distance": 2.0})
            for x, y, z in self.tables
        ]

    def interact_block(self, x, y=None, z=None) -> dict:
        if self.paused:
            raise MinecraftRemotePauseError("Game is paused")
        position = (x.x, x.y, x.z) if isinstance(x, Block) else (x, y, z)
        if position in self.tables:
            self._close_menu()
            self.menu = "table"
            self.container_id = self.next_id
            self.next_id += 1
            self.screen = "CraftingScreen"
        return self.state()

    def _close_menu(self) -> None:
        for i, stack in enumerate(self._grid()):
            if stack:
                self._move_to_storage(stack)
                self._grid()[i] = None
        self.menu, self.container_id, self.screen = "inventory", 0, None

    def press(self, key: str, seconds: float = 0.1, blocking: bool = True, async_: bool = False) -> dict:
        if self.paused:
            raise MinecraftRemotePauseError("Game is paused")
        if key == "inventory" and self.screen == "CraftingScreen" and self.key_closes_screen:
            self._close_menu()
        return {"ok": True}

    def close_screen(self) -> dict:
        if self.paused:
            raise MinecraftRemotePauseError("Game is paused")
        if self.screen == "CraftingScreen" and self.key_closes_screen:
            self._close_menu()
        return self.state()

    def chat(self, *parts) -> dict:
        self.chats.append(" ".join(str(part) for part in parts))
        return {"ok": True}

    # -- helpers for assertions ---------------------------------------
    def total(self, item: str) -> int:
        return sum(stack[1] for stack in self.inv if stack and stack[0] == _id(item))

    def grid_empty(self) -> bool:
        return all(stack is None for stack in self.inv_grid + self.table_grid)


class CraftingTests(unittest.TestCase):
    def setUp(self) -> None:
        patcher = patch.object(crafting, "POLL_SECONDS", 0)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ("RESULT_TIMEOUT", "OPEN_TIMEOUT", "CLOSE_TIMEOUT"):
            patcher = patch.object(crafting, name, 0.05)
            patcher.start()
            self.addCleanup(patcher.stop)

    def assert_clean(self, game: FakeGame) -> None:
        self.assertIsNone(game.cursor, "an item was left on the cursor")
        self.assertTrue(game.grid_empty(), "items were left in a crafting grid")

    def test_planks_in_inventory_grid_without_opening_a_screen(self) -> None:
        game = FakeGame({3: ("oak_log", 5)})

        result = crafting.craft(game, "oak_planks")

        self.assertEqual(result, {"item": "minecraft:oak_planks", "crafted": 1, "count": 4})
        self.assertEqual(game.total("oak_log"), 4)
        self.assertIsNone(game.screen)
        self.assert_clean(game)

    def test_generic_planks_and_prefix_use_whatever_logs_you_have(self) -> None:
        game = FakeGame({12: ("birch_log", 1)})

        result = crafting.craft(game, "minecraft:planks")

        self.assertEqual(result, {"item": "minecraft:birch_planks", "crafted": 1, "count": 4})
        self.assert_clean(game)

    def test_sticks_use_one_kind_of_planks_in_a_column(self) -> None:
        game = FakeGame({0: ("birch_planks", 1), 1: ("oak_planks", 3)})

        result = crafting.craft(game, "stick")

        self.assertEqual(result["item"], "minecraft:stick")
        self.assertEqual(result["count"], 4)
        self.assertEqual(game.total("oak_planks"), 1)
        self.assertEqual(game.total("birch_planks"), 1)
        self.assert_clean(game)

    def test_count_repeats_the_craft(self) -> None:
        game = FakeGame({0: ("oak_planks", 6)})

        result = crafting.craft(game, "sticks", count=3)

        self.assertEqual(result, {"item": "minecraft:stick", "crafted": 3, "count": 12})
        self.assertEqual(game.total("oak_planks"), 0)
        self.assert_clean(game)

    def test_ingredients_spread_over_several_stacks(self) -> None:
        game = FakeGame({0: ("oak_planks", 1), 20: ("oak_planks", 1), 30: ("oak_planks", 2)})

        result = crafting.craft(game, "crafting_table")

        self.assertEqual(result["count"], 1)
        self.assertEqual(game.total("oak_planks"), 0)
        self.assert_clean(game)

    def test_three_by_three_at_an_already_open_table(self) -> None:
        game = FakeGame({0: ("oak_planks", 10)})
        game.tables = [(1, 64, 1)]
        game.interact_block(1, 64, 1)
        opened_id = game.container_id

        result = crafting.craft(game, "chest")

        self.assertEqual(result, {"item": "minecraft:chest", "crafted": 1, "count": 1})
        self.assertEqual(game.total("oak_planks"), 2)
        self.assertEqual(game.screen, "CraftingScreen", "a table the player opened stays open")
        self.assertEqual(game.container_id, opened_id)
        self.assert_clean(game)

    def test_small_recipe_uses_open_table(self) -> None:
        game = FakeGame({0: ("oak_log", 1)})
        game.tables = [(1, 64, 1)]
        game.interact_block(1, 64, 1)

        crafting.craft(game, "oak_planks")

        self.assertEqual(game.total("oak_planks"), 4)
        self.assertEqual(game.screen, "CraftingScreen")
        self.assertIn((1, 1, "pickup"), game.clicks)
        self.assert_clean(game)

    def test_opens_nearby_table_and_closes_it_again(self) -> None:
        game = FakeGame({0: ("oak_planks", 3), 5: ("stick", 2)})
        game.tables = [(4, 70, -2)]

        result = crafting.craft(game, "wooden_pickaxe")

        self.assertEqual(result, {"item": "minecraft:wooden_pickaxe", "crafted": 1, "count": 1})
        self.assertIsNone(game.screen)
        self.assertEqual(game.container_id, 0)
        self.assertEqual(game.total("stick"), 0)
        self.assert_clean(game)

    def test_table_that_does_not_close_leaves_a_chat_hint(self) -> None:
        game = FakeGame({0: ("oak_planks", 8)})
        game.tables = [(4, 70, -2)]
        game.key_closes_screen = False

        crafting.craft(game, "chest")

        self.assertEqual(game.total("chest"), 1)
        self.assertIn("Press Escape", game.chats[-1])

    def test_missing_ingredients_message(self) -> None:
        game = FakeGame({0: ("oak_log", 1)})

        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            crafting.craft(game, "stick")

        self.assertEqual(
            str(caught.exception), 'To craft stick you need 2 planks. You have 0. Try mc.craft("planks") first.'
        )
        self.assertEqual(game.clicks, [])

    def test_missing_ingredients_message_with_count(self) -> None:
        game = FakeGame({0: ("oak_planks", 2)})

        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            crafting.craft(game, "stick", count=3)

        self.assertEqual(str(caught.exception), "To craft stick 3 times you need 6 planks. You have 2.")

    def test_mixed_kinds_are_not_mixed_in_one_craft(self) -> None:
        game = FakeGame({0: ("oak_planks", 1), 1: ("birch_planks", 1)})

        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            crafting.craft(game, "stick")

        self.assertIn("of one kind", str(caught.exception))
        self.assertEqual(game.clicks, [])

    def test_no_table_message(self) -> None:
        game = FakeGame({0: ("oak_planks", 8)})

        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            crafting.craft(game, "chest")

        self.assertEqual(
            str(caught.exception),
            "Crafting chest needs a crafting table. Place one within 4 blocks and try again.",
        )
        self.assertEqual(game.clicks, [])

    def test_unknown_recipe_suggests_close_names(self) -> None:
        game = FakeGame()

        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            crafting.craft(game, "oak_plank")

        message = str(caught.exception)
        self.assertTrue(message.startswith('I do not know a recipe for "oak_plank". Did you mean "oak_planks"'))
        self.assertTrue(message.endswith("Try mc.recipes() to see what I can craft."))

    def test_unknown_recipe_without_suggestion(self) -> None:
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            crafting.craft(FakeGame(), "xyz")

        self.assertEqual(
            str(caught.exception),
            'I do not know a recipe for "xyz". Try mc.recipes() to see what I can craft.',
        )

    def test_failed_verification_cleans_the_grid(self) -> None:
        game = FakeGame({0: ("oak_planks", 4)})
        game.refuse_results = True

        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            crafting.craft(game, "crafting_table")

        self.assertIn("did not make crafting_table", str(caught.exception))
        self.assertEqual(game.total("oak_planks"), 4)
        self.assert_clean(game)

    def test_failed_verification_at_a_table_closes_it(self) -> None:
        game = FakeGame({0: ("oak_planks", 8)})
        game.tables = [(4, 70, -2)]
        game.refuse_results = True

        with self.assertRaises(MinecraftRemoteTargetError):
            crafting.craft(game, "chest")

        self.assertEqual(game.total("oak_planks"), 8)
        self.assertIsNone(game.screen)
        self.assert_clean(game)

    def test_leftovers_in_the_grid_are_cleared_first(self) -> None:
        game = FakeGame({0: ("oak_log", 1)})
        game.inv_grid[3] = ["minecraft:dirt", 2]

        crafting.craft(game, "oak_planks")

        self.assertEqual(game.total("dirt"), 2)
        self.assertEqual(game.total("oak_planks"), 4)
        self.assert_clean(game)

    def test_error_while_carrying_puts_the_stack_back(self) -> None:
        game = FakeGame({7: ("oak_planks", 5)})
        original_click = game.click_slot
        calls = {"n": 0}

        def flaky_click(slot, button=0, click_type="pickup"):
            calls["n"] += 1
            if button == 1 and calls["n"] == 3:
                raise MinecraftRemoteTargetError("socket hiccup")
            return original_click(slot, button, click_type)

        game.click_slot = flaky_click

        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            crafting.craft(game, "crafting_table")

        self.assertEqual(str(caught.exception), "socket hiccup")
        self.assertEqual(game.total("oak_planks"), 5)
        self.assert_clean(game)

    def test_pause_before_crafting_stops(self) -> None:
        game = FakeGame({0: ("oak_log", 1)})
        game.paused = True

        with self.assertRaises(MinecraftRemotePauseError):
            crafting.craft(game, "oak_planks")
        self.assertEqual(game.clicks, [])

    def test_pause_while_opening_table_propagates(self) -> None:
        game = FakeGame({0: ("oak_planks", 8)})
        game.tables = [(4, 70, -2)]
        original_state = game.state
        game.state = lambda: {**original_state(), "pause_screen": False}
        game.paused = True  # interact_block sees the pause menu

        with self.assertRaises(MinecraftRemotePauseError):
            crafting.craft(game, "chest")
        self.assert_clean(game)

    def test_pause_during_cleanup_replaces_the_original_error(self) -> None:
        game = FakeGame({0: ("oak_planks", 8)})
        game.tables = [(4, 70, -2)]
        game.refuse_results = True

        def paused_press(*args, **kwargs):
            raise MinecraftRemotePauseError("Game is paused")

        game.press = paused_press
        game.close_screen = paused_press

        with self.assertRaises(MinecraftRemotePauseError) as caught:
            crafting.craft(game, "chest")
        self.assertIsInstance(caught.exception.__cause__, MinecraftRemoteTargetError)
        self.assert_clean(game)

    # -- recipes added for advancements ---------------------------------
    def craft_at_table(self, items: dict, name: str, count: int = 1) -> tuple[FakeGame, dict]:
        game = FakeGame(items)
        game.tables = [(4, 70, -2)]
        result = crafting.craft(game, name, count=count)
        self.assertIsNone(game.screen)
        self.assert_clean(game)
        return game, result

    def test_armor_piece(self) -> None:
        game, result = self.craft_at_table({0: ("iron_ingot", 7)}, "iron_helmet")

        self.assertEqual(result, {"item": "minecraft:iron_helmet", "crafted": 1, "count": 1})
        self.assertEqual(game.total("iron_ingot"), 2)

    def test_shield_uses_any_planks(self) -> None:
        game, result = self.craft_at_table({0: ("birch_planks", 6), 1: ("iron_ingot", 1)}, "shield")

        self.assertEqual(result["item"], "minecraft:shield")
        self.assertEqual(game.total("birch_planks"), 0)
        self.assertEqual(game.total("iron_ingot"), 0)

    def test_bed_takes_its_colour_from_the_wool(self) -> None:
        game, result = self.craft_at_table({0: ("lime_wool", 3), 1: ("oak_planks", 2), 2: ("birch_planks", 3)}, "bed")

        self.assertEqual(result, {"item": "minecraft:lime_bed", "crafted": 1, "count": 1})
        self.assertEqual(game.total("lime_wool"), 0)
        self.assertEqual(game.total("oak_planks") + game.total("birch_planks"), 2)

    def test_shapeless_recipe_in_the_inventory_grid(self) -> None:
        game = FakeGame({4: ("flint", 2), 9: ("iron_ingot", 1)})

        result = crafting.craft(game, "flint_and_steel")

        self.assertEqual(result, {"item": "minecraft:flint_and_steel", "crafted": 1, "count": 1})
        self.assertEqual(game.total("flint"), 1)
        self.assertIsNone(game.screen)
        self.assert_clean(game)

    def test_four_item_shapeless_book_fits_the_inventory_grid(self) -> None:
        game = FakeGame({0: ("paper", 3), 1: ("leather", 1)})

        result = crafting.craft(game, "book")

        self.assertEqual(result["count"], 1)
        self.assertIsNone(game.screen)
        self.assert_clean(game)

    def test_wood_type_recipe(self) -> None:
        game, result = self.craft_at_table({0: ("spruce_planks", 12)}, "spruce_trapdoors", count=2)

        self.assertEqual(result, {"item": "minecraft:spruce_trapdoor", "crafted": 2, "count": 4})
        self.assertEqual(game.total("spruce_planks"), 0)

    def test_wood_type_recipe_needs_its_own_planks(self) -> None:
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            crafting.craft(FakeGame({0: ("oak_planks", 6), 1: ("spruce_log", 2)}), "spruce_trapdoor")

        self.assertEqual(
            str(caught.exception),
            'To craft spruce_trapdoor you need 6 spruce_planks. You have 0. Try mc.craft("spruce_planks", count=2) first.',
        )

    def test_bucket(self) -> None:
        game, result = self.craft_at_table({0: ("iron_ingot", 3)}, "bucket")

        self.assertEqual(result, {"item": "minecraft:bucket", "crafted": 1, "count": 1})
        self.assertEqual(game.total("iron_ingot"), 0)

    def test_leftover_bottles_go_back_to_the_inventory(self) -> None:
        game = FakeGame({0: ("honey_bottle", 8)})

        result = crafting.craft(game, "honey_block", count=2)

        self.assertEqual(result, {"item": "minecraft:honey_block", "crafted": 2, "count": 2})
        self.assertEqual(game.total("glass_bottle"), 8)
        self.assert_clean(game)

    def test_item_with_two_recipes_uses_the_one_you_have_items_for(self) -> None:
        game = FakeGame({0: ("iron_block", 1)})

        result = crafting.craft(game, "iron_ingot")

        self.assertEqual(result, {"item": "minecraft:iron_ingot", "crafted": 1, "count": 9})
        self.assertEqual(game.total("iron_block"), 0)
        self.assert_clean(game)

    def test_item_with_two_recipes_explains_both(self) -> None:
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            crafting.craft(FakeGame({0: ("iron_nugget", 4)}), "iron_ingot")

        self.assertEqual(
            str(caught.exception),
            "To craft iron_ingot you need 9 iron_nugget. You have 4. "
            "Another recipe for iron_ingot uses 1 iron_block.",
        )

    def test_missing_stick_hint(self) -> None:
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            crafting.craft(FakeGame({0: ("iron_ingot", 3), 1: ("oak_planks", 2)}), "iron_pickaxe")

        self.assertEqual(
            str(caught.exception),
            'To craft iron_pickaxe you need 2 stick. You have 0. Try mc.craft("stick") first.',
        )

    def test_no_hint_when_the_ingredient_cannot_be_made_either(self) -> None:
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            crafting.craft(FakeGame({0: ("stick", 2)}), "iron_pickaxe")

        self.assertEqual(str(caught.exception), "To craft iron_pickaxe you need 3 iron_ingot. You have 0.")

    def test_eye_of_ender_alias(self) -> None:
        self.assertEqual(crafting.find_recipe("eye_of_ender").output, "minecraft:ender_eye")

    def test_bad_count(self) -> None:
        for bad in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                crafting.craft(FakeGame({0: ("oak_log", 1)}), "oak_planks", count=bad)


class RecipeTableTests(unittest.TestCase):
    def test_recipes_are_sorted_short_names(self) -> None:
        names = MinecraftRemote().recipes()

        self.assertEqual(names, sorted(names))
        for name in (
            "oak_planks", "pale_oak_planks", "planks", "stick", "crafting_table", "chest", "furnace",
            "torch", "ladder", "wooden_pickaxe", "stone_axe", "iron_shovel", "golden_sword",
            "diamond_hoe", "bread", "bowl", "bucket", "spruce_door", "oak_fence", "birch_fence_gate",
            "cherry_slab", "dark_oak_stairs", "cobblestone_slab", "cobblestone_stairs", "stone_slab",
            "stone_stairs", "cobblestone_wall", "white_bed", "red_bed", "paper",
        ):
            self.assertIn(name, names)
        for name in (
            "iron_helmet", "diamond_chestplate", "golden_leggings", "leather_boots", "shield", "turtle_helmet",
            "bow", "crossbow", "arrow", "fishing_rod", "flint_and_steel", "shears", "compass", "clock",
            "spyglass", "brush", "book", "enchanting_table", "bookshelf", "anvil", "brewing_stand", "beacon",
            "respawn_anchor", "lodestone", "ender_eye", "ender_chest", "end_crystal", "iron_block", "iron_ingot",
            "iron_nugget", "netherite_ingot", "bed", "oak_boat", "bamboo_raft", "warped_sign", "oak_trapdoor",
            "sugar", "bone_meal", "firework_rocket", "golden_apple", "cake", "decorated_pot", "glass_bottle",
        ):
            self.assertIn(name, names)
        # Items with two recipes are listed once, by item name.
        self.assertNotIn("iron_ingot_from_nuggets", names)
        self.assertNotIn("crimson_boat", names)
        self.assertTrue(all(":" not in name and "*" not in name for name in names))
        self.assertEqual(len(names), len(set(names)))

    def test_recipes_filter(self) -> None:
        self.assertEqual(
            crafting.recipe_names("*_helmet"),
            ["copper_helmet", "diamond_helmet", "golden_helmet", "iron_helmet", "leather_helmet", "turtle_helmet"],
        )
        self.assertIn("iron_pickaxe", crafting.recipe_names("minecraft:iron_*"))
        self.assertNotIn("golden_pickaxe", crafting.recipe_names("iron_*"))
        self.assertEqual(crafting.recipe_names("iron_ingot"), ["iron_ingot"])
        self.assertEqual(crafting.recipe_names("nothing_*"), [])

    def test_craftable_now(self) -> None:
        inventory = FakeGame({0: ("oak_planks", 4), 1: ("iron_ingot", 3)}).inventory()

        names = crafting.craftable_now(inventory)

        self.assertTrue({"stick", "crafting_table", "bucket", "shears", "oak_pressure_plate"} <= set(names))
        self.assertFalse({"iron_pickaxe", "chest", "iron_block", "shield"} & set(names))
        self.assertEqual(crafting.craftable_now(inventory, "iron_*"), ["iron_nugget"])

    def test_every_recipe_is_well_formed(self) -> None:
        outputs = set()
        for recipe in crafting.RECIPES.values():
            outputs.update([recipe.output] if recipe.output else recipe.output_from.values())
        valid_id = re.compile(r"^minecraft:[a-z][a-z0-9_]*[a-z0-9]$")
        for name, recipe in crafting.RECIPES.items():
            with self.subTest(name):
                self.assertEqual(recipe.name, name)
                self.assertRegex(name, r"^[a-z][a-z0-9_]*[a-z0-9]$")
                self.assertLessEqual(recipe.width, 3)
                self.assertLessEqual(recipe.height, 3)
                self.assertTrue(all(row.strip() for row in recipe.rows), "no empty rows")
                self.assertTrue(any(row[:1] not in ("", " ") for row in recipe.rows), "no empty first column")
                self.assertEqual(set(recipe.needs()), set(recipe.keys))
                self.assertLessEqual(sum(recipe.needs().values()), 9)
                self.assertTrue(1 <= recipe.makes <= 64)
                if recipe.fits_inventory_grid:
                    self.assertLessEqual(sum(recipe.needs().values()), 4)
                for key, ingredient in recipe.keys.items():
                    self.assertTrue(ingredient.items, key)
                    self.assertEqual(len(ingredient.items), len(set(ingredient.items)), key)
                    for item in ingredient.items:
                        self.assertRegex(item, valid_id)
                        self.assertTrue(item in outputs or item in RAW_ITEMS, f"unknown ingredient {item}")
                choices = [recipe.keys[recipe.output_key].items] if recipe.output_key else [()]
                for item in choices[0] or (None,):
                    choice = {k: v.items[0] for k, v in recipe.keys.items()}
                    if item is not None:
                        choice[recipe.output_key] = item
                    self.assertRegex(recipe.output_for(choice), valid_id)
                if recipe.item:
                    self.assertTrue(name.startswith(recipe.item + "_"), "variant names start with their item")
                    self.assertEqual(recipe.output, f"minecraft:{recipe.item}")
                elif recipe.output:
                    self.assertEqual(recipe.output, f"minecraft:{name}")

    def test_every_name_finds_its_recipes(self) -> None:
        for name in crafting.recipe_names():
            with self.subTest(name):
                recipes = crafting.find_recipes(name)
                self.assertTrue(all(recipe.title == name for recipe in recipes))
                self.assertEqual(crafting.find_recipes(f"minecraft:{name}"), recipes)

    def test_shapeless_recipes_are_marked(self) -> None:
        for name in ("book", "flint_and_steel", "firework_rocket", "netherite_ingot", "ender_eye", "oak_chest_boat"):
            self.assertTrue(crafting.RECIPES[name].shapeless, name)
        self.assertEqual(crafting.RECIPES["netherite_ingot"].needs(), {"A": 4, "B": 4})
        self.assertFalse(crafting.RECIPES["shield"].shapeless)

    def test_bed_matches_wool_colour(self) -> None:
        recipe = crafting.RECIPES["lime_bed"]
        self.assertEqual(recipe.keys["W"].items, ("minecraft:lime_wool",))
        self.assertEqual(recipe.output, "minecraft:lime_bed")

    def test_two_by_two_recipes(self) -> None:
        small = {name for name, recipe in crafting.RECIPES.items() if recipe.fits_inventory_grid}
        self.assertTrue({
            "oak_planks", "planks", "stick", "crafting_table", "torch", "book", "flint_and_steel", "shears",
            "ender_eye", "loom", "iron_nugget", "iron_ingot_from_iron_block", "firework_rocket",
        } <= small)
        self.assertFalse({
            "chest", "wooden_pickaxe", "oak_door", "white_bed", "bed", "iron_helmet", "iron_boots", "shield",
            "bow", "bucket", "netherite_ingot", "beetroot_soup", "iron_ingot_from_nuggets",
        } & small)

    def test_generated_wood_recipes(self) -> None:
        for wood in crafting.WOOD_TYPES:
            for kind in ("door", "trapdoor", "fence", "fence_gate", "slab", "stairs", "sign", "pressure_plate", "button"):
                recipe = crafting.RECIPES[f"{wood}_{kind}"]
                self.assertIn(f"minecraft:{wood}_planks", recipe.keys["P"].items)
                self.assertEqual(len(recipe.keys["P"].items), 1, "one wood type only")
        self.assertEqual(crafting.RECIPES["cherry_boat"].keys["P"].items, ("minecraft:cherry_planks",))

    def test_bed_from_any_wool(self) -> None:
        recipe = crafting.RECIPES["bed"]
        self.assertEqual(len(recipe.keys["W"].items), 16)
        self.assertEqual(recipe.output_for({"W": "minecraft:cyan_wool", "P": "minecraft:oak_planks"}), "minecraft:cyan_bed")

    def test_tag_ingredients(self) -> None:
        self.assertNotIn("minecraft:bamboo_block", crafting.RECIPES["campfire"].keys["L"].items)
        self.assertIn("minecraft:crimson_stem", crafting.RECIPES["smoker"].keys["L"].items)
        self.assertIn("minecraft:blackstone", crafting.RECIPES["stone_pickaxe"].keys["M"].items)
        self.assertIn("minecraft:bamboo_slab", crafting.RECIPES["barrel"].keys["S"].items)

    def test_client_craft_delegates(self) -> None:
        client = MinecraftRemote()
        with patch.object(crafting, "craft", return_value={"item": "x", "crafted": 1, "count": 1}) as fake:
            self.assertEqual(client.craft("stick", count=2), {"item": "x", "crafted": 1, "count": 1})
        fake.assert_called_once_with(client, "stick", 2)


if __name__ == "__main__":
    unittest.main()
