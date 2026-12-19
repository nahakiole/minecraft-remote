from __future__ import annotations

import unittest
from unittest.mock import patch

from minecraft_remote import (
    Block,
    Entity,
    MinecraftRemote,
    MinecraftRemoteConnectionError,
    MinecraftRemoteTargetError,
    MinecraftRemoteTimeoutError,
)
from minecraft_remote.models import Position, block_coordinates, full_id, name_matcher


BLOCKS = [
    {"id": "minecraft:stone", "x": 0, "y": 63, "z": 0, "distance": 1.0},
    {"id": "minecraft:birch_log", "x": 6, "y": 64, "z": 1, "distance": 6.0},
    {"id": "minecraft:oak_log", "x": 3, "y": 64, "z": -2, "distance": 3.5},
    {"id": "minecraft:oak_log", "x": 9, "y": 64, "z": 0, "distance": 9.0},
]

ENTITIES = [
    {"id": 12, "type": "minecraft:cow", "name": "Cow", "distance": 9.0,
     "position": {"x": 4.5, "y": 64.0, "z": -7.3}},
    {"id": 3, "type": "minecraft:sheep", "name": "Dolly", "distance": 1.0,
     "position": {"x": 1.0, "y": 64.0, "z": 1.0}},
    {"id": 7, "type": "minecraft:cow", "name": "Cow", "distance": 2.0,
     "position": {"x": -1.2, "y": 64.0, "z": 2.0}},
]


def fake_call(method: str, **params):
    if method == "find_blocks":
        # A mod from before find_blocks existed.
        raise MinecraftRemote._command_error({"code": "unknown_method", "message": "Unknown method: find_blocks"})
    if method == "scan_blocks":
        return {"blocks": [dict(block) for block in BLOCKS]}
    if method == "scan_entities":
        return {"entities": [dict(entity) for entity in ENTITIES]}
    raise AssertionError(f"unexpected call {method}")


class NameTests(unittest.TestCase):
    def test_short_names_become_full_ids(self) -> None:
        self.assertEqual(full_id("oak_log"), "minecraft:oak_log")
        self.assertEqual(full_id("Oak Log"), "minecraft:oak_log")
        self.assertEqual(full_id("minecraft:oak_log"), "minecraft:oak_log")
        self.assertEqual(full_id("mymod:ruby_ore"), "mymod:ruby_ore")
        with self.assertRaises(ValueError):
            full_id("  ")

    def test_matcher_supports_wildcards_and_several_names(self) -> None:
        any_log = name_matcher("*_log")
        self.assertTrue(any_log("minecraft:oak_log"))
        self.assertTrue(any_log("minecraft:birch_log"))
        self.assertFalse(any_log("minecraft:stone"))

        ores = name_matcher(["diamond_ore", "minecraft:deepslate_diamond_ore"])
        self.assertTrue(ores("minecraft:deepslate_diamond_ore"))
        self.assertFalse(ores("minecraft:iron_ore"))
        self.assertFalse(ores(None))


class ModelTests(unittest.TestCase):
    def test_block_is_a_dictionary_with_friendly_attributes(self) -> None:
        block = Block(BLOCKS[2])

        self.assertEqual(block, BLOCKS[2])
        self.assertEqual(block["x"], 3)
        self.assertEqual((block.x, block.y, block.z), (3, 64, -2))
        self.assertEqual(block.position, (3, 64, -2))
        self.assertEqual(block.name, "oak_log")
        self.assertEqual(block.id, "minecraft:oak_log")
        self.assertEqual(block.distance, 3.5)
        self.assertEqual(str(block), "Block('oak_log' at 3, 64, -2)")

    def test_entity_is_a_dictionary_with_friendly_attributes(self) -> None:
        sheep = Entity(ENTITIES[1])

        self.assertEqual(sheep, ENTITIES[1])
        self.assertEqual(sheep.name, "sheep")
        self.assertEqual(sheep.type, "minecraft:sheep")
        self.assertEqual(sheep.display_name, "Dolly")
        self.assertEqual(sheep.entity_id, 3)
        self.assertEqual(sheep.position, (1.0, 64.0, 1.0))

    def test_block_coordinates_accepts_numbers_blocks_and_entities(self) -> None:
        self.assertEqual(block_coordinates(1, 2, 3), (1, 2, 3))
        self.assertEqual(block_coordinates(Block(BLOCKS[2])), (3, 64, -2))
        self.assertEqual(block_coordinates(Entity(ENTITIES[0])), (4, 64, -8))
        with self.assertRaises(TypeError):
            block_coordinates(1, 2)
        with self.assertRaises(TypeError):
            block_coordinates(Block(BLOCKS[2]), 5, 6)

    def test_many_positions_where_one_is_needed_point_to_create_blocks(self) -> None:
        # mc.create_block(mc.sphere(center, 4)) is an easy mistake: say what to use instead.
        for many in ([Position(1, 2, 3), Position(1, 2, 4)], [(1, 2, 3), (4, 5, 6), (7, 8, 9)], [Block(BLOCKS[0])]):
            with self.assertRaisesRegex(TypeError, r"list of \d+ positions.*mc\.create_blocks\("):
                block_coordinates(many)
        self.assertEqual(block_coordinates([1, 2, 3]), (1, 2, 3))


