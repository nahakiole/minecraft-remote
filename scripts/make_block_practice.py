"""Generate the exercises for the "Predict the blocks" practice page.

Each exercise is a small easy-mode program. This script runs the program with
a pretend ``mc`` that only remembers where blocks were placed. The answers and
the step-by-step replay on the page come from that run, so the page can never
show a wrong solution.

Run it after changing an exercise::

    uv run python scripts/make_block_practice.py
"""

from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "assets" / "practice" / "exercises.js"

#: view -> (name of the axis across the page, name of the axis up the page, the axis that must stay fixed)
VIEWS = {
    "top": ("right", "forward", "up"),
    "front": ("right", "up", "forward"),
    "side": ("forward", "up", "right"),
}

EXERCISES: list[dict[str, Any]] = [
    {
        "id": "row",
        "title": "A row of blocks",
        "idea": "for loop",
        "view": "top", "across": (-3, 3), "upward": (0, 6),
        "code": """
            for step in range(4):
                spot = mc.position_ahead(step + 1)
                mc.place_block(spot, block="stone")
        """,
        "hint": "range(4) counts 0, 1, 2, 3. The program adds 1, so the first block is 1 step ahead of you.",
    },
    {
        "id": "start-stop",
        "title": "Start and stop",
        "idea": "range(start, stop)",
        "view": "top", "across": (-3, 3), "upward": (0, 7),
        "code": """
            for step in range(3, 6):
                spot = mc.position_ahead(step)
                mc.place_block(spot, block="stone")
        """,
        "hint": "range(3, 6) starts at 3 and stops before 6. So it counts 3, 4, 5.",
    },
    {
        "id": "every-second",
        "title": "Every second block",
        "idea": "range with a step",
        "view": "top", "across": (-3, 3), "upward": (0, 8),
        "code": """
            for step in range(1, 8, 2):
                spot = mc.position_ahead(step)
                mc.place_block(spot, block="oak_planks")
        """,
        "hint": "The third number is the step size. range(1, 8, 2) counts 1, 3, 5, 7.",
    },
    {
        "id": "sideways",
        "title": "Left and right",
        "idea": "negative numbers",
        "view": "top", "across": (-4, 4), "upward": (0, 5),
        "code": """
            for side in range(-2, 3):
                spot = mc.position_ahead(2, right=side)
                mc.place_block(spot, block="stone")
        """,
        "hint": "right=-2 is two blocks to your left. range(-2, 3) counts -2, -1, 0, 1, 2.",
    },
    {
        "id": "tower",
        "title": "A tower",
        "idea": "building upward",
        "view": "side", "across": (0, 5), "upward": (0, 6),
        "code": """
            for height in range(5):
                spot = mc.position_ahead(2, up=height)
                mc.place_block(spot, block="cobblestone")
        """,
        "hint": "The tower always stands 2 steps ahead. Only up changes: 0, 1, 2, 3, 4.",
    },
    {
        "id": "diagonal",
        "title": "A diagonal line",
        "idea": "one variable, two directions",
        "view": "top", "across": (-1, 5), "upward": (0, 6),
        "code": """
            for step in range(5):
                spot = mc.position_ahead(step + 1, right=step)
                mc.place_block(spot, block="glass")
        """,
        "hint": "Each time, the block goes one further ahead and one further right.",
    },
    {
        "id": "stairs",
        "title": "Stairs",
        "idea": "one variable, two directions",
        "view": "side", "across": (0, 6), "upward": (0, 5),
        "code": """
            for step in range(4):
                spot = mc.position_ahead(step + 2, up=step)
                mc.place_block(spot, block="oak_planks")
        """,
        "hint": "The first step is 2 ahead on the ground. Each next step is one further and one higher.",
    },
    {
        "id": "floor",
        "title": "A floor",
        "idea": "a loop inside a loop",
        "view": "top", "across": (-3, 3), "upward": (0, 6),
        "code": """
            for forward in range(1, 4):
                for right in range(-1, 3):
                    spot = mc.position_ahead(forward, right=right)
                    mc.place_block(spot, block="oak_planks")
        """,
        "hint": "For each of the 3 rows ahead, the inner loop places 4 blocks: right = -1, 0, 1, 2.",
    },
    {
        "id": "wall",
        "title": "A wall",
        "idea": "a loop inside a loop",
        "view": "front", "across": (-4, 4), "upward": (0, 5),
        "code": """
            for row in range(3):
                for column in range(-2, 3):
                    spot = mc.position_ahead(3, up=row, right=column)
                    mc.place_block(spot, block="stone")
        """,
        "hint": "3 rows high. In every row the columns go from -2 to 2, so the wall is 5 wide.",
    },
    {
        "id": "stripes",
        "title": "Stripes",
        "idea": "if and else",
        "view": "front", "across": (-1, 7), "upward": (0, 4),
        "code": """
            for column in range(6):
                for row in range(3):
                    spot = mc.position_ahead(3, up=row, right=column)
                    if column % 2 == 0:
                        mc.place_block(spot, block="stone")
                    else:
                        mc.place_block(spot, block="oak_planks")
        """,
        "hint": "column % 2 is the rest after dividing by 2. It is 0 for 0, 2, 4. Those columns are stone.",
    },
    {
        "id": "checkerboard",
        "title": "A checkerboard",
        "idea": "if without else",
        "view": "top", "across": (-1, 5), "upward": (0, 5),
        "code": """
            for forward in range(1, 5):
                for right in range(4):
                    if (forward + right) % 2 == 0:
                        spot = mc.position_ahead(forward, right=right)
                        mc.place_block(spot, block="stone")
        """,
        "hint": "Add forward and right. A block is only placed when the sum is even: 2, 4, 6.",
    },
    {
        "id": "frame",
        "title": "A fence with a gate",
        "idea": "and, or, not",
        "view": "top", "across": (-3, 3), "upward": (0, 6),
        "code": """
            for forward in range(1, 6):
                for right in range(-2, 3):
                    on_the_edge = forward == 1 or forward == 5 or abs(right) == 2
                    is_the_gate = forward == 1 and right == 0
                    if on_the_edge and not is_the_gate:
                        spot = mc.position_ahead(forward, right=right)
                        mc.place_block(spot, block="cobblestone")
        """,
        "hint": "Only the outside ring gets blocks. One block of the ring is left out: the one right in front of you.",
    },
    {
        "id": "triangle",
        "title": "A triangle",
        "idea": "the inner loop uses the outer variable",
        "view": "front", "across": (-1, 5), "upward": (0, 5),
        "code": """
            for row in range(4):
                for column in range(4 - row):
                    spot = mc.position_ahead(3, up=row, right=column)
                    mc.place_block(spot, block="stone")
        """,
        "hint": "Row 0 gets 4 blocks, row 1 gets 3, row 2 gets 2, row 3 gets 1.",
    },
    {
        "id": "pyramid",
        "title": "A pyramid",
        "idea": "the inner loop uses the outer variable",
        "view": "front", "across": (-4, 4), "upward": (0, 5),
        "code": """
            for row in range(4):
                for column in range(-3 + row, 4 - row):
                    spot = mc.position_ahead(3, up=row, right=column)
                    mc.place_block(spot, block="gold_block")
        """,
        "hint": "Row 0 goes from -3 to 3. Each higher row starts one later and stops one earlier.",
    },
    {
        "id": "while",
        "title": "Bigger and bigger steps",
        "idea": "while loop",
        "view": "top", "across": (-3, 3), "upward": (0, 9),
        "code": """
            step = 1
            while step <= 8:
                spot = mc.position_ahead(step)
                mc.place_block(spot, block="glass")
                step = step * 2
        """,
        "hint": "step doubles each time: 1, 2, 4, 8. Then it is 16, and the loop stops.",
    },
    {
        "id": "window",
        "title": "A wall with a window",
        "idea": "two kinds of blocks",
        "view": "front", "across": (-4, 4), "upward": (0, 5),
        "code": """
            for row in range(4):
                for column in range(-2, 3):
                    spot = mc.position_ahead(3, up=row, right=column)
                    is_window = row in (1, 2) and column in (-1, 0, 1)
                    if is_window:
                        mc.place_block(spot, block="glass")
                    else:
                        mc.place_block(spot, block="stone")
        """,
        "hint": "The window is 3 wide and 2 high, in rows 1 and 2. Everything else is stone.",
    },
    # ---- 3D: these build in all three directions. The page shows one height at a time.
    {
        "id": "3d-diagonal",
        "title": "Up and away",
        "idea": "one variable, three directions",
        "view": "3d", "across": (-1, 4), "upward": (0, 5), "layers": (0, 3),
        "code": """
            for step in range(4):
                spot = mc.position_ahead(step + 1, up=step, right=step)
                mc.place_block(spot, block="glass")
        """,
        "hint": "Every height has exactly one block. Each one is one further ahead, one higher and one further right.",
    },
    {
        "id": "3d-stairs",
        "title": "Wide stairs",
        "idea": "a loop inside a loop, going up",
        "view": "3d", "across": (-2, 2), "upward": (0, 6), "layers": (0, 3),
        "code": """
            for step in range(4):
                for side in range(-1, 2):
                    spot = mc.position_ahead(step + 2, up=step, right=side)
                    mc.place_block(spot, block="oak_planks")
        """,
        "hint": "Each stair is a row of 3 blocks: right = -1, 0, 1. Stair 0 is 2 ahead on the ground. Each next stair is one further and one higher.",
    },
    {
        "id": "3d-striped-tower",
        "title": "A striped tower",
        "idea": "three loops and if",
        "view": "3d", "across": (-2, 3), "upward": (0, 4), "layers": (0, 3),
        "code": """
            for height in range(4):
                for forward in range(2, 4):
                    for right in range(2):
                        spot = mc.position_ahead(forward, up=height, right=right)
                        if height % 2 == 0:
                            mc.place_block(spot, block="stone")
                        else:
                            mc.place_block(spot, block="oak_planks")
        """,
        "hint": "Every height has the same 4 blocks: forward 2 and 3, right 0 and 1. Heights 0 and 2 are stone, heights 1 and 3 are planks.",
    },
    {
        "id": "3d-platform",
        "title": "A lookout",
        "idea": "one loop after another",
        "view": "3d", "across": (-2, 2), "upward": (0, 5), "layers": (0, 3),
        "code": """
            for height in range(3):
                spot = mc.position_ahead(3, up=height)
                mc.place_block(spot, block="cobblestone")

            for forward in range(2, 5):
                for right in range(-1, 2):
                    spot = mc.position_ahead(forward, up=3, right=right)
                    mc.place_block(spot, block="oak_planks")
        """,
        "hint": "First a pillar: 3 blocks on top of each other, 3 steps ahead. Then a 3 by 3 floor at up=3, right on top of the pillar.",
    },
    {
        "id": "3d-house",
        "title": "A house with a door",
        "idea": "and, or, not in three directions",
        "view": "3d", "across": (-2, 2), "upward": (0, 5), "layers": (0, 2),
        "code": """
            for height in range(3):
                for forward in range(2, 5):
                    for right in range(-1, 2):
                        is_wall = forward == 2 or forward == 4 or abs(right) == 1
                        is_door = forward == 2 and right == 0 and height < 2
                        if is_wall and not is_door:
                            spot = mc.position_ahead(forward, up=height, right=right)
                            mc.place_block(spot, block="stone")
        """,
        "hint": "Every height is a ring of 8 blocks around an empty middle. On heights 0 and 1, the block right in front of you is left out: that is the door.",
    },
    {
        "id": "3d-pyramid",
        "title": "A real pyramid",
        "idea": "the inner loops use the outer variable",
        "view": "3d", "across": (-3, 3), "upward": (0, 6), "layers": (0, 2),
        "code": """
            for height in range(3):
                size = 2 - height
                for forward in range(-size, size + 1):
                    for right in range(-size, size + 1):
                        spot = mc.position_ahead(4 + forward, up=height, right=right)
                        mc.place_block(spot, block="gold_block")
        """,
        "hint": "size is 2, then 1, then 0. So the squares are 5 by 5, 3 by 3 and 1 by 1. The middle is always 4 steps ahead.",
    },
]


