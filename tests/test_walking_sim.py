"""Walking tests against the kinematic simulator in ``tests/sim.py``.

Each test runs the real SDK walking code with a virtual clock, so a ten
second walk takes milliseconds. The numbers in the assertions are the
targets the walking code was tuned to; see sim.py for the model.
"""

from __future__ import annotations

import inspect
import math
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim as S  # noqa: E402
from minecraft_remote import (
    MinecraftRemote,
    MinecraftRemoteNavigationError,
    MinecraftRemotePauseError,
    MinecraftRemoteTargetError,
    MinecraftRemoteTimeoutError,
)
from minecraft_remote.navigation import (
    DEFAULT_SCAFFOLD_BLOCKS,
    NavigationGrid,
    info_from_id,
    is_passable,
    plan_path,
)


def random_targets(count: int, seed: int, near: float, far: int) -> list[tuple[int, int, float]]:
    rng = random.Random(seed)
    targets = []
    while len(targets) < count:
        x, z = rng.randint(-far, far), rng.randint(-far, far)
        if near <= math.hypot(x, z) <= far:
            targets.append((x, z, rng.uniform(-180, 180)))
    return targets


def grid_from(world: dict, center=(0, 64, 0), radius: int = 10, **options) -> NavigationGrid:
    sim = S.Sim(world, center[0] + 0.5, float(center[1]), center[2] + 0.5)
    return NavigationGrid.from_nav_scan(sim.nav_scan_payload(radius), **options)


class SimulatorTests(unittest.TestCase):
    def test_walking_speed_matches_minecraft(self) -> None:
        sim = S.Sim(S.flat(), *S.START, yaw=-90)
        sim.keys.add("forward")
        sim.advance(0.5)
        x = sim.x
        sim.advance(1.5)
        speed = (sim.x - x) / 1.5
        self.assertAlmostEqual(speed, 4.317, delta=0.05)

    def test_full_block_needs_a_jump_and_a_slab_does_not(self) -> None:
        for block, climbs in (("minecraft:stone", False), ("minecraft:oak_slab", True)):
            sim = S.Sim(S.row(S.flat(), 2, block), *S.START, yaw=-90)
            sim.keys.add("forward")
            sim.advance(2.0)
            self.assertEqual(sim.x > 3.0, climbs, block)


class ArrivalTests(unittest.TestCase):
    """Step 1: the walk ends where it should, and never with a false error."""

    def check_flat_targets(self, walk, stop: float) -> None:
        for x, z, yaw in random_targets(100, seed=1, near=3, far=11):
            result = S.run(S.flat(), S.START, lambda mc: walk(mc, x, z), yaw=yaw)
            with self.subTest(target=(x, z), yaw=yaw):
                self.assertIsNone(result.error)
                distance = result.distance_to_block(x, z)
                self.assertLessEqual(distance, stop + 0.25 + 0.3)
                self.assertGreaterEqual(distance, stop - 0.3)

    def test_walk_to_block_defaults_arrive_on_flat_ground(self) -> None:
        self.check_flat_targets(lambda mc, x, z: mc.walk_to_block(x, 64, z), 1.25)

    def test_walk_to_defaults_arrive_on_flat_ground(self) -> None:
        self.check_flat_targets(lambda mc, x, z: mc.walk_to(x, 64, z), 2.0)

    def test_already_next_to_the_goal_is_not_an_error(self) -> None:
        # The planner's goal cell is the start cell, but the player is still
        # a little too far away: walk the last bit instead of failing.
        result = S.run(S.flat(), (0.1, 64.0, 0.5), lambda mc: mc.walk_to_block(1, 64, 0, stop_distance=0.5), yaw=-90)

        self.assertIsNone(result.error)
        self.assertLessEqual(result.distance_to_block(1, 0), 0.5 + 0.25 + 0.3)

    def test_solid_target_ends_next_to_it(self) -> None:
        world = S.tree(S.flat(), 5, 0)
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(5, 64, 0, stop_distance=0.5), yaw=-90)

        self.assertIsNone(result.error)
        self.assertLess(result.distance_to_block(5, 0), 2.0)


class StallTests(unittest.TestCase):
    """Step 2: a route that is blocked in reality is given up quickly."""

    @staticmethod
    def phantom(world: dict, cells) -> dict:
        # The scan reports grass, but the block is glass.
        lies = {}
        for x, y, z in cells:
            world[(x, y, z)] = "minecraft:glass"
            lies[(x, y, z)] = "minecraft:short_grass"
        return lies

    def test_blocked_cell_is_remembered_and_avoided(self) -> None:
        world = S.wall(S.flat(), 4, gaps=(0, 4))
        lies = self.phantom(world, [(4, y, 0) for y in (64, 65, 66)])

        result = S.run(world, S.START, lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90, lies=lies)

        self.assertIsNone(result.error)
        self.assertLessEqual(result.distance_to_block(8, 0), 1.8)

    def test_three_stalls_stop_with_the_blocking_block_named(self) -> None:
        world = S.flat()
        lies = self.phantom(world, [(4, y, z) for y in (64, 65, 66) for z in range(-40, 41)])

        result = S.run(world, S.START, lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90, lies=lies, settle=0.0)

        self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
        self.assertTrue(result.sim.on_ground)  # not mid-jump when the error arrives
        self.assertLess(result.elapsed, 6.0)
        message = str(result.error)
        self.assertIn("I got stuck on the way to (8, 64, 0), blocked by short_grass at 4, 64,", message)
        self.assertIn("Walk around it and try again.", message)
        self.assertEqual(result.sim.keys, set())


class StepUpTests(unittest.TestCase):
    """Step 3: jumps come from the terrain, one per step and none on flat ground."""

    def climb(self, **options) -> S.Result:
        world = S.staircase(S.flat(), 2, 5, tread=1)
        return S.run(world, S.START, lambda mc: mc.walk_to_block(8, 69, 0, stop_distance=0.5), yaw=-90, **options)

    def test_staircase_takes_one_jump_per_step(self) -> None:
        result = self.climb()

        self.assertIsNone(result.error)
        self.assertEqual(result.jumps, 5)
        # 3.0 before the walk waited for the player to stop sliding at the end.
        self.assertLess(result.elapsed, 3.3)
        self.assertGreaterEqual(result.sim.y, 69.0)

    def test_staircase_with_auto_jump_leaves_jumping_to_minecraft(self) -> None:
        result = self.climb(auto_jump=True)

        self.assertIsNone(result.error)
        self.assertEqual(result.jump_presses, 0)
        self.assertGreaterEqual(result.sim.y, 69.0)

    def test_staircase_with_an_old_mod(self) -> None:
        result = self.climb(nav_scan=False)

        self.assertIsNone(result.error)
        self.assertEqual(result.jumps, 5)

    def test_wide_treads_also_one_jump_per_step(self) -> None:
        world = S.staircase(S.flat(), 2, 5, tread=2)
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(13, 69, 0, stop_distance=0.5), yaw=-90)

        self.assertIsNone(result.error)
        self.assertEqual(result.jumps, 5)
        self.assertLessEqual(result.distance_to_block(13, 0), 1.05)

    def test_plan_keeps_every_height_change(self) -> None:
        grid = grid_from(S.staircase(S.flat(), 2, 5, tread=1))
        plan = plan_path(grid, (0, 64, 0), (8, 69, 0), 0.5)

        assert plan is not None
        self.assertEqual(sum(plan.jumps), 5)
        heights = [node[1] for node in plan.path]
        self.assertEqual(heights, sorted(heights))
        self.assertEqual(len(set(heights)), 6)

    def test_flat_walk_never_jumps(self) -> None:
        result = S.run(S.flat(), S.START, lambda mc: mc.walk_to_block(20, 64, 5), yaw=-90)

        self.assertIsNone(result.error)
        self.assertEqual(result.jumps, 0)