class FriendlyClientTests(unittest.TestCase):
    def test_scans_return_blocks_and_entities(self) -> None:
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "call", side_effect=fake_call):
            blocks = client.scan_blocks(8)
            entities = client.scan_entities(16)

        self.assertTrue(all(isinstance(block, Block) for block in blocks))
        self.assertTrue(all(isinstance(entity, Entity) for entity in entities))
        self.assertEqual(blocks, BLOCKS)

    def test_find_and_nearest_block_accept_short_names(self) -> None:
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "call", side_effect=fake_call):
            oak = client.find_nearby_blocks("oak_log")
            full = client.find_nearby_blocks("minecraft:oak_log")
            nearest_log = client.nearest_block("*_log")
            nearest_any = client.nearest_block(["birch_log", "stone"])
            missing = client.nearest_block("diamond_ore")

        self.assertEqual([block.distance for block in oak], [3.5, 9.0])
        self.assertEqual(oak, full)
        self.assertEqual(nearest_log.position, (3, 64, -2))
        self.assertEqual(nearest_any.name, "stone")
        self.assertIsNone(missing)

    def test_find_blocks_asks_the_mod_to_search_far(self) -> None:
        calls = []

        def new_mod(method: str, **params):
            calls.append((method, params))
            return {"blocks": [
                {"id": "minecraft:oak_log", "x": 40, "y": 64, "z": 0, "distance": 40.0},
                {"id": "minecraft:birch_log", "x": 3, "y": 64, "z": 0, "distance": 3.0},
            ]}

        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "call", side_effect=new_mod):
            logs = client.find_nearby_blocks(["oak_log", "minecraft:birch_log"], radius=48)

        self.assertEqual(calls, [("find_blocks", {"ids": ["minecraft:oak_log", "minecraft:birch_log"], "radius": 48})])
        self.assertEqual([block.name for block in logs], ["birch_log", "oak_log"])

    def test_find_blocks_falls_back_on_an_older_mod(self) -> None:
        calls = []

        def old_mod(method: str, **params):
            calls.append((method, params.get("radius")))
            return fake_call(method, **params)

        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "call", side_effect=old_mod):
            first = client.find_nearby_blocks("oak_log", radius=40)
            second = client.nearest_block("oak_log", radius=40)

        # The old mod is asked once; after that only the plain scan, at its biggest size.
        self.assertEqual(calls, [("find_blocks", 40), ("scan_blocks", 16), ("scan_blocks", 16)])
        self.assertEqual(len(first), 2)
        self.assertEqual(second.position, (3, 64, -2))

    def test_nearest_entity_filters_and_sorts(self) -> None:
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "call", side_effect=fake_call):
            cow = client.nearest_entity("cow")
            anything = client.nearest_entity()
            pig = client.nearest_entity("pig")
            cows = client.find_nearby_entities("minecraft:cow")

        self.assertEqual(cow.entity_id, 7)
        self.assertEqual(anything.name, "sheep")
        self.assertIsNone(pig)
        self.assertEqual([entity.entity_id for entity in cows], [7, 12])

    def test_find_inventory_item_accepts_short_names(self) -> None:
        inventory = {"slots": [
            {"slot": 0, "empty": True},
            {"slot": 1, "empty": False, "item": "minecraft:oak_planks", "count": 4},
            {"slot": 2, "empty": False, "item": "minecraft:stick", "count": 2},
        ]}
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "inventory", return_value=inventory):
            self.assertEqual([slot["slot"] for slot in client.find_inventory_item("oak_planks")], [1])
            self.assertEqual([slot["slot"] for slot in client.find_inventory_item("*_planks")], [1])
            self.assertEqual(client.find_inventory_item("diamond"), [])

    def test_walk_to_accepts_a_block_an_entity_or_numbers(self) -> None:
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "navigate_to_block", return_value={}) as navigate:
            client.walk_to(Block(BLOCKS[2]))
            client.walk_to(Entity(ENTITIES[0]), sprint=True)
            client.walk_to(10, 64, -3, stop_distance=1.0)

        self.assertEqual(navigate.call_args_list[0].args, (3, 64, -2))
        self.assertEqual(navigate.call_args_list[0].kwargs["stop_distance"], 2.0)
        self.assertEqual(navigate.call_args_list[1].args, (4, 64, -8))
        self.assertTrue(navigate.call_args_list[1].kwargs["sprint"])
        self.assertEqual(navigate.call_args_list[2].args, (10, 64, -3))
        self.assertEqual(navigate.call_args_list[2].kwargs["stop_distance"], 1.0)

    def test_walk_to_explains_a_missing_search_result(self) -> None:
        with self.assertRaisesRegex(TypeError, "returns None when it finds nothing"):
            MinecraftRemote().walk_to(None)

    def test_look_at_aims_at_block_center_and_entity_body(self) -> None:
        state = {"position": {"x": 0.0, "y": 64.0, "z": 0.0}, "yaw": 0.0, "pitch": 0.0}
        client = MinecraftRemote()
        with (
            patch.object(MinecraftRemote, "state", return_value=state),
            patch.object(MinecraftRemote, "_animate_look", return_value=state) as animate,
        ):
            client.look_at(Block({"id": "minecraft:stone", "x": 0, "y": 65, "z": 5}))
            from_block = animate.call_args.args
            client.look_at(0, 65, 5)
            from_numbers = animate.call_args.args
            client.look_at(Entity({"id": 1, "type": "minecraft:cow", "position": {"x": 0.0, "y": 65.12, "z": 5.0}}))
            entity_yaw, entity_pitch = animate.call_args.args

        self.assertEqual(from_block, from_numbers)
        self.assertAlmostEqual(entity_yaw, 0.0)
        self.assertAlmostEqual(entity_pitch, 0.0, places=5)

    def test_mine_and_interact_accept_objects(self) -> None:
        client = MinecraftRemote()
        state = {"looking_at": {"type": "miss"}, "pause_screen": False}
        with (
            patch.object(MinecraftRemote, "look_at", return_value=state) as look_at,
            self.assertRaisesRegex(Exception, r"could not aim at the block at \(3, 64, -2\)"),
        ):
            client.mine_block(Block(BLOCKS[2]))
        self.assertEqual(look_at.call_args.args, (3, 64, -2))

        with patch.object(MinecraftRemote, "call", return_value={}) as call:
            client.interact_block(Block(BLOCKS[2]))
            client.interact_entity(Entity(ENTITIES[0]))
            client.interact_entity(99)
        self.assertEqual(call.call_args_list[0].kwargs, {"x": 3, "y": 64, "z": -2})
        self.assertEqual(call.call_args_list[1].kwargs, {"id": 12})
        self.assertEqual(call.call_args_list[2].kwargs, {"id": 99})

    def test_simple_moves_use_the_minecraft_yaw_and_pitch_directions(self) -> None:
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "look", return_value={}) as look:
            client.turn_right()
            client.turn_left(45)
            client.turn_around()
            client.look_up(20)
            client.look_down()

        self.assertEqual(look.call_args_list[0].kwargs["yaw"], 90.0)
        self.assertEqual(look.call_args_list[1].kwargs["yaw"], -45)
        self.assertEqual(look.call_args_list[2].kwargs["yaw"], 180.0)
        self.assertEqual(look.call_args_list[3].kwargs["pitch"], -20)
        self.assertEqual(look.call_args_list[4].kwargs["pitch"], 30.0)

    def test_chat_joins_several_values_like_print(self) -> None:
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "call", return_value={}) as call:
            client.chat("Chopped", 3, "logs")
            client.chat("Hello")
        self.assertEqual(call.call_args_list[0].kwargs, {"message": "Chopped 3 logs"})
        self.assertEqual(call.call_args_list[1].kwargs, {"message": "Hello"})

    def test_walk_back_and_sneak(self) -> None:
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "walk_forward", return_value={}) as walk:
            client.walk_back(3)
            client.walk_back(-2)
        self.assertEqual([entry.args[0] for entry in walk.call_args_list], [-3, -2])

        with patch.object(MinecraftRemote, "key", return_value={}) as key:
            client.sneak(0.5, blocking=False)
        self.assertEqual(key.call_args.args, ("sneak", True))
        self.assertEqual(key.call_args.kwargs["seconds"], 0.5)

    def test_look_straight_keeps_direction_and_levels_pitch(self) -> None:
        state = {"yaw": 123.0, "pitch": 40.0}
        client = MinecraftRemote()
        with (
            patch.object(MinecraftRemote, "state", return_value=state),
            patch.object(MinecraftRemote, "call", return_value={}) as call,
            patch("minecraft_remote.client.time.sleep"),
        ):
            client.look_straight()
        self.assertEqual(call.call_args.kwargs["yaw"], 123.0)
        self.assertEqual(call.call_args.kwargs["pitch"], 0.0)


