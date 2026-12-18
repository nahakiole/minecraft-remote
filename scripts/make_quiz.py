"""Generate the questions for the "Speed quiz" page.

Most questions show a small program. This script runs each program and takes
the right answer from what it really prints, so the quiz cannot teach a wrong
answer. Only the wrong choices and the explanations are written by hand.

Run it after changing a question::

    uv run python scripts/make_quiz.py
"""

from __future__ import annotations

import contextlib
import io
import json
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
}

PRINTS = "What does this print?"
LINES = "How many lines does this print?"
ERROR = "Which error does this give?"


def q(topic: str, code: str, wrong: list[str], why: str, ask: str = PRINTS, answer: str | None = None) -> dict[str, Any]:
    return {"topic": topic, "code": code, "wrong": wrong, "why": why, "ask": ask, "answer": answer}


QUESTIONS: list[dict[str, Any]] = [
    # --- Variables and maths -------------------------------------------------
    q("basics", "x = 5\nx = x + 2\nprint(x)", ["5", "52", "x + 2"],
      "x starts as 5. Then Python works out 5 + 2 and puts 7 back into x."),
    q("basics", "print(7 // 2)", ["3.5", "4", "1"],
      "// divides and throws away the part after the point. 7 / 2 is 3.5, so 7 // 2 is 3."),
    q("basics", "print(7 % 2)", ["3", "3.5", "0"],
      "% gives the rest after dividing. 2 fits into 7 three times, and 1 is left over."),
    q("basics", 'print("3" + "4")', ["7", "3 + 4", "12"],
      'With quotes these are texts, not numbers. + sticks texts together: "34".'),
    q("basics", "print(2 + 3 * 4)", ["20", "24", "9"],
      "Times comes before plus, like in maths: 3 * 4 = 12, then 2 + 12 = 14."),
    q("basics", 'name = "Alex"\nprint("Hi", name)', ["Hi name", "HiAlex", "Hi, name"],
      "name has no quotes, so Python uses what is in the variable. print puts a space between the two."),
    q("basics", 'print(int("5") + 1)', ["51", "5 1", "5"],
      'int("5") turns the text "5" into the number 5. Then 5 + 1 = 6.'),
    q("basics", "logs = 3\nlogs = logs * 2\nlogs = logs - 1\nprint(logs)", ["6", "3", "4"],
      "3 times 2 is 6, then 6 minus 1 is 5. Each line changes the same box."),
    q("basics", 'print(len("stone"))', ["1", "4", "6"],
      "len counts the letters of a text. s-t-o-n-e has 5."),
    q("basics", "print(10 / 4)", ["2", "3", "2.4"],
      "A single / always gives a decimal number: 10 / 4 = 2.5."),
    q("basics", "a = 2\nb = a\na = 9\nprint(b)", ["9", "a", "11"],
      "b got a copy of the value 2. Changing a later does not change b."),

    # --- if, and, or, not ----------------------------------------------------
    q("if", 'x = 7\nif x > 5:\n    print("big")\nelse:\n    print("small")', ["small", "x", "7"],
      "7 is bigger than 5, so the first part runs."),
    q("if", 'x = 5\nif x > 5:\n    print("A")\nelif x == 5:\n    print("B")\nelse:\n    print("C")', ["A", "C", "A B"],
      "5 > 5 is False. Then Python checks the elif: 5 == 5 is True, so it prints B and skips the else."),
    q("if", "print(4 != 4)", ["True", "0", "4"],
      "!= means not equal. 4 and 4 are equal, so the answer is False."),
    q("if", "print(5 > 3 and 2 > 4)", ["True", "5", "2"],
      "and needs both sides to be True. 5 > 3 is True, but 2 > 4 is False."),
    q("if", "print(5 > 3 or 2 > 4)", ["False", "3", "4"],
      "or is happy when at least one side is True. 5 > 3 is True."),
    q("if", "print(not 5 > 3)", ["True", "3", "5"],
      "5 > 3 is True. not turns it around: False."),
    q("if", "food = 4\nis_hungry = food < 6\nprint(is_hungry)", ["False", "4", "6"],
      "4 < 6 is True. A variable can hold True or False, just like a number."),
    q("if", 'x = 10\nif x % 2 == 0:\n    print("even")\nelse:\n    print("odd")', ["odd", "5", "0"],
      "10 % 2 is the rest after dividing by 2: that is 0. So the number is even."),
    q("if", 'has_axe = True\nlogs = 2\nif has_axe and logs >= 3:\n    print("build")\nelse:\n    print("chop")', ["build", "True", "2"],
      "has_axe is True, but 2 >= 3 is False. and needs both, so the else part runs."),
    q("if", 'x = 3\nif x > 1:\n    print("A")\nif x > 2:\n    print("B")', ["1", "0", "3"],
      "These are two separate ifs (no elif), and both are True. So both lines print.", ask=LINES),

    # --- for and while -------------------------------------------------------
    q("loops", "total = 0\nfor i in range(4):\n    total = total + i\nprint(total)", ["4", "10", "3"],
      "range(4) counts 0, 1, 2, 3. Added together: 0 + 1 + 2 + 3 = 6."),
    q("loops", "count = 0\nfor i in range(2, 6):\n    count = count + 1\nprint(count)", ["6", "5", "3"],
      "range(2, 6) counts 2, 3, 4, 5. It stops before 6. That is 4 rounds."),
    q("loops", "for i in range(3):\n    print(i)", ["1\n2\n3", "0\n1\n2\n3", "3"],
      "range(3) starts at 0 and stops before 3: 0, 1, 2."),
    q("loops", 'for step in range(1, 8, 2):\n    print("Hi")', ["8", "7", "3"],
      "The third number is the step size: 1, 3, 5, 7. Four rounds.", ask=LINES),
    q("loops", "count = 0\nfor row in range(3):\n    for column in range(4):\n        count = count + 1\nprint(count)", ["7", "3", "4"],
      "For each of the 3 rows, the inner loop runs 4 times. 3 * 4 = 12."),
    q("loops", "step = 1\nwhile step < 20:\n    step = step * 2\nprint(step)", ["16", "20", "19"],
      "step goes 1, 2, 4, 8, 16, 32. At 16 the loop runs once more, because 16 < 20."),
    q("loops", "x = 10\nwhile x > 0:\n    x = x - 3\nprint(x)", ["0", "1", "-3"],
      "x goes 10, 7, 4, 1, -2. At 1 the loop still runs, because 1 > 0."),
    q("loops", "for i in range(10):\n    if i == 3:\n        break\nprint(i)", ["10", "9", "2"],
      "break leaves the loop at once. That happens when i is 3."),
    q("loops", 'word = ""\nfor i in range(3):\n    word = word + "ab"\nprint(word)', ["ab", "ab3", "abab"],
      'Each round sticks one more "ab" on the end. Three rounds: ababab.'),
    q("loops", 'for i in range(2):\n    print("A")\nprint("B")', ["2", "4", "1"],
      'print("B") is not moved in, so it is outside the loop and runs once. A, A, B.', ask=LINES),
    q("loops", "for i in range(-2, 3):\n    print(i)", ["3", "4", "6"],
      "range(-2, 3) counts -2, -1, 0, 1, 2. Five numbers.", ask=LINES),

    # --- Lists ---------------------------------------------------------------
    q("lists", 'tools = ["axe", "pickaxe", "shovel"]\nprint(tools[0])', ["pickaxe", "shovel", "tools"],
      "Lists count from 0. tools[0] is the first thing."),
    q("lists", 'tools = ["axe", "pickaxe", "shovel"]\nprint(tools[1])', ["axe", "shovel", "1"],
      "Lists count from 0, so [1] is the second thing."),
    q("lists", 'tools = ["axe", "pickaxe", "shovel"]\nprint(len(tools))', ["2", "4", "16"],
      "len counts the things in the list: there are 3."),
    q("lists", 'tools = ["axe", "pickaxe"]\ntools.append("hoe")\nprint(len(tools))', ["2", "4", "hoe"],
      "append adds one thing to the end. 2 things become 3."),
    q("lists", 'tools = ["axe", "pickaxe", "shovel"]\nprint(tools[-1])', ["axe", "pickaxe", "-1"],
      "A negative number counts from the end. [-1] is the last thing."),
    q("lists", 'tools = ["axe", "pickaxe", "shovel"]\nprint("hoe" in tools)', ["True", "hoe", "0"],
      'in asks: is it in the list? There is no "hoe", so False.'),
    q("lists", "numbers = [3, 1, 4]\ntotal = 0\nfor number in numbers:\n    total = total + number\nprint(total)", ["3", "314", "4"],
      "The loop takes each number in turn: 3 + 1 + 4 = 8."),
    q("lists", "numbers = [5, 2, 9]\nprint(max(numbers))", ["5", "2", "16"],
      "max gives the biggest thing in the list."),
    q("lists", 'blocks = ["stone", "dirt"]\nfor block in blocks:\n    print(block)', ["1", "3", "9"],
      "The loop runs once for each thing in the list. Two things, two lines.", ask=LINES),

    # --- Functions -----------------------------------------------------------
    q("functions", "def double(number):\n    return number * 2\n\nprint(double(4))", ["4", "42", "44"],
      "The function gets 4, works out 4 * 2 and gives back 8."),
    q("functions", 'def greet(name):\n    return "Hi " + name\n\nprint(greet("Sam"))', ["Hi name", "greet", "Sam"],
      'name becomes "Sam" inside the function. The texts are stuck together.'),
    q("functions", "def area(width, height):\n    return width * height\n\nprint(area(3, 4))", ["7", "34", "81"],
      "width is 3 and height is 4. 3 * 4 = 12."),
    q("functions", "def add_one(number):\n    return number + 1\n\nprint(add_one(add_one(5)))", ["6", "5", "11"],
      "The inside call runs first and gives 6. Then add_one(6) gives 7."),
    q("functions", "def is_big(number):\n    return number > 10\n\nprint(is_big(7))", ["True", "7", "10"],
      "7 > 10 is False, and that is what the function gives back."),
    q("functions", 'def say():\n    print("A")\n\nsay()\nsay()', ["1", "3", "0"],
      "Writing def only makes the command. It runs each time you call it: twice.", ask=LINES),
    q("functions", "def grow(number):\n    number = number + 1\n    return number\n\nx = 5\ngrow(x)\nprint(x)", ["6", "None", "1"],
      "The function works on its own copy and gives back 6, but nobody keeps the 6. x is still 5."),
    q("functions", "def grow(number):\n    return number + 1\n\nx = 5\nx = grow(x)\nprint(x)", ["5", "None", "1"],
      "This time the answer is put back into x, so x becomes 6."),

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
]