class CollisionDataTests(unittest.TestCase):
    """Step 4: nav_scan collision shapes, and the name-based fallback."""

    def test_open_door_and_gate_are_walked_through(self) -> None:
        for kind in ("door", "gate"):
            world = S.door_wall(S.flat(), 3, open=True, kind=kind)
            plan = plan_path(grid_from(world), (0, 64, 0), (6, 64, 0), 0.5)
            with self.subTest(kind=kind):
                assert plan is not None
                self.assertTrue(plan.reaches_target)
                self.assertIn((3, 64, 0), plan.nodes)

    def test_closed_door_and_gate_block_the_route(self) -> None:
        for kind in ("door", "gate"):
            world = S.door_wall(S.flat(), 3, open=False, kind=kind)
            plan = plan_path(grid_from(world), (0, 64, 0), (6, 64, 0), 0.5)
            with self.subTest(kind=kind):
                self.assertTrue(plan is None or not plan.reaches_target)

    def test_closed_door_error_names_the_door(self) -> None:
        world = S.door_wall(S.flat(), 3, open=False)
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(7, 64, 0), yaw=-90)

        self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
        self.assertEqual(
            str(result.error),
            "I could not find a safe way to walk to (7, 64, 0). The way is blocked by a closed door "
            "(oak_door) at 3, 64, 0. I could build a way with a few blocks, but you have no dirt or "
            "cobblestone to place. Try walking closer yourself first.",
        )

    def test_fence_is_not_climbable(self) -> None:
        world = S.row(S.flat(), 3, "minecraft:oak_fence")
        grid = grid_from(world)

        plan = plan_path(grid, (0, 64, 0), (6, 64, 0), 0.5)

        self.assertFalse(grid.standable((3, 65, 0)))
        assert plan is not None
        self.assertFalse(plan.reaches_target)
        self.assertTrue(all(node[0] < 3 for node in plan.nodes))

    def test_slab_and_dirt_path_roads_need_no_jumps(self) -> None:
        roads = {
            "slab": (S.road(S.flat(), 2, 20, block="minecraft:oak_slab"), S.START),
            "path": (S.road(S.flat(), -5, 20), (0.5, 63.9375, 0.5)),
        }
        for name, (world, start) in roads.items():
            result = S.run(world, start, lambda mc: mc.walk_to_block(15, 64, 0, stop_distance=0.5), yaw=-90)
            with self.subTest(road=name):
                self.assertIsNone(result.error)
                self.assertEqual(result.jumps, 0)
                self.assertLessEqual(result.distance_to_block(15, 0), 1.05)

    def test_start_on_a_partial_block_is_not_a_step_up(self) -> None:
        world = S.road(S.flat(), -5, 20)
        for collision_data in (True, False):
            sim = S.Sim(world, 0.5, 63.9375, 0.5)
            if collision_data:
                grid = NavigationGrid.from_nav_scan(sim.nav_scan_payload(8))
            else:
                blocks = [{"id": b, "x": p[0], "y": p[1], "z": p[2]} for p, b in sim.scan_cube(8) if b]
                grid = NavigationGrid.from_scan((0, 63, 0), 8, blocks)
            start = grid.resolve_start({"x": 0.5, "y": 63.9375, "z": 0.5})
            plan = plan_path(grid, start, (8, 64, 0), 0.5)
            with self.subTest(collision_data=collision_data):
                self.assertEqual(start, (0, 63, 0))
                assert plan is not None
                self.assertFalse(any(plan.jumps))

    def test_old_mod_falls_back_to_block_names(self) -> None:
        world = S.wall(S.flat(), 4, gaps=(3,))
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90, nav_scan=False)

        self.assertIsNone(result.error)
        self.assertEqual(result.sim.log["call:nav_scan"], 1)
        self.assertGreaterEqual(result.sim.log["call:scan_blocks"], 1)

    def test_incomplete_nav_scan_payload_falls_back(self) -> None:
        class BrokenScan(S.Sim):
            def nav_scan_payload(self, radius):
                return {"origin": {"x": 0, "y": 0, "z": 0}}

        sim = BrokenScan(S.flat(), *S.START, yaw=-90)
        mc = S.SimRemote(sim)
        with mock.patch.object(S.client_module, "time", sim.clock):
            mc.walk_to_block(8, 64, 0)
        self.assertGreaterEqual(sim.log["call:scan_blocks"], 1)

    def test_name_fallback_classification(self) -> None:
        walk_through = [
            "minecraft:oak_door", "minecraft:spruce_fence_gate", "minecraft:oak_trapdoor",
            "minecraft:stone_pressure_plate", "minecraft:oak_button", "minecraft:lever",
            "minecraft:oak_sign", "minecraft:oak_wall_sign", "minecraft:white_banner",
            "minecraft:short_dry_grass", "minecraft:tall_dry_grass", "minecraft:sugar_cane",
            "minecraft:seagrass", "minecraft:kelp", "minecraft:vine", "minecraft:pale_hanging_moss",
            "minecraft:pitcher_plant", "minecraft:crimson_fungus", "minecraft:melon_stem",
            "minecraft:cobweb", "minecraft:scaffolding", "minecraft:light",
        ]
        solid = ["minecraft:mangrove_roots", "minecraft:muddy_mangrove_roots", "minecraft:chorus_flower", "minecraft:stone"]
        for block_id in walk_through:
            with self.subTest(block_id=block_id):
                self.assertTrue(is_passable(block_id))
        for block_id in solid:
            with self.subTest(block_id=block_id):
                self.assertFalse(is_passable(block_id))
                self.assertTrue(info_from_id(block_id).supports)
        self.assertEqual(info_from_id("minecraft:dirt_path").top, 0.9375)
        self.assertEqual(info_from_id("minecraft:oak_fence").kind, "tall")

    def test_mangrove_roots_are_a_wall_even_for_old_mods(self) -> None:
        world = S.row(S.flat(), 4, "minecraft:mangrove_roots", 2)
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90, nav_scan=False)

        self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
        self.assertIn("mangrove_roots at 4, 64, 0", str(result.error))
        self.assertLess(result.elapsed, 2.0)