class BuildingAndInventoryTests(unittest.TestCase):
    INVENTORY = {"selected_hotbar": 2, "slots": [
        {"slot": 0, "empty": False, "item": "minecraft:stone_pickaxe", "count": 1},
        {"slot": 1, "empty": True},
        {"slot": 4, "empty": False, "item": "minecraft:oak_log", "count": 5},
        {"slot": 20, "empty": False, "item": "minecraft:oak_log", "count": 7},
        {"slot": 21, "empty": False, "item": "minecraft:oak_planks", "count": 32},
        {"slot": 40, "empty": False, "item": "minecraft:shield", "count": 1},
    ]}

    def test_count_and_has(self) -> None:
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "inventory", return_value=self.INVENTORY):
            self.assertEqual(client.count("oak_log"), 12)
            self.assertEqual(client.count("*_planks"), 32)
            self.assertEqual(client.count("diamond"), 0)
            self.assertTrue(client.has("oak_log", 12))
            self.assertFalse(client.has("oak_log", 13))
            self.assertFalse(client.has("diamond"))

    def test_hold_selects_a_hotbar_item(self) -> None:
        client = MinecraftRemote()
        with (
            patch.object(MinecraftRemote, "inventory", return_value=self.INVENTORY),
            patch.object(MinecraftRemote, "call", return_value={}) as call,
        ):
            slot = client.hold("*_pickaxe")
        self.assertEqual(slot["slot"], 0)
        call.assert_called_once_with("select_hotbar", slot=0)

    def test_hold_swaps_a_stored_item_into_the_selected_hotbar_slot(self) -> None:
        client = MinecraftRemote()
        with (
            patch.object(MinecraftRemote, "inventory", return_value=self.INVENTORY),
            patch.object(MinecraftRemote, "state", return_value={"selected_hotbar": 2}),
            patch.object(MinecraftRemote, "call", return_value={}) as call,
        ):
            client.hold("oak_planks")
        call.assert_called_once_with("click_slot", slot=21, button=2, click_type="swap")

    def test_hold_explains_missing_items_and_open_screens(self) -> None:
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "inventory", return_value=self.INVENTORY):
            with self.assertRaisesRegex(MinecraftRemoteTargetError, "You have no diamond"):
                client.hold("diamond")
            with self.assertRaisesRegex(
                MinecraftRemoteTargetError,
                r'You have no oak_plank in your inventory\. Did you mean "oak_planks"\? Similar things you have: oak_planks',
            ):
                client.hold("oak_plank")
            with self.assertRaisesRegex(MinecraftRemoteTargetError, "armor or off-hand"):
                client.hold("shield")
            with patch.object(MinecraftRemote, "state", return_value={"screen": "ChestScreen"}):
                with self.assertRaisesRegex(MinecraftRemoteTargetError, "Close the open screen"):
                    client.hold("oak_planks")

    def test_position_ahead_follows_the_facing_direction(self) -> None:
        client = MinecraftRemote()
        expected = {
            0.0: (10, 64, 22),      # south: +z
            90.0: (8, 64, 20),      # west: -x
            180.0: (10, 64, 18),    # north: -z
            -90.0: (12, 64, 20),    # east: +x
            370.0: (10, 64, 22),    # wraps around and snaps to south
        }
        for yaw, position in expected.items():
            state = {"block_x": 10, "block_y": 64, "block_z": 20, "yaw": yaw}
            with patch.object(MinecraftRemote, "state", return_value=state):
                self.assertEqual(client.position_ahead(2), position, yaw)

        south = {"block_x": 10, "block_y": 64, "block_z": 20, "yaw": 0.0}
        with patch.object(MinecraftRemote, "state", return_value=south):
            # Facing south, your right hand points west.
            self.assertEqual(client.position_ahead(1, up=2, right=3), (7, 66, 21))

    def test_place_block_accepts_a_position_and_holds_the_block(self) -> None:
        client = MinecraftRemote(place_seconds=0)
        with (
            patch.object(MinecraftRemote, "hold") as hold,
            patch.object(MinecraftRemote, "call", return_value={"placed": True, "id": "minecraft:oak_planks"}) as call,
        ):
            result = client.place_block((3, 64, -2), block="oak_planks")
            client.place_block(1, 2, 3)
        hold.assert_called_once_with("oak_planks")
        self.assertTrue(result["placed"])
        self.assertEqual(call.call_args_list[0].kwargs, {"x": 3, "y": 64, "z": -2})
        self.assertEqual(call.call_args_list[1].kwargs, {"x": 1, "y": 2, "z": 3})

    def test_look_at_and_mine_block_accept_a_position(self) -> None:
        state = {"position": {"x": 0.0, "y": 64.0, "z": 0.0}, "yaw": 0.0, "pitch": 0.0,
                 "looking_at": {"type": "miss"}, "pause_screen": False}
        client = MinecraftRemote()
        with (
            patch.object(MinecraftRemote, "state", return_value=state),
            patch.object(MinecraftRemote, "_animate_look", return_value=state) as animate,
        ):
            client.look_at((0, 65, 5))
            from_tuple = animate.call_args.args
            client.look_at(0, 65, 5)
            self.assertEqual(from_tuple, animate.call_args.args)
            with self.assertRaisesRegex(MinecraftRemoteTargetError, r"could not aim at the block at \(0, 65, 5\)"):
                client.mine_block((0, 65, 5))

    def test_place_block_explains_failures(self) -> None:
        client = MinecraftRemote(place_seconds=0)
        cases = {
            "not_holding_block": "not holding a block",
            "occupied": "already a block",
            "too_far": "too far away",
            "no_support": "would float",
            "blocked": "did not place",
        }
        for reason, text in cases.items():
            with patch.object(MinecraftRemote, "call", return_value={"placed": False, "reason": reason}):
                with self.assertRaisesRegex(MinecraftRemoteTargetError, text):
                    client.place_block(1, 2, 3)

    def test_place_block_steps_back_when_the_player_is_in_the_way(self) -> None:
        calls = []

        def call(method: str, **params):
            calls.append(method)
            if method == "state":
                # Facing south (+z), feet poking into the block ahead.
                return {"position": {"x": 0.5, "y": 64.0, "z": 0.8}, "yaw": 0.0}
            return {"placed": calls.count("place_block") > 1, "reason": "blocked"}

        client = MinecraftRemote(place_seconds=0)
        with (
            patch.object(MinecraftRemote, "call", side_effect=call),
            patch.object(MinecraftRemote, "walk_back", return_value={}) as walk_back,
        ):
            client.place_block(0, 64, 1)
        walk_back.assert_called_once_with(0.5)
        self.assertEqual(calls.count("place_block"), 2)

    def test_old_mod_gets_an_update_hint(self) -> None:
        error = MinecraftRemote._command_error({"code": "command_failed", "message": "Unknown method: place_block"})
        self.assertEqual(error.code, "mod_too_old")
        self.assertIn("uv run minecraft-remote install", str(error))


