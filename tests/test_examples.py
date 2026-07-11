from __future__ import annotations

import unittest

from examples.find_diamonds import nearby_diamonds, same_block
from examples.hunt_cows import cow_with_id, cows_nearby


class FakeMinecraftRemote:
    def __init__(self, *, blocks: list[dict] | None = None, entities: list[dict] | None = None) -> None:
        self.blocks = blocks or []
        self.entities = entities or []

    def scan_blocks(self, radius: int) -> list[dict]:
        return self.blocks

    def scan_entities(self, radius: float) -> list[dict]:
        return self.entities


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


if __name__ == "__main__":
    unittest.main()