class SmoothnessTests(unittest.TestCase):
    """Step 5: straight, steady walking with few corrections."""

    def test_open_ground_walks_are_fast_and_steady(self) -> None:
        seconds_per_block = []
        for x, z, yaw in random_targets(40, seed=3, near=5, far=25):
            result = S.run(S.flat(), S.START, lambda mc: mc.walk_to_block(x, 64, z), yaw=yaw)
            with self.subTest(target=(x, z), yaw=yaw):
                self.assertIsNone(result.error)
                self.assertLessEqual(result.turn_direction_changes, 2)
                self.assertEqual(result.sneaks, 0)
            seconds_per_block.append(result.elapsed / math.hypot(x, z))
        self.assertLessEqual(sum(seconds_per_block) / len(seconds_per_block), 0.28)

    def test_long_walk_keeps_moving_through_rescans(self) -> None:
        result = S.run(S.flat(), S.START, lambda mc: mc.walk_to_block(40, 64, 0), yaw=-90)

        self.assertIsNone(result.error)
        self.assertGreaterEqual(result.sim.log["call:nav_scan"], 3)
        self.assertEqual(result.stationary_ticks, 0)
        self.assertEqual(result.sim.log["press:forward"], 1)
        self.assertEqual(result.sim.log["call:release_all"], 1)

    def test_obstacles_are_passed_without_scraping(self) -> None:
        scenes = {
            "wall with a gap": S.wall(S.flat(), 4, gaps=(3,)),
            "tree in the way": S.tree(S.flat(), 4, 0),
        }
        for name, world in scenes.items():
            for collision_data in (True, False):
                result = S.run(world, S.START, lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90, nav_scan=collision_data)
                with self.subTest(scene=name, collision_data=collision_data):
                    self.assertIsNone(result.error)
                    self.assertLessEqual(result.wall_contact_ticks, 5)

    def test_steering_uses_linear_easing_and_still_works_without_it(self) -> None:
        for easing in (True, False):
            result = S.run(S.flat(), S.START, lambda mc: mc.walk_to_block(-10, 64, 6), yaw=-90, easing=easing)
            with self.subTest(mod_understands_easing=easing):
                self.assertIsNone(result.error)
                self.assertGreater(result.sim.log["easing:linear"], 0)
                self.assertLessEqual(result.distance_to_block(-10, 6), 1.8)

    def test_pitch_is_levelled_once_at_the_start(self) -> None:
        result = S.run(S.flat(), S.START, lambda mc: mc.walk_to_block(-15, 64, 4), yaw=-90, pitch=-30.0)

        self.assertIsNone(result.error)
        self.assertAlmostEqual(result.sim.pitch, 0.0)

    def test_slow_connection_still_stops_in_the_right_place(self) -> None:
        for x, z, yaw in random_targets(20, seed=5, near=4, far=15):
            result = S.run(S.flat(), S.START, lambda mc: mc.walk_to_block(x, 64, z), yaw=yaw, rtt=0.08)
            with self.subTest(target=(x, z)):
                self.assertIsNone(result.error)
                self.assertLessEqual(result.distance_to_block(x, z), 1.25 + 0.25 + 0.3)
                self.assertGreaterEqual(result.distance_to_block(x, z), 1.25 - 0.3)


class DefaultsAndMessagesTests(unittest.TestCase):
    """Step 6: defaults, notes, error messages and walk_forward."""

    def test_max_drop_default_is_two(self) -> None:
        for method in (MinecraftRemote.walk_to_block, MinecraftRemote.navigate_to_block):
            self.assertEqual(inspect.signature(method).parameters["max_drop"].default, 2)

    def test_two_block_terrace_is_walked_down_and_three_is_refused(self) -> None:
        down_two = S.run(S.terrace(S.flat(), 3, 2), (0.5, 66.0, 0.5), lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90)
        # Changed on purpose: by default a step is dug into the earth edge
        # instead (see EarthStairsTests), so this checks dig_earth=False.
        down_three = S.run(
            S.terrace(S.flat(), 3, 3), (0.5, 67.0, 0.5), lambda mc: mc.walk_to_block(8, 64, 0, dig_earth=False), yaw=-90
        )

        self.assertIsNone(down_two.error)
        self.assertIsInstance(down_three.error, MinecraftRemoteNavigationError)
        self.assertIn("a drop of 3 blocks at 3, 67, 0", str(down_three.error))
        self.assertGreater(down_three.sim.y, 66.9)

    def test_cliff_margin_only_for_deep_drops(self) -> None:
        shallow = S.trench(S.flat(), 3, 1, 2)
        deep = S.trench(S.flat(), 3, 1, 6)
        self.assertTrue(grid_from(shallow).standable((2, 64, 0)))
        self.assertFalse(grid_from(deep).standable((2, 64, 0)))

    def test_player_does_not_walk_into_a_pit_it_cannot_leave(self) -> None:
        # Without digging the earth trench cannot be left again, so it is refused.
        world = S.trench(S.flat(), 4, 1, 2)
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(8, 64, 0, dig_earth=False), yaw=-90)

        self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
        self.assertIn("a drop of 2 blocks at 4, 64, 0", str(result.error))
        self.assertEqual(result.sim.y, 64.0)

    def test_earth_pit_is_left_by_cutting_one_step(self) -> None:
        # Changed on purpose: with digging (the default) the trench is crossed
        # by cutting one step into its far wall.
        result = S.run(S.trench(S.flat(), 4, 1, 2), S.START, lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90)

        self.assertIsNone(result.error)
        self.assertEqual(result.value["blocks_broken"], 1)
        self.assertEqual(result.sim.broken, [((5, 63, 0), "minecraft:grass_block")])

    def test_house_roof_is_not_treated_as_a_cave(self) -> None:
        world = S.flat()
        for x in range(2, 9):
            for z in range(-2, 3):
                world[(x, 67, z)] = "minecraft:oak_planks"
        plan = plan_path(grid_from(world), (0, 64, 0), (9, 64, 0), 0.5)

        assert plan is not None
        self.assertEqual(plan.path, ((0, 64, 0), (9, 64, 0)))

    def test_water_is_named_in_the_error(self) -> None:
        world = S.flat()
        for z in range(-40, 41):
            for x in (4, 5):
                world[(x, 63, z)] = "minecraft:water"
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90)

        self.assertEqual(
            str(result.error),
            "I could not find a safe way to walk to (8, 64, 0). The way is blocked by water at 4, 63, 0. "
            "I could build a way with a few blocks, but you have no dirt or cobblestone to place. "
            "Try walking closer yourself first.",
        )

    def test_far_below_target_ends_on_top_with_a_note(self) -> None:
        result = S.run(S.flat(), S.START, lambda mc: mc.walk_to_block(5, 54, 0), yaw=-90)

        self.assertIsNone(result.error)
        self.assertEqual(result.value["navigation_note"], "target is 10 blocks below")

    def test_target_on_a_cliff_ends_at_its_foot_with_a_note(self) -> None:
        world = S.flat()
        for x in range(4, 30):
            for z in range(-40, 41):
                for y in range(64, 70):
                    world[(x, y, z)] = "minecraft:stone"
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(5, 70, 0), yaw=-90)

        self.assertIsNone(result.error)
        self.assertEqual(result.value["navigation_note"], "target is 6 blocks above")

    def test_walk_forward_lands_close_to_the_distance(self) -> None:
        for blocks, sprint, yaw in ((5, False, -90), (5, True, -90), (3, False, 30), (-3, False, -90), (1.5, False, 0)):
            result = S.run(S.flat(), S.START, lambda mc: mc.walk_forward(blocks, sprint=sprint), yaw=yaw)
            moved = math.hypot(result.sim.x - 0.5, result.sim.z - 0.5)
            with self.subTest(blocks=blocks, sprint=sprint):
                self.assertIsNone(result.error)
                self.assertAlmostEqual(moved, abs(blocks), delta=0.15)

    def test_walk_forward_hops_one_step(self) -> None:
        world = S.row(S.flat(), 3, "minecraft:stone")
        result = S.run(world, S.START, lambda mc: mc.walk_forward(5), yaw=-90)

        self.assertIsNone(result.error)
        self.assertEqual(result.jumps, 1)
        self.assertAlmostEqual(result.sim.x - 0.5, 5.0, delta=0.3)

    def test_walk_forward_reports_a_wall_quickly(self) -> None:
        world = S.row(S.flat(), 3, "minecraft:stone", 3)
        result = S.run(world, S.START, lambda mc: mc.walk_forward(5), yaw=-90)

        self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
        self.assertNotIsInstance(result.error, MinecraftRemoteTimeoutError)
        self.assertEqual(str(result.error), "I only walked 2.2 of 5 blocks. stone is in the way.")
        self.assertLess(result.elapsed, 1.6)
        self.assertEqual(result.sim.keys, set())


