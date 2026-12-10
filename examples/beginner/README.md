# Beginner examples

Nine short programs for people who are new to Python. Each one teaches one
idea and goes with a lesson in the "First adventures" tutorial
(`docs/tutorials/`).

| File | What it does | Python idea |
| --- | --- | --- |
| `01_say_hello.py` | Says hello in chat and prints where you stand | Running a program, top to bottom |
| `02_walk_a_square.py` | Walks roughly a square | `for` loops and indentation |
| `03_what_am_i_looking_at.py` | Tells you what is under the crosshair | Variables and `if`/`else` |
| `04_find_a_tree.py` | Finds the nearest tree and walks to it | `None` and checking results |
| `05_chop_a_tree.py` | Chops a few logs from a nearby tree | `try`/`except` and bounded loops |
| `06_animal_spotter.py` | Counts the animals around you | Functions and dictionaries |
| `07_build_a_tower.py` | Builds a tower of oak planks in front of you | `range()` with a variable, arguments by name |
| `08_build_a_wall.py` | Builds a cobblestone wall, bottom row first | Nested loops and constants |
| `09_what_do_i_have.py` | Reports some inventory counts and holds your best pickaxe | Lists and `elif` |

All nine use easy mode: they start with `from minecraft_remote.easy import mc`
and then list their commands, with no `main()` function. `mc` connects to
Minecraft when it is first used, lets go of all keys when the program ends,
and prints a short message instead of a traceback when Minecraft cannot do
something. Set `MINECRAFT_REMOTE_TRACEBACK=1` to see the full traceback.

There are no command-line options. To change what a program does, open the
file and change the values near the top, such as `SIDE_LENGTH`, `HEIGHT`, or
`BLOCK`.

Three programs change your world: 05 breaks blocks, and 07 and 08 place
blocks. 07 and 08 need the blocks in your inventory (creative mode, or
`/give @s oak_planks 64` and `/give @s cobblestone 64` with cheats on), and a
mod version that supports `place_block`.

## Run one

Open a single-player world (a flat practice world is best), then run a file
from the folder it is in:

```sh
uv run 01_say_hello.py
```

From the root of this repository, use the full path instead:

```sh
uv run python examples/beginner/01_say_hello.py
```

Press **Escape** in Minecraft at any time to open the pause menu. That stops
the program.
