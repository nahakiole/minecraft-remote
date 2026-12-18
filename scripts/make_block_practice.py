"""Generate the exercises for the "Predict the blocks" practice page.

Each exercise is a small easy-mode program. This script runs the program with
a pretend ``mc`` that only remembers where blocks were placed. The answers and
the step-by-step replay on the page come from that run, so the page can never
show a wrong solution.

Every exercise has several number sets. The page picks another one each time,
so you have to read the program instead of remembering the picture.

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

def V(names: str, *rows: tuple) -> list[dict[str, Any]]:
    """Number sets for one exercise: ``V("n a", (4, 1), (3, 2))``."""

    keys = names.split()
    return [dict(zip(keys, row)) for row in rows]


#: Each exercise is a template. ``{...}`` in the code and the hint is filled in
#: from one of its number sets, so the page can show new numbers every time.
EXERCISES: list[dict[str, Any]] = [
    {
        "id": "row", "title": "A row of blocks", "idea": "for loop",
        "view": "top", "across": (-3, 3), "upward": (0, 6),
        "numbers": V("n a", (4, 1), (3, 2), (5, 1), (2, 3), (3, 3)),
        "code": """
            for step in range({n}):
                spot = mc.position_ahead(step + {a})
                mc.place_block(spot, block="stone")
        """,
        "hint": "range({n}) counts {seq(range(n))}. The program adds {a}, so the first block is at forward {a}.",
    },
    {
        "id": "start-stop", "title": "Start and stop", "idea": "range(start, stop)",
        "view": "top", "across": (-3, 3), "upward": (0, 7),
        "numbers": V("a b", (3, 6), (2, 5), (4, 7), (1, 4), (2, 7)),
        "code": """
            for step in range({a}, {b}):
                spot = mc.position_ahead(step)
                mc.place_block(spot, block="stone")
        """,
        "hint": "range({a}, {b}) starts at {a} and stops before {b}. So it counts {seq(range(a, b))}.",
    },
    {
        "id": "every-second", "title": "Bigger steps", "idea": "range with a step",
        "view": "top", "across": (-3, 3), "upward": (0, 8),
        "numbers": V("a b s", (1, 8, 2), (1, 8, 3), (2, 8, 2), (2, 9, 3), (1, 9, 4)),
        "code": """
            for step in range({a}, {b}, {s}):
                spot = mc.position_ahead(step)
                mc.place_block(spot, block="oak_planks")
        """,
        "hint": "The third number is the step size. range({a}, {b}, {s}) counts {seq(range(a, b, s))}.",
    },
    {
        "id": "sideways", "title": "Left and right", "idea": "negative numbers",
        "view": "top", "across": (-4, 4), "upward": (0, 5),
        "numbers": V("a b f", (-2, 3, 2), (-3, 1, 2), (-1, 4, 3), (-4, 0, 1), (-3, 3, 4)),
        "code": """
            for side in range({a}, {b}):
                spot = mc.position_ahead({f}, right=side)
                mc.place_block(spot, block="stone")
        """,
        "hint": "A negative right is to your left. range({a}, {b}) counts {seq(range(a, b))}. Every block is {f} ahead.",
    },
    {
        "id": "tower", "title": "A tower", "idea": "building upward",
        "view": "side", "across": (0, 5), "upward": (0, 6),
        "numbers": V("n f", (5, 2), (4, 3), (6, 1), (3, 4), (4, 5)),
        "code": """
            for height in range({n}):
                spot = mc.position_ahead({f}, up=height)
                mc.place_block(spot, block="cobblestone")
        """,
        "hint": "The tower always stands {f} ahead. Only up changes: {seq(range(n))}.",
    },
    {
        "id": "diagonal", "title": "A diagonal line", "idea": "one variable, two directions",
        "view": "top", "across": (-1, 5), "upward": (0, 6),
        "numbers": V("n a", (5, 1), (4, 2), (3, 3), (4, 1), (3, 2)),
        "code": """
            for step in range({n}):
                spot = mc.position_ahead(step + {a}, right=step)
                mc.place_block(spot, block="glass")
        """,
        "hint": "Each time, the block goes one further ahead and one further right. The first one is {a} ahead.",
    },
    {
        "id": "stairs", "title": "Stairs", "idea": "one variable, two directions",
        "view": "side", "across": (0, 6), "upward": (0, 5),
        "numbers": V("n a", (4, 2), (3, 3), (5, 1), (4, 1), (3, 2)),
        "code": """
            for step in range({n}):
                spot = mc.position_ahead(step + {a}, up=step)
                mc.place_block(spot, block="oak_planks")
        """,
        "hint": "The first step is {a} ahead on the ground. Each next step is one further and one higher.",
    },
    {
        "id": "floor", "title": "A floor", "idea": "a loop inside a loop",
        "view": "top", "across": (-3, 3), "upward": (0, 6),
        "numbers": V("a b c d", (1, 4, -1, 3), (2, 4, -2, 2), (1, 3, 0, 3), (3, 6, -1, 2), (2, 5, -3, 0)),
        "code": """
            for forward in range({a}, {b}):
                for right in range({c}, {d}):
                    spot = mc.position_ahead(forward, right=right)
                    mc.place_block(spot, block="oak_planks")
        """,
        "hint": "For each of the {b - a} rows ahead, the inner loop places {d - c} blocks: right = {seq(range(c, d))}.",
    },
    {
        "id": "wall", "title": "A wall", "idea": "a loop inside a loop",
        "view": "front", "across": (-4, 4), "upward": (0, 5),
        "numbers": V("h c d", (3, -2, 3), (2, -3, 2), (4, -1, 2), (3, 0, 4), (5, -1, 1)),
        "code": """
            for row in range({h}):
                for column in range({c}, {d}):
                    spot = mc.position_ahead(3, up=row, right=column)
                    mc.place_block(spot, block="stone")
        """,
        "hint": "{h} rows high. In every row the columns go from {c} to {d - 1}, so the wall is {d - c} wide.",
    },
    {
        "id": "stripes", "title": "Stripes", "idea": "if and else",
        "view": "front", "across": (-1, 7), "upward": (0, 4),
        "numbers": V("w h r", (6, 3, 0), (5, 2, 1), (4, 4, 0), (7, 2, 0), (5, 3, 1)),
        "code": """
            for column in range({w}):
                for row in range({h}):
                    spot = mc.position_ahead(3, up=row, right=column)
                    if column % 2 == {r}:
                        mc.place_block(spot, block="stone")
                    else:
                        mc.place_block(spot, block="oak_planks")
        """,
        "hint": "column % 2 is the rest after dividing by 2. It is {r} for {seq(c for c in range(w) if c % 2 == r)}. Those columns are stone.",
    },
    {
        "id": "checkerboard", "title": "A checkerboard", "idea": "if without else",
        "view": "top", "across": (-1, 5), "upward": (0, 5),
        "numbers": V("b w r", (5, 4, 0), (4, 5, 1), (5, 3, 1), (4, 4, 0), (6, 3, 0)),
        "code": """
            for forward in range(1, {b}):
                for right in range({w}):
                    if (forward + right) % 2 == {r}:
                        spot = mc.position_ahead(forward, right=right)
                        mc.place_block(spot, block="stone")
        """,
        "hint": "Add forward and right. A block is only placed when the sum is {'even' if r == 0 else 'odd'}.",
    },
    {
        "id": "frame", "title": "A fence with a gate", "idea": "and, or, not",
        "view": "top", "across": (-3, 3), "upward": (0, 6),
        "numbers": V("b w", (6, 2), (5, 2), (6, 1), (4, 3), (5, 3)),
        "code": """
            for forward in range(1, {b}):
                for right in range({-w}, {w + 1}):
                    on_the_edge = forward == 1 or forward == {b - 1} or abs(right) == {w}
                    is_the_gate = forward == 1 and right == 0
                    if on_the_edge and not is_the_gate:
                        spot = mc.position_ahead(forward, right=right)
                        mc.place_block(spot, block="cobblestone")
        """,
        "hint": "Only the outside ring gets blocks. One block of the ring is left out: the one right in front of you.",
    },
    {
        "id": "triangle", "title": "A triangle", "idea": "the inner loop uses the outer variable",
        "view": "front", "across": (-1, 5), "upward": (0, 5),
        "numbers": V("n", (4,), (3,), (5,)),
        "code": """
            for row in range({n}):
                for column in range({n} - row):
                    spot = mc.position_ahead(3, up=row, right=column)
                    mc.place_block(spot, block="stone")
        """,
        "hint": "Row 0 gets {n} blocks, row 1 gets {n - 1}. Each higher row gets one less, and the top row gets 1.",
    },
    {
        "id": "pyramid", "title": "A pyramid", "idea": "the inner loop uses the outer variable",
        "view": "front", "across": (-4, 4), "upward": (0, 5),
        "numbers": V("n", (4,), (3,), (5,)),
        "code": """
            for row in range({n}):
                for column in range({1 - n} + row, {n} - row):
                    spot = mc.position_ahead(3, up=row, right=column)
                    mc.place_block(spot, block="gold_block")
        """,
        "hint": "Row 0 goes from {1 - n} to {n - 1}. Each higher row starts one later and stops one earlier.",
    },
    {
        "id": "while", "title": "Bigger and bigger steps", "idea": "while loop",
        "view": "top", "across": (-3, 3), "upward": (0, 9),
        "numbers": V("a m k", (1, 8, 2), (1, 9, 3), (2, 8, 2), (1, 7, 2), (3, 9, 2)),
        "code": """
            step = {a}
            while step <= {m}:
                spot = mc.position_ahead(step)
                mc.place_block(spot, block="glass")
                step = step * {k}
        """,
        "hint": "step is multiplied by {k} each time: {seq(grow(a, m, k))}. Then it is {grow(a, m, k)[-1] * k}, and the loop stops.",
    },
    {
        "id": "window", "title": "A wall with a window", "idea": "two kinds of blocks",
        "view": "front", "across": (-4, 4), "upward": (0, 5),
        "numbers": V("h rows", (4, (1, 2)), (5, (2, 3)), (5, (1, 2, 3)), (4, (2, 3)), (5, (1, 2))),
        "code": """
            for row in range({h}):
                for column in range(-2, 3):
                    spot = mc.position_ahead(3, up=row, right=column)
                    is_window = row in {rows} and column in (-1, 0, 1)
                    if is_window:
                        mc.place_block(spot, block="glass")
                    else:
                        mc.place_block(spot, block="stone")
        """,
        "hint": "The window is 3 wide and {len(rows)} high, in rows {seq(rows)}. Everything else is stone.",
    },
    # ---- 3D: these build in all three directions. The page shows one height at a time.
    {
        "id": "3d-diagonal", "title": "Up and away", "idea": "one variable, three directions",
        "view": "3d", "across": (-1, 4), "upward": (0, 5),
        "numbers": V("n a", (4, 1), (3, 2), (4, 2), (3, 1), (3, 3)),
        "code": """
            for step in range({n}):
                spot = mc.position_ahead(step + {a}, up=step, right=step)
                mc.place_block(spot, block="glass")
        """,
        "hint": "Every height has exactly one block. Each one is one further ahead, one higher and one further right. The first is {a} ahead.",
    },
    {
        "id": "3d-stairs", "title": "Wide stairs", "idea": "a loop inside a loop, going up",
        "view": "3d", "across": (-2, 2), "upward": (0, 6),
        "numbers": V("n c d", (4, -1, 2), (3, -2, 3), (4, 0, 2), (3, -1, 1), (4, -2, 1)),
        "code": """
            for step in range({n}):
                for side in range({c}, {d}):
                    spot = mc.position_ahead(step + 2, up=step, right=side)
                    mc.place_block(spot, block="oak_planks")
        """,
        "hint": "Each stair is a row of {d - c} blocks: right = {seq(range(c, d))}. Stair 0 is 2 ahead on the ground. Each next stair is one further and one higher.",
    },
    {
        "id": "3d-striped-tower", "title": "A striped tower", "idea": "three loops and if",
        "view": "3d", "across": (-2, 3), "upward": (0, 4),
        "numbers": V("h r", (4, 0), (3, 1), (4, 1), (3, 0)),
        "code": """
            for height in range({h}):
                for forward in range(2, 4):
                    for right in range(2):
                        spot = mc.position_ahead(forward, up=height, right=right)
                        if height % 2 == {r}:
                            mc.place_block(spot, block="stone")
                        else:
                            mc.place_block(spot, block="oak_planks")
        """,
        "hint": "Every height has the same 4 blocks: forward 2 and 3, right 0 and 1. Heights {seq(x for x in range(h) if x % 2 == r)} are stone, the others are planks.",
    },
    {
        "id": "3d-platform", "title": "A lookout", "idea": "one loop after another",
        "view": "3d", "across": (-2, 2), "upward": (0, 5),
        "numbers": V("h", (3,), (2,), (1,)),
        "code": """
            for height in range({h}):
                spot = mc.position_ahead(3, up=height)
                mc.place_block(spot, block="cobblestone")

            for forward in range(2, 5):
                for right in range(-1, 2):
                    spot = mc.position_ahead(forward, up={h}, right=right)
                    mc.place_block(spot, block="oak_planks")
        """,
        "hint": "First a pillar: {h} high, 3 steps ahead. Then a 3 by 3 floor at up={h}, right on top of the pillar.",
    },
    {
        "id": "3d-house", "title": "A house with a door", "idea": "and, or, not in three directions",
        "view": "3d", "across": (-2, 2), "upward": (0, 5),
        "numbers": V("h d", (3, 2), (2, 1), (3, 1), (2, 2)),
        "code": """
            for height in range({h}):
                for forward in range(2, 5):
                    for right in range(-1, 2):
                        is_wall = forward == 2 or forward == 4 or abs(right) == 1
                        is_door = forward == 2 and right == 0 and height < {d}
                        if is_wall and not is_door:
                            spot = mc.position_ahead(forward, up=height, right=right)
                            mc.place_block(spot, block="stone")
        """,
        "hint": "Every height is a ring of 8 blocks around an empty middle. Where height is smaller than {d}, the block right in front of you is left out: that is the door.",
    },
    {
        "id": "3d-pyramid", "title": "A real pyramid", "idea": "the inner loops use the outer variable",
        "view": "3d", "across": (-3, 3), "upward": (0, 6),
        "numbers": V("n m", (3, 4), (2, 3), (2, 4), (3, 3)),
        "code": """
            for height in range({n}):
                size = {n - 1} - height
                for forward in range(-size, size + 1):
                    for right in range(-size, size + 1):
                        spot = mc.position_ahead({m} + forward, up=height, right=right)
                        mc.place_block(spot, block="gold_block")
        """,
        "hint": "size is {seq(range(n - 1, -1, -1))}. A square is 2 times size plus 1 wide, so the top one is a single block. The middle is always {m} steps ahead.",
    },
]

HELPERS = {
    "seq": lambda values: ", ".join(str(value) for value in values),
    "grow": lambda start, most, factor: [start * factor ** power for power in range(12) if start * factor ** power <= most],
    "range": range, "len": len,
}


def fill(template: str, values: dict[str, Any]) -> str:
    """Fill the ``{...}`` parts of a template from one number set."""

    return eval("f" + repr(template), {**HELPERS, **values})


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


def solve_one(exercise: dict[str, Any], values: dict[str, Any]) -> dict[str, Any]:
    """Run one exercise with one number set and describe the result."""

    label = f"{exercise['id']} {values}"
    code = fill(textwrap.dedent(exercise["code"]).strip("\n"), values)
    pretend = PretendMinecraft()
    exec(compile(code, exercise["id"], "exec"), {"mc": pretend, "__name__": "__practice__"})
    three_d = exercise["view"] == "3d"
    across_name, upward_name, fixed_name = ("right", "forward", "") if three_d else VIEWS[exercise["view"]]
    (left, right), (bottom, top) = exercise["across"], exercise["upward"]
    steps = []
    answer: dict[str, str] = {}
    fixed = {0} if three_d else {placed[fixed_name] for placed in pretend.placed}
    if len(fixed) != 1:
        raise ValueError(f"{label}: all blocks must share one '{fixed_name}' value for this view")
    for placed in pretend.placed:
        x, y = placed[across_name], placed[upward_name]
        if not (left <= x <= right and bottom <= y <= top):
            raise ValueError(f"{label}: block at {x}, {y} is outside the grid")
        if (placed["right"], placed["forward"]) == (0, 0) and placed["up"] < 2:
            raise ValueError(f"{label}: a block is placed inside the player")
        step = {"x": x, "y": y, "block": placed["block"], "line": placed["line"], "values": placed["values"]}
        key = f"{x},{y}"
        if three_d:
            if not 0 <= placed["up"] <= 5:
                raise ValueError(f"{label}: block at height {placed['up']} is outside the layers")
            step["z"] = placed["up"]
            key = f"{x},{y},{placed['up']}"
        if key in answer:
            raise ValueError(f"{label}: two blocks are placed at {key}")
        answer[key] = placed["block"]
        steps.append(step)
    if not answer:
        raise ValueError(f"{label}: the program places no blocks")
    heights = {int(key.split(",")[2]) for key in answer} if three_d else {0}
    if heights != set(range(max(heights) + 1)):
        raise ValueError(f"{label}: every layer needs at least one block")
    return {
        "layers": [0, max(heights)],
        "fixed": fixed.pop(),
        "code": "from minecraft_remote.easy import mc\n\n" + code,
        "hint": fill(exercise["hint"], values),
        "blocks": sorted(set(answer.values())),
        "answer": answer,
        "steps": steps,
    }


def solve(exercise: dict[str, Any]) -> dict[str, Any]:
    """Describe one exercise, with every one of its number sets, for the web page."""

    versions = [solve_one(exercise, values) for values in exercise["numbers"]]
    answers = [json.dumps(version["answer"], sort_keys=True) for version in versions]
    if len(set(answers)) != len(answers):
        raise ValueError(f"{exercise['id']}: two number sets give the same picture")
    if len(versions) < 3:
        raise ValueError(f"{exercise['id']}: needs at least 3 number sets")
    return {
        "id": exercise["id"],
        "title": exercise["title"],
        "idea": exercise["idea"],
        "view": exercise["view"],
        "across": list(exercise["across"]),
        "upward": list(exercise["upward"]),
        "code_offset": 2,          # lines added in front of the program
        "versions": versions,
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
    versions = sum(len(exercise["numbers"]) for exercise in EXERCISES)
    print(f"Wrote {len(EXERCISES)} exercises ({versions} versions) to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
