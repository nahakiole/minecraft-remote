# First adventures

This is a short track of lessons for people who are new to Python. In each
lesson you run one small program that makes your Minecraft player do
something, then you change it to make it your own.

## What you will build

By the end you will have programs that:

- say hello in chat and tell you where you are standing;
- walk your player around a square;
- tell you what you are looking at;
- find the nearest tree and walk to it;
- chop a few logs from that tree;
- count the animals around you;
- build a tower and a wall; and
- check what is in your inventory and pick the best tool.

Each program teaches one Python idea. The ideas build on each other, so do the
lessons in order.

## What you need

Finish [Getting started](../getting-started.md) first. You should have:

- Minecraft running with the **Fabric** profile;
- a `minecraft-python` project folder made with `uv`; and
- a `main.py` that you ran with `uv run main.py`. If you do not have one, run
  `uv run minecraft-remote new` in the folder to make it.

!!! tip "Use a flat practice world"

    Make a new single-player world with the **Superflat** world type for these
    lessons. It is easy to walk around, and nothing important gets broken.
    Lessons 4 and 5 need trees, so plant a few saplings or use a normal world
    for those. Lessons 7 and 8 need blocks to build with, so creative mode is
    the easiest choice.

!!! warning "Escape is your stop button"

    Press **Escape** in Minecraft whenever you want a program to stop. This
    opens the pause menu, and the program stops controlling your player.

## The lessons

| Lesson | What you make | Python idea |
| --- | --- | --- |
| [1. Say hello](01-say-hello.md) | A chat message and your position | Running a program, top to bottom |
| [2. Walk a square](02-walk-a-square.md) | Your player walks a square | `for` loops and indentation |
| [3. What am I looking at?](03-what-am-i-looking-at.md) | A chat message about the crosshair | Variables and `if`/`else` |
| [4. Find a tree](04-find-a-tree.md) | Walk to the nearest tree | `None` and checking results |
| [5. Chop a tree](05-chop-a-tree.md) | Mine a few logs | `try`/`except` and loops that stop |
| [6. Animal spotter](06-animal-spotter.md) | Count the animals nearby | Functions and dictionaries |
| [7. Build a tower](07-build-a-tower.md) | A tower of blocks in front of you | `range()` with a variable, arguments by name |
| [8. Build a wall](08-build-a-wall.md) | A wall, row by row | Nested loops and constants |
| [9. What do I have?](09-what-do-i-have.md) | An inventory report, and the best pickaxe in your hand | Lists and `elif` |
| [10. Your own ideas](10-your-own-ideas.md) | Anything you like | Putting it all together |

After the lessons, try the [challenges](challenges.md) and the
[project ideas](project-ideas.md).

## How each lesson works

1. Read the goal.
2. Replace the code in your `main.py` with the lesson's program.
3. Run it with `uv run main.py` and watch Minecraft.
4. Read what each line does.
5. Try the small changes in "Try changing it".

You do not have to understand every line before you run a program. Running it
first and reading it second is a good way to learn.

Every program starts with `from minecraft_remote.easy import mc`. This is
called **easy mode**: you write your commands one after another, and if
something goes wrong, you get a short message instead of a long error report.
Larger programs use a slightly longer frame, explained in
[From easy mode to a real program](../guides/project-structure.md).