class GapHelperTests(unittest.TestCase):
    def test_hold_prefers_the_best_material_then_the_hotbar(self) -> None:
        inventory = {"selected_hotbar": 0, "slots": [
            {"slot": 1, "empty": False, "item": "minecraft:wooden_pickaxe", "count": 1},
            {"slot": 3, "empty": False, "item": "minecraft:iron_pickaxe", "count": 1},
            {"slot": 20, "empty": False, "item": "minecraft:diamond_pickaxe", "count": 1},
            {"slot": 5, "empty": False, "item": "minecraft:golden_pickaxe", "count": 1},
        ]}
        client = MinecraftRemote()
        with (
            patch.object(MinecraftRemote, "inventory", return_value=inventory),
            patch.object(MinecraftRemote, "state", return_value={"selected_hotbar": 0}),
            patch.object(MinecraftRemote, "call", return_value={}) as call,
        ):
            slot = client.hold("*_pickaxe")
        self.assertEqual(slot["item"], "minecraft:diamond_pickaxe")
        call.assert_called_once_with("click_slot", slot=20, button=0, click_type="swap")

        del inventory["slots"][2]
        with (
            patch.object(MinecraftRemote, "inventory", return_value=inventory),
            patch.object(MinecraftRemote, "call", return_value={}) as call,
        ):
            slot = client.hold("*_pickaxe")
        self.assertEqual(slot["item"], "minecraft:iron_pickaxe")
        call.assert_called_once_with("select_hotbar", slot=3)

    def test_block_at_returns_details_and_air(self) -> None:
        wheat = {"id": "minecraft:wheat", "x": 1, "y": 64, "z": 2, "air": False, "properties": {"age": "7"}}
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "call", return_value=wheat) as call:
            block = client.block_at((1, 64, 2))
        call.assert_called_once_with("block_at", x=1, y=64, z=2)
        self.assertEqual(block.name, "wheat")
        self.assertTrue(block.is_fully_grown)
        self.assertFalse(block.is_air)
        self.assertFalse(Block({"id": "minecraft:wheat", "properties": {"age": "3"}}).is_fully_grown)
        self.assertFalse(Block({"id": "minecraft:stone"}).is_fully_grown)
        self.assertTrue(Block({"id": "minecraft:air"}).is_air)

    def test_block_at_falls_back_to_a_scan_on_an_old_mod(self) -> None:
        from minecraft_remote import MinecraftRemoteCommandError

        def call(method: str, **params):
            if method == "block_at":
                raise MinecraftRemoteCommandError("too old", code="mod_too_old")
            if method == "state":
                return {"block_x": 0, "block_y": 64, "block_z": 0}
            if method == "scan_blocks":
                self.assertEqual(params["radius"], 3)
                return {"blocks": [{"id": "minecraft:stone", "x": 3, "y": 63, "z": 1, "distance": 3.3}]}
            raise AssertionError(method)

        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "call", side_effect=call):
            self.assertEqual(client.block_at(3, 63, 1).name, "stone")
            self.assertTrue(client.block_at(3, 64, 1).is_air)

    def test_build_orders_blocks_so_each_one_has_support(self) -> None:
        ground = {(0, 63, 0)}
        placed: list[tuple[int, int, int]] = []

        def call(method: str, **params):
            self.assertEqual(method, "place_block")
            position = (params["x"], params["y"], params["z"])
            if position in ground:
                return {"placed": False, "reason": "occupied", "id": "minecraft:stone"}
            below = (position[0], position[1] - 1, position[2])
            if below not in ground:
                return {"placed": False, "reason": "no_support"}
            ground.add(position)
            placed.append(position)
            return {"placed": True, "id": "minecraft:oak_planks"}

        client = MinecraftRemote(place_seconds=0)
        with patch.object(MinecraftRemote, "call", side_effect=call):
            # Listed top first: build() must work out the bottom-up order.
            count = client.build([(0, 66, 0), (0, 65, 0), (0, 64, 0), (0, 63, 0)])
        self.assertEqual(count, 3)
        self.assertEqual(placed, [(0, 64, 0), (0, 65, 0), (0, 66, 0)])

    def test_build_reports_what_could_not_be_placed(self) -> None:
        client = MinecraftRemote(place_seconds=0)
        with patch.object(MinecraftRemote, "call", return_value={"placed": False, "reason": "no_support"}):
            with self.assertRaisesRegex(MinecraftRemoteTargetError, r"placed 0 blocks, but 2 could not.*would float"):
                client.build([(0, 70, 0), (0, 71, 0)])

    def test_place_nearby_picks_free_ground_and_returns_the_spot(self) -> None:
        ground = [{"id": "minecraft:dirt", "x": x, "y": 63, "z": z} for x in range(-4, 5) for z in range(-4, 5)]
        ground.append({"id": "minecraft:stone", "x": 1, "y": 64, "z": 0})
        placed = []

        def call(method: str, **params):
            if method == "state":
                return {"block_x": 0, "block_y": 64, "block_z": 0}
            if method == "scan_blocks":
                return {"blocks": ground}
            if method == "place_block":
                placed.append((params["x"], params["y"], params["z"]))
                return {"placed": True}
            raise AssertionError(method)

        client = MinecraftRemote(place_seconds=0)
        with patch.object(MinecraftRemote, "call", side_effect=call):
            spot = client.place_nearby()
        self.assertEqual(placed, [spot])
        self.assertEqual(spot[1], 64)
        self.assertNotIn(spot, [(0, 64, 0), (1, 64, 0)])
        self.assertEqual(abs(spot[0]) + abs(spot[2]), 1)

    def test_wait_stops_when_the_pause_menu_opens(self) -> None:
        from minecraft_remote import MinecraftRemotePauseError

        client = MinecraftRemote()
        states = iter([{"pause_screen": False}, {"pause_screen": False}, {"pause_screen": True}])
        with (
            patch.object(MinecraftRemote, "state", side_effect=lambda: next(states)),
            patch("minecraft_remote.client.time.sleep") as sleep,
        ):
            with self.assertRaises(MinecraftRemotePauseError):
                client.wait(60)
        self.assertEqual(sleep.call_count, 2)

        with patch.object(MinecraftRemote, "state", return_value={"pause_screen": False}):
            self.assertEqual(client.wait(0), {"pause_screen": False})