#: How hard each question is, in the order above: 1 = warm-up, 2 = normal, 3 = tricky.
#: A round starts with the easy ones.
LEVELS = {
    "basics": "12221121123",
    "if": "1212222233",
    "loops": "22122333212",
    "lists": "111221211",
    "functions": "11122232",
    "errors": "11122322",
    "minecraft": "112211212222",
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

def run(code: str) -> tuple[str, str | None]:
    """Run a program. Returns (what it printed, name of the error or None)."""

    output = io.StringIO()
    try:
        with contextlib.redirect_stdout(output):
            exec(compile(code, "<question>", "exec"), {"__name__": "__quiz__"})
    except Exception as error:  # noqa: BLE001 - the error kind is the answer
        return output.getvalue(), type(error).__name__
    return output.getvalue(), None


def solve(number: int, place: int, question: dict[str, Any]) -> dict[str, Any]:
    """``place`` is the position of the question inside its topic, from 0."""

    code = textwrap.dedent(question["code"]).strip("\n")
    answer = question["answer"]
    topic = question["topic"]
    extra: dict[str, Any] = {"level": int(LEVELS[topic][place])}
    if topic in EXAMPLES:
        example = EXAMPLES[topic][place]
        extra["example"] = example
        if topic == "errors":
            printed, error = run(example)
            if error is not None:
                raise ValueError(f"Question {number}: the repaired program fails with {error}")
            extra["example_prints"] = printed.rstrip("\n")
    elif answer is None:
        extra["steps"] = trace(code)
    if answer is None:
        printed, error = run(code)
        if question["ask"] == ERROR:
            if error is None:
                raise ValueError(f"Question {number}: expected an error, but the program runs")
            answer = error
        elif error is not None:
            raise ValueError(f"Question {number}: the program fails with {error}")
        elif question["ask"] == LINES:
            answer = str(len(printed.splitlines()))
        else:
            answer = printed.rstrip("\n")
    if not answer:
        raise ValueError(f"Question {number}: no answer")
    choices = [answer, *question["wrong"]]
    if len(set(choices)) != 4:
        raise ValueError(f"Question {number}: needs 4 different choices, got {choices}")
    if question["topic"] not in TOPICS:
        raise ValueError(f"Question {number}: unknown topic {question['topic']}")
    return {
        "id": f"{question['topic']}-{number}",
        "topic": question["topic"],
        "ask": question["ask"],
        "code": code,
        "answer": answer,
        "wrong": question["wrong"],
        "why": question["why"],
        **extra,
    }


def render() -> str:
    for topic in TOPICS:
        count = sum(question["topic"] == topic for question in QUESTIONS)
        if len(LEVELS[topic]) != count or len(EXAMPLES.get(topic, [None] * count)) != count:
            raise ValueError(f"LEVELS or EXAMPLES for {topic} do not match its {count} questions")
    places: dict[str, int] = {}
    solved = []
    for number, question in enumerate(QUESTIONS, 1):
        place = places.get(question["topic"], 0)
        places[question["topic"]] = place + 1
        solved.append(solve(number, place, question))
    data = {"topics": TOPICS, "questions": solved}
    return "// Generated by scripts/make_quiz.py. Do not edit by hand.\nwindow.PYTHON_QUIZ = " + json.dumps(data, indent=1) + ";\n"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(), encoding="utf-8")
    print(f"Wrote {len(QUESTIONS)} questions to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
