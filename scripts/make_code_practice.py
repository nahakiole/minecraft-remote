"""Generate the exercises for four practice pages that run in the browser.

- **Fix the broken build**: a program with one wrong line, the picture it
  should build, and the picture it really builds.
- **Finish the program**: a program with gaps and the picture it should build.
- **Walk to the gold block**: small maps to cross with walk and turn commands.
- **Be the computer**: short programs to follow line by line.

Like ``make_block_practice.py``, this script runs every program itself. The
pictures, the answers and the line-by-line runs on the pages come from those
runs, so a page can never show a wrong solution.

Run it after changing an exercise::

    uv run python scripts/make_code_practice.py
"""

from __future__ import annotations

import copy
import itertools
import json
import sys
import textwrap
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from make_block_practice import VIEWS, PretendMinecraft, V, fill  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "assets" / "practice" / "code-exercises.js"
IMPORT = "from minecraft_remote.easy import mc\n\n"
OFFSET = 2  # lines the import adds in front of every program


class CannotShow(Exception):
    """The program ran, but its blocks do not fit the picture."""


def picture(code: str, exercise: dict[str, Any]) -> dict[str, str]:
    """Run a block-placing program and return its picture: ``"x,y" -> block``."""

    pretend = PretendMinecraft()
    exec(compile(code, exercise["id"], "exec"), {"mc": pretend, "__name__": "__practice__"})
    across_name, upward_name, fixed_name = VIEWS[exercise["view"]]
    (left, right), (bottom, top) = exercise["across"], exercise["upward"]
    answer: dict[str, str] = {}
    if len({placed[fixed_name] for placed in pretend.placed}) > 1:
        raise CannotShow(f"the blocks do not share one '{fixed_name}' value")
    for placed in pretend.placed:
        x, y = placed[across_name], placed[upward_name]
        if not (left <= x <= right and bottom <= y <= top):
            raise CannotShow(f"a block at {x}, {y} is outside the picture")
        if (placed["right"], placed["forward"]) == (0, 0) and placed["up"] < 2:
            raise CannotShow("a block would be placed inside the player")
        answer[f"{x},{y}"] = placed["block"]
    return answer


def program(template: str, values: dict[str, Any]) -> list[str]:
    return fill(textwrap.dedent(template).strip("\n"), values).split("\n")


# --------------------------------------------------------------------------
# Fix the broken build
# --------------------------------------------------------------------------