class PretendMinecraft:
    """Stands in for ``mc``: remembers every block the program places."""

    def __init__(self) -> None:
        self.placed: list[dict[str, Any]] = []

    @staticmethod
    def position_ahead(forward: int = 1, up: int = 0, right: int = 0) -> dict[str, int]:
        return {"forward": int(forward), "up": int(up), "right": int(right)}

    def place_block(self, spot: dict[str, int], *, block: str) -> None:
        frame = sys._getframe(1)
        values = {
            name: value for name, value in frame.f_locals.items()
            if isinstance(value, (int, bool)) and not name.startswith("_")
        }
        self.placed.append({**spot, "block": block, "line": frame.f_lineno, "values": values})


def solve(exercise: dict[str, Any]) -> dict[str, Any]:
    """Run one exercise and describe it for the web page."""

    code = textwrap.dedent(exercise["code"]).strip("\n")
    pretend = PretendMinecraft()
    exec(compile(code, exercise["id"], "exec"), {"mc": pretend, "__name__": "__practice__"})
    three_d = exercise["view"] == "3d"
    across_name, upward_name, fixed_name = ("right", "forward", "") if three_d else VIEWS[exercise["view"]]
    (left, right), (bottom, top) = exercise["across"], exercise["upward"]
    low, high = exercise.get("layers", (0, 0))
    steps = []
    answer: dict[str, str] = {}
    fixed = {0} if three_d else {placed[fixed_name] for placed in pretend.placed}
    if len(fixed) != 1:
        raise ValueError(f"{exercise['id']}: all blocks must share one '{fixed_name}' value for this view")
    for placed in pretend.placed:
        x, y = placed[across_name], placed[upward_name]
        if not (left <= x <= right and bottom <= y <= top):
            raise ValueError(f"{exercise['id']}: block at {x}, {y} is outside the grid")
        step = {"x": x, "y": y, "block": placed["block"], "line": placed["line"], "values": placed["values"]}
        key = f"{x},{y}"
        if three_d:
            z = placed["up"]
            if not low <= z <= high:
                raise ValueError(f"{exercise['id']}: block at height {z} is outside the layers")
            if (x, y) == (0, 0) and z < 2:
                raise ValueError(f"{exercise['id']}: a block is placed inside the player")
            step["z"] = z
            key = f"{x},{y},{z}"
        if key in answer:
            raise ValueError(f"{exercise['id']}: two blocks are placed at {key}")
        answer[key] = placed["block"]
        steps.append(step)
    if not answer:
        raise ValueError(f"{exercise['id']}: the program places no blocks")
    if three_d and {int(key.split(",")[2]) for key in answer} != set(range(low, high + 1)):
        raise ValueError(f"{exercise['id']}: every layer needs at least one block")
    return {
        "id": exercise["id"],
        "title": exercise["title"],
        "idea": exercise["idea"],
        "view": exercise["view"],
        "across": [left, right],
        "upward": [bottom, top],
        "layers": [low, high],
        "fixed": fixed.pop(),
        "code": "from minecraft_remote.easy import mc\n\n" + code,
        "code_offset": 2,          # lines added in front of the program
        "hint": exercise["hint"],
        "blocks": sorted(set(answer.values())),
        "answer": answer,
        "steps": steps,
    }


def render() -> str:
    data = [solve(exercise) for exercise in EXERCISES]
    return (
        "// Generated by scripts/make_block_practice.py. Do not edit by hand.\n"
        "window.BLOCK_PRACTICE = " + json.dumps(data, indent=1) + ";\n"
    )


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(), encoding="utf-8")
    print(f"Wrote {len(EXERCISES)} exercises to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
