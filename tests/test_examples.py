from __future__ import annotations

import unittest
from unittest.mock import patch

from examples.find_diamonds import nearby_diamonds, same_block
from examples.hunt_cows import approach_last_position, cow_with_id, cows_nearby, hunt_cow
from minecraft_remote import MinecraftRemoteTimeoutError


class FakeMinecraftRemote:
    def __init__(self, *, blocks: list[dict] | None = None, entities: list[dict] | None = None) -> None:
        self.blocks = blocks or []
        self.entities = entities or []

    def scan_blocks(self, radius: int) -> list[dict]:
        return self.blocks

    def scan_entities(self, radius: float) -> list[dict]:
        return self.entities

    def state(self) -> dict:
        return {"pause_screen": False}


class CompleteExampleTests(unittest.TestCase):
    def test_diamond_scanner_filters_both_ore_types_and_sorts_distance(self) -> None:
        mc = FakeMinecraftRemote(blocks=[
            {"id": "minecraft:stone", "distance": 1.0},
            {"id": "minecraft:deepslate_diamond_ore", "distance": 7.0},
            {"id": "minecraft:diamond_ore", "distance": 3.0},
        ])

        diamonds = nearby_diamonds(mc, radius=12)

        self.assertEqual(
            [block["id"] for block in diamonds],
            ["minecraft:diamond_ore", "minecraft:deepslate_diamond_ore"],
        )

    def test_same_block_requires_exact_coordinates(self) -> None:
        target = {"x": 4, "y": -52, "z": 8}

        self.assertTrue(same_block(target, {"type": "block", "x": 4, "y": -52, "z": 8}))
        self.assertFalse(same_block(target, {"type": "block", "x": 4, "y": -51, "z": 8}))
        self.assertFalse(same_block(target, {"type": "entity", "entity_id": 4}))

    def test_cow_scanner_filters_sorts_and_reacquires_runtime_id(self) -> None:
        cow_far = {"id": 12, "type": "minecraft:cow", "distance": 9.0}
        cow_near = {"id": 7, "type": "minecraft:cow", "distance": 2.0}
        mc = FakeMinecraftRemote(entities=[
            cow_far,
            {"id": 3, "type": "minecraft:sheep", "distance": 1.0},
            cow_near,
        ])

        self.assertEqual(cows_nearby(mc, radius=16), [cow_near, cow_far])
        self.assertIs(cow_with_id(mc, 12, radius=16), cow_far)
        self.assertIsNone(cow_with_id(mc, 99, radius=16))

    def test_cow_approach_allows_normal_downhill_steps(self) -> None:
        cow = {
            "distance": 5.0,
            "position": {"x": -42.2, "y": 85.0, "z": 13.8},
        }
        mc = FakeMinecraftRemote()
        calls: list[tuple[tuple, dict]] = []
        mc.navigate_to_block = lambda *args, **kwargs: calls.append((args, kwargs))

        approach_last_position(mc, cow, timeout=12.0)

        self.assertEqual(calls[0][0], (-43, 85, 13))
        self.assertEqual(calls[0][1]["max_drop"], 1)
        self.assertEqual(calls[0][1]["scan_radius"], 10)
        self.assertFalse(calls[0][1]["avoid_caves"])

    def test_cow_hunt_reacquires_after_partial_navigation_timeout(self) -> None:
        cow = {
            "id": 331,
            "type": "minecraft:cow",
            "name": "Cow",
            "distance": 5.0,
            "position": {"x": -42.2, "y": 85.0, "z": 13.8},
        }
        mc = FakeMinecraftRemote(entities=[cow])

        def timeout(*args, **kwargs):
            raise MinecraftRemoteTimeoutError("partial progress")

        mc.navigate_to_block = timeout
        with (
            patch("examples.hunt_cows.time.monotonic", side_effect=[0.0, 0.0, 0.0, 2.0]),
            patch("examples.hunt_cows.time.sleep"),
            patch("builtins.print"),
        ):
            hits = hunt_cow(mc, radius=16, max_hits=1, timeout=1.0, attack=False)

        self.assertEqual(hits, 0)


if __name__ == "__main__":
    unittest.main()