class WorldInfoAndChestTests(unittest.TestCase):
    def test_time_weather_and_sneaking_come_from_state(self) -> None:
        state = {"time_of_day": 6500, "raining": True, "thundering": False, "sneaking": True}
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "state", return_value=state):
            self.assertEqual(client.time_of_day, 6500)
            self.assertEqual(client.clock, "12:30")
            self.assertTrue(client.is_day)
            self.assertTrue(client.is_raining)
            self.assertFalse(client.is_thundering)
            self.assertTrue(client.is_sneaking)
        with patch.object(MinecraftRemote, "state", return_value={}):
            with self.assertRaisesRegex(Exception, "too old"):
                client.time_of_day

    def test_command_returns_the_answer_and_ask_returns_typed_text(self) -> None:
        log = [{"id": 1, "text": "old line"}]

        def call(method: str, **params):
            if method == "chat_log":
                since = params["since"]
                return {"messages": [m for m in log if m["id"] > since], "last_id": log[-1]["id"]}
            if method == "command":
                log.append({"id": len(log) + 1, "text": "The time is 6000"})
                return {"ok": True}
            if method == "chat":
                log.append({"id": len(log) + 1, "text": params["message"]})
                log.append({"id": len(log) + 1, "text": "<Alex> tower"})
                return {"ok": True}
            if method == "state":
                return {"pause_screen": False}
            raise AssertionError(method)

        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "call", side_effect=call), patch("minecraft_remote.client.time.sleep"):
            self.assertEqual(client.read_chat(), [])
            self.assertEqual(client.command("time query daytime")["answer"], "The time is 6000")
            log.append({"id": len(log) + 1, "text": "<Alex> hi"})
            self.assertEqual(client.read_chat(), ["<Alex> hi"])

    def test_chest_helpers_move_matching_stacks(self) -> None:
        def slots():
            chest = [{"slot": i, "empty": True} for i in range(27)]
            chest[0] = {"slot": 0, "empty": False, "item": "minecraft:diamond", "count": 3}
            player = [{"slot": 27 + i, "empty": True} for i in range(36)]
            player[2] = {"slot": 29, "empty": False, "item": "minecraft:cobblestone", "count": 40}
            player[5] = {"slot": 32, "empty": False, "item": "minecraft:oak_log", "count": 7}
            return chest + player

        clicks = []

        def call(method: str, **params):
            if method == "container":
                return {"container_id": 3, "slots": slots()}
            if method == "click_slot":
                clicks.append(params["slot"])
                after = slots()
                after[params["slot"]] = {"slot": params["slot"], "empty": True}
                return {"container_id": 3, "slots": after}
            raise AssertionError(method)

        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "call", side_effect=call):
            self.assertEqual([s["item"] for s in client.chest_items()], ["minecraft:diamond"])
            self.assertEqual(client.put_in_chest("cobblestone"), 40)
            self.assertEqual(client.take_from_chest(), 3)
        self.assertEqual(clicks, [29, 0])
        with patch.object(MinecraftRemote, "call", return_value={"container_id": 0, "slots": []}):
            with self.assertRaisesRegex(MinecraftRemoteTargetError, "open_chest"):
                client.chest_items()