class SafetyTests(unittest.TestCase):
    def test_pause_stops_walking_and_releases_keys(self) -> None:
        for action in (lambda mc: mc.walk_to_block(20, 64, 0), lambda mc: mc.walk_forward(10)):
            result = S.run(S.flat(), S.START, action, yaw=-90, pause_after=1.0)
            with self.subTest():
                self.assertIsInstance(result.error, MinecraftRemotePauseError)
                self.assertEqual(result.sim.keys, set())

    def test_deadline_message(self) -> None:
        result = S.run(S.flat(), S.START, lambda mc: mc.walk_to_block(20, 64, 0, timeout=1.0), yaw=-90)

        self.assertIsInstance(result.error, MinecraftRemoteTimeoutError)
        self.assertRegex(
            str(result.error),
            r"^I stopped \d+\.\d blocks away from \(20, 64, 0\) because it took too long\. "
            r"Something may be in the way\.$",
        )
        self.assertEqual(result.sim.keys, set())


def down_stairs(rises: tuple[int, ...], tread: int) -> tuple[dict, int]:
    """Earth steps going down toward +x; the start (x < 2) is ``sum(rises)`` high."""

    world = S.flat()
    height = sum(rises)
    S.bank(world, -40, 42, height)
    x = 2
    for rise in rises:
        height -= rise
        if height:
            S.bank(world, x, tread, height)
        x += tread
    return world, sum(rises)


SWORD_AND_DIRT = {0: ("wooden_sword", 1), 5: ("dirt", 16)}


class BreakingTests(unittest.TestCase):
    """Leaves and earth in the way are broken only when that clearly pays off."""

    def test_hedge_is_broken_instead_of_a_long_detour(self) -> None:
        world = S.hedge(S.flat(), 4)
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90)

        self.assertIsNone(result.error)
        self.assertLessEqual(result.distance_to_block(8, 0), 1.25 + 0.3)
        self.assertGreaterEqual(result.value["blocks_broken"], 1)
        self.assertTrue(all(name == "minecraft:oak_leaves" for _, name in result.sim.broken))
        self.assertEqual(result.value["blocks_broken"], len(result.sim.broken))
        self.assertLess(result.elapsed, 6.0)

    def test_stone_wall_is_never_broken(self) -> None:
        world = S.wall(S.flat(), 4, height=2)
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90)

        self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
        self.assertIn("blocked by stone at 4, 64, 0", str(result.error))
        self.assertEqual(result.sim.broken, [])

    def test_short_hedge_is_walked_around(self) -> None:
        world = S.hedge(S.flat(), 4, z0=-2, z1=2)
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90)

        self.assertIsNone(result.error)
        self.assertEqual(result.sim.broken, [])

    def test_a_block_that_is_not_really_leaves_is_left_alone(self) -> None:
        # The scan says leaves, but the block is stone: it must not be broken.
        world = S.hedge(S.flat(), 4, z0=-3, z1=3)
        lies = {}
        for y in (64, 65):
            world[(4, y, 0)] = "minecraft:stone"
            lies[(4, y, 0)] = "minecraft:oak_leaves"
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90, lies=lies)

        self.assertIsNone(result.error)
        self.assertNotIn("minecraft:stone", [name for _, name in result.sim.broken])
        self.assertEqual(result.sim.world[(4, 64, 0)], "minecraft:stone")

    def test_earth_bank_is_tunnelled_and_stone_is_not(self) -> None:
        earth = S.run(S.bank(S.flat(), 4, 2, 3), S.START, lambda mc: mc.walk_to_block(9, 64, 0), yaw=-90)
        stone = S.run(
            S.bank(S.flat(), 4, 2, 3, "minecraft:stone"), S.START, lambda mc: mc.walk_to_block(9, 64, 0), yaw=-90
        )

        self.assertIsNone(earth.error)
        self.assertEqual(earth.value["blocks_broken"], 4)
        self.assertEqual({cell for cell, _ in earth.sim.broken}, {(4, 64, 0), (4, 65, 0), (5, 64, 0), (5, 65, 0)})
        self.assertEqual(earth.sim.count("dirt"), 4)  # the dug dirt was picked up
        self.assertIsInstance(stone.error, MinecraftRemoteNavigationError)
        self.assertEqual(stone.sim.broken, [])

    def test_two_high_dirt_ledge_becomes_a_step(self) -> None:
        world = S.bank(S.flat(), 4, 30, 2)
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(9, 66, 0), yaw=-90)

        self.assertIsNone(result.error)
        self.assertEqual(result.sim.broken, [((4, 65, 0), "minecraft:dirt")])
        self.assertEqual(result.sim.y, 66.0)

    def test_no_digging_next_to_water_or_lava(self) -> None:
        for fluid in ("minecraft:water", "minecraft:lava"):
            world = S.bank(S.flat(), 4, 2, 3)
            for z in range(-40, 41):
                world[(5, 66, z)] = fluid  # on top of the bank, beside the cells to dig
                for x in range(-40, 41):
                    for y in (61, 62, 63):
                        world[(x, y, z)] = "minecraft:stone"  # no stairs dug under the bank
            result = S.run(world, S.START, lambda mc: mc.walk_to_block(9, 64, 0), yaw=-90)
            with self.subTest(fluid=fluid):
                self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
                self.assertNotIn((5, 65, 0), [cell for cell, _ in result.sim.broken])

    def test_dig_earth_false_restores_the_old_behaviour(self) -> None:
        result = S.run(
            S.bank(S.flat(), 4, 2, 3), S.START, lambda mc: mc.walk_to_block(9, 64, 0, dig_earth=False), yaw=-90
        )

        self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
        self.assertEqual(
            str(result.error),
            "I could not find a safe way to walk to (9, 64, 0). The way is blocked by dirt at 4, 64, 0. "
            "I could build a way with a few blocks, but you have no dirt or cobblestone to place. "
            "Try walking closer yourself first.",
        )
        self.assertEqual(result.sim.broken, [])

    def test_no_digging_when_a_slightly_longer_way_exists(self) -> None:
        world = S.bank(S.flat(), 4, 2, 3)
        for x in (4, 5):
            for z in (3, 4, 5):
                for y in (64, 65, 66):
                    world.pop((x, y, z), None)
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(9, 64, 0), yaw=-90)

        self.assertIsNone(result.error)
        self.assertEqual(result.sim.broken, [])

    def test_break_leaves_false_and_can_break(self) -> None:
        off = S.run(S.hedge(S.flat(), 4), S.START, lambda mc: mc.walk_to_block(8, 64, 0, break_leaves=False), yaw=-90)
        custom = S.run(
            S.hedge(S.flat(), 4), S.START, lambda mc: mc.walk_to_block(8, 64, 0, can_break=["dirt"]), yaw=-90
        )

        for result in (off, custom):
            self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
            self.assertIn("oak_leaves at 4, 64, 0", str(result.error))
            self.assertEqual(result.sim.broken, [])

    def test_shovel_is_used_for_earth_and_the_hand_item_comes_back(self) -> None:
        slots = {0: ("wooden_sword", 1), 20: ("stone_shovel", 1)}
        hand = S.run(
            S.bank(S.flat(), 4, 2, 3), S.START, lambda mc: mc.walk_to_block(9, 64, 0), yaw=-90,
            slots={0: ("wooden_sword", 1)},
        )
        result = S.run(S.bank(S.flat(), 4, 2, 3), S.START, lambda mc: mc.walk_to_block(9, 64, 0), yaw=-90, slots=slots)

        self.assertIsNone(result.error)
        self.assertEqual(result.value["blocks_broken"], 4)
        self.assertEqual(result.sim.selections[0], 1)  # the shovel went into a free hotbar slot
        self.assertEqual(result.sim.selected, 0)
        self.assertEqual(result.sim.slots[0], ("minecraft:wooden_sword", 1))
        # Four dirt blocks: 0.75 s each by hand, 0.19 s with a stone shovel.
        self.assertLess(result.elapsed, hand.elapsed - 1.5)


