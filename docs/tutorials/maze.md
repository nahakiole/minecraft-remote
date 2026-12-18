# Escape the maze

One program builds a maze around your player. Then **you** write the program
that finds the way out. This is a real programming puzzle: your player cannot
see the whole maze, only the walls right next to it.

You need a world with cheats allowed (Game Menu → Open to LAN → Allow
Commands: ON). The maze changes the world and there is no undo, so use a
practice world and stand on a flat, open place.

## 1. Build the maze

The files are in the `playground` folder of the project. Run the builder:

```bash
uv run playground/maze.py
```

A stone maze appears in front of you and your player is moved to the **green
block** at the start. The way out is the opening in the outside wall with a
**gold block** behind it. The terminal shows a map of the maze.

At the top of `maze.py` you can change things:

| Setting | What it does |
| --- | --- |
| `WIDTH`, `DEPTH` | How many rooms the maze has. Start small, such as 4 by 4. |
| `SEED` | A number such as `7` builds the same maze every time. `None` is a new maze each run. |
| `SHOW_MAP` | `False` hides the map in the terminal. No spoilers! |

## 2. Your tools

Your player always stands in the middle of a room. `maze_tools.py` gives you
these commands:

| Command | Meaning |
| --- | --- |
| `step()` | Walk into the next room. Only when there is no wall ahead! |
| `mc.turn_left()`, `mc.turn_right()` | Turn a quarter turn. |
| `wall_ahead()` | `True` when a wall is right in front of you. |
| `wall_left()`, `wall_right()` | `True` when a wall is on that side. |
| `at_exit()` | `True` when you stand on the gold block. |

## 3. Write the escape program

Open `playground/maze_escape.py`. It holds a first try that you can run:

```python
from minecraft_remote.easy import mc

from maze_tools import at_exit, step, wall_ahead

MAX_MOVES = 60

mc.resume_game()
moves = 0

while not at_exit() and moves < MAX_MOVES:
    if wall_ahead():
        mc.turn_right()
    else:
        step()
    moves = moves + 1

if at_exit():
    mc.chat("I am out! It took", moves, "moves.")
else:
    mc.chat("I gave up after", moves, "moves.")
```

```bash
uv run playground/maze_escape.py
```

Watch what happens. This program only turns when it bumps into a wall, so it
walks past doors on its left and right and often runs in circles. Your job is
to make it smarter.

## Ideas

1. **Look around in every room.** Use `wall_left()` and `wall_right()` too,
   not only `wall_ahead()`.
2. **The right-hand trick.** In a real maze you can keep your right hand on
   the wall and never let go. In code: if there is no wall on your right, turn
   right and step. Otherwise, if there is no wall ahead, step. Otherwise turn
   left.
3. **Count.** How many rooms did you walk through? Say it in chat at the end.
4. **Harder:** remember the rooms you have been in (a list of positions) and
   do not walk into a dead end twice.

Stuck? `playground/maze_solution.py` has one solution. Try it yourself first!

## Why this is good practice

The escape program uses everything from the first lessons at once: a `while`
loop that runs until a goal is reached, `if`, `elif` and `else` to decide, and
`not` to turn a question around. Warm up with the
[speed quiz](practice.md#quiz) and [Predict the blocks](practice.md#predict).