class AnimalAndCrosshairTests(unittest.TestCase):
    def test_is_animal_uses_category_and_falls_back_to_names(self) -> None:
        self.assertTrue(Entity({"type": "minecraft:cow", "category": "creature"}).is_animal)
        self.assertTrue(Entity({"type": "minecraft:cod", "category": "water_ambient"}).is_animal)
        self.assertFalse(Entity({"type": "minecraft:zombie", "category": "monster"}).is_animal)
        self.assertTrue(Entity({"type": "minecraft:zombie", "category": "monster"}).is_monster)
        self.assertFalse(Entity({"type": "minecraft:item", "category": "misc"}).is_animal)
        # Older mods send no category.
        self.assertTrue(Entity({"type": "minecraft:sheep"}).is_animal)
        self.assertFalse(Entity({"type": "minecraft:item"}).is_animal)

    def test_find_animals_leaves_out_items_and_monsters(self) -> None:
        entities = {"entities": [
            {"id": 1, "type": "minecraft:item", "category": "misc", "distance": 0.5, "position": {"x": 0, "y": 0, "z": 0}},
            {"id": 2, "type": "minecraft:zombie", "category": "monster", "distance": 1.0, "position": {"x": 0, "y": 0, "z": 0}},
            {"id": 3, "type": "minecraft:cow", "category": "creature", "distance": 6.0, "position": {"x": 0, "y": 0, "z": 0}},
            {"id": 4, "type": "minecraft:pig", "category": "creature", "distance": 3.0, "position": {"x": 0, "y": 0, "z": 0}},
        ]}
        client = MinecraftRemote()
        with patch.object(MinecraftRemote, "call", return_value=entities):
            animals = client.find_animals()
            nearest = client.nearest_animal()
        self.assertEqual([animal.name for animal in animals], ["pig", "cow"])
        self.assertEqual(nearest.entity_id, 4)

    def test_crosshair_entity_always_has_a_readable_name(self) -> None:
        client = MinecraftRemote()
        old_mod = {"looking_at": {"type": "entity", "entity_id": 7, "entity_type": "minecraft:polar_bear"}}
        new_mod = {"looking_at": {"type": "entity", "entity_id": 7, "entity_type": "minecraft:cow",
                                  "id": "minecraft:cow", "name": "Bessie"}}
        with patch.object(MinecraftRemote, "state", return_value=old_mod):
            target = client.looking_at
        self.assertEqual(target["name"], "Polar Bear")
        self.assertEqual(target["id"], "minecraft:polar_bear")
        with patch.object(MinecraftRemote, "state", return_value=new_mod):
            self.assertEqual(client.looking_at["name"], "Bessie")