#: ``code`` is the correct program. ``bug`` is (line number in ``code``, the
#: wrong line that the page shows instead). ``wrong`` are other lines offered
#: as a fix that do not work. Lines are written with their indentation.
BUGS: list[dict[str, Any]] = [
    {
        "id": "low-wall", "title": "The wall is too low", "idea": "range(n) counts n times",
        "view": "front", "across": (-1, 4), "upward": (0, 5),
        "numbers": V("h w", (3, 4), (4, 3), (3, 3)),
        "code": """
            for row in range({h}):
                for column in range({w}):
                    spot = mc.position_ahead(2, up=row, right=column)
                    mc.place_block(spot, block="cobblestone")
        """,
        "bug": (1, "for row in range({h - 1}):"),
        "wrong": ["for row in range({h + 1}):", "for row in range(1, {h}):"],
        "why": "range({h}) counts {seq(range(h))}: that is {h} rows. range({h - 1}) stops one row too early.",
    },
    {
        "id": "wrong-way", "title": "The path goes sideways", "idea": "forward and right",
        "view": "top", "across": (-1, 5), "upward": (0, 6),
        "numbers": V("n", (5,), (4,), (6,)),
        "code": """
            for step in range(1, {n}):
                spot = mc.position_ahead(step)
                mc.place_block(spot, block="stone")
        """,
        "bug": (2, "    spot = mc.position_ahead(1, right=step)"),
        "wrong": ["    spot = mc.position_ahead(step, right=step)", "    spot = mc.position_ahead(step + 1)"],
        "why": "The first number of position_ahead is forward. The path should go forward, so step belongs there.",
    },
    {
        "id": "one-missing", "title": "One block is missing", "idea": "range stops before the end",
        "view": "top", "across": (-4, 4), "upward": (0, 5),
        "numbers": V("k", (2,), (1,), (3,)),
        "code": """
            for column in range(-{k}, {k + 1}):
                spot = mc.position_ahead(3, right=column)
                mc.place_block(spot, block="stone")
        """,
        "bug": (1, "for column in range(-{k}, {k}):"),
        "wrong": ["for column in range(-{k + 1}, {k}):", "for column in range({k + 1}):"],
        "why": "range stops before its second number. To reach {k}, the second number must be {k + 1}.",
    },
    {
        "id": "no-gaps", "title": "The fence has no gaps", "idea": "range with a step",
        "view": "top", "across": (-2, 2), "upward": (0, 8),
        "numbers": V("b", (8,), (6,), (4,)),
        "code": """
            for step in range(1, {b}, 2):
                spot = mc.position_ahead(step)
                mc.place_block(spot, block="oak_planks")
        """,
        "bug": (1, "for step in range(1, {b}):"),
        "wrong": ["for step in range(2, {b}, 2):", "for step in range(1, {b}, 3):"],
        "why": "The third number is the step size. With 2, range counts {seq(range(1, b, 2))} and skips every second spot.",
    },
    {
        "id": "door", "title": "The door is far too big", "idea": "and, or",
        "view": "front", "across": (-3, 3), "upward": (0, 4),
        "numbers": V("d", (0,), (1,), (-1,)),
        "code": """
            for row in range(3):
                for column in range(-2, 3):
                    if not (column == {d} and row < 2):
                        spot = mc.position_ahead(3, up=row, right=column)
                        mc.place_block(spot, block="oak_planks")
        """,
        "bug": (3, "        if not (column == {d} or row < 2):"),
        "wrong": ["        if column == {d} and row < 2:", "        if not (column == {d} and row > 2):"],
        "why": "The door is where column is {d} and the row is low, both at once. With or, one of the two is enough, so far too much is left out.",
    },
    {
        "id": "flat-stairs", "title": "The stairs are flat", "idea": "use the loop variable",
        "view": "side", "across": (0, 6), "upward": (0, 6),
        "numbers": V("n", (4,), (3,), (5,)),
        "code": """
            for step in range({n}):
                spot = mc.position_ahead(step + 1, up=step)
                mc.place_block(spot, block="cobblestone")
        """,
        "bug": (2, "    spot = mc.position_ahead(step + 1)"),
        "wrong": ["    spot = mc.position_ahead(1, up=step)", "    spot = mc.position_ahead(step + 1, up=step + 1)"],
        "why": "Every stair is one higher than the last. That needs up=step, which grows with the loop.",
    },
    {
        "id": "one-block", "title": "Only one block appears", "idea": "indentation",
        "view": "top", "across": (-3, 3), "upward": (0, 6),
        "numbers": V("n r", (5, 1), (4, -1), (6, 2)),
        "code": """
            for step in range(1, {n}):
                spot = mc.position_ahead(step, right={r})
                mc.place_block(spot, block="stone")
        """,
        "bug": (3, "mc.place_block(spot, block=\"stone\")"),
        "wrong": ["        mc.place_block(spot, block=\"stone\")"],
        "why": "Only indented lines belong to the loop. Without the 4 spaces, the block is placed once, after the loop has finished.",
    },
    {
        "id": "stripes", "title": "Stripes instead of a checkerboard", "idea": "% gives the rest of a division",
        "view": "top", "across": (-3, 3), "upward": (0, 6),
        "numbers": V("n", (5,), (4,), (6,)),
        "code": """
            for forward in range(1, {n}):
                for right in range(-2, 3):
                    if (forward + right) % 2 == 0:
                        spot = mc.position_ahead(forward, right=right)
                        mc.place_block(spot, block="stone")
        """,
        "bug": (3, "        if right % 2 == 0:"),
        "wrong": ["        if forward % 2 == 0:", "        if (forward + right) % 2 == 2:"],
        "why": "A checkerboard changes with every step forward and every step to the side. So the test needs both numbers: forward + right.",
    },
    {
        "id": "leaning", "title": "The tower leans over", "idea": "up and right",
        "view": "front", "across": (-1, 5), "upward": (0, 6),
        "numbers": V("n", (4,), (3,), (5,)),
        "code": """
            for level in range({n}):
                spot = mc.position_ahead(2, up=level)
                mc.place_block(spot, block="cobblestone")
        """,
        "bug": (2, "    spot = mc.position_ahead(2, up=level, right=level)"),
        "wrong": ["    spot = mc.position_ahead(2, up=1, right=level)", "    spot = mc.position_ahead(2, up=level + 1)"],
        "why": "A straight tower only grows upward. right=level moves every block one further to the side, so the tower leans.",
    },
    {
        "id": "too-much-gold", "title": "Far too much gold", "idea": "== and !=",
        "view": "top", "across": (-2, 2), "upward": (0, 7),
        "numbers": V("n g", (6, 3), (5, 2), (7, 4)),
        "code": """
            for step in range(1, {n}):
                spot = mc.position_ahead(step)
                if step == {g}:
                    mc.place_block(spot, block="gold_block")
                else:
                    mc.place_block(spot, block="stone")
        """,
        "bug": (3, "    if step != {g}:"),
        "wrong": ["    if step == {g + 1}:", "    if step > {g}:"],
        "why": "== means \"is equal\", != means \"is not equal\". Only the block at step {g} should be gold, so the test needs ==.",
    },
    {
        "id": "upside-down", "title": "The triangle is upside down", "idea": "the inner loop uses the outer variable",
        "view": "front", "across": (-1, 5), "upward": (0, 5),
        "numbers": V("h", (4,), (3,), (5,)),
        "code": """
            for row in range({h}):
                for column in range({h} - row):
                    spot = mc.position_ahead(2, up=row, right=column)
                    mc.place_block(spot, block="oak_planks")
        """,
        "bug": (2, "    for column in range(row + 1):"),
        "wrong": ["    for column in range({h}):", "    for column in range({h} - row - 1):"],
        "why": "The bottom row is row 0 and must be the longest: {h} - 0 is {h} blocks. Every row above it is one block shorter.",
    },
    {
        "id": "one-too-many", "title": "One block too many", "idea": "< and <=",
        "view": "top", "across": (-2, 2), "upward": (0, 7),
        "numbers": V("n", (5,), (4,), (6,)),
        "code": """
            step = 1
            while step < {n}:
                spot = mc.position_ahead(step)
                mc.place_block(spot, block="stone")
                step = step + 1
        """,
        "bug": (2, "while step <= {n}:"),
        "wrong": ["while step < {n - 1}:", "while step > {n}:"],
        "why": "< means \"smaller than\". <= means \"smaller than or equal\", so the loop runs once more, with step at {n}.",
    },
]


def try_picture(lines: list[str], exercise: dict[str, Any]) -> dict[str, Any]:
    """The picture of a program, or the reason Python or the page cannot show it."""

    try:
        return {"blocks": picture("\n".join(lines), exercise)}
    except SyntaxError as error:  # IndentationError is one of these
        return {"error": f"{type(error).__name__}: {error.msg}"}
    except CannotShow as error:
        return {"error": str(error)}


