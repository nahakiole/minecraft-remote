"""The playground's small Python (JavaScript) must build what real Python builds."""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PLAYGROUND = ROOT / "docs" / "assets" / "js" / "playground.js"

FORWARD = [(0, 1), (1, 0), (0, -1), (-1, 0)]  # (right, forward) for each way the player can look


class PretendMinecraft:
    """What ``mc`` does in the playground, written again in real Python."""

    def __init__(self) -> None:
        self.blocks: dict[str, str] = {}
        self.right, self.forward, self.way = 0, 0, 0
        self.said: list[str] = []

    def position_ahead(self, forward: int = 1, up: int = 0, right: int = 0) -> tuple[int, int, int]:
        ahead, side = FORWARD[self.way], FORWARD[(self.way + 1) % 4]
        return (self.right + ahead[0] * forward + side[0] * right, self.forward + ahead[1] * forward + side[1] * right, up)

    def place_block(self, spot: tuple[int, int, int], block: str = "stone") -> None:
        self.blocks[",".join(str(part) for part in spot)] = block

    create_block = place_block

    def remove_block(self, spot: tuple[int, int, int]) -> None:
        self.blocks.pop(",".join(str(part) for part in spot), None)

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
    """Run programs in the playground. ``None`` runs its own examples and returns their code too."""

    script = (
        "const p = require(process.argv[1]);"
        "const given = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
        "const codes = given === null ? p.EXAMPLES.map(e => e.code) : given;"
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

    def test_the_examples_build_what_python_builds(self) -> None:
        results = in_playground(None)
        self.assertGreaterEqual(len(results), 5)
        self.assertTrue(all(result["blocks"] for result in results))
        self.check(results)

    def test_the_small_python_agrees_with_real_python(self) -> None:
        self.check(in_playground(PROGRAMS))

    def test_mistakes_get_a_friendly_message_with_the_line(self) -> None:
        mistakes = {
            "x = 3\nmc.place_block(spot)": (2, "do not know the name spot"),
            "for i in range(3)\n    mc.walk_forward(1)": (1, "colon"),
            "for i in range(3):\nmc.walk_forward(1)": (2, "IndentationError"),
            'mc.place_block(mc.position_ahead(2), block="bedrock")': (1, "no block called"),
            "mc.place_block(mc.position_ahead(0))": (1, "player stands"),
            "while True:\n    x = 1": (1, "never ends"),
            'print("5" + 5)': (1, "TypeError"),
            "mc.fly(3)": (1, "does not know mc.fly"),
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
