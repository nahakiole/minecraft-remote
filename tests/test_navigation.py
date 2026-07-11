from __future__ import annotations

import unittest

from minecraft_remote.navigation import NavigationGrid, plan_path


def flat_blocks(radius: int = 5, ground_y: int = 63) -> list[dict[str, object]]:
    return [
        {"id": "minecraft:stone", "x": x, "y": ground_y, "z": z}
        for x in range(-radius, radius + 1)
        for z in range(-radius, radius + 1)
    ]


class NavigationTests(unittest.TestCase):
    def grid(self, blocks, **options) -> NavigationGrid:
        return NavigationGrid.from_scan((0, 64, 0), 5, blocks, **options)

    def test_flat_route_reaches_target(self) -> None:
        plan = plan_path(self.grid(flat_blocks()), (0, 64, 0), (4, 64, 0), 0.1)

        self.assertIsNotNone(plan)
        assert plan is not None
        self.assertTrue(plan.reaches_target)
        self.assertEqual(plan.path, ((0, 64, 0), (4, 64, 0)))

    def test_route_walks_around_two_block_wall(self) -> None:
        blocks = flat_blocks()
        blocks.extend(
            {"id": "minecraft:stone", "x": 2, "y": y, "z": 0}
            for y in (64, 65)
        )

        plan = plan_path(self.grid(blocks), (0, 64, 0), (4, 64, 0), 0.1)

        self.assertIsNotNone(plan)
        assert plan is not None
        self.assertTrue(plan.reaches_target)
        self.assertNotIn((2, 64, 0), plan.path)
        self.assertTrue(any(node[2] != 0 for node in plan.path))

    def test_route_avoids_water(self) -> None:
        blocks = flat_blocks()
        blocks.append({"id": "minecraft:water", "x": 2, "y": 64, "z": 0})

        plan = plan_path(self.grid(blocks, avoid_water=True), (0, 64, 0), (4, 64, 0), 0.1)

        self.assertIsNotNone(plan)
        assert plan is not None
        self.assertTrue(plan.reaches_target)
        self.assertNotIn((2, 64, 0), plan.path)

    def test_route_does_not_cross_a_cliff_gap(self) -> None:
        blocks = [
            block
            for block in flat_blocks()
            if not (block["x"] == 2 and block["z"] in range(-5, 6))
        ]

        plan = plan_path(self.grid(blocks, max_drop=1), (0, 64, 0), (4, 64, 0), 0.1)

        self.assertIsNone(plan)

    def test_route_keeps_space_from_a_single_deep_hole(self) -> None:
        blocks = [
            block
            for block in flat_blocks()
            if not (block["x"] == 2 and block["z"] == 0)
        ]

        plan = plan_path(
            self.grid(blocks, max_drop=1, avoid_cliffs=True),
            (0, 64, 0),
            (4, 64, 0),
            0.1,
        )

        self.assertIsNotNone(plan)
        assert plan is not None
        self.assertTrue(plan.reaches_target)
        self.assertTrue(all(abs(node[0] - 2) + abs(node[2]) > 1 for node in plan.path[1:-1]))

    def test_cave_roof_is_a_soft_penalty(self) -> None:
        blocks = flat_blocks()
        blocks.extend(
            {"id": "minecraft:stone", "x": x, "y": 67, "z": 0}
            for x in range(1, 4)
        )

        plan = plan_path(
            self.grid(blocks, avoid_caves=True, cave_penalty=6.0),
            (0, 64, 0),
            (4, 64, 0),
            0.1,
        )

        self.assertIsNotNone(plan)
        assert plan is not None
        self.assertTrue(plan.reaches_target)
        self.assertTrue(any(node[2] != 0 for node in plan.path))


if __name__ == "__main__":
    unittest.main()