def solve_bug(exercise: dict[str, Any]) -> dict[str, Any]:
    versions = []
    for values in exercise["numbers"]:
        label = f"{exercise['id']} {values}"
        lines = program(exercise["code"], values)
        number, buggy = exercise["bug"]
        right_line = lines[number - 1]
        want = picture("\n".join(lines), exercise)

        def swapped(line: str) -> list[str]:
            return lines[: number - 1] + [fill(line, values)] + lines[number:]

        got = try_picture(swapped(buggy), exercise)
        if "error" in got or got["blocks"] == want:
            raise ValueError(f"{label}: the bug must build a different picture, got {got}")
        choices = [{"line": right_line, "right": True, "blocks": want}]
        for line in exercise["wrong"]:
            result = try_picture(swapped(line), exercise)
            if result.get("blocks") == want:
                raise ValueError(f"{label}: the wrong fix {line!r} builds the right picture")
            if "error" in result and "Error" not in result["error"]:
                raise ValueError(f"{label}: the wrong fix {line!r} cannot be shown: {result['error']}")
            choices.append({"line": fill(line, values), "right": False, **result})
        choices.sort(key=lambda choice: choice["line"].strip())
        if len({choice["line"] for choice in choices}) != len(choices) or fill(buggy, values) in [c["line"] for c in choices]:
            raise ValueError(f"{label}: every offered line must be different")
        versions.append({
            "code": IMPORT + "\n".join(swapped(buggy)),
            "bug_line": number + OFFSET,
            "want": want,
            "got": got["blocks"],
            "choices": choices,
            "why": fill(exercise["why"], values),
        })
    if len({json.dumps(version["want"], sort_keys=True) for version in versions}) != len(versions):
        raise ValueError(f"{exercise['id']}: two number sets give the same picture")
    return {key: exercise[key] for key in ("id", "title", "idea", "view")} | {
        "across": list(exercise["across"]), "upward": list(exercise["upward"]), "versions": versions,
    }


# --------------------------------------------------------------------------
# Finish the program
# --------------------------------------------------------------------------