class BuildingTests(unittest.TestCase):
    """Blocks from the inventory are placed only when that clearly pays off."""

    @staticmethod
    def ledge() -> dict:
        world = S.flat()
        for x in range(4, 41):
            for z in range(-40, 41):
                for y in (64, 65):
                    world[(x, y, z)] = "minecraft:stone"
        return world

    def test_step_block_climbs_a_two_high_ledge(self) -> None:
        result = S.run(self.ledge(), S.START, lambda mc: mc.walk_to_block(8, 66, 0), yaw=-90, slots=SWORD_AND_DIRT)

        self.assertIsNone(result.error)
        self.assertEqual(result.value["blocks_placed"], 1)
        self.assertEqual(result.sim.placed, [(3, 64, 0)])
        self.assertEqual(result.sim.y, 66.0)
        self.assertEqual(result.sim.count("dirt"), 15)
        self.assertEqual(result.sim.selected, 0)  # the sword is in the hand again

    def test_pillar_out_of_a_pit(self) -> None:
        for size in (1, 2):
            world = S.pit(S.flat(), 0, 0, size, 3)
            slots = {0: ("wooden_sword", 1), 12: ("cobblestone", 10)}
            result = S.run(world, (0.5, 61.0, 0.5), lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90, slots=slots)
            with self.subTest(size=size):
                self.assertIsNone(result.error)
                self.assertEqual(result.value["blocks_placed"], 2)
                self.assertEqual(result.sim.y, 64.0)
                self.assertEqual(result.sim.count("cobblestone"), 8)
                self.assertEqual(result.sim.selected, 0)
                self.assertEqual(result.sim.slots[0], ("minecraft:wooden_sword", 1))

    def test_pillar_needs_headroom(self) -> None:
        world = S.pit(S.flat(), 0, 0, 1, 3)
        world[(0, 63, 0)] = "minecraft:stone"  # a lid: only two air blocks above the floor
        world[(0, 62, 0)] = "minecraft:air"
        result = S.run(world, (0.5, 61.0, 0.5), lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90, slots=SWORD_AND_DIRT)

        self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
        self.assertEqual(result.sim.placed, [])

    def test_placing_in_a_loop_keeps_the_same_ahead(self) -> None:
        def wall(mc):
            mc.place_seconds = 0.1
            spots = []
            for side in (-2, 2, -1, 1, 0):
                spot = mc.position_ahead(2, right=side)
                mc.place_block(spot, block="dirt")
                spots.append(spot)
            return spots, mc.state()["yaw"]

        result = S.run(S.flat(), S.START, wall, yaw=-90, slots=SWORD_AND_DIRT)

        self.assertIsNone(result.error)
        spots, yaw = result.value
        # Facing east: ahead is +x, right is +z. Every block is in the same row.
        self.assertEqual(sorted(spots), [(2, 64, z) for z in (-2, -1, 0, 1, 2)])
        self.assertEqual(sorted(result.sim.placed), sorted(spots))
        self.assertAlmostEqual(yaw, -90.0, places=3)

    def test_a_wall_wider_than_your_reach_is_built_from_one_start(self) -> None:
        # The wall of the docs: its far end is out of reach, so the player walks
        # closer. "Ahead" must keep counting from where the program started.
        def wall(mc):
            mc.place_seconds = 0.1
            for row in range(3):
                for column in range(5):
                    mc.place_block(mc.position_ahead(3, up=row, right=column), block="dirt")
            moved = mc.position_ahead(0)       # still the start, although the player walked
            mc.turn_left()
            return moved, mc.position_ahead(1), mc.state()

        result = S.run(S.flat(), S.START, wall, yaw=-90, slots=SWORD_AND_DIRT)

        self.assertIsNone(result.error)
        # Facing east: ahead is +x, right is +z.
        self.assertEqual(sorted(result.sim.placed), sorted((3, 64 + row, column) for row in range(3) for column in range(5)))
        start, after_turn, state = result.value
        self.assertEqual(start, (0, 64, 0))
        here = (int(state["block_x"]), int(state["block_y"]), int(state["block_z"]))
        self.assertNotEqual(here, (0, 64, 0))                       # the player did walk closer
        # Turning yourself ends it: now ahead counts from where the player really stands, facing north.
        self.assertEqual(after_turn, (here[0], here[1], here[2] - 1))

    def test_pillar_up_builds_a_tower_under_the_player(self) -> None:
        result = S.run(S.flat(), S.START, lambda mc: mc.pillar_up(3), slots=SWORD_AND_DIRT)

        self.assertIsNone(result.error)
        self.assertEqual(result.value, 3)
        self.assertEqual(result.sim.placed, [(0, 64, 0), (0, 65, 0), (0, 66, 0)])
        self.assertEqual(result.sim.y, 67.0)
        self.assertEqual(result.sim.count("dirt"), 13)
        self.assertEqual(result.sim.selected, 0)  # the sword is in the hand again

    def test_pillar_up_lets_the_mod_time_the_jump(self) -> None:
        result = S.run(S.flat(), S.START, lambda mc: mc.pillar_up(3), slots=SWORD_AND_DIRT)

        self.assertEqual(result.sim.log["call:jump_place"], 3)
        self.assertEqual(result.sim.log["call:place_block"], 0)

    def test_pillar_up_looks_down_and_turns_back(self) -> None:
        pitches = []

        def build(mc):
            real = mc.sim.place
            mc.sim.place = lambda *cell: (pitches.append(mc.sim.pitch), real(*cell))[1]
            mc.pillar_up(2)
            return mc.state()

        result = S.run(S.flat(), S.START, build, yaw=-90, slots=SWORD_AND_DIRT)

        self.assertIsNone(result.error)
        self.assertTrue(pitches and all(pitch > 80 for pitch in pitches), pitches)
        self.assertAlmostEqual(result.value["yaw"], -90.0, places=3)
        self.assertAlmostEqual(result.value["pitch"], 0.0, places=3)

    def test_pillar_up_works_with_slow_answers(self) -> None:
        # A game drawing 10 pictures a second answers every 100 ms.
        result = S.run(S.flat(), S.START, lambda mc: mc.pillar_up(3), slots=SWORD_AND_DIRT, rtt=0.1)

        self.assertIsNone(result.error)
        self.assertEqual(result.sim.placed, [(0, 64, 0), (0, 65, 0), (0, 66, 0)])

    def test_pillar_up_still_works_with_an_older_mod(self) -> None:
        result = S.run(S.flat(), S.START, lambda mc: mc.pillar_up(3), slots=SWORD_AND_DIRT, jump_place=False)

        self.assertIsNone(result.error)
        self.assertEqual(result.value, 3)
        self.assertEqual(result.sim.log["call:jump_place"], 1)  # asked once, then remembered
        self.assertEqual(result.sim.placed, [(0, 64, 0), (0, 65, 0), (0, 66, 0)])

    def test_pillar_up_uses_the_block_you_name(self) -> None:
        slots = {0: ("dirt", 8), 3: ("cobblestone", 8)}
        result = S.run(S.flat(), S.START, lambda mc: mc.pillar_up(2, block="cobblestone"), slots=slots)

        self.assertIsNone(result.error)
        self.assertEqual((result.sim.count("cobblestone"), result.sim.count("dirt")), (6, 8))

    def test_pillar_up_stops_under_a_ceiling(self) -> None:
        world = S.flat()
        world[(0, 67, 0)] = "minecraft:stone"      # room for one jump, not for two
        result = S.run(world, S.START, lambda mc: mc.pillar_up(4), slots=SWORD_AND_DIRT)

        self.assertIsInstance(result.error, MinecraftRemoteTargetError)
        self.assertIn("I placed 1 of 4 blocks", str(result.error))
        self.assertIn("above your head", str(result.error))
        self.assertEqual(result.sim.placed, [(0, 64, 0)])
        self.assertEqual(result.sim.selected, 0)

    def test_pillar_up_needs_blocks(self) -> None:
        nothing = S.run(S.flat(), S.START, lambda mc: mc.pillar_up(2), slots={0: ("wooden_sword", 1)})
        self.assertIsInstance(nothing.error, MinecraftRemoteTargetError)
        self.assertIn("You carry no block", str(nothing.error))
        self.assertEqual(nothing.sim.placed, [])

        too_few = S.run(S.flat(), S.START, lambda mc: mc.pillar_up(3), slots={0: ("dirt", 2)})
        self.assertIsInstance(too_few.error, MinecraftRemoteTargetError)
        self.assertIn("I placed 2 of 3 blocks. You have no blocks left", str(too_few.error))

        sand = S.run(S.flat(), S.START, lambda mc: mc.pillar_up(1, block="sand"), slots={0: ("sand", 8)})
        self.assertIsInstance(sand.error, MinecraftRemoteTargetError)   # sand would fall

    def test_bridge_over_a_deep_gap(self) -> None:
        result = S.run(S.gap(S.flat(), 4, 2), S.START, lambda mc: mc.walk_to_block(9, 64, 0), yaw=-90, slots=SWORD_AND_DIRT)

        self.assertIsNone(result.error)
        self.assertEqual(result.sim.placed, [(4, 63, 0), (5, 63, 0)])
        self.assertEqual(result.value["blocks_placed"], 2)
        self.assertEqual(result.sim.y, 64.0)

    def test_bridge_over_lava_is_finished_before_stepping_on_it(self) -> None:
        world = S.gap(S.flat(), 4, 2, depth=1, bottom="minecraft:lava")
        stepped = []

        class Watch(S.Sim):
            def place(self, x, y, z):
                stepped.append(self.x)
                return super().place(x, y, z)

        sim = Watch(world, *S.START, yaw=-90, slots=dict(SWORD_AND_DIRT))
        mc = S.SimRemote(sim)
        with mock.patch.object(S.client_module, "time", sim.clock):
            mc.walk_to_block(9, 64, 0)
        self.assertEqual(sim.placed, [(4, 63, 0), (5, 63, 0)])
        self.assertTrue(all(x < 4.0 for x in stepped))
        self.assertLess(max(sim.falls, default=0.0), 0.3)

    def test_no_blocks_gives_the_old_error_and_a_hint(self) -> None:
        result = S.run(S.gap(S.flat(), 4, 2), S.START, lambda mc: mc.walk_to_block(9, 64, 0), yaw=-90)

        self.assertEqual(
            str(result.error),
            "I could not find a safe way to walk to (9, 64, 0). The way is blocked by a deep drop at 4, 64, 0. "
            "I could build a way with a few blocks, but you have no dirt or cobblestone to place. "
            "Try walking closer yourself first.",
        )
        self.assertEqual(result.sim.placed, [])

    def test_never_more_blocks_than_in_the_inventory(self) -> None:
        result = S.run(S.gap(S.flat(), 4, 3), S.START, lambda mc: mc.walk_to_block(9, 64, 0), yaw=-90, slots={2: ("dirt", 2)})

        self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
        self.assertIn("I could build a way with 3 blocks, but you only have 2.", str(result.error))
        self.assertEqual(result.sim.placed, [])
        self.assertEqual(result.sim.count("dirt"), 2)

    def test_no_building_when_a_slightly_longer_way_exists(self) -> None:
        bridge_world = S.gap(S.flat(), 4, 2)
        for x in (4, 5):
            for z in (3, 4, 5):
                for y in range(S.GROUND - 9, S.GROUND + 1):
                    bridge_world[(x, y, z)] = "minecraft:stone"
        wall_world = S.wall(S.flat(), 4, height=3, gaps=(3, 4))
        for name, world in (("gap", bridge_world), ("wall", wall_world)):
            result = S.run(world, S.START, lambda mc: mc.walk_to_block(9, 64, 0), yaw=-90, slots=SWORD_AND_DIRT)
            with self.subTest(name):
                self.assertIsNone(result.error)
                self.assertEqual(result.sim.placed, [])

    def test_place_blocks_false_keeps_the_old_behaviour(self) -> None:
        result = S.run(
            S.gap(S.flat(), 4, 2), S.START, lambda mc: mc.walk_to_block(9, 64, 0, place_blocks=False),
            yaw=-90, slots=SWORD_AND_DIRT,
        )

        self.assertEqual(
            str(result.error),
            "I could not find a safe way to walk to (9, 64, 0). The way is blocked by a deep drop at 4, 64, 0. "
            "Try walking closer yourself first.",
        )
        self.assertEqual(result.sim.placed, [])

    def test_custom_scaffold_blocks(self) -> None:
        slots = {0: ("dirt", 16), 1: ("oak_planks", 16)}
        result = S.run(
            S.gap(S.flat(), 4, 2), S.START, lambda mc: mc.walk_to_block(9, 64, 0, scaffold_blocks=["oak_planks"]),
            yaw=-90, slots=slots,
        )

        self.assertIsNone(result.error)
        self.assertEqual(result.sim.count("oak_planks"), 14)
        self.assertEqual(result.sim.count("dirt"), 16)

        # Sand would fall into the gap, so it never counts as a building block.
        sand = S.run(
            S.gap(S.flat(), 4, 2), S.START, lambda mc: mc.walk_to_block(9, 64, 0, scaffold_blocks=["sand"]),
            yaw=-90, slots={0: ("sand", 16)},
        )
        self.assertIsInstance(sand.error, MinecraftRemoteNavigationError)
        self.assertIn("but you have no sand to place.", str(sand.error))
        self.assertEqual(sand.sim.placed, [])

    def test_pause_while_building_stops_and_lets_go_of_every_key(self) -> None:
        world = S.pit(S.flat(), 0, 0, 1, 3)
        slots = {0: ("wooden_sword", 1), 12: ("cobblestone", 10)}
        result = S.run(world, (0.5, 61.0, 0.5), lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90, slots=slots, pause_after=0.6)

        self.assertIsInstance(result.error, MinecraftRemotePauseError)
        self.assertEqual(result.sim.keys, set())
        self.assertLessEqual(len(result.sim.placed), 1)