class EasyModeTests(unittest.TestCase):
    def test_easy_mode_offers_a_lazy_shared_client(self) -> None:
        with patch("minecraft_remote.client.create_connection") as connect:
            from minecraft_remote import easy

            self.assertIsInstance(easy.mc, MinecraftRemote)
            connect.assert_not_called()

    def test_easy_mode_prints_short_errors(self) -> None:
        import io
        from contextlib import redirect_stderr

        from minecraft_remote import MinecraftRemotePauseError, easy

        stream = io.StringIO()
        with redirect_stderr(stream):
            try:
                raise MinecraftRemoteTargetError("You have no diamond in your inventory.")
            except MinecraftRemoteTargetError as error:
                easy._friendly_excepthook(type(error), error, error.__traceback__)
        output = stream.getvalue()
        self.assertIn("You have no diamond in your inventory.", output)
        self.assertIn("test_friendly.py", output)
        self.assertNotIn("Traceback", output)

        stream = io.StringIO()
        with redirect_stderr(stream):
            error = MinecraftRemotePauseError("Game is paused")
            easy._friendly_excepthook(type(error), error, None)
        self.assertEqual(stream.getvalue().strip(), "Stopped: the pause menu is open in Minecraft.")

    def test_easy_mode_cleanup_releases_keys_only_when_connected(self) -> None:
        from minecraft_remote import easy

        with patch.object(MinecraftRemote, "release_all") as release, patch.object(MinecraftRemote, "close") as close:
            easy._finish()
            release.assert_not_called()
            easy.mc._ws = object()
            try:
                easy._finish()
            finally:
                easy.mc._ws = None
            release.assert_called_once()
            close.assert_called_once()


class FriendlyErrorTests(unittest.TestCase):
    def test_connection_refused_explains_what_to_check(self) -> None:
        with patch("minecraft_remote.client.create_connection", side_effect=ConnectionRefusedError(61, "refused")):
            with self.assertRaises(MinecraftRemoteConnectionError) as raised:
                MinecraftRemote().ping()

        message = str(raised.exception)
        self.assertIn("I could not find Minecraft at ws://127.0.0.1:8765", message)
        self.assertIn("Fabric profile", message)
        self.assertIn("single-player world", message)
        self.assertIn("ConnectionRefusedError", message)

    def test_connect_timeout_is_still_a_timeout_error(self) -> None:
        with patch("minecraft_remote.client.create_connection", side_effect=TimeoutError("slow")):
            with self.assertRaisesRegex(MinecraftRemoteTimeoutError, "Minecraft did not answer"):
                MinecraftRemote(timeout=2).ping()


class PositionTests(unittest.TestCase):
    """Positions are tuples you can calculate with."""

    def test_is_still_a_plain_tuple(self) -> None:
        spot = Position(10, 64, -3)
        x, y, z = spot
        self.assertEqual((x, y, z), (10, 64, -3))
        self.assertEqual(spot, (10, 64, -3))
        self.assertEqual((spot.x, spot.y, spot.z), (10, 64, -3))
        self.assertEqual(str(spot), "(10, 64, -3)")
        self.assertEqual(block_coordinates(spot), (10, 64, -3))
        self.assertEqual({spot: "here"}[(10, 64, -3)], "here")

    def test_reads_positions_from_many_things(self) -> None:
        self.assertEqual(Position((1, 2, 3)), (1, 2, 3))
        self.assertEqual(Position([1, 2, 3]), (1, 2, 3))
        self.assertEqual(Position(Block({"id": "minecraft:stone", "x": 1, "y": 2, "z": 3})), (1, 2, 3))
        self.assertEqual(Position(Entity(ENTITIES[0])), (4.5, 64.0, -7.3))
        with self.assertRaises(TypeError):
            Position(1, 2)
        with self.assertRaises(TypeError):
            Position("oak_log")

    def test_adding_subtracting_and_scaling(self) -> None:
        spot = Position(10, 64, -3)
        self.assertEqual(spot + (1, 0, 2), (11, 64, -1))
        self.assertEqual((1, 0, 2) + spot, (11, 64, -1))
        self.assertEqual(spot + Position(0, 5, 0), (10, 69, -3))
        self.assertEqual(Position(13, 60, -3) - spot, (3, -4, 0))
        self.assertEqual((13, 60, -3) - spot, (3, -4, 0))
        self.assertEqual(spot * 2, (20, 128, -6))
        self.assertEqual(2 * spot, (20, 128, -6))
        self.assertEqual(-spot, (-10, -64, 3))
        self.assertIsInstance(spot + (1, 0, 0), Position)
        self.assertEqual(spot, (10, 64, -3))          # the original never changes

    def test_moving_along_the_compass(self) -> None:
        spot = Position(10, 64, -3)
        self.assertEqual(spot.up(3), (10, 67, -3))
        self.assertEqual(spot.down(), (10, 63, -3))
        self.assertEqual(spot.north(2), (10, 64, -5))
        self.assertEqual(spot.south(2), (10, 64, -1))
        self.assertEqual(spot.east(), (11, 64, -3))
        self.assertEqual(spot.west(4), (6, 64, -3))
        self.assertEqual(spot.offset(x=1, y=2, z=3), (11, 66, 0))
        self.assertEqual(spot.up(2).east(1).north(1), (11, 66, -4))

    def test_measuring(self) -> None:
        spot = Position(0, 64, 0)
        self.assertEqual(spot.distance_to((3, 64, 4)), 5.0)
        self.assertEqual((Position(3, 64, 4) - spot).length, 5.0)
        self.assertEqual(Position(1.9, 64.2, -0.5).block, (1, 64, -1))

    def test_blocks_entities_and_the_player_give_positions(self) -> None:
        block = Block({"id": "minecraft:stone", "x": 1, "y": 2, "z": 3})
        self.assertEqual(block.position.up(), (1, 3, 3))
        self.assertEqual(Entity(ENTITIES[2]).position.block, (-2, 64, 2))

        client = MinecraftRemote()
        state = {"position": {"x": 0.5, "y": 64.0, "z": 0.5}, "yaw": -90.0, "pitch": 0.0}
        with patch.object(MinecraftRemote, "call", return_value=state):
            player = client.player_position
            ahead = client.position_ahead(2, up=1, right=1)
            door = client.offset((10, 64, 10), forward=3, up=1, right=2)
        self.assertEqual((player.x, player.y, player.z), (0.5, 64.0, 0.5))
        self.assertEqual(player.block.up(2), (0, 66, 0))
        self.assertEqual(ahead, (2, 65, 1))             # facing east: ahead is +x, right is +z
        self.assertEqual(ahead.east(1), (3, 65, 1))
        self.assertEqual(door, (13, 65, 12))