#: ``<A>`` and ``<B>`` in ``code`` are the gaps. ``slots`` lists what can go in
#: each gap, and ``right`` what belongs there. The page accepts every
#: combination that builds the goal picture, not only this one.
BLANKS: list[dict[str, Any]] = [
    {
        "id": "row", "title": "A row of blocks", "idea": "for loop",
        "view": "top", "across": (-2, 2), "upward": (0, 8),
        "numbers": V("n a", (4, 2), (3, 3), (5, 2)),
        "code": """
            for step in range(<A>):
                spot = mc.position_ahead(step + <B>)
                mc.place_block(spot, block="stone")
        """,
        "slots": {"A": ["{n - 1}", "{n}", "{n + 1}"], "B": ["{a - 1}", "{a}", "{a + 1}"]},
        "right": {"A": "{n}", "B": "{a}"},
        "hint": "Count the blocks in the goal: that is how often the loop must run. The first block shows what to add to step, which starts at 0.",
    },
    {
        "id": "start-stop", "title": "Start and stop", "idea": "range(start, stop)",
        "view": "top", "across": (-2, 2), "upward": (0, 8),
        "numbers": V("a b", (2, 5), (3, 7), (2, 6)),
        "code": """
            for step in range(<A>, <B>):
                spot = mc.position_ahead(step)
                mc.place_block(spot, block="stone")
        """,
        "slots": {"A": ["{a - 1}", "{a}", "{a + 1}"], "B": ["{b - 1}", "{b}", "{b + 1}"]},
        "right": {"A": "{a}", "B": "{b}"},
        "hint": "The first number is where the row starts. The row stops one before the second number.",
    },
    {
        "id": "wall", "title": "High or wide?", "idea": "nested loops",
        "view": "front", "across": (-1, 6), "upward": (0, 6),
        "numbers": V("h w", (3, 4), (2, 5), (4, 3)),
        "code": """
            for row in range(<A>):
                for column in range(<B>):
                    spot = mc.position_ahead(2, up=row, right=column)
                    mc.place_block(spot, block="cobblestone")
        """,
        "slots": {"A": ["{h - 1}", "{h}", "{h + 1}", "{w}"], "B": ["{w - 1}", "{w}", "{w + 1}", "{h}"]},
        "right": {"A": "{h}", "B": "{w}"},
        "hint": "row is used for up, so the first gap is how high the wall is. column is used for right: how wide.",
    },
    {
        "id": "which-way", "title": "Which way does it go?", "idea": "forward and right",
        "view": "top", "across": (-4, 4), "upward": (0, 6),
        "numbers": V("f", (2,), (3,), (4,)),
        "code": """
            for step in range(1, 5):
                spot = mc.position_ahead(<A>, right=<B>)
                mc.place_block(spot, block="oak_planks")
        """,
        "slots": {"A": ["step", "{f}", "{f + 1}"], "B": ["step", "-step", "0"]},
        "right": {"A": "{f}", "B": "step"},
        "hint": "In the goal every block is the same distance in front of you, so forward is a fixed number. What changes from block to block?",
    },
    {
        "id": "skip", "title": "Leave gaps", "idea": "range with a step",
        "view": "top", "across": (-2, 2), "upward": (0, 9),
        "numbers": V("b s", (8, 2), (8, 3), (9, 4)),
        "code": """
            for step in range(1, <A>, <B>):
                spot = mc.position_ahead(step)
                mc.place_block(spot, block="stone")
        """,
        "slots": {"A": ["{b - 2}", "{b}", "{b + 1}"], "B": ["1", "2", "3", "4"]},
        "right": {"A": "{b}", "B": "{s}"},
        "hint": "How far apart are two blocks in the goal? That is the step size, the third number.",
    },
    {
        "id": "door", "title": "A wall with a door", "idea": "if with or",
        "view": "front", "across": (-3, 3), "upward": (0, 4),
        "numbers": V("d h", (1, 3), (0, 3), (1, 4)),
        "code": """
            for row in range({h}):
                for column in range(-2, 3):
                    if <A>:
                        spot = mc.position_ahead(3, up=row, right=column)
                        mc.place_block(spot, block="oak_planks")
        """,
        "slots": {"A": ["column != 0", "row > {d}", "row > {d} and column != 0", "row > {d} or column != 0"]},
        "right": {"A": "row > {d} or column != 0"},
        "hint": "A block is placed when the test is true. Blocks belong above the door, and also everywhere beside it.",
    },
    {
        "id": "stairs", "title": "Stairs", "idea": "use the loop variable",
        "view": "side", "across": (0, 7), "upward": (0, 7),
        "numbers": V("n", (4,), (3,), (5,)),
        "code": """
            for step in range(<A>):
                spot = mc.position_ahead(step + 1, up=<B>)
                mc.place_block(spot, block="cobblestone")
        """,
        "slots": {"A": ["{n - 1}", "{n}", "{n + 1}"], "B": ["0", "step", "step + 1", "{n}"]},
        "right": {"A": "{n}", "B": "step"},
        "hint": "The first stair stands on the ground, at up=0. Each one after it is one higher. Which name counts 0, 1, 2, ...?",
    },
    {
        "id": "frame", "title": "A window frame", "idea": "the last number of range",
        "view": "front", "across": (-1, 6), "upward": (0, 6),
        "numbers": V("h w", (4, 5), (5, 4), (4, 4)),
        "code": """
            for row in range({h}):
                for column in range({w}):
                    if row == 0 or row == <A> or column == 0 or column == <B>:
                        spot = mc.position_ahead(2, up=row, right=column)
                        mc.place_block(spot, block="glass")
        """,
        "slots": {"A": ["{h - 2}", "{h - 1}", "{h}"], "B": ["{w - 2}", "{w - 1}", "{w}"]},
        "right": {"A": "{h - 1}", "B": "{w - 1}"},
        "hint": "range({h}) counts {seq(range(h))}. Its last number is one less than {h}. The top edge of the frame is the last row.",
    },
    {
        "id": "left-right", "title": "From left to right", "idea": "range with negative numbers",
        "view": "top", "across": (-4, 4), "upward": (0, 4),
        "numbers": V("l r", (-2, 1), (-1, 3), (-3, 0)),
        "code": """
            for column in range(<A>, <B>):
                spot = mc.position_ahead(2, right=column)
                mc.place_block(spot, block="cobblestone")
        """,
        "slots": {"A": ["{l - 1}", "{l}", "{l + 1}"], "B": ["{r}", "{r + 1}", "{r + 2}"]},
        "right": {"A": "{l}", "B": "{r + 1}"},
        "hint": "To your left the numbers are negative. The first gap is the block furthest left. range stops one before its second number.",
    },
    {
        "id": "gold-end", "title": "Stone first, then gold", "idea": "if and else",
        "view": "top", "across": (-2, 2), "upward": (0, 7),
        "numbers": V("n g", (6, 2), (6, 3), (7, 3)),
        "code": """
            for step in range(1, {n}):
                spot = mc.position_ahead(step)
                if <A>:
                    mc.place_block(spot, block="gold_block")
                else:
                    mc.place_block(spot, block="stone")
        """,
        "slots": {"A": ["step == {g}", "step != {g}", "step < {g}", "step > {g}"]},
        "right": {"A": "step > {g}"},
        "hint": "When the test is true, the block is gold. Otherwise it is stone. From which step on are the blocks gold?",
    },
    {
        "id": "triangle", "title": "A triangle", "idea": "the inner loop uses the outer variable",
        "view": "front", "across": (-1, 5), "upward": (0, 5),
        "numbers": V("h", (4,), (3,), (5,)),
        "code": """
            for row in range({h}):
                for column in range(<A>):
                    spot = mc.position_ahead(2, up=row, right=column)
                    mc.place_block(spot, block="oak_planks")
        """,
        "slots": {"A": ["row", "row + 1", "{h} - row", "{h}"]},
        "right": {"A": "{h} - row"},
        "hint": "The gap says how many blocks a row gets. The bottom row is row 0 and it is the longest. Each row above it has one block less.",
    },
    {
        "id": "diagonal", "title": "A slanted line", "idea": "two numbers change at once",
        "view": "top", "across": (-4, 4), "upward": (0, 5),
        "numbers": V("n", (4,), (5,), (3,)),
        "code": """
            for step in range(1, {n}):
                spot = mc.position_ahead(<A>, right=<B>)
                mc.place_block(spot, block="stone")
        """,
        "slots": {"A": ["1", "step", "{n} - step"], "B": ["-step", "step", "step - 1"]},
        "right": {"A": "step", "B": "step - 1"},
        "hint": "Look at the first block, where step is 1: how far forward is it, and how far to the right? Then check the second block with step 2.",
    },
]


