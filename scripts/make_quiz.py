"""Generate the questions for the "Speed quiz" page.

Most questions show a small program. This script runs each program and takes
the right answer from what it really prints, so the quiz cannot teach a wrong
answer. Only the wrong choices and the explanations are written by hand.

Run it after changing a question::

    uv run python scripts/make_quiz.py
"""

from __future__ import annotations

import ast
import contextlib
import io
import json
import re
import sys
import textwrap
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "assets" / "quiz" / "questions.js"

TOPICS = {
    "basics": "Variables and maths",
    "if": "if, and, or, not",
    "loops": "for and while",
    "lists": "Lists",
    "functions": "Functions",
    "errors": "Red error messages",
    "minecraft": "Minecraft Remote",
    "write": "Write the code (no timer)",
}

PRINTS = "What does this print?"
LINES = "How many lines does this print?"
ERROR = "Which error does this give?"


def q(
    topic: str,
    code: str,
    wrong: list[str],
    why: str,
    ask: str = PRINTS,
    answer: str | None = None,
    params: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """One question. With ``params`` it is a template with several sets of values.

    ``code``, ``wrong``, ``why`` and ``answer`` may hold ``{...}`` with a
    value name or a small calculation, such as ``{a}`` or ``{a + b}``. Each
    set in ``params`` makes one version of the question, so a question that
    comes back can use new numbers.
    """

    return {"topic": topic, "code": code, "wrong": wrong, "why": why, "ask": ask, "answer": answer, "params": params or [{}]}


def P(names: str, *rows: tuple[Any, ...]) -> list[dict[str, Any]]:
    """Short way to write value sets: P("a b", (5, 2), (8, 3))."""

    keys = names.split()
    return [dict(zip(keys, row, strict=True)) for row in rows]


TOOLS = P("x y z", ("axe", "pickaxe", "shovel"), ("sword", "bow", "shield"), ("bread", "apple", "carrot"))

QUESTIONS: list[dict[str, Any]] = [
    # --- Variables and maths -------------------------------------------------
    q("basics", "x = {a}\nx = x + {b}\nprint(x)", ["{a}", "{a}{b}", "x + {b}"],
      "x starts as {a}. Then Python works out {a} + {b} and puts {a + b} back into x.",
      params=P("a b", (5, 2), (8, 3), (4, 6))),
    q("basics", "print({a} // {b})", ["{a / b}", "{a // b + 1}", "{a % b}"],
      "// divides and throws away the part after the point. {a} / {b} is {a / b}, so {a} // {b} is {a // b}.",
      params=P("a b", (7, 2), (9, 2), (14, 4))),
    q("basics", "print({a} % {b})", ["{a // b}", "{a / b}", "0"],
      "% gives the rest after dividing. {b} fits into {a} {a // b} times, and {a % b} is left over.",
      params=P("a b", (7, 2), (9, 4), (14, 4))),
    q("basics", 'print("{a}" + "{b}")', ["{a + b}", "{a} + {b}", "{a * b}"],
      'With quotes these are texts, not numbers. + sticks texts together: "{a}{b}".',
      params=P("a b", (3, 4), (2, 5), (6, 1))),
    q("basics", "print({a} + {b} * {c})", ["{(a + b) * c}", "{a * b * c}", "{a + b + c}"],
      "Times comes before plus, like in maths: {b} * {c} = {b * c}, then {a} + {b * c} = {a + b * c}.",
      params=P("a b c", (2, 3, 4), (1, 2, 5), (4, 2, 3))),
    q("basics", 'name = "{n}"\nprint("Hi", name)', ["Hi name", "Hi{n}", "Hi, name"],
      "name has no quotes, so Python uses what is in the variable. print puts a space between the two.",
      params=P("n", ("Alex",), ("Sam",), ("Mia",))),
    q("basics", 'print(int("{a}") + {b})', ["{a}{b}", "{a} {b}", "{a}"],
      'int("{a}") turns the text "{a}" into the number {a}. Then {a} + {b} = {a + b}.',
      params=P("a b", (5, 1), (7, 2), (3, 4))),
    q("basics", "logs = {a}\nlogs = logs * {b}\nlogs = logs - {c}\nprint(logs)", ["{a * b}", "{a}", "{a * b + c}"],
      "{a} times {b} is {a * b}, then {a * b} minus {c} is {a * b - c}. Each line changes the same box.",
      params=P("a b c", (3, 2, 1), (4, 3, 2), (5, 2, 4))),
    q("basics", 'print(len("{w}"))', ["1", "{len(w) - 1}", "{len(w) + 1}"],
      "len counts the letters of a text. {w} has {len(w)}.",
      params=P("w", ("stone",), ("planks",), ("dirt",))),
    q("basics", "print({a} / {b})", ["{a // b}", "{a // b + 1}", "{a * b}"],
      "A single / always gives a decimal number: {a} / {b} = {a / b}.",
      params=P("a b", (10, 4), (9, 2), (7, 2))),
    q("basics", "a = {x}\nb = a\na = {y}\nprint(b)", ["{y}", "a", "{x + y}"],
      "b got a copy of the value {x}. Changing a later does not change b.",
      params=P("x y", (2, 9), (4, 7), (6, 1))),

    q("basics", "x = {a}\ny = {b}\nprint(x * y)", ["{a + b}", "{a}{b}", "x * y"],
      "x is {a} and y is {b}. * means times: {a} * {b} = {a * b}.",
      params=P("a b", (3, 4), (2, 6), (5, 3))),
    q("basics", "apples = {a}\napples = apples - {b}\nprint(apples)", ["{a}", "{a + b}", "{b}"],
      "{a} minus {b} is {a - b}. The new value replaces the old one.",
      params=P("a b", (8, 3), (10, 4), (6, 5))),
    q("basics", 'word = "{t}"\nprint(word * 2)', ["{t}", "{t} 2", "{t}2"],
      'A text times 2 repeats the text: "{t}{t}".',
      params=P("t", ("ha",), ("go",), ("la",))),
    q("basics", "print(2 ** {a})", ["{2 * a}", "2{a}", "{a * a + 1}"],
      "** means to the power of. 2 multiplied by itself {a} times is {2 ** a}.",
      params=P("a", (3,), (4,), (5,))),
    q("basics", 'a = "{x}"\nb = "{y}"\nprint(a + b)', ["{y}{x}", "a + b", "{x} {y}"],
      "+ sticks two texts together, with nothing in between.",
      params=P("x y", ("sun", "flower"), ("cob", "web"), ("red", "stone"))),
    q("basics", "x = {a}\nx = x * x\nprint(x)", ["{a * 2}", "{a}{a}", "{a}"],
      "x * x is {a} * {a} = {a * a}.",
      params=P("a", (3,), (4,), (5,))),

    # --- if, and, or, not ----------------------------------------------------
    q("if", 'x = {a}\nif x > {b}:\n    print("big")\nelse:\n    print("small")', ["{other}", "x", "{a}"],
      "{a} > {b} is {a > b}, so the {part} part runs.",
      params=P("a b other part", (7, 5, "small", "first"), (3, 5, "big", "else"), (9, 4, "small", "first"))),
    q("if", 'x = {a}\nif x > 5:\n    print("A")\nelif x == 5:\n    print("B")\nelse:\n    print("C")', ["{o1}", "{o2}", "A B"],
      "{w}",
      params=P("a o1 o2 w",
               (5, "A", "C", "5 > 5 is False. Then Python checks the elif: 5 == 5 is True, so it prints B and skips the else."),
               (8, "B", "C", "8 > 5 is True, so it prints A. The elif and the else are skipped."),
               (2, "A", "B", "2 > 5 is False and 2 == 5 is False too, so only the else part runs."))),
    q("if", "print({a} != {b})", ["{not a != b}", "0", "{a}"],
      "!= means not equal. Is {a} different from {b}? That is {a != b}.",
      params=P("a b", (4, 4), (4, 7), (6, 6))),
    q("if", "print({a} > {b} and {c} > {d})", ["{not (a > b and c > d)}", "{a}", "{c}"],
      "and needs both sides to be True. {a} > {b} is {a > b}, and {c} > {d} is {c > d}.",
      params=P("a b c d", (5, 3, 2, 4), (5, 3, 6, 4), (1, 3, 6, 4))),
    q("if", "print({a} > {b} or {c} > {d})", ["{not (a > b or c > d)}", "{b}", "{d}"],
      "or is happy when at least one side is True. {a} > {b} is {a > b}, and {c} > {d} is {c > d}.",
      params=P("a b c d", (5, 3, 2, 4), (1, 3, 2, 4), (1, 3, 6, 4))),
    q("if", "print(not {a} > {b})", ["{a > b}", "{b}", "{a}"],
      "{a} > {b} is {a > b}. not turns it around: {not a > b}.",
      params=P("a b", (5, 3), (2, 6), (7, 1))),
    q("if", "food = {a}\nis_hungry = food < 6\nprint(is_hungry)", ["{not a < 6}", "{a}", "6"],
      "{a} < 6 is {a < 6}. A variable can hold True or False, just like a number.",
      params=P("a", (4,), (9,), (2,))),
    q("if", 'x = {a}\nif x % 2 == 0:\n    print("even")\nelse:\n    print("odd")', ["{other}", "{a // 2}", "{a % 2}"],
      "{a} % 2 is the rest after dividing by 2: that is {a % 2}. So the other word is wrong.",
      params=P("a other", (10, "odd"), (7, "even"), (12, "odd"))),
    q("if", 'has_axe = {h}\nlogs = {a}\nif has_axe and logs >= 3:\n    print("build")\nelse:\n    print("chop")', ["{other}", "{h}", "{a}"],
      "has_axe is {h}, and {a} >= 3 is {a >= 3}. and needs both to be True, so the {part} part runs.",
      params=P("h a other part", (True, 2, "build", "else"), (True, 5, "chop", "first"), (False, 4, "build", "else"))),
    q("if", 'x = {a}\nif x > 1:\n    print("A")\nif x > 2:\n    print("B")', ["{o1}", "{o2}", "3"], "{w}", ask=LINES,
      params=P("a o1 o2 w",
               (3, "1", "0", "These are two separate ifs (no elif), and both are True. So both lines print."),
               (2, "2", "0", "These are two separate ifs. 2 > 1 is True, but 2 > 2 is False. Only A prints."),
               (1, "1", "2", "These are two separate ifs. 1 > 1 is False and 1 > 2 is False. Nothing prints."))),

    q("if", 'age = {a}\nif age >= 10:\n    print("yes")\nelse:\n    print("no")', ["{other}", "age", "True"],
      ">= means bigger or equal. {a} >= 10 is {a >= 10}.",
      params=P("a other", (10, "no"), (9, "yes"), (12, "no"))),
    q("if", "print({a} == {b})", ["{not a == b}", "{a}", "0"],
      "== asks: are both sides equal? {a} == {b} is {a == b}.",
      params=P("a b", (3, 3), (3, 5), (7, 7))),
    q("if", 'x = {a}\nif x > 3:\n    print("A")\nprint("B")', ["{o1}", "{o2}", "3"], "{w}", ask=LINES,
      params=P("a o1 o2 w",
               (5, "1", "0", "5 > 3 is True, so A prints. The B line is not moved in, so it always runs. Two lines."),
               (1, "2", "0", "1 > 3 is False, so A does not print. The B line is not moved in, so it always runs. One line."),
               (4, "1", "0", "4 > 3 is True, so A prints. The B line is not moved in, so it always runs. Two lines."))),
    q("if", 'block = "{b}"\nif block == "stone" or block == "dirt":\n    print("dig")\nelse:\n    print("leave")', ["{other}", "{b}", "True"],
      "The block is {b}. or needs only one of the two sides to be True.",
      params=P("b other", ("stone", "leave"), ("sand", "dig"), ("dirt", "leave"))),
    q("if", "x = {a}\nprint(x > 2 and x < 8)", ["{not (a > 2 and a < 8)}", "{a}", "2"],
      "Both must be True: {a} > 2 is {a > 2}, and {a} < 8 is {a < 8}.",
      params=P("a", (5,), (9,), (1,))),

    # --- for and while -------------------------------------------------------
    q("loops", "total = 0\nfor i in range({n}):\n    total = total + i\nprint(total)", ["{n}", "{sum(range(n + 1))}", "{n - 1}"],
      "range({n}) counts {seq(range(n))}. Added together: {plus(range(n))} = {sum(range(n))}.",
      params=P("n", (4,), (5,), (6,))),
    q("loops", "count = 0\nfor i in range({a}, {b}):\n    count = count + 1\nprint(count)", ["{b}", "{b - a + 1}", "{b - a - 1}"],
      "range({a}, {b}) counts {seq(range(a, b))}. It stops before {b}. That is {b - a} rounds.",
      params=P("a b", (2, 6), (3, 8), (4, 7))),
    q("loops", "for i in range({n}):\n    print(i)", ["{lines(range(1, n + 1))}", "{lines(range(n + 1))}", "{n}"],
      "range({n}) starts at 0 and stops before {n}: {seq(range(n))}.",
      params=P("n", (3,), (2,), (4,))),
    q("loops", 'for step in range({a}, {b}, {s}):\n    print("Hi")', ["{b}", "{b - a}", "{len(range(a, b, s)) + 1}"],
      "The third number is the step size: {seq(range(a, b, s))}. That is {len(range(a, b, s))} rounds.", ask=LINES,
      params=P("a b s", (1, 8, 2), (2, 11, 3), (1, 10, 4))),
    q("loops", "count = 0\nfor row in range({a}):\n    for column in range({b}):\n        count = count + 1\nprint(count)", ["{a + b}", "{a}", "{b}"],
      "For each of the {a} rows, the inner loop runs {b} times. {a} * {b} = {a * b}.",
      params=P("a b", (3, 4), (2, 5), (3, 5))),
    q("loops", "step = 1\nwhile step < {n}:\n    step = step * 2\nprint(step)", ["{r // 2}", "{n}", "{n - 1}"],
      "step goes {way}. At {r // 2} the loop runs once more, because {r // 2} < {n}.",
      params=P("n r way", (20, 32, "1, 2, 4, 8, 16, 32"), (10, 16, "1, 2, 4, 8, 16"), (40, 64, "1, 2, 4, 8, 16, 32, 64"))),
    q("loops", "x = {a}\nwhile x > 0:\n    x = x - {b}\nprint(x)", ["0", "{r + b}", "{-b}"],
      "x goes {way}. At {r + b} the loop still runs, because {r + b} > 0.",
      params=P("a b r way", (10, 3, -2, "10, 7, 4, 1, -2"), (7, 2, -1, "7, 5, 3, 1, -1"), (9, 4, -3, "9, 5, 1, -3"))),
    q("loops", "for i in range(10):\n    if i == {k}:\n        break\nprint(i)", ["10", "9", "{k - 1}"],
      "break leaves the loop at once. That happens when i is {k}.",
      params=P("k", (3,), (5,), (7,))),
    q("loops", 'word = ""\nfor i in range({n}):\n    word = word + "{t}"\nprint(word)', ["{t}", "{t}{n}", "{t * (n - 1)}"],
      'Each round sticks one more "{t}" on the end. {n} rounds: {t * n}.',
      params=P("n t", (3, "ab"), (4, "z"), (3, "hi"))),
    q("loops", 'for i in range({n}):\n    print("A")\nprint("B")', ["{n}", "{n * 2}", "1"],
      'print("B") is not moved in, so it is outside the loop and runs once. {n} times A, then one B.', ask=LINES,
      params=P("n", (2,), (3,), (4,))),
    q("loops", "for i in range({a}, {b}):\n    print(i)", ["{b}", "{b - a - 1}", "{b - a + 1}"],
      "range({a}, {b}) counts {seq(range(a, b))}. That is {b - a} numbers.", ask=LINES,
      params=P("a b", (-2, 3), (-3, 2), (-2, 4))),

    q("loops", 'for i in range({n}):\n    print("Hi")', ["{n - 1}", "{n + 1}", "1"],
      "range({n}) repeats {n} times.", ask=LINES,
      params=P("n", (3,), (5,), (4,))),
    q("loops", "x = 1\nfor i in range({n}):\n    x = x * 2\nprint(x)", ["{2 * n}", "{n}", "{2 ** n + 2}"],
      "x doubles {n} times: {way}.",
      params=P("n way", (3, "1, 2, 4, 8"), (4, "1, 2, 4, 8, 16"), (5, "1, 2, 4, 8, 16, 32"))),
    q("loops", "count = 0\nwhile count < {n}:\n    count = count + 1\nprint(count)", ["{n - 1}", "{n + 1}", "0"],
      "The loop stops as soon as count < {n} is False. That is when count is {n}.",
      params=P("n", (5,), (3,), (8,))),
    q("loops", "for i in range({n}):\n    if i % 2 == 0:\n        print(i)", ["{n}", "{n // 2}", "{n - 1}"],
      "Only the even numbers are printed: {seq(range(0, n, 2))}.", ask=LINES,
      params=P("n", (5,), (7,), (9,))),
    q("loops", "for i in range({a}, {b}):\n    last = i\nprint(last)", ["{b}", "{a}", "{b - a}"],
      "range({a}, {b}) stops before {b}. The last number is {b - 1}.",
      params=P("a b", (2, 6), (3, 9), (4, 7))),

    # --- Lists ---------------------------------------------------------------
    q("lists", 'tools = ["{x}", "{y}", "{z}"]\nprint(tools[0])', ["{y}", "{z}", "tools"],
      "Lists count from 0. tools[0] is the first thing.", params=TOOLS),
    q("lists", 'tools = ["{x}", "{y}", "{z}"]\nprint(tools[1])', ["{x}", "{z}", "1"],
      "Lists count from 0, so [1] is the second thing.", params=TOOLS),
    q("lists", "tools = {lit(l)}\nprint(len(tools))", ["{len(l) - 1}", "{len(l) + 1}", "0"],
      "len counts the things in the list: there are {len(l)}.",
      params=P("l", (["axe", "pickaxe", "shovel"],), (["sword", "bow", "shield", "torch"],), (["bread", "apple"],))),
    q("lists", 'tools = {lit(l)}\ntools.append("hoe")\nprint(len(tools))', ["{len(l)}", "{len(l) + 2}", "hoe"],
      "append adds one thing to the end. {len(l)} things become {len(l) + 1}.",
      params=P("l", (["axe", "pickaxe"],), (["sword", "bow", "shield"],), (["bread"],))),
    q("lists", 'tools = ["{x}", "{y}", "{z}"]\nprint(tools[-1])', ["{x}", "{y}", "-1"],
      "A negative number counts from the end. [-1] is the last thing.", params=TOOLS),
    q("lists", 'tools = ["{x}", "{y}", "{z}"]\nprint("{t}" in tools)', ["{t not in (x, y, z)}", "{t}", "0"],
      'in asks: is it in the list? Look for "{t}" in the list. The answer is {t in (x, y, z)}.',
      params=P("x y z t", ("axe", "pickaxe", "shovel", "hoe"), ("sword", "bow", "shield", "bow"), ("bread", "apple", "carrot", "cake"))),
    q("lists", "numbers = {lit(l)}\ntotal = 0\nfor number in numbers:\n    total = total + number\nprint(total)", ["{l[0]}", "{cat(l)}", "{l[-1]}"],
      "The loop takes each number in turn: {plus(l)} = {sum(l)}.",
      params=P("l", ([3, 1, 4],), ([2, 5, 1],), ([6, 2, 2],))),
    q("lists", "numbers = {lit(l)}\nprint(max(numbers))", ["{sorted(l)[1]}", "{min(l)}", "{sum(l)}"],
      "max gives the biggest thing in the list.",
      params=P("l", ([5, 2, 9],), ([3, 8, 4],), ([7, 1, 6],))),
    q("lists", "blocks = {lit(l)}\nfor block in blocks:\n    print(block)", ["1", "{len(l) + 1}", "{len(l) * 3 + 3}"],
      "The loop runs once for each thing in the list. {len(l)} things, {len(l)} lines.", ask=LINES,
      params=P("l", (["stone", "dirt"],), (["stone", "dirt", "sand"],), (["oak_log", "glass", "torch", "sand"],))),

    q("lists", "numbers = {lit(l)}\nprint(numbers[0] + numbers[1])", ["{l[0]}{l[1]}", "{sum(l)}", "{l[1]}"],
      "numbers[0] is {l[0]} and numbers[1] is {l[1]}. Together: {l[0] + l[1]}.",
      params=P("l", ([3, 1, 4],), ([2, 5, 1],), ([6, 2, 3],))),
    q("lists", 'tools = ["{x}", "{y}", "{z}"]\ntools[0] = "hoe"\nprint(tools[0])', ["{x}", "{y}", "tools"],
      "The first place in the list gets a new thing. {x} is gone.", params=TOOLS),
    q("lists", "numbers = []\nfor i in range({n}):\n    numbers.append(i)\nprint(len(numbers))", ["0", "{n - 1}", "{n + 1}"],
      "The list starts empty. Each round adds one number: {n} rounds, {n} things.",
      params=P("n", (3,), (4,), (5,))),
    q("lists", "numbers = {lit(l)}\nprint(min(numbers))", ["{sorted(l)[1]}", "{max(l)}", "{sum(l)}"],
      "min gives the smallest thing in the list.",
      params=P("l", ([5, 2, 9],), ([3, 8, 4],), ([7, 1, 6],))),
    q("lists", 'tools = ["{x}", "{y}", "{z}"]\nprint(len(tools[0]))', ["{len(x) + 1}", "1", "{len(x) + len(y)}"],
      'tools[0] is "{x}". len counts its letters: {len(x)}.', params=TOOLS),

    # --- Functions -----------------------------------------------------------
    q("functions", "def double(number):\n    return number * 2\n\nprint(double({a}))", ["{a}", "{a}2", "{a}{a}"],
      "The function gets {a}, works out {a} * 2 and gives back {a * 2}.",
      params=P("a", (4,), (6,), (9,))),
    q("functions", 'def greet(name):\n    return "Hi " + name\n\nprint(greet("{n}"))', ["Hi name", "greet", "{n}"],
      'name becomes "{n}" inside the function. The texts are stuck together.',
      params=P("n", ("Sam",), ("Kim",), ("Leo",))),
    q("functions", "def area(width, height):\n    return width * height\n\nprint(area({a}, {b}))", ["{a + b}", "{a}{b}", "{a * a * b}"],
      "width is {a} and height is {b}. {a} * {b} = {a * b}.",
      params=P("a b", (3, 4), (2, 6), (5, 3))),
    q("functions", "def add_one(number):\n    return number + 1\n\nprint(add_one(add_one({a})))", ["{a + 1}", "{a}", "{a}{a}"],
      "The inside call runs first and gives {a + 1}. Then add_one({a + 1}) gives {a + 2}.",
      params=P("a", (5,), (2,), (8,))),
    q("functions", "def is_big(number):\n    return number > 10\n\nprint(is_big({a}))", ["{not a > 10}", "{a}", "10"],
      "{a} > 10 is {a > 10}, and that is what the function gives back.",
      params=P("a", (7,), (15,), (3,))),
    q("functions", 'def say():\n    print("A")\n\n{calls}', ["{k - 1}", "{k + 1}", "0"],
      "Writing def only makes the command. It runs each time you call it: {k} times.", ask=LINES,
      params=P("k calls", (2, "say()\nsay()"), (3, "say()\nsay()\nsay()"), (4, "say()\nsay()\nsay()\nsay()"))),
    q("functions", "def grow(number):\n    number = number + 1\n    return number\n\nx = {a}\ngrow(x)\nprint(x)", ["{a + 1}", "None", "1"],
      "The function works on its own copy and gives back {a + 1}, but nobody keeps the {a + 1}. x is still {a}.",
      params=P("a", (5,), (8,), (3,))),
    q("functions", "def grow(number):\n    return number + 1\n\nx = {a}\nx = grow(x)\nprint(x)", ["{a}", "None", "1"],
      "This time the answer is put back into x, so x becomes {a + 1}.",
      params=P("a", (5,), (8,), (3,))),

    q("functions", "def add(a, b):\n    return a + b\n\nprint(add({x}, {y}))", ["{x}{y}", "{x * y}", "a + b"],
      "a becomes {x} and b becomes {y}. The function gives back {x} + {y} = {x + y}.",
      params=P("x y", (3, 4), (5, 1), (6, 3))),
    q("functions", 'def shout(word):\n    return word + "!"\n\nprint(shout("{t}"))', ["{t}", "word!", "shout"],
      'word becomes "{t}". The function sticks a ! on the end.',
      params=P("t", ("hi",), ("go",), ("wow",))),
    q("functions", "def half(number):\n    return number / 2\n\nx = half({a})\nprint(x + 1)", ["{a / 2}", "{a + 1}", "{a // 2}"],
      "half({a}) gives back {a / 2}. That is kept in x. Then x + 1 is {a / 2 + 1}.",
      params=P("a", (8,), (10,), (6,))),
    q("functions", "def is_even(number):\n    return number % 2 == 0\n\nprint(is_even({a}))", ["{not a % 2 == 0}", "{a % 2}", "{a}"],
      "{a} % 2 is {a % 2}. Is that equal to 0? {a % 2 == 0}.",
      params=P("a", (6,), (7,), (10,))),

    # --- Red error messages --------------------------------------------------
    q("errors", "for i in range(3)\n    print(i)", ["IndentationError", "NameError", "TypeError"],
      "The colon : at the end of the for line is missing. A missing sign is a SyntaxError.", ask=ERROR),
    q("errors", "print(logs)", ["SyntaxError", "TypeError", "IndentationError"],
      "Nobody made a variable called logs. Python does not know the name.", ask=ERROR),
    q("errors", 'if True:\nprint("hi")', ["SyntaxError", "NameError", "TypeError"],
      "The line after if must be moved in by 4 spaces.", ask=ERROR),
    q("errors", 'print("5" + 5)', ["NameError", "SyntaxError", "IndentationError"],
      'A text and a number cannot be added. Use int("5") + 5.', ask=ERROR),
    q("errors", 'tools = ["axe"]\nprint(tools[3])', ["NameError", "TypeError", "SyntaxError"],
      "The list has only one thing, at [0]. There is nothing at [3].", ask=ERROR),
    q("errors", 'print(int("stone"))', ["NameError", "TypeError", "SyntaxError"],
      '"stone" is not a number, so int cannot turn it into one. The value is wrong.', ask=ERROR),
    q("errors", 'print("Hello)', ["NameError", "TypeError", "IndentationError"],
      'The closing quote " is missing. A missing sign is a SyntaxError.', ask=ERROR),
    q("errors", "Print(3)", ["SyntaxError", "TypeError", "IndentationError"],
      "Python cares about big and small letters. It knows print, but not Print.", ask=ERROR),

    q("errors", "print(10 / 0)", ["TypeError", "ValueError", "SyntaxError"],
      "Nobody can divide by zero, and Python cannot either.", ask=ERROR),
    q("errors", 'def greet(name):\n    return "Hi " + name\n\nprint(greet())', ["NameError", "SyntaxError", "ValueError"],
      "greet needs one input (name), but the call gives none.", ask=ERROR),
    q("errors", 'tools = ["axe"]\nprint(Tools[0])', ["IndexError", "TypeError", "SyntaxError"],
      "Tools with a big T is a different name than tools. Python does not know it.", ask=ERROR),
    q("errors", 'for i in range(3):\n    print(i)\n  print("done")', ["SyntaxError", "NameError", "TypeError"],
      "The last line is moved in by 2 spaces. That fits neither inside the loop (4 spaces) nor outside (0).", ask=ERROR),

    # --- Minecraft Remote (answers written by hand) --------------------------
    q("minecraft", "", ["mc.forward(3)", "mc.walk(3 blocks)", "walk_forward.mc(3)"],
      "Commands start with mc. and then the name: mc.walk_forward(3).",
      ask="Which line makes your player walk 3 blocks forward?", answer="mc.walk_forward(3)"),
    q("minecraft", "spot = mc.position_ahead(2, up=1)", ["2 blocks up, 1 ahead", "1 block ahead, 2 right", "2 blocks behind you"],
      "The first number is how far in front of you. up=1 is one block above your feet.",
      ask="Where is spot?", answer="2 blocks ahead, 1 up"),
    q("minecraft", 'log = mc.nearest_block("*_log")', ["Only oak logs", "A block called star", "Nothing, it is a typo"],
      "The star * stands for anything: oak_log, birch_log, spruce_log...",
      ask='What does "*_log" look for?', answer="Any kind of log"),
    q("minecraft", 'ore = mc.nearest_block("diamond_ore")\nprint(ore)', ["0", "False", "diamond_ore"],
      "When nothing is found you get None. Check it with: if ore is None:",
      ask="No diamonds are near. What does this print?", answer="None"),
    q("minecraft", "mc.turn_right()", ["45 degrees", "180 degrees", "360 degrees"],
      "Without a number it is a quarter turn: 90 degrees.",
      ask="How far does your player turn?", answer="90 degrees"),
    q("minecraft", 'number = mc.count("oak_log")', ["Logs in the whole world", "Logs in the next tree", "Always 64"],
      "count looks into your inventory and adds up all the stacks.",
      ask="What is in number?", answer="Oak logs you carry"),
    q("minecraft", "for row in range(3):\n    for column in range(5):\n        spot = mc.position_ahead(3, up=row, right=column)\n        mc.place_block(spot, block=\"stone\")",
      ["8", "5", "3"], "3 rows with 5 blocks each: 3 * 5 = 15.",
      ask="How many blocks does this place?", answer="15"),
    q("minecraft", "", ["import minecraft", "mc = Minecraft()", "start mc"],
      "This line gives you mc, the remote control for your player.",
      ask="Which first line does every easy program need?", answer="from minecraft_remote.easy import mc"),
    q("minecraft", "spot = mc.position_ahead(2, right=-2)", ["2 ahead, 2 to your right", "2 behind, 2 up", "4 blocks ahead"],
      "right with a minus sign goes the other way: to your left.",
      ask="Where is spot?", answer="2 ahead, 2 to your left"),
    q("minecraft", "for side in range(4):\n    mc.walk_forward(3)\n    mc.turn_right()", ["A straight line", "A triangle", "A circle"],
      "Four times: walk a side, then a quarter turn. That closes a square.",
      ask="Which shape does your player walk?", answer="A square"),
    q("minecraft", 'if mc.has("bread"):\n    mc.eat("bread")', ["A number", "The word bread", "Nothing"],
      "has answers a yes-or-no question, so you can use it right in an if.",
      ask="What does mc.has give back?", answer="True or False"),
    q("minecraft", "", ["mc.place_block", "mc.walk_to", "mc.mine_block"],
      "create_block works like creative mode and needs cheats. place_block uses your hand and your items.",
      ask="Which command puts a block anywhere, like in creative mode?", answer="mc.create_block"),
    q("minecraft", "for i in range({n}):\n    mc.walk_forward({k})", ["{n + k}", "{k}", "{n}"],
      "The loop runs {n} times and walks {k} blocks each time: {n} * {k} = {n * k}.",
      ask="How many blocks does your player walk in total?", answer="{n * k}",
      params=P("n k", (4, 3), (2, 5), (3, 6))),
    q("minecraft", 'mc.hold("*_pickaxe")', ["Crafts a new pickaxe", "Drops all your pickaxes", "Counts your pickaxes"],
      "hold takes an item into your hand. With the star it picks the best pickaxe you carry.",
      ask="What does this do?", answer="Holds your best pickaxe"),
    q("minecraft", "", ['answer = mc.chat("How many?")', 'answer = input.mc("How many?")', 'mc.question = "How many?"'],
      "mc.ask writes the question into the chat and waits until you type an answer.",
      ask="Which line asks you a question in the chat and waits for your answer?", answer='answer = mc.ask("How many?")'),
    q("minecraft", "mc.turn_left()\nmc.turn_left()", ["The same way as before", "To the left of before", "To the right of before"],
      "Two quarter turns make half a turn. Your player looks the opposite way.",
      ask="Where does your player look after this?", answer="The opposite way"),
]

# More questions for every topic. They stand at the end, so the places in
# LEVELS and EXAMPLES below stay the same for the questions above.
QUESTIONS += [
    # --- Variables and maths -------------------------------------------------
    q("basics", "a = {x}\nb = {y}\nprint(a - b)", ["{x + y}", "{y - x}", "a - b"],
      "a is {x} and b is {y}. {x} - {y} = {x - y}.",
      params=P("x y", (9, 4), (12, 5), (7, 6))),
    q("basics", 'print("{w}".upper())', ["{w}", "{w.capitalize()}", "upper"],
      ".upper() gives back the text with every letter big.",
      params=P("w", ("stone",), ("creeper",), ("gold",))),
    q("basics", "print(round({a}))", ["{a}", "{round(a) + 1}", "{round(a) - 1}"],
      "round goes to the nearest whole number. {a} is closest to {round(a)}.",
      params=P("a", (3.7,), (5.2,), (8.9,))),
    q("basics", "x = {a}\nx += {b}\nprint(x)", ["{a}", "{b}", "{a}{b}"],
      "x += {b} is the short way to write x = x + {b}. {a} + {b} = {a + b}.",
      params=P("a b", (5, 2), (8, 3), (4, 6))),
    q("basics", 'blocks = {a}\nprint("I have", blocks, "blocks")', ["I have blocks blocks", "I have{a}blocks", "I have, {a}, blocks"],
      "print shows each part and puts a space between them. blocks without quotes is the variable: {a}.",
      params=P("a", (5,), (12,), (64,))),
    q("basics", "print(({a} + {b}) * {c})", ["{a + b * c}", "{a + b + c}", "{a * b * c}"],
      "Brackets come first: {a} + {b} = {a + b}. Then {a + b} * {c} = {(a + b) * c}.",
      params=P("a b c", (2, 3, 4), (1, 2, 5), (4, 2, 3))),
    q("basics", "print(str({a}) + str({b}))", ["{a + b}", "{a} {b}", "{a * b}"],
      'str turns a number into a text. Two texts are stuck together: "{a}" + "{b}" is "{a}{b}".',
      params=P("a b", (3, 4), (2, 5), (6, 1))),

    # --- if, and, or, not ----------------------------------------------------
    q("if", "print({a} == {b})", ["{not a == b}", "{a}", "="],
      "== asks: are the two equal? {a} == {b} is {a == b}. A single = would store a value instead.",
      params=P("a b", (4, 4), (4, 7), (6, 6))),
    q("if", 'x = {a}\nif x >= {b}:\n    print("yes")\nelse:\n    print("no")', ["{other}", "x", "{a}"],
      ">= means bigger than or equal. {a} >= {b} is {a >= b}.",
      params=P("a b other", (5, 5, "no"), (4, 5, "yes"), (6, 5, "no"))),
    q("if", 'print("{x}" in "{w}")', ["{not (x in w)}", "{x}", "{w}"],
      'in asks: is "{x}" somewhere inside "{w}"? That is {x in w}.',
      params=P("x w", ("log", "oak_log"), ("ore", "stone"), ("an", "sand"))),
    q("if", 'hungry = {h}\nhas_food = {f}\nif hungry and has_food:\n    print("eat")\nelse:\n    print("wait")', ["{other}", "True", "hungry"],
      "and needs both to be True. hungry is {h} and has_food is {f}.",
      params=P("h f other", (True, True, "wait"), (True, False, "eat"), (False, True, "eat"))),
    q("if", 'x = {a}\nif x > 3:\n    print("A")\nif x > 6:\n    print("B")', ["{w1}", "{w2}", "3"],
      "These are two separate ifs, and each one is checked on its own. {a} > 3 is {a > 3}, {a} > 6 is {a > 6}.", ask=LINES,
      params=P("a w1 w2", (8, "1", "0"), (5, "2", "0"), (2, "1", "2"))),
    q("if", "age = {a}\nprint(age > {lo} and age < {hi})", ["{not (a > lo and a < hi)}", "{a}", "{lo}"],
      "Both sides must be true. {a} > {lo} is {a > lo}, and {a} < {hi} is {a < hi}.",
      params=P("a lo hi", (8, 5, 10), (12, 5, 10), (3, 5, 10))),

    # --- for and while -------------------------------------------------------
    q("loops", 'for i in range({n}):\n    print("hi")', ["{n - 1}", "{n + 1}", "1"],
      "range({n}) makes the loop run {n} times, and every round prints one line.", ask=LINES,
      params=P("n", (3,), (4,), (5,))),
    q("loops", "for i in range({a}, {b}):\n    print(i)", ["{lines(range(a, b + 1))}", "{lines(range(a + 1, b))}", "{lines(range(0, b))}"],
      "range({a}, {b}) starts at {a} and stops before {b}: {seq(range(a, b))}.",
      params=P("a b", (2, 5), (1, 4), (3, 6))),
    q("loops", "total = 0\nfor n in [{x}, {y}, {z}]:\n    total = total + n\nprint(total)", ["{z}", "{x}{y}{z}", "0"],
      "total grows in every round: {x} + {y} + {z} = {x + y + z}.",
      params=P("x y z", (1, 2, 3), (2, 4, 5), (5, 5, 1))),
    q("loops", 'for letter in "{w}":\n    print(letter)', ["1", "{len(w) - 1}", "{len(w) + 1}"],
      "A for loop over a text takes one letter at a time. {w} has {len(w)} letters.", ask=LINES,
      params=P("w", ("axe",), ("sand",), ("stone",))),
    q("loops", "x = {a}\nwhile x < {b}:\n    x = x * 2\nprint(x)", ["{b}", "{a * 2}", "{a}"],
      "x doubles as long as it is smaller than {b}. The loop stops at the first value that is not smaller.",
      params=P("a b", (1, 10), (3, 20), (2, 9))),
    q("loops", "for i in range({n}, 0, -1):\n    print(i)", ["{lines(range(1, n + 1))}", "{lines(range(n, -1, -1))}", "{lines(range(n - 1, 0, -1))}"],
      "The third number, -1, counts down. It starts at {n} and stops before 0: {seq(range(n, 0, -1))}.",
      params=P("n", (3,), (4,), (5,))),
    q("loops", "count = 0\nfor i in range({n}):\n    if i % 2 == 0:\n        count = count + 1\nprint(count)", ["{n}", "{(n + 1) // 2 + 1}", "0"],
      "i % 2 == 0 is true for the even numbers. range({n}) counts {seq(range(n))}, and {(n + 1) // 2} of them are even.",
      params=P("n", (5,), (6,), (7,))),

    # --- Lists ---------------------------------------------------------------
    q("lists", 'tools = ["{x}", "{y}", "{z}"]\nprint(tools[-1])', ["{x}", "{y}", "-1"],
      "[-1] counts from the end: it is the last thing in the list.", params=TOOLS),
    q("lists", 'tools = ["{x}", "{y}"]\ntools.append("{z}")\nprint(tools[2])', ["{x}", "{y}", "2"],
      "append puts {z} at the end. The list now has places [0], [1] and [2].", params=TOOLS),
    q("lists", "nums = [{a}, {b}, {c}]\nprint(sum(nums))", ["3", "{a}{b}{c}", "{max(a, b, c)}"],
      "sum adds up everything in the list: {a} + {b} + {c} = {a + b + c}.",
      params=P("a b c", (1, 2, 4), (5, 5, 2), (2, 6, 1))),
    q("lists", "nums = [{a}, {b}, {c}]\nprint(max(nums))", ["{min(a, b, c)}", "{a + b + c}", "3"],
      "max gives back the biggest thing in the list.",
      params=P("a b c", (1, 2, 4), (5, 8, 2), (9, 6, 1))),
    q("lists", 'tools = ["{x}", "{y}", "{z}"]\nprint("{y}" in tools)', ["False", "{y}", "1"],
      "in asks: is this thing in the list? {y} is there, so the answer is True.", params=TOOLS),
    q("lists", 'tools = ["{x}", "{y}", "{z}"]\ntools.remove("{x}")\nprint(tools[0])', ["{x}", "{z}", "0"],
      "remove takes {x} out. Everything behind it moves one place forward, so {y} is now at [0].", params=TOOLS),
    q("lists", "nums = [{a}, {b}, {c}]\nnums[1] = {d}\nprint(nums)", ["[{a}, {b}, {c}]", "[{d}, {b}, {c}]", "[{a}, {b}, {c}, {d}]"],
      "nums[1] is the second place, because counting starts at 0. The {b} there is replaced by {d}.",
      params=P("a b c d", (1, 2, 4, 9), (5, 8, 2, 0), (3, 6, 7, 1))),

    # --- Functions -----------------------------------------------------------
    q("functions", "def double(n):\n    return n * 2\n\nprint(double({a}))", ["{a}", "{a + 2}", "n * 2"],
      "n becomes {a}. The function gives back {a} * 2 = {a * 2}.",
      params=P("a", (4,), (7,), (5,))),
    q("functions", 'def greet(name):\n    print("Hi", name)\n\ngreet("{n}")', ["Hi name", "{n}", "greet"],
      'The call puts "{n}" into name. Then the function prints Hi and the name.',
      params=P("n", ("Alex",), ("Sam",), ("Mia",))),
    q("functions", "def bigger(a, b):\n    if a > b:\n        return a\n    return b\n\nprint(bigger({x}, {y}))", ["{min(x, y)}", "{x + y}", "a"],
      "{x} > {y} is {x > y}, so the function gives back {max(x, y)}. return also ends the function.",
      params=P("x y", (3, 8), (9, 4), (5, 6))),
    q("functions", 'def twice(text):\n    return text + text\n\nprint(twice("{t}"))', ["{t}", "{t} {t}", "text + text"],
      'text becomes "{t}". + sticks it to itself: "{t}{t}".',
      params=P("t", ("ha",), ("go",), ("la",))),
    q("functions", 'def make():\n    print("A")\n    return "B"\n\nx = make()', ["B", "A\nB", "x"],
      "The function prints A. It gives back B, and B is kept in x, but nobody prints x."),
    q("functions", "def add_one(n):\n    return n + 1\n\nprint(add_one(add_one({a})))", ["{a + 1}", "{a}", "{a + 3}"],
      "The inner call runs first and gives {a + 1}. The outer call adds 1 again: {a + 2}.",
      params=P("a", (3,), (6,), (9,))),

    # --- Red error messages --------------------------------------------------
    q("errors", 'number = "3"\nprint(number - 1)', ["NameError", "SyntaxError", "ValueError"],
      'number is the text "3", and you cannot subtract from a text. The kind of value does not fit.', ask=ERROR),
    q("errors", 'if 3 > 2\n    print("yes")', ["NameError", "TypeError", "IndentationError"],
      "The colon at the end of the if line is missing. A missing sign is a SyntaxError.", ask=ERROR),
    q("errors", 'word = "stone"\nprint(word[9])', ["NameError", "TypeError", "ValueError"],
      "stone has only 5 letters, at [0] to [4]. There is nothing at [9].", ask=ERROR),
    q("errors", "numbers = [1, 2]\nnumbers.add(3)", ["NameError", "IndexError", "SyntaxError"],
      "A list has no command called add. The command is called append.", ask=ERROR),
    q("errors", "print(len(5))", ["ValueError", "NameError", "IndexError"],
      "len counts the things in a text or a list. A number has nothing to count: the kind of value does not fit.", ask=ERROR),
    q("errors", 'def hello():\nprint("hi")', ["SyntaxError", "NameError", "TypeError"],
      "The line under def must be moved in by 4 spaces.", ask=ERROR),

    # --- Minecraft Remote (answers written by hand) --------------------------
    q("minecraft", "", ['print("Hello")', "mc.say(Hello)", 'chat.mc("Hello")'],
      "mc.chat writes into the Minecraft chat. print only writes into the terminal.",
      ask="Which line writes Hello into the game chat?", answer='mc.chat("Hello")'),
    q("minecraft", "mc.turn_right()\nmc.turn_left()", ["The opposite way", "To the right of before", "To the left of before"],
      "A quarter turn to the right and one back to the left: the two cancel out.",
      ask="Where does your player look after this?", answer="The same way as before"),
    q("minecraft", 'tree = mc.nearest_block("*_log")\nmc.walk_to(tree)', ["Chops down a tree", "Plants a tree", "Counts the logs"],
      "nearest_block finds the closest log, and walk_to walks there. Nothing is chopped yet.",
      ask="What does your player do?", answer="Walks to the nearest log"),
    q("minecraft", 'for step in range(1, {n}):\n    spot = mc.position_ahead(step)\n    mc.place_block(spot, block="stone")', ["{n}", "{n + 1}", "1"],
      "range(1, {n}) counts {seq(range(1, n))}: that is {n - 1} rounds, with one block each.",
      ask="How many blocks does this place?", answer="{n - 1}",
      params=P("n", (4,), (5,), (6,))),
    q("minecraft", "spot = mc.position_ahead(3, up=2, right=1)", ["3", "1", "0"],
      "up=2 is the height. The first number, 3, is how far forward, and right=1 is one to the side.",
      ask="Which number says how high the spot is?", answer="2"),
    q("minecraft", 'if mc.count("oak_log") >= 4:\n    mc.chat("Enough")\nelse:\n    mc.chat("More")', ["Enough", "3", "Nothing"],
      "count gives 3. 3 >= 4 is False, so the else part runs.",
      ask="You carry 3 oak logs. What does the chat show?", answer="More"),
]


#: How hard each question is, in the order above: 1 = warm-up, 2 = normal, 3 = tricky.
#: A round starts with the easy ones.
LEVELS = {
    "basics": "122211211231123121222223",
    "if": "121222223321223122233",
    "loops": "22122333212132321222333",
    "lists": "111221211223132221233",
    "functions": "111222321132112233",
    "errors": "111223222323212332",
    "minecraft": "1122112122222221112223",
    "write": "11111122222233331122233223333233212233",
}

#: Shown after a wrong answer. For "errors" it is the repaired program (the
#: script checks that it really runs); for "minecraft" a small example.
EXAMPLES = {
    "errors": [
        "for i in range(3):\n    print(i)",
        "logs = 3\nprint(logs)",
        'if True:\n    print("hi")',
        'print(int("5") + 5)',
        'tools = ["axe"]\nprint(tools[0])',
        'print(int("12"))',
        'print("Hello")',
        "print(3)",
        "print(10 / 2)",
        'def greet(name):\n    return "Hi " + name\n\nprint(greet("Sam"))',
        'tools = ["axe"]\nprint(tools[0])',
        'for i in range(3):\n    print(i)\nprint("done")',
        'number = "3"\nprint(int(number) - 1)',
        'if 3 > 2:\n    print("yes")',
        'word = "stone"\nprint(word[0])',
        "numbers = [1, 2]\nnumbers.append(3)\nprint(numbers)",
        'print(len("5"))',
        'def hello():\n    print("hi")\n\nhello()',
    ],
    "minecraft": [
        "mc.walk_forward(3)   # 3 blocks forward\nmc.walk_back(1)      # 1 block back",
        "mc.position_ahead(2)         # 2 ahead, on the ground\nmc.position_ahead(2, up=1)   # 2 ahead, 1 up\nmc.position_ahead(2, up=3)   # 2 ahead, 3 up",
        'mc.nearest_block("oak_log")   # only oak\nmc.nearest_block("*_log")     # oak, birch, spruce...\nmc.hold("*_pickaxe")          # any pickaxe',
        'ore = mc.nearest_block("diamond_ore")\nif ore is None:\n    mc.chat("No diamonds here")\nelse:\n    mc.walk_to(ore)',
        "mc.turn_right()      # 90 degrees\nmc.turn_right(45)    # half as far\nmc.turn_around()     # 180 degrees",
        'if mc.count("oak_log") >= 4:\n    mc.craft("oak_planks", 4)',
        "# row 0: 5 blocks\n# row 1: 5 blocks\n# row 2: 5 blocks\n# 5 + 5 + 5 = 15",
        'from minecraft_remote.easy import mc\n\nmc.chat("Hello!")',
        "mc.position_ahead(2, right=2)    # 2 ahead, 2 to the right\nmc.position_ahead(2, right=0)    # straight ahead\nmc.position_ahead(2, right=-2)   # 2 ahead, 2 to the left",
        "for side in range(3):     # 3 sides...\n    mc.walk_forward(3)\n    mc.turn_right(120)    # ...make a triangle",
        'mc.has("bread")      # True or False\nmc.count("bread")    # a number, such as 3',
        'mc.place_block(spot, block="stone")    # by hand, close to you\nmc.create_block(spot, block="stone")   # anywhere, needs cheats',
        "# every round walks the same distance\n# rounds * blocks = total\nfor i in range(2):\n    mc.walk_forward(3)   # 2 * 3 = 6 blocks",
        'mc.hold("*_pickaxe")   # the best pickaxe you have\nmc.hold("torch")       # exactly this item',
        'answer = mc.ask("How many blocks?")\nnumber = int(answer)       # text -> number\nmc.walk_forward(number)',
        "mc.turn_left()     # a quarter turn\nmc.turn_left()     # another one: now half a turn\nmc.turn_around()   # the same in one command",
        'mc.chat("Hello")   # shows in Minecraft\nprint("Hello")     # shows in the terminal',
        "mc.turn_right()    # a quarter turn to the right\nmc.turn_left()     # and back again\n# now you look the same way as at the start",
        'tree = mc.nearest_block("*_log")   # find it\nmc.walk_to(tree)                   # walk there\nmc.mine_block(tree)                # only this chops it',
        "# range(1, 4) counts 1, 2, 3\n# step 1: one block\n# step 2: one block\n# step 3: one block\n# 3 blocks in all",
        "mc.position_ahead(3)                   # 3 forward, on the ground\nmc.position_ahead(3, up=2)             # 3 forward, 2 high\nmc.position_ahead(3, up=2, right=1)    # and 1 to the right",
        'logs = mc.count("oak_log")   # a number, such as 3\nif logs >= 4:\n    mc.chat("Enough")\nelse:\n    mc.chat("More")',
    ],
}
MAX_STEPS = 14


def show(value: Any) -> str:
    """A value the way you would type it in Python, with double quotes."""

    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        return "[" + ", ".join(show(item) for item in value) + "]"
    return repr(value)


def trace(code: str) -> list[dict[str, Any]]:
    """Run a program and write down, line by line, what changed and what was printed."""

    source = code.split("\n")
    output = io.StringIO()
    steps: list[dict[str, Any]] = []
    pending: list[Any] = []          # [frame, line number, variables before, printed so far, is a second look]

    def variables(frame: Any) -> dict[str, str]:
        return {
            name: show(value) for name, value in frame.f_locals.items()
            if not name.startswith("_") and isinstance(value, (int, float, str, bool, list, type(None)))
        }

    def finish() -> None:
        if not pending:
            return
        frame, line, before, printed, second_look = pending
        pending.clear()
        now = variables(frame)
        changes = [f"{name} = {value}" for name, value in now.items() if before.get(name) != value]
        prints = output.getvalue()[printed:].rstrip("\n")
        if second_look and not changes and not prints:
            return
        step: dict[str, Any] = {"code": source[line - 1].strip()}
        if changes:
            step["sets"] = ", ".join(changes)
        if prints:
            step["prints"] = prints
        steps.append(step)

    def tracer(frame: Any, event: str, argument: Any) -> Any:
        if frame.f_code.co_filename != "<question>":
            return None
        if event == "call" and frame.f_code.co_name != "<module>":
            # The function starts: show what its inputs are this time.
            finish()
            inputs = ", ".join(f"{name} = {value}" for name, value in variables(frame).items())
            steps.append({"code": source[frame.f_code.co_firstlineno - 1].strip(), "starts": inputs or "no inputs"})
        elif event == "line":
            finish()
            pending[:] = [frame, frame.f_lineno, variables(frame), len(output.getvalue()), False]
        elif event == "return":
            finish()
            caller = frame.f_back
            if frame.f_code.co_name != "<module>" and caller is not None and caller.f_code.co_filename == "<question>":
                if steps and argument is not None:
                    steps[-1]["gives"] = show(argument)
                # Look at the calling line once more: it may store the answer.
                pending[:] = [caller, caller.f_lineno, variables(caller), len(output.getvalue()), True]
        return tracer

    with contextlib.redirect_stdout(output):
        sys.settrace(tracer)
        try:
            exec(compile(code, "<question>", "exec"), {"__name__": "__quiz__"})
        finally:
            sys.settrace(None)
    finish()
    if len(steps) > MAX_STEPS:
        steps = steps[:8] + [{"skip": len(steps) - 13}] + steps[-5:]
    return steps

def w(
    task: str, answers: list[str], why: str, hint: str, params: list[dict[str, Any]] | None = None, given: str = ""
) -> dict[str, Any]:
    """A "write the code" question: a task in plain words and every answer that counts as right.

    ``given`` is code that is already there. The quiz shows it above the
    typing box, locked, so nobody has to guess what a variable holds.
    """

    return {"topic": "write", "task": task, "answers": answers, "why": why, "hint": hint,
            "params": params or [{}], "given": given}


def g(given: str, task: str, answers: list[str], why: str, hint: str, params: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Like :func:`w`, with the code that already exists written first."""

    return w(task, answers, why, hint, params, given)


WRITE_QUESTIONS: list[dict[str, Any]] = [
    w("Make a variable called {v} with the value {a}.", ["{v} = {a}"],
      "A variable is made with its name, then =, then the value.", "Name first, then =, then the value.",
      P("v a", ("logs", 5), ("steps", 8), ("apples", 3))),
    w("Print the text {t}.", ['print("{t}")'],
      "print shows something in the terminal. A text needs quotes around it.", 'Use print( ) and put the text in quotes "like this".',
      P("t", ("Hello",), ("Done",), ("Ready",))),
    g("logs = 4", "Add {b} to the variable logs.", ["logs = logs + {b}", "logs += {b}", "logs = {b} + logs"],
      "Take the old value, add {b}, and put the result back into logs.", "Start with: logs = logs ...",
      P("b", (1,), (3,), (5,))),
    w("Make your player walk {n} blocks forward.", ["mc.walk_forward({n})"],
      "Every command for the player starts with mc. and the number goes in the brackets.", "The command is called walk_forward. Do not forget mc. in front.",
      P("n", (3,), (5,), (2,))),
    w("Say {t} in the game chat.", ['mc.chat("{t}")'],
      "mc.chat writes into the Minecraft chat. A text needs quotes.", "The command is mc.chat( ). The text goes in quotes.",
      P("t", ("Hello",), ("Go",), ("Done",))),
    w("Make a variable called name with the text {t}.", ['name = "{t}"'],
      "A text needs quotes. Without quotes Python would look for a variable called {t}.", "name = ... and the text in quotes.",
      P("t", ("Alex",), ("Sam",), ("Mia",))),
    w("Write a loop that repeats {n} times. Call the loop variable step. Inside the loop, make your player jump with mc.jump().",
      ["for step in range({n}):\n    mc.jump()", "for step in range(0, {n}):\n    mc.jump()"],
      "for ... in range({n}): repeats {n} times. The line inside is moved in by 4 spaces.",
      "First line: for step in range( ): with a colon at the end. Second line: 4 spaces, then mc.jump()",
      P("n", (4,), (3,), (6,))),
    g('logs = mc.count("oak_log")', "If logs is bigger than {a}, print the text enough.", ['if logs > {a}:\n    print("enough")', 'if {a} < logs:\n    print("enough")'],
      "An if line ends with a colon. What should happen is moved in by 4 spaces.", "First line: if logs > ... : Second line: 4 spaces, then print( )",
      P("a", (3,), (5,), (10,))),
    w("Make a list called tools with the two texts {x} and {y}.", ['tools = ["{x}", "{y}"]'],
      "A list has square brackets [ ] and commas between the things.", "tools = [ ... , ... ] with each text in quotes.",
      P("x y", ("axe", "hoe"), ("bow", "sword"), ("torch", "bread"))),
    g('tools = ["axe", "pickaxe", "shovel"]', "Print the {word} thing of the list tools.", ["print(tools[{i}])"],
      "Lists count from 0, so the {word} thing is tools[{i}].", "Use print( ) and tools[ ] with a number. Remember: lists count from 0.",
      P("word i", ("first", 0), ("second", 1), ("third", 2))),
    w("Walk a square. Repeat 4 times (loop variable side): walk forward {n} blocks, then turn right.",
      ["for side in range(4):\n    mc.walk_forward({n})\n    mc.turn_right()", "for side in range(0, 4):\n    mc.walk_forward({n})\n    mc.turn_right()",
       "for side in range(4):\n    mc.walk_forward({n})\n    mc.turn_right(90)"],
      "Both commands are inside the loop, so both are moved in by 4 spaces.", "Three lines: the for line with a colon, then two lines moved in: mc.walk_forward( ) and mc.turn_right()",
      P("n", (3,), (5,), (4,))),
    g("x = 0", "As long as x is smaller than {a}, add 1 to x.",
      ["while x < {a}:\n    x = x + 1", "while x < {a}:\n    x += 1", "while x < {a}:\n    x = 1 + x", "while {a} > x:\n    x = x + 1", "while {a} > x:\n    x += 1"],
      "while repeats as long as the question is True. Inside, x must change, or the loop never ends.", "First line: while x < ... : Second line: 4 spaces, then x = x + 1",
      P("a", (10,), (5,), (20,))),
    w("Write a function called {f} with one input called number. It gives back number times {k}.",
      ["def {f}(number):\n    return number * {k}", "def {f}(number):\n    return {k} * number"],
      "def makes a new command. return gives the answer back to whoever called it.", "First line: def {f}(number): Second line: 4 spaces, then return ...",
      P("f k", ("double", 2), ("triple", 3), ("times_ten", 10))),
    g("food = mc.food", "If food is smaller than {a}, call mc.eat(). Otherwise say Full in the game chat.",
      ['if food < {a}:\n    mc.eat()\nelse:\n    mc.chat("Full")', 'if {a} > food:\n    mc.eat()\nelse:\n    mc.chat("Full")'],
      "else: stands at the same level as if, with its own colon. It runs when the if question is False.", "Four lines: if food < ... : then mc.eat() moved in, then else: then mc.chat( ) moved in.",
      P("a", (6,), (10,), (4,))),
    w("Count the {item} items you carry and put the number in a variable called {v}.", ['{v} = mc.count("{item}")'],
      "mc.count gives back a number. With = you keep it in a variable.", '{v} = mc.count( ) with the item name in quotes.',
      P("item v", ("oak_log", "logs"), ("cobblestone", "stones"), ("bread", "food"))),
    w("Repeat {a} times (loop variable row). Inside, repeat {b} times (loop variable column). Inside both loops, call mc.jump().",
      ["for row in range({a}):\n    for column in range({b}):\n        mc.jump()"],
      "The second loop is inside the first (4 spaces). mc.jump() is inside both (8 spaces). It runs {a * b} times.",
      "Three lines. Each one is moved in 4 spaces more than the line above.",
      P("a b", (3, 4), (2, 5), (4, 2))),
    w("Turn your player a quarter turn to the {d}.", ["mc.turn_{d}()", "mc.turn_{d}(90)"],
      "mc.turn_{d}() without a number is a quarter turn.", "The command is mc.turn_{d} with empty brackets ( ).",
      P("d", ("left",), ("right",))),
    w("Make a variable called total that holds {a} plus {b}. Let Python do the sum.", ["total = {a} + {b}", "total = {b} + {a}"],
      "Python works out the right side first and puts the result into total.", "total = ... + ...",
      P("a b", (4, 7), (12, 5), (8, 6))),
    g('name = "Alex"', "Say {t} and then the name in the game chat. Give mc.chat two things with a comma between them.",
      ['mc.chat("{t}", name)'],
      "The text has quotes. The variable name has none, so Python uses what is inside it.", 'mc.chat("...", name)',
      P("t", ("Hi",), ("Hello",), ("Bye",))),
    g("{l} = {lit(things[l])}", "Write a loop over the list {l}. Call the loop variable {v}. Inside the loop, print {v}.",
      ["for {v} in {l}:\n    print({v})"],
      "for ... in a list takes one thing after the other out of the list.", "First line: for {v} in {l}: Second line: 4 spaces, then print( )",
      P("l v", ("tools", "tool"), ("blocks", "block"), ("animals", "animal"))),
    g("spot = mc.position_ahead(2)", "Place a {b} block at the position spot, by hand.", ['mc.place_block(spot, block="{b}")'],
      "place_block needs the position first, then block= with the name in quotes.", 'mc.place_block(spot, block="...")',
      P("b", ("stone",), ("oak_planks",), ("cobblestone",))),
    w("If you have {f} (ask with mc.has), eat it with mc.eat.", ['if mc.has("{f}"):\n    mc.eat("{f}")'],
      "mc.has gives True or False, so it can stand right behind if.", 'First line: if mc.has("{f}"): Second line: 4 spaces, then mc.eat("{f}")',
      P("f", ("bread",), ("apple",), ("carrot",))),
    w("Write a function called square with one input called number. It gives back number times number.",
      ["def square(number):\n    return number * number", "def square(number):\n    return number ** 2"],
      "def makes a new command. return gives the answer back.", "First line: def square(number): Second line: 4 spaces, then return ..."),

    # --- Longer programs: several lines, written step by step -----------------
    w("Write 3 lines:\n1. Make a variable called logs with the value {a}.\n2. Add {b} to logs.\n3. Print logs.",
      ["logs = {a}\nlogs = logs + {b}\nprint(logs)"],
      "Each line does one small thing, from top to bottom. At the end logs is {a + b}.",
      "Line 1: logs = ... Line 2: logs = logs + ... Line 3: print(logs)",
      P("a b", (3, 2), (10, 5), (7, 1))),
    w("Add up numbers. Write 3 lines:\n1. Make a variable called total with the value 0.\n2. A loop that repeats {n} times, with the loop variable i.\n3. Inside the loop: add i to total.",
      ["total = 0\nfor i in range({n}):\n    total = total + i"],
      "total is made before the loop, so it is not set back to 0 in every round. Only line 3 is inside the loop.",
      "Line 1: total = 0 Line 2: for i in range( ): Line 3: 4 spaces, then total = total + i",
      P("n", (5,), (10,), (4,))),
    w("Count the even numbers. Write 4 lines:\n1. Make a variable called count with the value 0.\n2. A loop that repeats {n} times, with the loop variable i.\n3. Inside the loop: if i % 2 == 0 ...\n4. ... add 1 to count.",
      ["count = 0\nfor i in range({n}):\n    if i % 2 == 0:\n        count = count + 1"],
      "The if is inside the loop (4 spaces). The line that counts is inside the if (8 spaces).",
      "Each of lines 2, 3 and 4 is moved in 4 spaces more than the line before. Lines 2 and 3 end with a colon.",
      P("n", (10,), (6,), (20,))),
    w("Build a tower. Write 3 lines:\n1. A loop that repeats {n} times, with the loop variable height.\n2. Inside the loop: make a variable called spot from mc.position_ahead(2, up=height).\n3. Inside the loop: place a {b} block at spot with mc.place_block.",
      ['for height in range({n}):\n    spot = mc.position_ahead(2, up=height)\n    mc.place_block(spot, block="{b}")'],
      "height counts 0, 1, 2... so every round the spot is one block higher.",
      'Line 1: for height in range( ): Lines 2 and 3 are moved in: spot = mc.position_ahead(2, up=height) and mc.place_block(spot, block="{b}")',
      P("n b", (4, "cobblestone"), (5, "stone"), (3, "oak_planks"))),
    w('Chop wood until you have enough. Write 3 lines:\n1. As long as mc.count("oak_log") is smaller than {n} ...\n2. ... make a variable called log from mc.nearest_block("oak_log")\n3. ... and mine it with mc.mine_block(log).',
      ['while mc.count("oak_log") < {n}:\n    log = mc.nearest_block("oak_log")\n    mc.mine_block(log)'],
      "while asks its question again before every round. As soon as you carry {n} logs, the loop stops.",
      'Line 1: while mc.count("oak_log") < {n}: Lines 2 and 3 are moved in by 4 spaces.',
      P("n", (5,), (3,), (8,))),
    w("Write a function and use it. 5 lines:\n1. A function called walk_square with one input called size.\n2. Inside: a loop that repeats 4 times, with the loop variable side.\n3. Inside the loop: walk forward size blocks.\n4. Inside the loop: turn right.\n5. Not moved in at all: call walk_square({n}).",
      ["def walk_square(size):\n    for side in range(4):\n        mc.walk_forward(size)\n        mc.turn_right()\nwalk_square({n})"],
      "The def part only makes the command. Line 5 is outside the function and really runs it, with size = {n}.",
      "Line 1: def walk_square(size): Line 2 has 4 spaces, lines 3 and 4 have 8 spaces, line 5 has none.",
      P("n", (3,), (5,), (4,))),
    w("Day or night? Write 4 lines:\n1. If mc.is_day ...\n2. ... say {x} in the game chat.\n3. Otherwise ...\n4. ... say {y} in the game chat.",
      ['if mc.is_day:\n    mc.chat("{x}")\nelse:\n    mc.chat("{y}")', 'if mc.is_day == True:\n    mc.chat("{x}")\nelse:\n    mc.chat("{y}")'],
      "mc.is_day is already True or False, so it can stand right behind if. else: is at the same level as if.",
      'Line 1: if mc.is_day: Line 2: 4 spaces, mc.chat("{x}") Line 3: else: Line 4: 4 spaces, mc.chat("{y}")',
      P("x y", ("Good morning", "Good night"), ("Day", "Night"), ("Sun", "Moon"))),
    w("Write 4 lines:\n1. Make a list called blocks with the two texts {x} and {y}.\n2. A loop over blocks, with the loop variable block.\n3. Inside the loop: say block in the game chat.\n4. After the loop, not inside it: print the text done.",
      ['blocks = ["{x}", "{y}"]\nfor block in blocks:\n    mc.chat(block)\nprint("done")'],
      "Line 3 is moved in, so it runs for every block. Line 4 is not moved in, so it runs once at the end.",
      'Line 2: for block in blocks: Line 3 has 4 spaces. Line 4 has none: print("done")',
      P("x y", ("stone", "dirt"), ("sand", "glass"), ("oak_log", "torch"))),
    w("Build a wall. Write 4 lines:\n1. A loop that repeats {a} times, with the loop variable row.\n2. Inside: a loop that repeats {b} times, with the loop variable column.\n3. Inside both loops: make a variable called spot from mc.position_ahead(3, up=row, right=column).\n4. Inside both loops: place a stone block at spot with mc.place_block.",
      ['for row in range({a}):\n    for column in range({b}):\n        spot = mc.position_ahead(3, up=row, right=column)\n        mc.place_block(spot, block="stone")'],
      "For each of the {a} rows the inner loop places {b} blocks: {a * b} blocks in all.",
      "Line 1 has no spaces, line 2 has 4, lines 3 and 4 have 8. Lines 1 and 2 end with a colon.",
      P("a b", (3, 5), (2, 4), (4, 3))),
    w("Ask and walk. Write 3 lines:\n1. Ask {t} in the chat with mc.ask and keep the reply in a variable called answer.\n2. Turn answer into a number with int and keep it in a variable called number.\n3. Walk forward number blocks.",
      ['answer = mc.ask("{t}")\nnumber = int(answer)\nmc.walk_forward(number)'],
      "What you type in chat is a text. int turns it into a number that walk_forward can use.",
      'Line 1: answer = mc.ask("{t}") Line 2: number = int(answer) Line 3: mc.walk_forward(number)',
      P("t", ("How many?",), ("How far?",), ("Steps?",))),
]

# More typing tasks. At the end, for the same reason as above.
WRITE_QUESTIONS += [
    w("Make your player turn right.", ["mc.turn_right()", "mc.turn_right(90)"],
      "mc.turn_right() makes a quarter turn. The brackets stay empty.", "The command is called turn_right. Do not forget mc. in front and the brackets ( ) at the end."),
    g("logs = 10", "Take {b} away from the variable logs.", ["logs = logs - {b}", "logs -= {b}"],
      "Take the old value, subtract {b}, and put the result back into logs.", "Start with: logs = logs ...",
      P("b", (2,), (4,), (7,))),
    w("Make a list called tools with the two texts {x} and {y}.", ['tools = ["{x}", "{y}"]'],
      "A list stands in square brackets, with a comma between its things. Texts need quotes.",
      'tools = [ ... ] with square brackets. Put each text in quotes and a comma between them.',
      P("x y", ("axe", "hoe"), ("bow", "rod"), ("map", "bed"))),
    w("Write a loop that repeats {n} times. Call the loop variable side. Inside the loop, walk forward {k} blocks and then turn right.",
      ["for side in range({n}):\n    mc.walk_forward({k})\n    mc.turn_right()", "for side in range(0, {n}):\n    mc.walk_forward({k})\n    mc.turn_right()"],
      "Both lines inside the loop are moved in by 4 spaces, so both are repeated {n} times.",
      "Line 1: for side in range( ): with a colon. Lines 2 and 3: 4 spaces each, then mc.walk_forward( ) and mc.turn_right()",
      P("n k", (4, 3), (4, 5), (2, 6))),
    g("x = 7", "If x is equal to {a}, print the text yes. Otherwise print the text no.",
      ['if x == {a}:\n    print("yes")\nelse:\n    print("no")'],
      "Comparing needs two equal signs: ==. else has no test, only a colon.",
      "Four lines: if x == ...: then a print with 4 spaces, then else: and another print with 4 spaces.",
      P("a", (7,), (5,), (9,))),
]


HELPERS = {
    "seq": lambda numbers: ", ".join(str(number) for number in numbers),      # 0, 1, 2
    "plus": lambda numbers: " + ".join(str(number) for number in numbers),    # 0 + 1 + 2
    "lines": lambda numbers: "\n".join(str(number) for number in numbers),
    "cat": lambda numbers: "".join(str(number) for number in numbers),        # 012
    "lit": lambda value: show(value),                                         # ["axe", "hoe"]
    "things": {"tools": ["axe", "hoe", "bow"], "blocks": ["stone", "dirt", "sand"], "animals": ["cow", "pig", "sheep"]},
}


def fill(template: str, values: dict[str, Any]) -> str:
    """Put one set of values into a template: "{a + b}" becomes "7"."""

    return str(eval("f" + repr(template), dict(HELPERS), dict(values)))  # noqa: S307 - our own templates


def run(code: str) -> tuple[str, str | None]:
    """Run a program. Returns (what it printed, name of the error or None)."""

    output = io.StringIO()
    try:
        with contextlib.redirect_stdout(output):
            exec(compile(code, "<question>", "exec"), {"__name__": "__quiz__"})
    except Exception as error:  # noqa: BLE001 - the error kind is the answer
        return output.getvalue(), type(error).__name__
    return output.getvalue(), None


def solve_version(label: str, topic: str, place: int, question: dict[str, Any], values: dict[str, Any]) -> dict[str, Any]:
    """Work out one version of a question: its program, answer, choices and explanation."""

    code = fill(textwrap.dedent(question["code"]).strip("\n"), values)
    answer = None if question["answer"] is None else fill(question["answer"], values)
    extra: dict[str, Any] = {}
    if topic in EXAMPLES:
        example = EXAMPLES[topic][place]
        extra["example"] = example
        if topic == "errors":
            printed, error = run(example)
            if error is not None:
                raise ValueError(f"{label}: the repaired program fails with {error}")
            extra["example_prints"] = printed.rstrip("\n")
    elif answer is None:
        extra["steps"] = trace(code)
    if answer is None:
        printed, error = run(code)
        if question["ask"] == ERROR:
            if error is None:
                raise ValueError(f"{label}: expected an error, but the program runs")
            answer = error
        elif error is not None:
            raise ValueError(f"{label}: the program fails with {error}")
        elif question["ask"] == LINES:
            answer = str(len(printed.splitlines()))
        else:
            answer = printed.rstrip("\n")
    wrong = [fill(choice, values) for choice in question["wrong"]]
    if len({answer, *wrong}) != 4 or not answer:
        raise ValueError(f"{label}: needs 4 different choices, got {answer!r} and {wrong}")
    return {"code": code, "answer": answer, "wrong": wrong, "why": fill(question["why"], values), **extra}


def solve_writing(number: int, place: int, question: dict[str, Any]) -> dict[str, Any]:
    versions = []
    for values in question["params"]:
        answers = [fill(answer, values) for answer in question["answers"]]
        # "x = x + 1" may always be written as "x += 1" too.
        for answer in list(answers):
            short = re.sub(r"^(\s*)(\w+) = \2 \+ (.+)$", r"\1\2 += \3", answer, flags=re.MULTILINE)
            if short not in answers:
                answers.append(short)
        given = fill(question["given"], values)
        for answer in answers:
            ast.parse(given + "\n" + answer)        # every accepted answer must be real Python
        if len(set(answers)) != len(answers):
            raise ValueError(f"Write question {number}: the same answer twice")
        versions.append({
            "task": fill(question["task"], values), "given": given, "answers": answers,
            "why": fill(question["why"], values), "hint": fill(question["hint"], values),
        })
    if len({version["task"] for version in versions}) != len(versions):
        raise ValueError(f"Write question {number}: two versions are the same")
    return {"id": f"write-{number}", "topic": "write", "kind": "write", "level": int(LEVELS["write"][place]),
            "ask": "Write the code", "versions": versions}


def solve(number: int, place: int, question: dict[str, Any]) -> dict[str, Any]:
    """``place`` is the position of the question inside its topic, from 0."""

    topic = question["topic"]
    if topic not in TOPICS:
        raise ValueError(f"Question {number}: unknown topic {topic}")
    versions = [
        solve_version(f"Question {number} ({topic}) version {index}", topic, place, question, values)
        for index, values in enumerate(question["params"], 1)
    ]
    if len({version["code"] + version["answer"] for version in versions}) != len(versions):
        raise ValueError(f"Question {number}: two versions are the same")
    return {
        "id": f"{topic}-{number}",
        "topic": topic,
        "level": int(LEVELS[topic][place]),
        "ask": question["ask"],
        "versions": versions,
    }


def render() -> str:
    for topic in TOPICS:
        count = sum(question["topic"] == topic for question in [*QUESTIONS, *WRITE_QUESTIONS])
        if len(LEVELS[topic]) != count or len(EXAMPLES.get(topic, [None] * count)) != count:
            raise ValueError(f"LEVELS or EXAMPLES for {topic} do not match its {count} questions")
    places: dict[str, int] = {}
    solved = []
    for number, question in enumerate(QUESTIONS, 1):
        place = places.get(question["topic"], 0)
        places[question["topic"]] = place + 1
        solved.append(solve(number, place, question))
    solved += [solve_writing(number, number - 1, question) for number, question in enumerate(WRITE_QUESTIONS, 1)]
    data = {"topics": TOPICS, "questions": solved}
    return "// Generated by scripts/make_quiz.py. Do not edit by hand.\nwindow.PYTHON_QUIZ = " + json.dumps(data, indent=1) + ";\n"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(), encoding="utf-8")
    everything = [*QUESTIONS, *WRITE_QUESTIONS]
    versions = sum(len(question["params"]) for question in everything)
    print(f"Wrote {len(everything)} questions ({versions} versions) to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