class PickUpItemsTests(unittest.TestCase):
    """pick_up_items walks to piles on the ground, all of them or one kind."""

    def piles(self, with_item: bool = True) -> list[Entity]:
        found = []
        for number, (item, count, x) in enumerate([("oak_log", 3, 2.5), ("diamond", 1, 4.5), ("birch_log", 2, 6.5)]):
            pile = {"id": number, "type": "minecraft:item", "name": item, "distance": x,
                    "position": {"x": x, "y": 64.0, "z": 0.5}}
            if with_item:
                pile.update(item=f"minecraft:{item}", count=count)
            found.append(Entity(pile))
        found.append(Entity({"id": 9, "type": "minecraft:cow", "name": "Cow", "distance": 1.0,
                             "position": {"x": 1.0, "y": 64.0, "z": 0.5}}))
        return found

    def pick_up(self, *args, with_item: bool = True, **kwargs):
        client = MinecraftRemote()
        walked = []
        with patch.object(MinecraftRemote, "scan_entities", side_effect=lambda radius=8.0: self.piles(with_item)) as scan, \
                patch.object(MinecraftRemote, "walk_to", side_effect=lambda target, **options: walked.append(target[0])), \
                patch.object(MinecraftRemote, "wait"):
            reached = client.pick_up_items(*args, **kwargs)
        return reached, walked, scan.call_args.kwargs.get("radius")

    def test_picks_up_everything_by_default(self) -> None:
        self.assertEqual(self.pick_up(), (3, [2, 4, 6], 6))
        # An older mod that does not say what the piles are is enough for this.
        self.assertEqual(self.pick_up(with_item=False)[0], 3)

    def test_a_number_first_still_means_the_radius(self) -> None:
        self.assertEqual(self.pick_up(10), (3, [2, 4, 6], 10.0))

    def test_picks_up_only_one_kind(self) -> None:
        self.assertEqual(self.pick_up("diamond"), (1, [4], 6))
        self.assertEqual(self.pick_up("minecraft:diamond")[1], [4])
        self.assertEqual(self.pick_up("*_log", radius=12), (2, [2, 6], 12))
        self.assertEqual(self.pick_up(["diamond", "birch_log"])[1], [4, 6])
        self.assertEqual(self.pick_up("emerald"), (0, [], 6))

    def test_one_kind_needs_a_mod_that_reports_items(self) -> None:
        with self.assertRaises(Exception) as caught:
            self.pick_up("diamond", with_item=False)
        self.assertEqual(getattr(caught.exception, "code", None), "mod_too_old")

    def test_dropped_items_say_what_they_are(self) -> None:
        log, _, _, cow = self.piles()
        self.assertEqual((log.item, log.count), ("oak_log", 3))
        self.assertEqual((cow.item, cow.count), ("", 0))


if __name__ == "__main__":
    unittest.main()


class MineThroughLeavesTests(unittest.TestCase):
    def test_mine_block_clears_leaves_that_hide_the_target(self) -> None:
        world = {(0, 64, 2): "minecraft:oak_leaves", (0, 64, 3): "minecraft:oak_log"}

        def looking() -> dict:
            for z in (2, 3):
                if (0, 64, z) in world:
                    return {"looking_at": {"type": "block", "id": world[(0, 64, z)], "x": 0, "y": 64, "z": z}}
            return {"looking_at": {"type": "miss"}}

        def attack(self) -> dict:
            target = looking()["looking_at"]
            world.pop((target["x"], target["y"], target["z"]), None)
            return looking()

        def call(self, method: str, **params):
            position = (params.get("x"), params.get("y"), params.get("z"))
            return {"id": world.get(position, "minecraft:air")}

        client = MinecraftRemote()
        with (
            patch.object(MinecraftRemote, "look_at", side_effect=lambda *a, **k: looking()),
            patch.object(MinecraftRemote, "state", side_effect=looking),
            patch.object(MinecraftRemote, "attack", attack),
            patch.object(MinecraftRemote, "key", return_value={}),
            patch.object(MinecraftRemote, "call", call),
            patch.object(MinecraftRemote, "_movement_cleanup", return_value=None),
        ):
            client.mine_block(0, 64, 3)
        self.assertEqual(world, {})

    def test_mine_block_still_refuses_when_stone_hides_the_target(self) -> None:
        state = {"looking_at": {"type": "block", "id": "minecraft:stone", "x": 0, "y": 64, "z": 2}}
        client = MinecraftRemote()
        with (
            patch.object(MinecraftRemote, "look_at", return_value=state),
            patch.object(MinecraftRemote, "attack") as attack,
        ):
            with self.assertRaisesRegex(MinecraftRemoteTargetError, "could not aim"):
                client.mine_block(0, 64, 3)
        attack.assert_not_called()