class DescentTests(unittest.TestCase):
    """Getting down to the target's height: landing blocks, careful steps
    off narrow ledges, and stairs dug into earth."""

    @staticmethod
    def cliff(drop: int, block: str = "minecraft:stone") -> dict:
        world = S.flat()
        for x in range(-40, 4):
            for z in range(-40, 41):
                for y in range(64, 64 + drop):
                    world[(x, y, z)] = block
        return world

    def test_wall_is_climbed_and_left_down_the_other_side(self) -> None:
        world = S.wall(S.wall(S.flat(), 4), 5)  # 3 high, 2 thick
        result = S.run(world, S.START, lambda mc: mc.walk_to_block(7, 64, 0), yaw=-90, slots={5: ("dirt", 30)})

        self.assertIsNone(result.error)
        self.assertEqual(result.sim.y, 64.0)  # at the target's height, not on the wall
        self.assertNotIn("navigation_note", result.value)
        self.assertGreater(result.sim.x, 6.0)
        self.assertLessEqual(result.distance_to_block(7, 0), 2.0)
        self.assertLessEqual(max(result.sim.falls), 2.5)
        self.assertGreaterEqual(result.value["blocks_placed"], 3)
        self.assertEqual(result.value["blocks_placed"], len(result.sim.placed))

    def test_drop_of_three_is_split_by_a_landing_block(self) -> None:
        result = S.run(
            self.cliff(3), (0.5, 67.0, 0.5), lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90, slots={5: ("dirt", 30)}
        )

        self.assertIsNone(result.error)
        self.assertEqual(result.sim.y, 64.0)
        self.assertEqual(result.value["blocks_placed"], 1)
        self.assertEqual(result.sim.count("dirt"), 29)
        self.assertLessEqual(max(result.sim.falls), 2.5)

    def test_deeper_drops_take_a_landing_block_per_step(self) -> None:
        for drop in (4, 5):
            result = S.run(
                self.cliff(drop), (0.5, 64.0 + drop, 0.5), lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90,
                slots={5: ("dirt", 30)},
            )
            with self.subTest(drop=drop):
                self.assertIsNone(result.error)
                self.assertEqual(result.sim.y, 64.0)
                self.assertLessEqual(result.value["blocks_placed"], 2)
                self.assertLessEqual(max(result.sim.falls), 2.5)

    def test_drop_without_blocks_says_so(self) -> None:
        result = S.run(self.cliff(3), (0.5, 67.0, 0.5), lambda mc: mc.walk_to_block(8, 64, 0), yaw=-90)

        self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
        self.assertEqual(
            str(result.error),
            "I could not find a safe way to walk to (8, 64, 0). The way is blocked by a drop of 3 blocks at "
            "4, 67, 0. I could build a way with a few blocks, but you have no dirt or cobblestone to place. "
            "Try walking closer yourself first.",
        )
        self.assertEqual(result.sim.y, 67.0)

    def test_stairs_are_dug_down_an_earth_cliff(self) -> None:
        for drop in (3, 5):
            world = S.terrace(S.flat(), 4, drop)
            result = S.run(
                world, (0.5, 64.0 + drop, 0.5), lambda mc: mc.walk_to_block(8, 64, 0, place_blocks=False), yaw=-90
            )
            with self.subTest(drop=drop):
                self.assertIsNone(result.error)
                self.assertEqual(result.sim.y, 64.0)
                self.assertGreater(result.value["blocks_broken"], 0)
                self.assertEqual(result.value["blocks_placed"], 0)
                self.assertLessEqual(max(result.sim.falls), 2.5)

    def test_hint_is_only_given_when_it_is_true(self) -> None:
        world = S.gap(S.flat(), 4, 3)
        grid = grid_from(world, scaffold=0)
        hint = lambda have: MinecraftRemote._build_hint(  # noqa: E731
            grid, (0, 64, 0), (9, 64, 0), 0.5, have, DEFAULT_SCAFFOLD_BLOCKS
        )

        self.assertEqual(hint(0), "I could build a way with a few blocks, but you have no dirt or cobblestone to place. ")
        self.assertEqual(hint(2), "I could build a way with 3 blocks, but you only have 2. ")
        self.assertEqual(hint(3), "")  # enough blocks: something else stopped the walk
        self.assertEqual(hint(30), "")
        self.assertEqual(
            MinecraftRemote._build_hint(grid, (0, 64, 0), (9, 64, 0), 0.5, 0, ("oak_planks",)),
            "I could build a way with a few blocks, but you have no oak_planks to place. ",
        )
        self.assertEqual(MinecraftRemote._build_hint(grid, (0, 64, 0), (9, 64, 0), 0.5, 0, ()), "")


