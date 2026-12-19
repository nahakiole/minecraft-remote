"""The playground's small Python (JavaScript) must build what real Python builds."""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path
from typing import Any

from minecraft_remote.creative import CreativeHelpers
from minecraft_remote.models import Position, block_coordinates

ROOT = Path(__file__).resolve().parents[1]
PLAYGROUND = ROOT / "docs" / "assets" / "js" / "playground.js"

FORWARD = [(0, 1), (1, 0), (0, -1), (-1, 0)]  # (right, forward) for each way the player can look


def key(spot: Any) -> str:
    """The playground's name for a block: right, forward, up. Its player starts looking south."""

    x, y, z = block_coordinates(spot)
    return f"{-x},{z},{y}"


class PretendMinecraft:
    """What ``mc`` does in the playground, written again in real Python.

    Spots are real ``Position`` objects and the shapes come from the real
    library, so the playground's own shape maths is checked against it.
    """

    box = staticmethod(CreativeHelpers.box)
    line = staticmethod(CreativeHelpers.line)
    sphere = staticmethod(CreativeHelpers.sphere)
    dome = staticmethod(CreativeHelpers.dome)
    circle = staticmethod(CreativeHelpers.circle)
    cylinder = staticmethod(CreativeHelpers.cylinder)
    pyramid = staticmethod(CreativeHelpers.pyramid)

    def __init__(self) -> None:
        self.blocks: dict[str, str] = {}
        self.right, self.forward, self.way = 0, 0, 0
        self.said: list[str] = []

    def offset(self, position: Any, forward: int = 0, up: int = 0, right: int = 0) -> Position:
        ahead, side = FORWARD[self.way], FORWARD[(self.way + 1) % 4]
        move_right = ahead[0] * forward + side[0] * right
        move_forward = ahead[1] * forward + side[1] * right
        return Position(position) + (-move_right, up, move_forward)

    def position_ahead(self, forward: int = 1, up: int = 0, right: int = 0) -> Position:
        return self.offset(Position(-self.right, 0, self.forward), forward, up, right)

    def place_block(self, spot: Any, block: str = "stone") -> None:
        self.blocks[key(spot)] = block

    create_block = place_block

    def remove_block(self, spot: Any) -> None:
        self.blocks.pop(key(spot), None)

    def create_blocks(self, positions: Any, block: str = "stone", replace: bool = True) -> int:
        cells = {key(spot) for spot in positions}
        for cell in cells:
            if block == "air":
                self.blocks.pop(cell, None)
            elif replace or cell not in self.blocks:
                self.blocks[cell] = block
        return len(cells)

    def build(self, positions: Any, block: str = "stone") -> int:
        before = len(self.blocks)
        self.create_blocks(positions, block, replace=False)
        return len(self.blocks) - before

    def remove_blocks(self, positions: Any) -> int:
        return self.create_blocks(positions, "air")

    def fill(self, corner: Any, other_corner: Any, block: str = "stone", hollow: bool = False, replace: bool = True) -> int:
        everything = self.box(corner, other_corner)
        if hollow:
            shell = set(self.box(corner, other_corner, hollow=True))
            self.create_blocks(shell, block, replace)
            if replace:
                self.create_blocks([cell for cell in everything if cell not in shell], "air")
        else:
            self.create_blocks(everything, block, replace)
        return len(everything)

    def clear_area(self, corner: Any, other_corner: Any) -> int:
        return self.fill(corner, other_corner, "air")

    def replace_blocks(self, corner: Any, other_corner: Any, old_block: str, new_block: str) -> int:
        everything = self.box(corner, other_corner)
        self.create_blocks([cell for cell in everything if self.blocks.get(key(cell)) == old_block], new_block)
        return len(everything)

    def walk_forward(self, blocks: int) -> None:
        self.right += FORWARD[self.way][0] * blocks
        self.forward += FORWARD[self.way][1] * blocks

    def walk_back(self, blocks: int) -> None:
        self.walk_forward(-blocks)

    def turn_right(self, degrees: int = 90) -> None:
        self.way = (self.way + degrees // 90) % 4

    def turn_left(self, degrees: int = 90) -> None:
        self.way = (self.way - degrees // 90) % 4

    def turn_around(self) -> None:
        self.turn_right(180)

    def chat(self, *parts: Any) -> None:
        self.said.append(" ".join(str(part) for part in parts))


def in_python(code: str) -> dict[str, Any]:
    mc = PretendMinecraft()
    lines = [line for line in code.split("\n") if not line.startswith("from minecraft_remote")]
    exec("\n".join(lines), {"mc": mc, "print": mc.chat})  # noqa: S102 - our own programs
    return {"blocks": mc.blocks, "player": {"r": mc.right, "f": mc.forward, "way": mc.way}, "said": mc.said}


def in_playground(programs: list[str] | None) -> list[dict[str, Any]]:
    """Run programs in the playground. ``None`` runs its own examples and the challenges' solutions."""

    script = (
        "const p = require(process.argv[1]);"
        "const given = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
        "const codes = given === null ? p.EXAMPLES.map(e => e.code).concat(p.CHALLENGES.map(c => c.solution)) : given;"
        "console.log(JSON.stringify(codes.map(code => Object.assign({code: code}, p.run(code)))));"
    )
    done = subprocess.run(
        ["node", "-e", script, str(PLAYGROUND)], input=json.dumps(programs), capture_output=True, text=True, check=True
    )
    return json.loads(done.stdout)


PROGRAMS = [
    "x = 7\nwhile x > 0:\n    x -= 2\n    if x == 3:\n        continue\n    mc.place_block(mc.position_ahead(x + 2, up=x % 3), block='dirt')\nprint(x, x // 2, -7 // 2, -7 % 3, 2 ** 5)",
    "names = ['stone', 'sand'] * 2\nfor i in range(len(names)):\n    mc.create_block(mc.position_ahead(2, right=i - 1), block=names[i])\nmc.chat('glass' in names, 'sand' in names, names[-1], not 3 > 2 or 1 < 2 <= 2)",
    "total = 0\nfor n in range(10, 0, -3):\n    if n % 2 == 0 and n > 2:\n        total += n\n    elif n == 7:\n        break\n    else:\n        total = total * 2\nprint('total', total, 'ab' + 'c' * 2, int('12') + abs(-3), min(4, 2), max([1, 9]))",
    "mc.turn_left()\nmc.walk_forward(2)\nmc.turn_around()\nmc.walk_back(1)\nmc.turn_right(270)\nfor up in range(3):\n    mc.place_block(mc.position_ahead(2, up, -1))\nmc.remove_block(mc.position_ahead(2, 1, -1))",
    # Every shape, solid and hollow, against the library's own maths.
    "c = mc.position_ahead(9, up=7, right=-2)\nprint(len(mc.sphere(c, 4)), len(mc.sphere(c, 3.5, hollow=True)), len(mc.dome(c, 4)), len(mc.dome(c, 3, hollow=False)))\nmc.create_blocks(mc.sphere(c, 4, hollow=True), 'glass')\nmc.create_blocks(mc.dome(c.up(6), 2.5), 'sand')\nprint(mc.create_blocks(mc.circle(c.down(7), 5, hollow=True), block='bricks'), mc.create_blocks(mc.circle(c.down(6), 2)))",
    "t = mc.position_ahead(4)\nprint(mc.create_blocks(mc.cylinder(t, 2.2, 5, hollow=True), 'stone_bricks'), mc.create_blocks(mc.pyramid(t.up(5), 3), 'red_wool'))\nmc.create_blocks(mc.pyramid(mc.position_ahead(12, right=3), 4, hollow=True), 'sand')\nfor a in [[0, 0, 0, 7, 3, 2], [1, 5, 2, -6, 0, -3], [0, 0, 1, 0, 0, 1], [-5, 2, 9, 4, 3, 0], [0, 0, 0, 5, 2, 0]]:\n    cells = mc.line(mc.position_ahead(a[0], a[1], a[2]), mc.position_ahead(a[3], a[4], a[5]))\n    print(len(cells), mc.create_blocks(cells, 'oak_fence'))",
    "a = mc.position_ahead(2, up=0, right=-3)\nb = mc.position_ahead(7, up=4, right=3)\nprint(mc.fill(a, b, 'stone', hollow=True), len(mc.box(a, b)), len(mc.box(b, a, hollow=True)))\nprint(mc.fill(a.up(1), b.down(1), 'glass', replace=False), mc.replace_blocks(a, b, 'stone', 'bricks'))\nprint(mc.clear_area(mc.offset(a, forward=1, right=1), mc.offset(a, forward=1, up=2, right=5)))\nprint(mc.build(mc.box(a, b.down(4)), block='sand'), mc.remove_blocks(mc.box(a, a.up(4))))\nmc.fill(mc.position_ahead(-3), mc.position_ahead(-5, 2, 1))",
    "s = mc.position_ahead(3, up=2, right=1)\nprint(s.x, s.y, s.z, s.up().y, s.down(2).y, s.north(2).z, s.south().z, s.east(3).x, s.west().x, s.offset(x=1, y=2, z=3).z, s.offset(4).x)\nmc.turn_right()\nmc.walk_forward(2)\nfor spot in [s, s.up(2), s.east(), s.north(3), mc.offset(s, forward=2, up=1, right=-1), mc.position_ahead(1)]:\n    mc.create_block(spot, block='gold_block')\nmc.create_blocks(mc.sphere(mc.position_ahead(0), 1))",
    # Maths with spots: + - * and the minus sign, with three numbers or another spot.
    "s = mc.position_ahead(3, up=2, right=1)\nt = s + (1, 1, 1)\nu = (0, 2, 0) + s\nv = s - (1, 0, 2)\nw = (s - t) * 3\n"
    "print(t.x - s.x, t.y - s.y, t.z - s.z, u.y - s.y, v.x - s.x, v.z - s.z, w.x, w.y, (-w).z, (2 * w).x, s[1] == s.y, s[0] == s.x, s[2] == s.z, "
    "t.distance_to(s) > 1.7, (t - s).length < 1.8, s.block == s, s + [1, 0, 0] == s.east(), t == s, ((4, 5, 6) - s).y + s.y, (1, 2), (3,))\n"
    "for spot in [t, u, v, s + (s.up(2) - s), s - (0, -2, 0)]:\n    mc.create_block(spot, block='gold_block')",
    "for letter in 'abc':\n    print(letter, letter == 'b', str(3) + letter)  # a comment with a # in it\nprint(True and 5, 0 or 'x', [1, 'a'], None)",
]


@unittest.skipUnless(shutil.which("node"), "needs node to run the playground's JavaScript")
class PlaygroundTests(unittest.TestCase):
    def check(self, results: list[dict[str, Any]]) -> None:
        for result in results:
            with self.subTest(code=result["code"]):
                self.assertIsNone(result["problem"])
                expected = in_python(result["code"])
                self.assertEqual(result["blocks"], expected["blocks"])
                self.assertEqual(result["player"], expected["player"])
                self.assertEqual(result["said"], expected["said"])

    def test_the_examples_and_challenges_build_what_python_builds(self) -> None:
        results = in_playground(None)
        self.assertGreaterEqual(len(results), 22)
        self.assertTrue(all(result["blocks"] for result in results))
        self.check(results)

    def test_the_small_python_agrees_with_real_python(self) -> None:
        self.check(in_playground(PROGRAMS))

    def test_mistakes_get_a_friendly_message_with_the_line(self) -> None:
        mistakes = {
            "x = 3\nmc.place_block(spot)": (2, "do not know the name spot"),
            "c = mc.position_ahead(6)\nmc.create_block(mc.sphere(c, 2), block='glass')": (2, "use mc.create_blocks("),
            "c = mc.position_ahead(6)\nmc.remove_block(mc.sphere(c, 2))": (2, "use mc.remove_blocks("),
            "c = mc.position_ahead(6)\nmc.sphere(mc.sphere(c, 2), 2)": (2, "needs one spot, but this is a list"),
            "for i in range(3)\n    mc.walk_forward(1)": (1, "colon"),
            "for i in range(3):\nmc.walk_forward(1)": (2, "IndentationError"),
            'mc.place_block(mc.position_ahead(2), block="bedrock")': (1, "no block called"),
            "mc.place_block(mc.position_ahead(0))": (1, "player stands"),
            "while True:\n    x = 1": (1, "never ends"),
            'print("5" + 5)': (1, "TypeError"),
            "mc.fly(3)": (1, "does not know mc.fly"),
            "mc.create_blocks(mc.sphere(mc.position_ahead(20, up=20), 15), 'stone')": (1, "more than 4000 blocks"),
            "mc.create_blocks(mc.position_ahead(2).up, 'stone')": (1, "without brackets"),
            "spot = 3\nspot.up(1)": (2, "Only a spot has"),
            'print("hello)': (1, "not closed"),
        }
        results = in_playground(list(mistakes))
        for result in results:
            line, words = mistakes[result["code"]]
            with self.subTest(code=result["code"]):
                self.assertIsNotNone(result["problem"])
                self.assertEqual(result["problem"]["line"], line)
                self.assertIn(words, result["problem"]["text"])


if __name__ == "__main__":
    unittest.main()