def solve_blank(exercise: dict[str, Any]) -> dict[str, Any]:
    versions = []
    for values in exercise["numbers"]:
        label = f"{exercise['id']} {values}"
        template = "\n".join(program(exercise["code"], values))
        names = sorted(exercise["slots"])
        slots = []
        for name in names:
            options = list(dict.fromkeys(fill(option, values) for option in exercise["slots"][name]))
            if all(option.lstrip("-").isdigit() for option in options):
                options.sort(key=int)
            slots.append({"name": name, "options": options})

        def filled(choice: tuple[str, ...]) -> list[str]:
            code = template
            for name, option in zip(names, choice):
                code = code.replace(f"<{name}>", option)
            return code.split("\n")

        goal = picture("\n".join(filled(tuple(fill(exercise["right"][name], values) for name in names))), exercise)
        if not goal:
            raise ValueError(f"{label}: the goal has no blocks")
        results = {}
        for picks in itertools.product(*(range(len(slot["options"])) for slot in slots)):
            result = try_picture(filled(tuple(slot["options"][pick] for slot, pick in zip(slots, picks))), exercise)
            if "blocks" in result:
                result["ok"] = result["blocks"] == goal
            results[",".join(str(pick) for pick in picks)] = result
        if not any(result.get("ok") for result in results.values()):
            raise ValueError(f"{label}: no combination builds the goal")
        versions.append({
            "code": IMPORT + template,
            "slots": slots,
            "goal": goal,
            "results": results,
            "hint": fill(exercise["hint"], values),
        })
    if len({json.dumps(version["goal"], sort_keys=True) for version in versions}) != len(versions):
        raise ValueError(f"{exercise['id']}: two number sets give the same picture")
    return {key: exercise[key] for key in ("id", "title", "idea", "view")} | {
        "across": list(exercise["across"]), "upward": list(exercise["upward"]), "versions": versions,
    }


# --------------------------------------------------------------------------
# Walk to the gold block
# --------------------------------------------------------------------------

#: In a map: ``.`` grass, ``#`` stone, ``~`` water, ``G`` the gold block, and
#: ``^ > v <`` the player and where it looks. A level with ``size`` instead of
#: ``map`` gets its map from its solution: the path is grass, the rest stone.
LEVELS: list[dict[str, Any]] = [
    {
        "id": "straight", "title": "Straight ahead", "idea": "one command",
        "text": "Walk to the gold block. One command is enough.",
        "map": [".G.", "...", "...", ".^."],
        "solution": "mc.walk_forward(3)",
        "hint": "Count the squares between you and the gold block. mc.walk_forward(2) walks 2 squares.",
    },
    {
        "id": "corner", "title": "Around the corner", "idea": "commands run from top to bottom",
        "text": "The gold block is around a corner. Walk, turn, walk.",
        "map": ["...G", ".##.", "^##."],
        "solution": "mc.walk_forward(2)\nmc.turn_right()\nmc.walk_forward(3)",
        "hint": "Python runs your lines from top to bottom. First walk up, then mc.turn_right(), then walk again.",
    },
    {
        "id": "zigzag", "title": "Zigzag", "idea": "left and right are seen from the player",
        "text": "Two turns this time. Left and right are counted from where your player looks, not from where you sit.",
        "map": ["..#G", "..#.", "....", "^#.."],
        "solution": "mc.walk_forward(1)\nmc.turn_right()\nmc.walk_forward(3)\nmc.turn_left()\nmc.walk_forward(2)",
        "hint": "After mc.turn_right() your player looks to the right side of the picture. From there, up the picture is to its left.",
    },
    {
        "id": "behind", "title": "The wrong way", "idea": "mc.turn_around()",
        "text": "The gold block is behind you. Turn around first.",
        "map": ["#.#", "#^#", "#.#", "#G#"],
        "solution": "mc.turn_around()\nmc.walk_forward(2)",
        "hint": "mc.turn_around() makes your player look the other way. After that, forward is down the picture.",
    },
    {
        "id": "pond", "title": "Around the pond", "idea": "for loop",
        "text": "Walk around the pond. You walk and turn three times, so let a loop repeat it.",
        "map": ["....", ".~~.", ".~~.", "^##G"],
        "max_lines": 4,
        "solution": "for side in range(3):\n    mc.walk_forward(3)\n    mc.turn_right()",
        "hint": "Write for side in range(3): and put the two commands under it, each with 4 spaces in front.",
    },
    {
        "id": "stairs", "title": "Up the stairs", "idea": "a loop with four commands",
        "text": "Every stair is the same four commands. Write them once and repeat them.",
        "size": (5, 5), "start": (0, 4, "^"), "max_lines": 6,
        "solution": "for stair in range(4):\n    mc.walk_forward(1)\n    mc.turn_right()\n    mc.walk_forward(1)\n    mc.turn_left()",
        "hint": "One stair is: walk 1, turn right, walk 1, turn left. Count the stairs to know the number for range.",
    },
    {
        "id": "spiral", "title": "Longer and longer", "idea": "the loop variable is a number",
        "text": "Each stretch is one square longer than the last. Use the loop variable as the number of steps.",
        "size": (5, 5), "start": (2, 2, "^"), "max_lines": 4,
        "solution": "for step in range(1, 5):\n    mc.walk_forward(step)\n    mc.turn_right()",
        "hint": "range(1, 5) counts 1, 2, 3, 4. Inside the loop, mc.walk_forward(step) walks that many squares.",
    },
    {
        "id": "growing-stairs", "title": "Stairs that grow", "idea": "use the loop variable twice",
        "text": "Every stair is bigger than the one before: 1 square, then 2, then 3.",
        "size": (7, 7), "start": (0, 6, "^"), "max_lines": 6,
        "solution": "for size in range(1, 4):\n    mc.walk_forward(size)\n    mc.turn_right()\n    mc.walk_forward(size)\n    mc.turn_left()",
        "hint": "range(1, 4) counts 1, 2, 3. Use the loop variable for both walks of a stair.",
    },
    {
        "id": "inward", "title": "Into the middle", "idea": "range can count down",
        "text": "This time each stretch is one square shorter than the last: 4, 3, 2, 1.",
        "size": (5, 5), "start": (0, 4, "^"), "max_lines": 4,
        "solution": "for step in range(4, 0, -1):\n    mc.walk_forward(step)\n    mc.turn_right()",
        "hint": "range(4, 0, -1) counts 4, 3, 2, 1. The third number, -1, means: one less every round.",
    },
    {
        "id": "snake", "title": "The long hallway", "idea": "find the part that repeats",
        "text": "The hallway winds back and forth. Find the part that happens twice.",
        "size": (9, 5), "start": (0, 4, "^"), "max_lines": 10,
        "solution": (
            "for lap in range(2):\n    mc.walk_forward(4)\n    mc.turn_right()\n    mc.walk_forward(2)\n    mc.turn_right()\n"
            "    mc.walk_forward(4)\n    mc.turn_left()\n    mc.walk_forward(2)\n    mc.turn_left()"
        ),
        "hint": "Up 4, across 2, down 4, across 2: after that you look up again and the same thing starts over.",
    },
    {
        "id": "landings", "title": "Stairs with landings", "idea": "a loop inside a loop",
        "text": "Two stairs, then a flat part, and all of that twice. A loop can stand inside another loop.",
        "size": (9, 5), "start": (0, 4, "^"), "max_lines": 10,
        "solution": (
            "for part in range(2):\n    for stair in range(2):\n        mc.walk_forward(1)\n        mc.turn_right()\n"
            "        mc.walk_forward(1)\n        mc.turn_left()\n    mc.turn_right()\n    mc.walk_forward(2)\n    mc.turn_left()"
        ),
        "hint": "The inner loop makes 2 stairs and is indented by 8 spaces. The flat part comes after it, indented by 4 spaces, so it belongs to the outer loop only.",
    },
    {
        "id": "big-spiral", "title": "The big spiral", "idea": "let the loop do the counting",
        "text": "A long way out of the middle, turning left this time. It still fits in three lines.",
        "size": (6, 6), "start": (2, 3, "^"), "max_lines": 4,
        "solution": "for step in range(1, 6):\n    mc.walk_forward(step)\n    mc.turn_left()",
        "hint": "Count the squares of each stretch: 1, 2, 3, 4, 5. Which range counts like that?",
    },
]