class SmartWalkNeverHurtsTests(unittest.TestCase):
    """Breaking and building may only ever help: whenever a walk arrives with
    them switched off, it also arrives with them on."""

    OFF = {"break_leaves": False, "dig_earth": False, "place_blocks": False}

    @staticmethod
    def scenes():
        top = (0.5, 68.0, 0.5)  # on the plateau
        return [
            ("cliff edge, target below beyond it", lambda: S.cliff_plateau(S.flat()), top, (-7, 64, -22)),
            ("cliff edge, far target", lambda: S.cliff_plateau(S.flat()), top, (4, 63, -36)),
            ("cliff edge, target down the slope", lambda: S.cliff_plateau(S.flat()), top, (0, 64, 20)),
            ("wall with a gap", lambda: S.wall(S.flat(), 4, gaps=(3,)), S.START, (8, 64, 0)),
            ("tree", lambda: S.tree(S.flat(), 4, 0), S.START, (8, 64, 0)),
            ("short hedge", lambda: S.hedge(S.flat(), 4, z0=-2, z1=2), S.START, (8, 64, 0)),
            ("terrace down", lambda: S.terrace(S.flat(), 3, 2), (0.5, 66.0, 0.5), (8, 64, 0)),
            ("trench", lambda: S.trench(S.flat(), 4, 1, 2), S.START, (8, 64, 0)),
        ]

    def test_switching_it_on_never_makes_a_walk_fail(self) -> None:
        for name, build, start, target in self.scenes():
            off = S.run(build(), start, lambda mc: mc.walk_to_block(*target, scan_radius=12, **self.OFF), yaw=-90)
            on = S.run(
                build(), start, lambda mc: mc.walk_to_block(*target, scan_radius=12), yaw=-90, slots={5: ("dirt", 64)}
            )
            with self.subTest(name):
                if off.error is None:
                    self.assertIsNone(on.error)
                self.assertLessEqual(max(on.sim.falls, default=0.0), 2.5)
                self.assertLessEqual(max(off.sim.falls, default=0.0), 2.5)

    def test_cliff_edge_is_not_a_dead_end(self) -> None:
        # Seen in the game: the walk went to the edge of a 4-block cliff and
        # stopped there with "blocked by a drop of 4 blocks".
        for options in ({}, {"dig_earth": False}):
            result = S.run(
                S.cliff_plateau(S.flat()), (0.5, 68.0, 0.5),
                lambda mc: mc.walk_to_block(4, 63, -36, scan_radius=12, **options), yaw=180,
                slots={5: ("dirt", 64)},
            )
            with self.subTest(options=options):
                self.assertIsNone(result.error)
                self.assertEqual(result.sim.y, 64.0)
                self.assertLessEqual(result.distance_to_block(4, -36), 2.0)
                self.assertLessEqual(max(result.sim.falls), 2.5)


class FallAndStopTests(unittest.TestCase):
    """Measured in the real game: falls deeper than max_drop and early stops."""

    def scenarios(self):
        for rises in ((2, 1), (1, 2), (2, 2), (2, 1, 2), (1, 1, 2)):
            for tread in (1, 2):
                world, height = down_stairs(rises, tread)
                yield f"down {rises} tread {tread}", world, (0.5, 64.0 + height, 0.5), (14, 64, 0)
        yield "terrace 2", S.terrace(S.flat(), 3, 2), (0.5, 66.0, 0.5), (8, 64, 0)
        yield "trench", S.trench(S.flat(), 4, 1, 2), S.START, (8, 64, 0)
        yield "staircase", S.staircase(S.flat(), 2, 5), S.START, (8, 69, 0)
        yield "pit", S.pit(S.flat(), 0, 0, 1, 3), (0.5, 61.0, 0.5), (8, 64, 0)

    def test_falls_never_exceed_max_drop(self) -> None:
        # A fall is measured from the highest point in the air to the landing.
        # Half a block on top of max_drop allows the planner's partial-block
        # floors (a slab top to the ground) and landing a jump on a step.
        for name, world, start, target in self.scenarios():
            for sprint in (False, True):
                result = S.run(
                    world, start, lambda mc: mc.walk_to_block(*target, sprint=sprint), yaw=-90, slots=SWORD_AND_DIRT
                )
                with self.subTest(name, sprint=sprint):
                    self.assertLessEqual(max(result.sim.falls, default=0.0), 2.0 + 0.5)
                    self.assertNotIsInstance(result.error, MinecraftRemoteTimeoutError)

    def test_stop_distance_is_respected(self) -> None:
        for stop in (1.5, 2.0):
            for rtt in (0.02, 0.06):
                for sprint in (False, True):
                    for x, z, yaw in random_targets(12, seed=7, near=5, far=16):
                        result = S.run(
                            S.flat(), S.START, lambda mc: mc.walk_to(x, 64, z, stop_distance=stop, sprint=sprint),
                            yaw=yaw, rtt=rtt,
                        )
                        with self.subTest(stop=stop, rtt=rtt, sprint=sprint, target=(x, z)):
                            self.assertIsNone(result.error)
                            self.assertLessEqual(result.distance_to_block(x, z), stop + 0.3)
                            self.assertGreaterEqual(result.distance_to_block(x, z), stop - 0.6)

    def test_sprint_is_let_go_before_the_stop(self) -> None:
        result = S.run(S.flat(), S.START, lambda mc: mc.walk_to_block(30, 64, 0, sprint=True), yaw=-90)

        self.assertIsNone(result.error)
        self.assertFalse(result.sim.sprinting)
        self.assertLessEqual(result.distance_to_block(30, 0), 1.25 + 0.3)


