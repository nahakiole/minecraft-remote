"""The playground maze: the plan is a real maze and the solution escapes it."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PLAYGROUND = Path(__file__).resolve().parents[1] / "playground"
sys.path.insert(0, str(PLAYGROUND))

import maze  # noqa: E402
import maze_solution  # noqa: E402
import maze_tools  # noqa: E402

STEPS = ((0, 1), (-1, 0), (0, -1), (1, 0))  # south, west, north, east


class PretendMinecraft:
    """A flat world that remembers blocks and moves a player like the game does."""

    def __init__(self, facing: int = 0) -> None:
        self.blocks: dict[tuple[int, int, int], str] = {}
        self.position = [0.5, 64.0, 0.5]
        self.facing = facing
        self.commands: list[str] = []

    # --- what maze.py uses -------------------------------------------------
    def resume_game(self) -> None:
        pass

    def chat(self, *words: object) -> None:
        pass

    def position_ahead(self, forward: int = 1, up: int = 0, right: int = 0) -> tuple[int, int, int]:
        x, y, z = (int(self.position[0] // 1), int(self.position[1]), int(self.position[2] // 1))
        forward_x, forward_z = STEPS[self.facing]
        right_x, right_z = STEPS[(self.facing + 1) % 4]
        return (x + forward_x * forward + right_x * right, y + up, z + forward_z * forward + right_z * right)

    def clear_area(self, corner, other) -> None:
        self.fill(corner, other, "air")

    def fill(self, corner, other, block) -> None:
        for x in range(min(corner[0], other[0]), max(corner[0], other[0]) + 1):
            for y in range(min(corner[1], other[1]), max(corner[1], other[1]) + 1):
                for z in range(min(corner[2], other[2]), max(corner[2], other[2]) + 1):
                    self.create_block((x, y, z), block=block)

    def create_blocks(self, positions, block) -> None:
        for position in positions:
            self.create_block(position, block=block)

    def create_block(self, position, *, block) -> None:
        if block == "air":
            self.blocks.pop(tuple(position), None)
        else:
            self.blocks[tuple(position)] = block

    def command(self, command: str) -> None:
        self.commands.append(command)
        _, _, x, y, z, yaw, _ = command.split()
        self.position = [float(x), float(y), float(z)]
        self.facing = round(float(yaw) / 90.0) % 4

    # --- what maze_tools.py uses ---------------------------------------------
    def block_at(self, position):
        name = self.blocks.get(tuple(position), "air")
        return SimpleNamespace(id=f"minecraft:{name}", is_air=name == "air")

    @property
    def player_position(self) -> tuple[float, float, float]:
        return tuple(self.position)

    def turn_left(self) -> None:
        self.facing = (self.facing - 1) % 4

    def turn_right(self) -> None:
        self.facing = (self.facing + 1) % 4

    def walk_forward(self, blocks: float) -> None:
        forward_x, forward_z = STEPS[self.facing]
        # Like the real game: a little short of the target every time.
        self.position[0] += forward_x * (blocks - 0.12)
        self.position[2] += forward_z * (blocks - 0.12)
        feet = (int(self.position[0] // 1), int(self.position[1]), int(self.position[2] // 1))
        if feet in self.blocks:
            raise AssertionError(f"walked into a wall at {feet}")


class MazePlanTests(unittest.TestCase):
    def test_every_room_can_be_reached_and_there_is_one_way(self) -> None:
        for seed in range(25):
            width, depth = 3 + seed % 5, 3 + seed % 4
            walls, start, exit_square = maze.make_maze(width, depth, seed)
            rooms = {(2 * a + 1, 2 * f + 1) for a in range(width) for f in range(depth)}
            self.assertFalse(rooms & walls)
            doors = 0
            seen, todo = {start}, [start]
            while todo:
                across, forward = todo.pop()
                for step_across, step_forward in STEPS:
                    door = (across + step_across, forward + step_forward)
                    room = (across + 2 * step_across, forward + 2 * step_forward)
                    if room in rooms and door not in walls:
                        doors += 1
                        if room not in seen:
                            seen.add(room)
                            todo.append(room)
            self.assertEqual(seen, rooms)
            self.assertEqual(doors // 2, len(rooms) - 1)       # a tree: no loops
            self.assertNotIn((exit_square[0], exit_square[1] - 1), walls)
            self.assertEqual(exit_square[1], 2 * depth + 1)

    def test_same_seed_gives_the_same_maze(self) -> None:
        self.assertEqual(maze.make_maze(5, 5, 7), maze.make_maze(5, 5, 7))
        self.assertNotEqual(maze.make_maze(5, 5, 7)[0], maze.make_maze(5, 5, 8)[0])

    def test_map_shows_start_and_exit(self) -> None:
        walls, start, exit_square = maze.make_maze(4, 4, 1)
        text = maze.draw_map(walls, start, exit_square, 4, 4)
        self.assertEqual(text.count("S"), 1)
        self.assertEqual(text.count("E"), 1)


class MazeInTheWorldTests(unittest.TestCase):
    def build(self, facing: int, seed: int) -> PretendMinecraft:
        world = PretendMinecraft(facing)
        with mock.patch.object(maze, "mc", world), mock.patch.object(maze, "SEED", seed), \
                mock.patch.object(maze, "SHOW_MAP", False):
            maze.main()
        return world

    def test_player_starts_on_green_facing_into_the_maze(self) -> None:
        for facing in range(4):
            world = self.build(facing, seed=3)
            self.assertEqual(world.facing, facing)
            with mock.patch.object(maze_tools, "mc", world):
                self.assertEqual(world.block_at(world.position_ahead(0, up=-1)).id, "minecraft:emerald_block")
                self.assertTrue(world.block_at(world.position_ahead(0)).is_air)
                self.assertFalse(maze_tools.at_exit())

    def test_right_hand_solution_reaches_the_gold_block(self) -> None:
        for facing in range(4):
            for seed in range(6):
                world = self.build(facing, seed)
                with mock.patch.object(maze_tools, "mc", world), mock.patch.object(maze_solution, "mc", world):
                    steps = maze_solution.escape()
                    self.assertTrue(maze_tools.at_exit(), f"facing {facing}, seed {seed}")
                    self.assertGreater(steps, 0)


if __name__ == "__main__":
    unittest.main()