DIRECTIONS = {"^": 0, ">": 1, "v": 2, "<": 3}
MOVES = [(0, -1), (1, 0), (0, 1), (-1, 0)]


class PretendWalker:
    """Stands in for ``mc`` on a map: remembers every square the player enters."""

    def __init__(self, x: int, y: int, direction: int) -> None:
        self.x, self.y, self.direction = x, y, direction
        self.path = [(x, y)]

    def walk_forward(self, blocks: int = 1) -> None:
        for _ in range(int(blocks)):
            self.x += MOVES[self.direction][0]
            self.y += MOVES[self.direction][1]
            self.path.append((self.x, self.y))

    def turn_right(self, degrees: int = 90) -> None:
        self.direction = (self.direction + degrees // 90) % 4

    def turn_left(self, degrees: int = 90) -> None:
        self.direction = (self.direction - degrees // 90) % 4

    def turn_around(self) -> None:
        self.direction = (self.direction + 2) % 4


def count_lines(code: str) -> int:
    return sum(1 for line in code.split("\n") if line.strip() and not line.strip().startswith(("#", "from ")))


def solve_level(level: dict[str, Any]) -> dict[str, Any]:
    label = level["id"]
    if "map" in level:
        rows = [list(row) for row in level["map"]]
        (x, y, facing), = [(x, y, cell) for y, row in enumerate(rows) for x, cell in enumerate(row) if cell in DIRECTIONS]
        rows[y][x] = "."
    else:
        (width, height), (x, y, facing) = level["size"], level["start"]
        rows = [["#"] * width for _ in range(height)]
    walker = PretendWalker(x, y, DIRECTIONS[facing])
    exec(compile(level["solution"], label, "exec"), {"mc": walker})
    if "map" not in level:
        for px, py in walker.path:
            if not (0 <= px < len(rows[0]) and 0 <= py < len(rows)):
                raise ValueError(f"{label}: the solution leaves the map at {px}, {py}")
            rows[py][px] = "."
        rows[walker.y][walker.x] = "G"
    for px, py in walker.path:
        if not (0 <= px < len(rows[0]) and 0 <= py < len(rows)) or rows[py][px] in "#~":
            raise ValueError(f"{label}: the solution walks into something at {px}, {py}")
    if rows[walker.y][walker.x] != "G":
        raise ValueError(f"{label}: the solution does not end on the gold block")
    if (walker.x, walker.y) in walker.path[:-1]:
        raise ValueError(f"{label}: the path crosses the gold block before the end")
    lines = count_lines(level["solution"])
    if lines > level.get("max_lines", lines):
        raise ValueError(f"{label}: the solution has {lines} lines, more than max_lines")
    return {
        "id": level["id"], "title": level["title"], "idea": level["idea"], "text": level["text"],
        "map": ["".join(row) for row in rows],
        "start": {"x": x, "y": y, "direction": DIRECTIONS[facing]},
        "max_lines": level.get("max_lines", 0),
        "best": lines,
        "hint": level["hint"],
    }


# --------------------------------------------------------------------------
# Be the computer
# --------------------------------------------------------------------------

TRACES: list[dict[str, Any]] = [
    {
        "id": "counter", "title": "A number changes", "idea": "a variable keeps its newest value",
        "numbers": V("a b", (3, 4), (5, 2), (2, 6)),
        "code": """
            count = {a}
            count = count + {b}
            count = count * 2
            mc.chat("count is", count)
        """,
    },
    {
        "id": "order", "title": "The order matters", "idea": "lines run from top to bottom",
        "numbers": V("a b", (2, 7), (5, 3), (4, 9)),
        "code": """
            first = {a}
            second = {b}
            first = second
            second = first + 1
            mc.chat(first, second)
        """,
    },
    {
        "id": "add-up", "title": "A loop adds up", "idea": "for loop with a total",
        "numbers": V("n", (4,), (5,), (3,)),
        "code": """
            total = 0
            for step in range(1, {n}):
                total = total + step
            mc.chat("total", total)
        """,
    },
    {
        "id": "if-else", "title": "This way or that way", "idea": "if and else",
        "numbers": V("a b", (3, 4), (5, 4), (4, 4)),
        "code": """
            logs = {a}
            if logs >= {b}:
                planks = logs * 4
            else:
                planks = 0
            mc.chat("planks", planks)
        """,
    },
    {
        "id": "count-big", "title": "Count the big ones", "idea": "an if inside a loop",
        "numbers": V("x y z t", (2, 7, 5, 4), (6, 1, 3, 2), (4, 8, 9, 8)),
        "code": """
            found = 0
            for size in [{x}, {y}, {z}]:
                if size > {t}:
                    found = found + 1
            mc.chat("found", found)
        """,
    },
    {
        "id": "while", "title": "As long as there are blocks", "idea": "while loop",
        "numbers": V("a b", (7, 3), (9, 4), (8, 3)),
        "code": """
            blocks = {a}
            rounds = 0
            while blocks >= {b}:
                blocks = blocks - {b}
                rounds = rounds + 1
            mc.chat(rounds, "rounds,", blocks, "left")
        """,
    },
    {
        "id": "nested", "title": "A loop inside a loop", "idea": "nested loops",
        "numbers": V("r c", (2, 2), (3, 2), (2, 3)),
        "code": """
            count = 0
            for row in range({r}):
                for column in range({c}):
                    count = count + 1
            mc.chat(count)
        """,
    },
    {
        "id": "elif", "title": "Three ways to go", "idea": "if, elif, else",
        "numbers": V("t", (4,), (9,), (15,)),
        "code": """
            hour = {t}
            if hour < 6:
                word = "night"
            elif hour < 12:
                word = "morning"
            else:
                word = "day"
            mc.chat("It is", word)
        """,
    },
    {
        "id": "swap", "title": "Swap two values", "idea": "a helper variable",
        "numbers": V("a b", (3, 8), (6, 1), (5, 9)),
        "code": """
            left = {a}
            right = {b}
            keep = left
            left = right
            right = keep
            mc.chat(left, right)
        """,
    },
    {
        "id": "glue", "title": "Text grows", "idea": "+ glues text together",
        "numbers": V("s n", ("ha", 2), ("la", 3), ("go", 2)),
        "code": """
            word = "{s}"
            for turn in range({n}):
                word = word + "{s}"
            mc.chat(word)
        """,
    },
    {
        "id": "even", "title": "Count the even numbers", "idea": "% gives the rest of a division",
        "numbers": V("a", (3,), (4,), (7,)),
        "code": """
            evens = 0
            for number in range({a}, {a + 3}):
                if number % 2 == 0:
                    evens = evens + 1
            mc.chat("evens", evens)
        """,
    },
    {
        "id": "biggest", "title": "Find the biggest", "idea": "remember the best one so far",
        "numbers": V("x y z", (3, 8, 5), (6, 2, 9), (4, 7, 7)),
        "code": """
            best = 0
            for size in [{x}, {y}, {z}]:
                if size > best:
                    best = size
            mc.chat("biggest", best)
        """,
    },
    {
        "id": "join", "title": "Text and numbers", "idea": "str( ) turns a number into text",
        "numbers": V("s n", ("Steve", 3), ("Alex", 7), ("Robin", 5)),
        "code": """
            name = "{s}"
            level = {n}
            label = name + " level " + str(level)
            level = level + 1
            label = label + "!"
            mc.chat(label)
        """,
    },
    {
        "id": "repeat-text", "title": "Text times a number", "idea": "* repeats a text",
        "numbers": V("n s", (2, "door"), (3, "gap"), (1, "gate")),
        "code": """
            wall = "#" * {n}
            row = wall + "{s}" + wall
            size = len(row)
            mc.chat(row, size)
        """,
    },
    {
        "id": "list", "title": "A list of blocks", "idea": "lists: [0], [-1], append and len",
        "numbers": V("a b", ("glass", "dirt"), ("sand", "wool"), ("clay", "ice")),
        "code": """
            blocks = ["stone", "{a}"]
            blocks.append("{b}")
            first = blocks[0]
            last = blocks[-1]
            count = len(blocks)
            mc.chat(first, last, count)
        """,
    },
    {
        "id": "list-grow", "title": "A loop fills a list", "idea": "append in a loop",
        "numbers": V("n m", (3, 2), (3, 5), (4, 3)),
        "code": """
            heights = []
            for step in range({n}):
                heights.append(step * {m})
            mc.chat(heights)
        """,
    },
    {
        "id": "stacks", "title": "Stacks of 64", "idea": "// divides and drops the rest, % is the rest",
        "numbers": V("a", (130,), (200,), (75,)),
        "code": """
            blocks = {a}
            stacks = blocks // 64
            rest = blocks % 64
            mc.chat(stacks, "stacks and", rest)
        """,
    },
    {
        "id": "logic", "title": "Two tests at once", "idea": "and, or, not",
        "numbers": V("h r", (70, False), (5, False), (70, True)),
        "code": """
            height = {h}
            raining = {r}
            if height > 60 and not raining:
                mc.chat("build the tower")
            if height < 10 or raining:
                mc.chat("go inside")
        """,
    },
    {
        "id": "break", "title": "Stop the loop early", "idea": "break leaves the loop",
        "numbers": V("a m", (7, 5), (10, 4), (5, 3)),
        "code": """
            found = 0
            for number in range({a}, 20):
                if number % {m} == 0:
                    found = number
                    break
            mc.chat("found", found)
        """,
    },
    {
        "id": "grid", "title": "Rows and columns", "idea": "nested loops with a counter",
        "numbers": V("r c", (2, 2), (2, 3), (3, 2)),
        "code": """
            placed = 0
            for row in range({r}):
                for column in range({c}):
                    placed = placed + 1
            mc.chat("blocks", placed)
        """,
    },
    {
        "id": "function", "title": "A function gives back a value", "idea": "def and return",
        "numbers": V("a", (3,), (5,), (4,)),
        "code": """
            def double(number):
                return number * 2

            small = double({a})
            big = double(small)
            mc.chat(small, big)
        """,
    },
    {
        "id": "function-if", "title": "A function that decides", "idea": "return ends the function",
        "numbers": V("x y z", (3, 8, 5), (6, 2, 9), (4, 7, 1)),
        "code": """
            def bigger(a, b):
                if a > b:
                    return a
                return b

            best = bigger({x}, {y})
            best = bigger(best, {z})
            mc.chat("best", best)
        """,
    },
]


def show(value: Any) -> str:
    """A value the way a child would type it: 5, True, "night"."""

    return json.dumps(value) if isinstance(value, str) else str(value)


def run_trace(code: str) -> list[dict[str, Any]]:
    """Run a program and note, for every line, what it changed and said."""

    steps: list[dict[str, Any]] = []
    said: list[str] = []

    class Chat:
        @staticmethod
        def chat(*parts: Any) -> None:
            said.append(" ".join(str(part) for part in parts))

    world: dict[str, Any] = {"mc": Chat()}
    state: dict[str, Any] = {"line": None, "before": {}, "frame": None}

    def variables() -> dict[str, Any]:
        """The variables Python has now: the program's own, and inside a function also the function's."""

        frame = state["frame"]
        names = dict(world)
        if frame is not None and frame.f_code.co_name != "<module>":
            names.update(frame.f_locals)
        return {
            name: copy.deepcopy(value) for name, value in names.items()
            if name != "mc" and not name.startswith("_") and isinstance(value, (bool, int, str, list))
        }

    def close(next_line: int | None, jump: str = "") -> None:
        if state["line"] is None:
            return
        now = variables()
        sets = {
            name: show(value) for name, value in now.items()
            if name not in state["before"] or state["before"][name] != value
            or type(state["before"][name]) is not type(value)
        }
        step: dict[str, Any] = {"line": state["line"], "sets": sets, "says": list(said), "next": next_line}
        drops = sorted(name for name in state["before"] if name not in now)
        if drops:
            step["drops"] = drops  # a function is over: Python forgets its variables
        if jump:
            step["jump"] = jump    # "call": into a function, "return": back to the line that called it
        steps.append(step)
        said.clear()
        state["before"] = now

    def tracer(frame: Any, event: str, _argument: Any) -> Any:
        if frame.f_code.co_filename != "<trace>":
            return None
        if event == "line":
            called = state["frame"] is not None and frame is not state["frame"] and frame.f_back is state["frame"]
            state["frame"] = frame     # first, so a function's values count as set by the calling line
            close(frame.f_lineno, "call" if called else "")
            state["line"] = frame.f_lineno
        elif event == "return" and frame.f_code.co_name != "<module>":
            # Back to the calling line: what it stores now belongs to that line again.
            close(frame.f_back.f_lineno, "return")
            state["line"] = frame.f_back.f_lineno
            state["frame"] = frame.f_back
        return tracer

    compiled = compile(code, "<trace>", "exec")
    sys.settrace(tracer)
    try:
        exec(compiled, world)
    finally:
        sys.settrace(None)
    close(None)
    return steps


def solve_trace(exercise: dict[str, Any]) -> dict[str, Any]:
    versions = []
    for values in exercise["numbers"]:
        lines = program(exercise["code"], values)
        steps = []
        for step in run_trace("\n".join(lines)):
            text = lines[step["line"] - 1].strip()
            item: dict[str, Any] = {"line": step["line"] + OFFSET, "sets": step["sets"], "says": step["says"]}
            if text.startswith(("if ", "elif ", "while ")):
                item["test"] = text.split(" ", 1)[1].rstrip(":")
                item["inside"] = step["next"] == step["line"] + 1
            elif text.startswith("for ") and not step["sets"]:
                item["ends"] = True  # the loop has no value left and is over
            if step.get("drops"):
                item["drops"] = step["drops"]
            if step.get("jump"):
                item["jump"] = step["next"] + OFFSET  # asked: which line runs next?
            steps.append(item)
        asked = sum(len(step["sets"]) + len(step["says"]) + ("test" in step) + ("jump" in step) for step in steps)
        if not 3 <= asked <= 22:
            raise ValueError(f"{exercise['id']} {values}: {asked} questions is too few or too many")
        versions.append({"code": IMPORT + "\n".join(lines), "steps": steps})
    if len({json.dumps(version["steps"], sort_keys=True) for version in versions}) != len(versions):
        raise ValueError(f"{exercise['id']}: two number sets run the same way")
    return {"id": exercise["id"], "title": exercise["title"], "idea": exercise["idea"], "versions": versions}


def render() -> str:
    data = {
        "bugs": [solve_bug(exercise) for exercise in BUGS],
        "blanks": [solve_blank(exercise) for exercise in BLANKS],
        "walk": [solve_level(level) for level in LEVELS],
        "trace": [solve_trace(exercise) for exercise in TRACES],
    }
    return (
        "// Generated by scripts/make_code_practice.py. Do not edit by hand.\n"
        "window.CODE_PRACTICE = " + json.dumps(data, separators=(",", ":")) + ";\n"
    )


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(), encoding="utf-8")
    print(
        f"Wrote {len(BUGS)} broken builds, {len(BLANKS)} programs to finish, {len(LEVELS)} maps "
        f"and {len(TRACES)} programs to follow to {OUTPUT.relative_to(ROOT)}"
    )


if __name__ == "__main__":
    main()
