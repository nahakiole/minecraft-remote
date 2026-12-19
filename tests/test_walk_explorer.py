"""The explorer maps of "Walk to the gold block".

The maps are made in the browser, new for every run. This test lets node make
many of them and run each level's solution in the page's own Python, then runs
the same solution in real Python on the same maps, with the library's own
Position and Block. Both must walk the same way and reach the gold block.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

from minecraft_remote.models import Block, Position

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "docs" / "assets" / "js"
MOVES = [(0, -1), (1, 0), (0, 1), (-1, 0)]
FLOORS = {".": "grass_block", "G": "gold_block", "E": "emerald_block", "L": "lava"}
HEAD = "from minecraft_remote.easy import mc\n\n"

NODE = """
const pg = require(process.argv[1] + '/playground.js'), ex = require(process.argv[1] + '/walk-explorer.js');
const programs = JSON.parse(process.argv[2]);
const out = [];
for (const level of ex.LEVELS) {
  for (let seed = 1; seed <= Number(process.argv[3]); seed += 1) {
    const made = ex.make(level, seed), row = { id: level.id, seed, map: made.map, start: made.start, count: made.count, say: Boolean(level.say), stop: Boolean(level.stop), runs: {} };
    const texts = Object.assign({ solution: level.solution }, programs[level.id] || {}, programs['*'] || {});
    for (const name of Object.keys(texts)) {
      const result = ex.simulate(pg.run, level, made, %s + texts[name]);
      row.runs[name] = { outcome: result.outcome, player: result.player, said: result.said, steps: result.actions.length,
                         problem: result.problem ? result.problem.text : null };
    }
    row.solution = level.solution;
    out.push(row);
  }
}
console.log(JSON.stringify(out));
""" % json.dumps(HEAD)


class Stop(Exception):
    pass


class PretendExplorer:
    """What the library does on such a map, as far as these programs use it."""

    def __init__(self, row: dict) -> None:
        self.map = row["map"]
        self.x, self.y, self.direction = row["start"]["x"], row["start"]["y"], row["start"]["direction"]
        self.stop_on_gold = row["stop"]
        self.said: list[str] = []
        self.outcome: str | None = None

    def tile(self, x: int, y: int) -> str:
        return self.map[y][x] if 0 <= y < len(self.map) and 0 <= x < len(self.map[y]) else ""

    def walk_forward(self, blocks: int = 1) -> None:
        for _ in range(blocks):
            x, y = self.x + MOVES[self.direction][0], self.y + MOVES[self.direction][1]
            kind = self.tile(x, y)
            if kind in ("", "#"):
                self.outcome = "bump"
                raise Stop
            self.x, self.y = x, y
            if kind == "L":
                self.outcome = "lava"
                raise Stop
            if kind == "G" and self.stop_on_gold:
                self.outcome = "gold"
                raise Stop

    def turn_left(self) -> None:
        self.direction = (self.direction - 1) % 4

    def turn_right(self) -> None:
        self.direction = (self.direction + 1) % 4

    def position_ahead(self, forward: int = 1, up: int = 0, right: int = 0) -> Position:
        ahead, side = MOVES[self.direction], MOVES[(self.direction + 1) % 4]
        return Position(self.x + ahead[0] * forward + side[0] * right, up, self.y + ahead[1] * forward + side[1] * right)

    def block_at(self, position: Position) -> Block:
        kind, up = self.tile(position.x, position.z), position.y
        if kind in ("", "#"):
            name = "stone" if up <= 1 else "air"
        elif up >= 0:
            name = "air"
        else:
            name = FLOORS[kind] if up == -1 else "stone"
        return Block({"id": "minecraft:" + name, "air": name == "air", "x": position.x, "y": position.y, "z": position.z})

    def chat(self, *words: object) -> None:
        self.said.append(" ".join(str(word) for word in words))


@unittest.skipUnless(shutil.which("node"), "node is needed to run the page's JavaScript")
class WalkExplorerTest(unittest.TestCase):
    rows: list[dict]

    @classmethod
    def setUpClass(cls) -> None:
        programs = {
            "explore-hallway": {"counted": "mc.walk_forward(4)", "far": "mc.walk_forward(20)"},
            "explore-lava": {"blind": "while True:\n    if mc.block_at(mc.position_ahead(1)).is_air:\n        mc.walk_forward(1)\n    else:\n        mc.turn_left()"},
            "explore-emeralds": {"silent": "while mc.block_at(mc.position_ahead(1)).is_air:\n    mc.walk_forward(1)"},
            "*": {
                "endless": "while True:\n    mc.turn_left()",
                "indent": "while True:\nmc.turn_left()",
                "unknown": "mc.fly()",
            },
        }
        done = subprocess.run(["node", "-e", NODE, str(JS), json.dumps(programs), "60"], capture_output=True, text=True, check=True)
        cls.rows = json.loads(done.stdout)

    def test_there_are_six_levels_with_many_maps(self) -> None:
        self.assertEqual(len({row["id"] for row in self.rows}), 6)
        for level in {row["id"] for row in self.rows}:
            maps = {"\n".join(row["map"]) for row in self.rows if row["id"] == level}
            self.assertGreater(len(maps), 5, level)

    def test_every_solution_reaches_the_gold_block_on_every_map(self) -> None:
        for row in self.rows:
            self.assertEqual(row["runs"]["solution"]["outcome"], "gold", (row["id"], row["seed"], row["runs"]["solution"]))

    def test_real_python_walks_the_same_way(self) -> None:
        for row in self.rows:
            mc = PretendExplorer(row)
            try:
                exec(compile(row["solution"], row["id"], "exec"), {"mc": mc})
            except Stop:
                pass
            page = row["runs"]["solution"]
            label = (row["id"], row["seed"])
            self.assertEqual((mc.x, mc.y, mc.direction), (page["player"]["x"], page["player"]["y"], page["player"]["direction"]), label)
            self.assertEqual(mc.said, page["said"], label)
            self.assertEqual(mc.tile(mc.x, mc.y), "G", label)
            if row["say"]:
                self.assertEqual(mc.said[-1], str(row["count"]), label)

    def test_counting_squares_does_not_work(self) -> None:
        outcomes = {row["runs"]["counted"]["outcome"] for row in self.rows if row["id"] == "explore-hallway"}
        self.assertIn("gold", outcomes)       # right on some maps ...
        self.assertTrue(outcomes - {"gold"})  # ... but not on all of them
        far = {row["runs"]["far"]["outcome"] for row in self.rows if row["id"] == "explore-hallway"}
        self.assertEqual(far, {"bump"})       # and a big number runs into the wall

    def test_mistakes_end_the_run_with_the_right_reason(self) -> None:
        for row in self.rows:
            runs = row["runs"]
            self.assertEqual(runs["endless"]["outcome"], "problem", row["id"])
            self.assertIn("never ends", runs["endless"]["problem"])
            self.assertEqual(runs["indent"]["outcome"], "problem")
            self.assertIn("IndentationError", runs["indent"]["problem"])
            self.assertIn("not mc.fly", runs["unknown"]["problem"])
            if row["id"] == "explore-lava":
                self.assertEqual(runs["blind"]["outcome"], "lava", row["seed"])
            if row["id"] == "explore-emeralds":
                self.assertEqual(runs["silent"]["outcome"], "chat", row["seed"])


if __name__ == "__main__":
    unittest.main()
