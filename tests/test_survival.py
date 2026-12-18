from __future__ import annotations

import unittest
from unittest.mock import patch

from minecraft_remote import (
    MinecraftRemote,
    MinecraftRemoteCommandError,
    MinecraftRemotePauseError,
    MinecraftRemoteTargetError,
)
from minecraft_remote.survival import Advancement, SurvivalHelpers, Trade


def _id(name: str) -> str:
    return name if ":" in name else f"minecraft:{name}"


SMELTS = {"minecraft:raw_iron": "minecraft:iron_ingot", "minecraft:beef": "minecraft:cooked_beef"}
FUEL = {"minecraft:coal": 8, "minecraft:oak_planks": 1.5, "minecraft:stick": 0.5}


class Clock:
    """Fake time: sleeping moves the clock forward, and so does every command."""

    def __init__(self) -> None:
        self.now = 1000.0

    def sleep(self, seconds: float) -> None:
        self.now += max(0.0, seconds)

    def monotonic(self) -> float:
        return self.now


class FakeGame:
    """A small model of the parts of Minecraft the survival helpers use.

    Logical inventory: 0-8 hotbar, 9-35 main, 36 feet, 37 legs, 38 chest, 39 head, 40 off-hand.
    Player menu: 0-4 crafting, 5-8 armor (head..feet), 9-35 main, 36-44 hotbar, 45 off-hand.
    Other menus: their own slots first, then 27 main and 9 hotbar slots.
    """

    MENU_SIZES = {"furnace": 3, "smoker": 3, "blast_furnace": 3, "merchant": 3, "enchantment": 2}

    def __init__(self, clock: Clock, items: dict[int, tuple[str, int]] | None = None) -> None:
        self.clock = clock
        self.inv: list[list | None] = [None] * 41
        for slot, (item, count) in (items or {}).items():
            self.inv[slot] = [_id(item), count]
        self.selected = 0
        self.state_extra: dict = {}
        self.food = 20
        self.health = 20.0
        self.level = 0
        self.alive = True
        self.time_of_day = 18000
        self.sleeping = False
        self.menu = "inventory"
        self.extra: list[list | None] = []
        self.container_id = 0
        self.cursor: list | None = None
        self.blocks: list[dict] = []
        self.entities: list[dict] = []
        self.keys: list[tuple[str, bool]] = []
        self.calls: list[tuple[str, dict]] = []
        self.using_ticks = 0
        self.burn = 0.0
        self.offers: list[dict] = []
        self.payment_offer: int | None = None
        self.hits_to_kill = 3
        self.hits = 0
        self.advancement_list: list[dict] = []
        self.dimension = "minecraft:overworld"

    # -- menus ------------------------------------------------------------
    def _menu_slots(self) -> list[tuple[str, int]]:
        if self.menu == "inventory":
            slots = [("none", i) for i in range(5)] + [("inv", 39 - i) for i in range(4)]
            return slots + [("inv", i) for i in range(9, 36)] + [("inv", i) for i in range(9)] + [("inv", 40)]
        own = [("extra", i) for i in range(len(self.extra))]
        return own + [("inv", i) for i in range(9, 36)] + [("inv", i) for i in range(9)]

    def _get(self, number: int):
        where, index = self._menu_slots()[number]
        if where == "inv":
            return self.inv[index]
        if where == "extra":
            return self.extra[index]
        return None

    def _set(self, number: int, value) -> None:
        where, index = self._menu_slots()[number]
        value = value if value and value[1] > 0 else None
        if where == "inv":
            self.inv[index] = value
        elif where == "extra":
            self.extra[index] = value

    def _stack_json(self, value) -> dict:
        if not value:
            return {"empty": True}
        return {"empty": False, "item": value[0], "count": value[1], "max_count": 64}

    def container(self) -> dict:
        slots = []
        for number, (where, index) in enumerate(self._menu_slots()):
            entry = self._stack_json(self._get(number))
            entry.update({"slot": number, "container_slot": index})
            slots.append(entry)
        result = {"container_id": self.container_id, "kind": self.menu, "slots": slots}
        if self.menu in ("furnace", "smoker", "blast_furnace"):
            result["lit"] = self.burn > 0
            result["cook_progress"] = 0.5
        if self.menu == "merchant":
            result["offers"] = [
                {"index": i, "cost": self._stack_json([_id(o["cost"][0]), o["cost"][1]]),
                 "cost_2": {"empty": True},
                 "result": self._stack_json([_id(o["result"][0]), o["result"][1]]),
                 "out_of_stock": o.get("out_of_stock", False)}
                for i, o in enumerate(self.offers)
            ]
        if self.menu == "enchantment":
            ready = self.extra[0] and self.extra[1]
            result["enchant_costs"] = [2, 5, 10] if ready else [0, 0, 0]
        return result

    def _tick_furnace(self) -> None:
        if self.menu not in ("furnace", "smoker", "blast_furnace"):
            return
        source, fuel, output = self.extra
        if not source or source[0] not in SMELTS:
            return
        if self.burn <= 0:
            if not fuel or fuel[0] not in FUEL:
                return
            self.burn += FUEL[fuel[0]]
            fuel[1] -= 1
            if fuel[1] <= 0:
                self.extra[1] = None
        result = SMELTS[source[0]]
        if output and output[0] != result:
            return
        self.burn -= 1
        source[1] -= 1
        if source[1] <= 0:
            self.extra[0] = None
        self.extra[2] = [result, (output[1] if output else 0) + 1]

    def _open(self, menu: str) -> None:
        self.menu = menu
        self.extra = [None] * self.MENU_SIZES[menu]
        self.container_id += 1

    def _close(self) -> None:
        for stack in self.extra:
            if stack:
                self._give(stack[0], stack[1])
        self.menu, self.extra = "inventory", []
        self.container_id = 0

    def _give(self, item: str, count: int) -> int:
        for index in list(range(9)) + list(range(9, 36)):
            if self.inv[index] and self.inv[index][0] == item and self.inv[index][1] < 64:
                room = min(count, 64 - self.inv[index][1])
                self.inv[index][1] += room
                count -= room
            if count <= 0:
                return 0
        for index in list(range(9)) + list(range(9, 36)):
            if self.inv[index] is None:
                self.inv[index] = [item, count]
                return 0
        return count

    def click(self, slot: int, button: int, click_type: str) -> None:
        stack = self._get(slot)
        if click_type == "pickup":
            if self.menu == "merchant" and slot == 2:
                if stack and self.cursor is None:
                    self.cursor = list(stack)
                    self._pay()
                return
            if self.cursor is None:
                if stack:
                    self.cursor = list(stack)
                    self._set(slot, None)
            elif button == 1:
                if stack is None:
                    self._set(slot, [self.cursor[0], 1])
                    self.cursor[1] -= 1
                elif stack[0] == self.cursor[0]:
                    stack[1] += 1
                    self.cursor[1] -= 1
                if self.cursor[1] <= 0:
                    self.cursor = None
            else:
                if stack is None:
                    self._set(slot, self.cursor)
                    self.cursor = None
                elif stack[0] == self.cursor[0]:
                    room = min(64 - stack[1], self.cursor[1])
                    stack[1] += room
                    self.cursor[1] -= room
                    if self.cursor[1] <= 0:
                        self.cursor = None
                else:
                    self._set(slot, self.cursor)
                    self.cursor = list(stack)
        elif click_type == "quick_move":
            if stack and self._menu_slots()[slot][0] == "extra":
                if self.menu == "merchant" and slot == 2:
                    self._give(stack[0], stack[1])
                    self._pay()
                    return
                left = self._give(stack[0], stack[1])
                self._set(slot, [stack[0], left])
            elif stack and self.menu == "inventory" and 9 <= slot <= 44:
                armor = {"minecraft:carved_pumpkin": 39}.get(stack[0])
                if armor is not None and self.inv[armor] is None:
                    self.inv[armor] = list(stack)
                    self._set(slot, None)
        elif click_type == "throw":
            if stack:
                self._set(slot, [stack[0], 0 if button == 1 else stack[1] - 1])
        elif click_type == "swap":
            target = 40 if button == 40 else button
            other = self.inv[target]
            self.inv[target] = list(stack) if stack else None
            self._set(slot, other)

    # -- trading ----------------------------------------------------------
    def _select_trade(self, index: int) -> None:
        offer = self.offers[index]
        item, need = _id(offer["cost"][0]), offer["cost"][1]
        have = self.extra[0][1] if self.extra[0] else 0
        for slot in list(range(9, 36)) + list(range(9)):
            stack = self.inv[slot]
            if have >= need:
                break
            if stack and stack[0] == item:
                take = min(need - have, stack[1])
                stack[1] -= take
                have += take
                if stack[1] <= 0:
                    self.inv[slot] = None
        self.extra[0] = [item, have] if have else None
        self.payment_offer = index
        self._update_result()

    def _update_result(self) -> None:
        offer = self.offers[self.payment_offer]
        paid = self.extra[0]
        if paid and paid[1] >= offer["cost"][1]:
            self.extra[2] = [_id(offer["result"][0]), offer["result"][1]]
        else:
            self.extra[2] = None

    def _pay(self) -> None:
        offer = self.offers[self.payment_offer]
        self.extra[0][1] -= offer["cost"][1]
        if self.extra[0][1] <= 0:
            self.extra[0] = None
        self._update_result()

    # -- the command entry point --------------------------------------------
    def state(self) -> dict:
        screen = None if self.menu == "inventory" else "SomeScreen"
        if self.using_ticks and ("use", True) in self.keys[-1:]:
            self.using_ticks -= 1
            if self.using_ticks == 0:
                held = self.inv[self.selected]
                held[1] -= 1
                if held[1] <= 0:
                    self.inv[self.selected] = None
                self.food = min(20, self.food + 5)
        state = {
            "position": {"x": 0.5, "y": 64.0, "z": 0.5}, "yaw": 0.0, "pitch": 0.0,
            "health": self.health, "food": self.food, "experience_level": self.level,
            "alive": self.alive, "pause_screen": False, "screen": screen,
            "selected_hotbar": self.selected, "time_of_day": self.time_of_day,
            "thundering": False, "sleeping": self.sleeping, "dimension": self.dimension,
            "biome": "minecraft:plains", "light": 12, "in_water": False, "on_fire": False,
            "game_mode": "survival", "on_ground": True,
            "looking_at": {"type": "entity", "entity_id": 5, "id": "minecraft:zombie",
                           "position": {"x": 1.5, "y": 64.0, "z": 0.5}},
        }
        state.update(self.state_extra)
        return state

    def __call__(self, method: str, **params):
        self.clock.now += 0.01
        self.calls.append((method, params))
        if method == "state" or method == "set_look":
            return self.state()
        if method == "inventory":
            slots = []
            for index, stack in enumerate(self.inv):
                entry = self._stack_json(stack)
                entry["slot"] = index
                slots.append(entry)
            return {"slots": slots, "selected_hotbar": self.selected}
        if method == "container":
            # Like the real game, the furnace works between polls, not inside a click.
            self._tick_furnace()
            return self.container()
        if method == "click_slot":
            self.click(params["slot"], params.get("button", 0), params.get("click_type", "pickup"))
            return self.container()
        if method == "select_hotbar":
            self.selected = params["slot"]
            return {}
        if method == "key":
            self.keys.append((params["key"], params["down"]))
            if params["key"] == "use" and params["down"]:
                self.using_ticks = 3
            return {"ok": True}
        if method == "use":
            held = self.inv[self.selected]
            if held and held[0].endswith("_helmet"):
                self.inv[39], self.inv[self.selected] = held, self.inv[39]
            return self.state()
        if method == "scan_blocks":
            return {"blocks": [dict(block) for block in self.blocks]}
        if method == "find_blocks":
            from fnmatch import fnmatchcase

            return {"blocks": [
                dict(block) for block in self.blocks if any(fnmatchcase(block["id"], wanted) for wanted in params["ids"])
            ]}
        if method == "scan_entities":
            return {"entities": [dict(entity) for entity in self.entities]}
        if method == "interact_block":
            block = next(b for b in self.blocks if (b["x"], b["y"], b["z"]) == (params["x"], params["y"], params["z"]))
            kind = block["id"].split(":", 1)[1]
            if kind in self.MENU_SIZES or kind == "enchanting_table":
                self._open("enchantment" if kind == "enchanting_table" else kind)
            elif kind.endswith("_bed") and self.time_of_day >= 12542:
                self.sleeping = True
            return self.state()
        if method == "interact_entity":
            self._open("merchant")
            return self.state()
        if method == "close_screen":
            self._close()
            return self.state()
        if method == "select_trade":
            self._select_trade(params["index"])
            return self.container()
        if method == "menu_button":
            option = params["button"] + 1
            cost = [2, 5, 10][params["button"]]
            if self.level >= cost and self.extra[1] and self.extra[1][1] >= option:
                self.level -= option
                self.extra[1][1] -= option
                if self.extra[1][1] <= 0:
                    self.extra[1] = None
                self.extra[0][0] = self.extra[0][0]  # enchanted (not modeled)
            return self.container()
        if method == "attack":
            self.hits += 1
            if self.hits >= self.hits_to_kill:
                self.entities = [e for e in self.entities if e["id"] != 5]
            return self.state()
        if method == "advancements":
            return {"advancements": [dict(a) for a in self.advancement_list]}
        if method == "respawn":
            was_dead = not self.alive
            self.alive = True
            return {"respawned": was_dead}
        if method == "release_all":
            return {"ok": True}
        raise AssertionError(f"unexpected call {method} {params}")


class SurvivalTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.clock = Clock()
        self.mc = MinecraftRemote()
        for patcher in (
            patch("time.sleep", self.clock.sleep),
            patch("time.monotonic", self.clock.monotonic),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def game(self, items=None) -> FakeGame:
        game = FakeGame(self.clock, items)
        patcher = patch.object(MinecraftRemote, "call", side_effect=game)
        patcher.start()
        self.addCleanup(patcher.stop)
        return game


class MixinTests(SurvivalTestCase):
    def test_client_has_the_survival_helpers(self) -> None:
        self.assertTrue(issubclass(MinecraftRemote, SurvivalHelpers))
        for name in ("eat", "drop", "equip", "smelt", "sleep_in_bed", "respawn", "fight",
                     "attack_entity", "open_trades", "trade", "enchant", "use_on", "wait_until",
                     "advancements", "advancement", "has_advancement", "advancements_left"):
            self.assertTrue(callable(getattr(self.mc, name)), name)


ADVANCEMENTS = [
    {"id": "minecraft:story/mine_stone", "title": "Stone Age", "description": "Mine Stone",
     "kind": "task", "done": True, "percent": 1.0, "remaining": [], "completed": ["get_stone"]},
    {"id": "minecraft:story/iron_tools", "title": "Isn't It Iron Pick", "description": "Upgrade",
     "kind": "task", "done": False, "percent": 0.0, "remaining": ["iron_pickaxe"], "completed": []},
    {"id": "minecraft:adventure/adventuring_time", "title": "Adventuring Time", "description": "Biomes",
     "kind": "challenge", "done": False, "percent": 0.1, "remaining": ["minecraft:desert"], "completed": []},
]


class AdvancementTests(SurvivalTestCase):
    def test_list_is_sorted_by_title(self) -> None:
        game = self.game()
        game.advancement_list = ADVANCEMENTS
        titles = [adv.title for adv in self.mc.advancements()]
        self.assertEqual(titles, ["Adventuring Time", "Isn't It Iron Pick", "Stone Age"])
        self.assertIsInstance(self.mc.advancements()[0], Advancement)
        self.assertEqual(repr(self.mc.advancement("Stone Age")), "Advancement('Stone Age', done)")

    def test_find_by_title_or_id_ignoring_case_and_punctuation(self) -> None:
        self.game().advancement_list = ADVANCEMENTS
        self.assertEqual(self.mc.advancement("isnt it iron pick").name, "story/iron_tools")
        self.assertEqual(self.mc.advancement("story/mine_stone").title, "Stone Age")
        self.assertEqual(self.mc.advancement("minecraft:story/mine_stone").title, "Stone Age")
        adventure = self.mc.advancement("Adventuring Time")
        self.assertEqual(adventure.remaining, ["minecraft:desert"])
        self.assertEqual(adventure.tab, "adventure")

    def test_has_advancement(self) -> None:
        self.game().advancement_list = ADVANCEMENTS
        self.assertTrue(self.mc.has_advancement("Stone Age"))
        self.assertFalse(self.mc.has_advancement("Isn't It Iron Pick"))
        # Not shown in the game yet, but a real advancement: not done.
        self.assertFalse(self.mc.has_advancement("Free the End"))
        self.assertFalse(self.mc.advancement("end/kill_dragon")["visible"])

    def test_unknown_name_suggests_close_matches(self) -> None:
        self.game().advancement_list = ADVANCEMENTS
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.advancement("Stone Ag")
        self.assertIn('Did you mean "Stone Age"', str(caught.exception))

    def test_advancements_left(self) -> None:
        self.game().advancement_list = ADVANCEMENTS
        self.assertEqual([a.title for a in self.mc.advancements_left()], ["Adventuring Time", "Isn't It Iron Pick"])


class PropertyTests(SurvivalTestCase):
    def test_state_properties(self) -> None:
        game = self.game()
        game.food = 15
        game.level = 7
        game.dimension = "minecraft:the_nether"
        self.assertEqual(self.mc.dimension, "the_nether")
        self.assertEqual(self.mc.biome, "plains")
        self.assertEqual(self.mc.light, 12)
        self.assertTrue(self.mc.is_alive)
        self.assertFalse(self.mc.is_in_water)
        self.assertFalse(self.mc.is_on_fire)
        self.assertEqual(self.mc.health, 20.0)
        self.assertEqual(self.mc.food, 15)
        self.assertTrue(self.mc.is_hungry)
        self.assertEqual(self.mc.xp_level, 7)

    def test_old_mod_is_reported(self) -> None:
        with patch.object(MinecraftRemote, "call", return_value={"health": 20}):
            with self.assertRaises(MinecraftRemoteCommandError) as caught:
                self.mc.dimension
        self.assertEqual(caught.exception.code, "mod_too_old")


class WaitUntilTests(SurvivalTestCase):
    def test_returns_value_or_false_after_timeout(self) -> None:
        self.game()
        values = iter([0, 0, "yes"])
        self.assertEqual(self.mc.wait_until(lambda: next(values), timeout=10), "yes")
        start = self.clock.now
        self.assertFalse(self.mc.wait_until(lambda: False, timeout=3))
        self.assertLess(self.clock.now - start, 4)

    def test_pause_stops_waiting(self) -> None:
        game = self.game()
        game.state_extra["pause_screen"] = True
        with self.assertRaises(MinecraftRemotePauseError):
            self.mc.wait_until(lambda: False, timeout=5)

    def test_needs_a_function(self) -> None:
        with self.assertRaises(TypeError):
            self.mc.wait_until(True)


class EatTests(SurvivalTestCase):
    def test_eats_smallest_food_that_fills_the_bar(self) -> None:
        game = self.game({0: ("cooked_beef", 3), 1: ("bread", 5), 2: ("rotten_flesh", 9)})
        game.food = 15
        result = self.mc.eat()
        self.assertEqual(result["item"], "bread")
        self.assertEqual(game.inv[1], ["minecraft:bread", 4])
        self.assertEqual(result["food"], 20)
        self.assertEqual(game.keys[-1], ("use", False))

    def test_not_hungry(self) -> None:
        self.game({0: ("bread", 5)})
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.eat()
        self.assertIn("not hungry", str(caught.exception))

    def test_no_food_and_risky_food(self) -> None:
        game = self.game({0: ("dirt", 5)})
        game.food = 10
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.eat()
        self.assertIn("no food", str(caught.exception))
        game.inv[1] = ["minecraft:rotten_flesh", 2]
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.eat()
        self.assertIn('mc.eat("rotten_flesh")', str(caught.exception))

    def test_dead_player_gets_a_hint(self) -> None:
        game = self.game({0: ("bread", 5)})
        game.alive = False
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.eat()
        self.assertIn("mc.respawn()", str(caught.exception))
        self.assertTrue(self.mc.respawn())
        self.assertFalse(self.mc.respawn())


class DropTests(SurvivalTestCase):
    def test_drop_one_some_and_all(self) -> None:
        game = self.game({0: ("dirt", 5), 9: ("dirt", 64)})
        self.assertEqual(self.mc.drop("dirt"), 1)
        self.assertEqual(self.mc.drop("dirt", 6), 6)
        self.assertEqual(self.mc.drop("dirt", count="all"), 62)
        self.assertIsNone(game.inv[0])
        self.assertIsNone(game.inv[9])

    def test_too_many(self) -> None:
        self.game({0: ("dirt", 5)})
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.drop("dirt", 6)
        self.assertIn("only 5", str(caught.exception))
        with self.assertRaises(ValueError):
            self.mc.drop("dirt", 0)


class EquipTests(SurvivalTestCase):
    def test_helmet_is_put_on_with_a_right_click(self) -> None:
        game = self.game({12: ("iron_helmet", 1)})
        self.assertEqual(self.mc.equip("*_helmet"), {"item": "iron_helmet", "slot": "head"})
        self.assertEqual(game.inv[39], ["minecraft:iron_helmet", 1])

    def test_shield_goes_to_the_off_hand(self) -> None:
        game = self.game({3: ("shield", 1)})
        self.assertEqual(self.mc.equip("shield")["slot"], "off-hand")
        self.assertEqual(game.inv[40], ["minecraft:shield", 1])

    def test_pumpkin_falls_back_to_shift_click(self) -> None:
        game = self.game({2: ("carved_pumpkin", 1)})
        self.assertEqual(self.mc.equip("carved_pumpkin")["slot"], "head")
        self.assertEqual(game.inv[39], ["minecraft:carved_pumpkin", 1])

    def test_not_wearable(self) -> None:
        self.game({0: ("dirt", 1)})
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.equip("dirt")
        self.assertIn("not something you can wear", str(caught.exception))


FURNACE = {"id": "minecraft:furnace", "x": 2, "y": 64, "z": 0, "distance": 1.5}


class SmeltTests(SurvivalTestCase):
    def test_smelts_with_coal_and_returns_leftover_fuel(self) -> None:
        game = self.game({0: ("raw_iron", 5), 1: ("coal", 3)})
        game.blocks = [FURNACE]
        self.assertEqual(self.mc.smelt("raw_iron", 3), 3)
        self.assertEqual(game.inv[0], ["minecraft:raw_iron", 2])
        self.assertEqual(game.inv[1], ["minecraft:coal", 2])  # one piece burned
        self.assertIn(["minecraft:iron_ingot", 3], game.inv)
        self.assertEqual(game.menu, "inventory")  # closed again
        self.assertIsNone(game.cursor)

    def test_picks_enough_planks_when_there_is_no_coal(self) -> None:
        game = self.game({0: ("beef", 3), 1: ("oak_planks", 10)})
        game.blocks = [FURNACE]
        self.assertEqual(self.mc.smelt("beef", 3), 3)
        self.assertEqual(game.inv[1], ["minecraft:oak_planks", 8])

    def test_missing_items_fuel_and_furnace(self) -> None:
        game = self.game({0: ("raw_iron", 2)})
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.smelt("raw_iron", 3)
        self.assertIn("You have 2", str(caught.exception))
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.smelt("raw_iron", 1)
        self.assertIn("no fuel", str(caught.exception))
        game.inv[1] = ["minecraft:coal", 1]
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.smelt("raw_iron", 1)
        self.assertIn("no furnace", str(caught.exception))

    def test_unsmeltable_item_is_taken_back(self) -> None:
        game = self.game({0: ("dirt", 2), 1: ("coal", 1)})
        game.blocks = [FURNACE]
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.smelt("dirt", 2)
        self.assertIn("cannot smelt dirt", str(caught.exception))
        self.assertEqual(game.inv[0], ["minecraft:dirt", 2])
        self.assertEqual(game.inv[1], ["minecraft:coal", 1])
        self.assertEqual(game.menu, "inventory")

    def test_open_furnace_and_state(self) -> None:
        game = self.game()
        game.blocks = [FURNACE]
        info = self.mc.open_furnace()
        self.assertEqual(info["kind"], "furnace")
        self.assertIsNone(info["input"])
        self.assertEqual(self.mc.furnace_state()["kind"], "furnace")


class SleepTests(SurvivalTestCase):
    def test_sleeps_at_night(self) -> None:
        game = self.game()
        game.blocks = [{"id": "minecraft:red_bed", "x": 1, "y": 64, "z": 0, "distance": 1.0}]
        original = game.state

        def state():
            if game.sleeping and self.clock.now > 1003:
                game.sleeping = False
                game.time_of_day = 0
            return original()

        game.state = state
        result = self.mc.sleep_in_bed()
        self.assertTrue(result["slept"])
        self.assertTrue(result["morning"])

    def test_explains_daytime_and_nether(self) -> None:
        game = self.game()
        game.time_of_day = 6000
        game.blocks = [{"id": "minecraft:red_bed", "x": 1, "y": 64, "z": 0, "distance": 1.0}]
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.sleep_in_bed()
        self.assertIn("only sleep at night", str(caught.exception))
        game.dimension = "minecraft:the_nether"
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.sleep_in_bed()
        self.assertIn("Beds explode", str(caught.exception))


ZOMBIE = {"id": 5, "type": "minecraft:zombie", "name": "Zombie", "category": "monster",
          "distance": 1.0, "position": {"x": 1.5, "y": 64.0, "z": 0.5}}


class FightTests(SurvivalTestCase):
    def test_fight_until_the_zombie_is_gone(self) -> None:
        game = self.game({4: ("iron_sword", 1)})
        game.entities = [dict(ZOMBIE)]
        result = self.mc.fight(ZOMBIE)
        self.assertEqual(result["won"], True)
        self.assertEqual(result["swings"], 3)
        self.assertEqual(game.selected, 4)

    def test_fight_stops_when_health_is_low(self) -> None:
        game = self.game()
        game.entities = [dict(ZOMBIE)]
        game.health = 4.0
        result = self.mc.fight(ZOMBIE)
        self.assertFalse(result["won"])
        self.assertEqual(result["swings"], 0)

    def test_attack_entity_hits_once(self) -> None:
        game = self.game()
        game.entities = [dict(ZOMBIE)]
        self.assertEqual(self.mc.attack_entity(ZOMBIE), {"hit": True, "gone": False})
        game.entities = []
        with self.assertRaises(MinecraftRemoteTargetError):
            self.mc.attack_entity(ZOMBIE)


VILLAGER = {"id": 9, "type": "minecraft:villager", "name": "Farmer", "distance": 1.5,
            "position": {"x": 1.5, "y": 64.0, "z": 0.5}}


class TradeTests(SurvivalTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.fake = self.game({0: ("wheat", 40), 1: ("emerald", 1)})
        self.fake.entities = [dict(VILLAGER)]
        self.fake.offers = [
            {"cost": ("wheat", 20), "result": ("emerald", 1)},
            {"cost": ("emerald", 1), "result": ("bread", 6)},
        ]

    def test_open_trades_lists_offers(self) -> None:
        trades = self.mc.open_trades()
        self.assertIsInstance(trades[0], Trade)
        self.assertEqual(str(trades[0]), "Trade(0: 20 wheat -> 1 emerald)")
        self.assertEqual(trades[1].result, "bread")

    def test_trade_by_name_twice(self) -> None:
        self.assertEqual(self.mc.trade("emerald", times=2), 2)
        self.assertIsNone(self.fake.inv[0])
        self.assertEqual(self.fake.inv[1], ["minecraft:emerald", 3])
        self.assertEqual(self.fake.menu, "inventory")

    def test_cannot_pay_or_unknown(self) -> None:
        self.fake.inv[1] = None
        self.mc.open_trades()
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.trade(1)
        self.assertIn("To buy bread you need 1 emerald. You have 0.", str(caught.exception))
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.trade("diamond")
        self.assertIn("does not sell", str(caught.exception))


class EnchantTests(SurvivalTestCase):
    def test_enchants_the_held_item(self) -> None:
        game = self.game({0: ("diamond_sword", 1), 5: ("lapis_lazuli", 5)})
        game.level = 12
        game.blocks = [{"id": "minecraft:enchanting_table", "x": 2, "y": 64, "z": 0, "distance": 2.0}]
        result = self.mc.enchant(2)
        self.assertEqual(result, {"item": "diamond_sword", "option": 2, "level": 10})
        self.assertEqual(game.inv[0], ["minecraft:diamond_sword", 1])
        self.assertEqual(game.inv[5], ["minecraft:lapis_lazuli", 3])
        self.assertEqual(game.menu, "inventory")

    def test_not_enough_levels_for_the_option(self) -> None:
        game = self.game({0: ("diamond_sword", 1), 5: ("lapis_lazuli", 5)})
        game.level = 4
        game.blocks = [{"id": "minecraft:enchanting_table", "x": 2, "y": 64, "z": 0, "distance": 2.0}]
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.enchant(2)
        self.assertIn("needs level 5", str(caught.exception))
        self.assertEqual(game.inv[0], ["minecraft:diamond_sword", 1])
        self.assertEqual(game.inv[5], ["minecraft:lapis_lazuli", 5])

    def test_no_lapis(self) -> None:
        self.game({0: ("diamond_sword", 1)}).level = 30
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.enchant()
        self.assertIn("lapis", str(caught.exception))


class UseOnTests(SurvivalTestCase):
    def test_use_on_entity_holds_item_and_right_clicks(self) -> None:
        game = self.game({3: ("shears", 1)})
        game.entities = [dict(ZOMBIE)]
        self.mc.use_on(ZOMBIE, "shears")
        self.assertEqual(game.selected, 3)
        self.assertIn(("use", True), game.keys)

    def test_use_on_far_block(self) -> None:
        self.game()
        with self.assertRaises(MinecraftRemoteTargetError) as caught:
            self.mc.use_on((20, 64, 0))
        self.assertIn("too far", str(caught.exception))




class SimilarItemsHintTests(unittest.TestCase):
    OWNED = {
        "minecraft:oak_planks": 12, "minecraft:oak_log": 3, "minecraft:dirt": 40,
        "minecraft:stone_pickaxe": 1, "minecraft:iron_pickaxe": 1,
    }

    def hint(self, wanted, owned=None) -> str:
        from minecraft_remote.survival import similar_items_hint

        return similar_items_hint(wanted, self.OWNED if owned is None else owned)

    def test_close_spelling_gets_a_did_you_mean_and_more_choices(self) -> None:
        self.assertTrue(self.hint("oak_plank").startswith(
            ' Did you mean "oak_planks"? Similar things you have: oak_planks (12), oak_log (3)'
        ))

    def test_same_kind_of_item_is_listed_with_counts(self) -> None:
        self.assertEqual(
            self.hint("diamond_pickaxe"),
            " Similar things you have: iron_pickaxe (1), stone_pickaxe (1)."
            " You also have: dirt (40), oak_planks (12), oak_log (3).",
        )

    def test_always_offers_several_choices(self) -> None:
        for wanted in ("oak_plank", "planks", "diamond_pickaxe", "coal", "*_axe", ["bread", "apple"]):
            self.assertGreaterEqual(self.hint(wanted).count("("), 3, wanted)

    def test_nothing_similar_lists_what_you_have(self) -> None:
        self.assertEqual(
            self.hint("zzz", {"minecraft:dirt": 40, "minecraft:egg": 2}), " You have: dirt (40), egg (2)."
        )

    def test_empty_inventory(self) -> None:
        self.assertEqual(self.hint(["bread", "apple"], {}), " Your inventory is empty.")


if __name__ == "__main__":
    unittest.main()