class WalkForwardPrecisionTests(unittest.TestCase):
    """Short walks end within 0.1 block and only return once standing still."""

    def test_short_walks_are_precise_and_end_standing_still(self) -> None:
        cases = [(1, "forward"), (2, "forward"), (0.5, "forward"), (1, "back"), (3, "forward")]
        for blocks, how in cases:
            for rtt in (0.02, 0.05, 0.08):
                for yaw in (-90, 0, 33, 200):
                    returned = {}

                    def action(mc):
                        value = mc.walk_back(blocks) if how == "back" else mc.walk_forward(blocks)
                        returned["at"] = (mc.sim.x, mc.sim.z)
                        return value

                    result = S.run(S.flat(), S.START, action, yaw=yaw, rtt=rtt)
                    moved = math.hypot(result.sim.x - 0.5, result.sim.z - 0.5)
                    with self.subTest(blocks=blocks, how=how, rtt=rtt, yaw=yaw):
                        self.assertIsNone(result.error)
                        self.assertAlmostEqual(moved, blocks, delta=0.1)
                        self.assertLess(math.dist(returned["at"], (result.sim.x, result.sim.z)), 0.01)
                        heading = math.radians(yaw + (180 if how == "back" else 0))
                        along = (result.sim.x - 0.5) * -math.sin(heading) + (result.sim.z - 0.5) * math.cos(heading)
                        self.assertGreater(along, 0)

    def test_short_walks_fit_a_time_budget(self) -> None:
        # Sim seconds at a 20 ms round trip, measured from the call to its return.
        # Sneaking steps wait 0.17 s for Minecraft to slow the player down
        # (measured in the real game), so budgets are a little above 0.8.
        budgets = {0.5: 0.9, 1: 1.0, 2: 1.3, 4: 1.8, 6: 2.3, -1: 1.0}
        for blocks, budget in budgets.items():
            for yaw in (-90, 0, 33):
                result = S.run(S.flat(), S.START, lambda mc: mc.walk_forward(blocks), yaw=yaw, rtt=0.02, settle=0.0)
                at = (result.sim.x, result.sim.z)
                result.sim.advance(1.0)
                with self.subTest(blocks=blocks, yaw=yaw):
                    self.assertIsNone(result.error)
                    self.assertLessEqual(result.elapsed, budget)
                    self.assertAlmostEqual(math.hypot(result.sim.x - 0.5, result.sim.z - 0.5), abs(blocks), delta=0.06)
                    self.assertLess(math.dist(at, (result.sim.x, result.sim.z)), 1e-6)  # no drift after return

    def test_longer_walks_up_to_six_blocks_are_precise(self) -> None:
        for blocks in (4, 5, 6, -4):
            for rtt in (0.02, 0.08):
                result = S.run(S.flat(), S.START, lambda mc: mc.walk_forward(blocks), yaw=-90, rtt=rtt, settle=0.0)
                at = result.sim.x
                result.sim.advance(1.0)
                with self.subTest(blocks=blocks, rtt=rtt):
                    self.assertIsNone(result.error)
                    self.assertAlmostEqual(result.sim.x - 0.5, blocks, delta=0.1)
                    self.assertEqual(result.sim.x, at)

    def test_error_exit_leaves_the_player_standing(self) -> None:
        # A wall too high to hop: the error comes after the hop has landed.
        world = S.row(S.flat(), 3, "minecraft:stone", 3)
        for blocks in (3, 5):
            result = S.run(world, S.START, lambda mc: mc.walk_forward(blocks), yaw=-90, settle=0.0)
            with self.subTest(blocks=blocks):
                self.assertIsInstance(result.error, MinecraftRemoteNavigationError)
                self.assertTrue(result.sim.on_ground)
                self.assertEqual(result.sim.y, 64.0)
                self.assertEqual(result.sim.keys, set())

    def test_repeated_single_steps_reach_the_next_cell_every_time(self) -> None:
        cells = []

        def action(mc):
            for _ in range(8):
                mc.walk_forward(1)
                cells.append(math.floor(mc.sim.x))

        result = S.run(S.flat(), S.START, action, yaw=-90, rtt=0.05)

        self.assertIsNone(result.error)
        self.assertEqual(cells, list(range(1, 9)))
        self.assertAlmostEqual(result.sim.x - 0.5, 8.0, delta=0.25)



class RealTerrainReplayTests(unittest.TestCase):
    """The real-game stress walk, replayed on terrain scanned in the real game
    (``tests/data/real-terrain.json.gz``: 50 ``nav_scan`` payloads and the
    player's inventory). 24 walks in a chain, each from where the last one
    ended, to random targets 8 to 60 blocks from home. Smart walking must
    mostly walk: few blocks broken or placed, no big falls."""

    DATA = Path(__file__).resolve().parent / "data" / "real-terrain.json.gz"

    @staticmethod
    def top(world: dict, x: int, z: int) -> tuple[int, str]:
        for y in range(108, 54, -1):
            block = world.get((x, y, z))
            if block is not None:
                return y + 1, S.parse(block)[0]
        raise AssertionError(f"no ground at {x}, {z}")

    def test_stress_walks_on_real_terrain(self) -> None:
        import gzip
        import json

        data = json.loads(gzip.decompress(self.DATA.read_bytes()))
        world = S.world_from_scans(data["scans"])
        slots = {e["slot"]: (e["item"], e["count"]) for e in data["inventory"]["slots"] if not e.get("empty")}
        rng = random.Random(1)
        home = (-243, -110)
        position = (-243.5, float(self.top(world, -244, -111)[0]), -110.5)
        arrived = valid = worked = 0
        falls: list[float] = []
        for walk in range(24):
            angle, distance = rng.random() * math.tau, rng.choice((8, 15, 25, 40, 60))
            x, z = int(home[0] + math.cos(angle) * distance), int(home[1] + math.sin(angle) * distance)
            y, top = self.top(world, x, z)
            outcome: dict = {}

            def action(mc: MinecraftRemote, target=(x, y, z), sprint=walk % 2 == 0) -> None:
                try:
                    mc.walk_to_block(*target, sprint=sprint, timeout=90, stop_distance=1.5)
                    outcome["ok"] = True
                except (MinecraftRemoteNavigationError, MinecraftRemoteTimeoutError):
                    outcome["ok"] = False

            result = S.run(world, position, action, slots=dict(slots), settle=0.0)
            self.assertIsNone(result.error)
            if "water" not in top:  # targets in water are refused on purpose
                valid += 1
                arrived += outcome["ok"]
            worked += bool(result.sim.placed or result.sim.broken)
            falls.extend(result.sim.falls)
            slots = dict(result.sim.slots)
            position = (result.sim.x, result.sim.y, result.sim.z)

        self.assertGreaterEqual(arrived, valid - 3)  # 21 of 24 or better
        self.assertLessEqual(worked, 2)
        self.assertLessEqual(max(falls, default=0.0), 2.5)


if __name__ == "__main__":
    unittest.main()
