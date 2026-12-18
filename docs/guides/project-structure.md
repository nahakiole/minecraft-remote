# From easy mode to a real program

Short programs fit in a few lines of easy mode. After reading this page, you
can turn an easy-mode program into the full form, split a growing program
into functions and files, and know when each step is worth it.

## One program, two ways

Easy mode starts with `from minecraft_remote.easy import mc`. The starter file
that `uv run minecraft-remote new` creates uses it. The full form, used in the
tutorials, wraps the same commands in a few extra lines, called the frame.

Here is one program written both ways. Both find the nearest tree log and walk
to it.

**Before: easy mode**

```python
from minecraft_remote.easy import mc

mc.resume_game()
log = mc.nearest_block("*_log", radius=8)
if log is None:
    mc.chat("No tree nearby.")
else:
    mc.chat("Found", log.name, "at", log.x, log.y, log.z)
    mc.walk_to(log)
```

**After: the full form**

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        log = mc.nearest_block("*_log", radius=8)
        if log is None:
            mc.chat("No tree nearby.")
        else:
            mc.chat("Found", log.name, "at", log.x, log.y, log.z)
            mc.walk_to(log)


if __name__ == "__main__":
    main()
```

The commands in the middle are the same. Only the frame is new:

| Line | What it is for |
| --- | --- |
| `from minecraft_remote import MinecraftRemote` | Brings in the tool that connects to Minecraft. Easy mode imported a ready-made `mc` instead. |
| `def main() -> None:` | Puts your commands in a function named `main`. Nothing inside it runs until something calls `main()`. `-> None` says the function does not give back an answer. |
| `with MinecraftRemote() as mc:` | Connects to Minecraft and calls the connection `mc`. When the indented block ends, even because of an error, the connection closes. |
| `if __name__ == "__main__":` | Is true only when you run this file yourself, not when another file imports it. |
| `main()` | Runs the commands. |

### What easy mode did for you

Easy mode does a few things by itself. With the full form, you decide.

- **It connects when you first use `mc`.** The `with` line connects instead.
- **It lets go of every key and disconnects when the program ends.** The
  `with` line closes the connection. The mod then lets go of the keys when it
  notices, which can take a moment. If your program holds keys with
  `mc.key(...)`, let go of them yourself. See
  [Keep your programs safe](safe-automation.md#always-let-go-of-held-keys).
- **It shortens error messages.** When Minecraft cannot do something, easy
  mode prints a short message with the line of your program where it
  happened, instead of a long Python traceback (the list of every function
  that was running when the error happened). For the pause menu it prints
  only `Stopped: the pause menu is open in Minecraft.` Mistakes in your
  Python code itself, such as a misspelled name, still show the full
  traceback.

To see the full traceback in easy mode, set `MINECRAFT_REMOTE_TRACEBACK` to
`1` when you run the program:

=== "macOS and Linux"

    ```sh
    MINECRAFT_REMOTE_TRACEBACK=1 uv run main.py
    ```

=== "Windows (PowerShell)"

    ```sh
    $env:MINECRAFT_REMOTE_TRACEBACK = "1"
    ```

    ```sh
    uv run main.py
    ```

The full form always shows the full traceback, unless you catch the error
yourself.

### When to switch

Easy mode is fine as long as it is comfortable. Switch to the full form when:

- the program is **longer than one screen**, and you want to split it into
  functions;
- the program has **more than one file**;
- you want to **test or import** your functions from another file without the
  program starting to move your player;
- you want to **catch errors yourself** and decide what happens next.

## Put helper functions above `main()`

A function is a named group of commands. Put your own functions above
`main()`, and give each one the connection `mc` as its first value (its first
argument):

```python
from minecraft_remote import MinecraftRemote


def chop_nearest_log(mc: MinecraftRemote) -> bool:
    log = mc.nearest_block("*_log", radius=8)
    if log is None:
        return False
    mc.walk_to(log)
    mc.mine_block(log)
    return True


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        for step in range(5):
            if not chop_nearest_log(mc):
                mc.chat("No more logs nearby.")
                break


if __name__ == "__main__":
    main()
```

`mc: MinecraftRemote` is a type hint: it tells readers (and your code editor)
that `mc` is a Minecraft connection. `-> bool` says the function answers
`True` or `False`.

Keep `main()` short, so it reads like a list of what the program does. Do not
put a `def` inside `main()`.

## Split into files

When one file gets too long, move helpers into a second file in the same
folder. Here `trees.py` holds the helper. It also has its own `main()`, so you
can run it alone to try the helper:

```python
from minecraft_remote import MinecraftRemote


def chop_nearest_log(mc: MinecraftRemote) -> bool:
    log = mc.nearest_block("*_log", radius=8)
    if log is None:
        return False
    mc.walk_to(log)
    mc.mine_block(log)
    return True


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        print("Chopped a log:", chop_nearest_log(mc))


if __name__ == "__main__":
    main()
```

`main.py` imports the helper by the file name, without `.py`:

```python
from minecraft_remote import MinecraftRemote
from trees import chop_nearest_log


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        for step in range(5):
            if not chop_nearest_log(mc):
                break
        mc.chat("Finished chopping.")


if __name__ == "__main__":
    main()
```

When `main.py` imports `trees`, the line `if __name__ == "__main__":` in
`trees.py` is false, so the trial run in `trees.py` does not start. This is
why the full form has that line.

!!! warning "Do not name a file `minecraft_remote.py`"

    A file with that name hides the real Minecraft Remote package. Imports then
    fail in a confusing way. The same goes for names of other packages you
    use, such as `time.py` or `random.py`.

## Going deeper

The rest of this page is for bigger projects: a folder layout, tests, and a
project file. Each idea is useful on its own.

### A practical layout

```text
my-minecraft-bot/
├── pyproject.toml
├── src/
│   └── my_bot/
│       ├── __init__.py
│       ├── main.py
│       ├── config.py
│       ├── navigation.py
│       ├── inventory.py
│       └── observations.py
└── tests/
    ├── test_navigation.py
    └── test_inventory.py
```

Split by job, not by length:

- `main.py` opens and closes the connection and runs the main sequence of
  steps.
- `observations.py` turns raw answers from Minecraft into small values your
  program understands.
- `navigation.py` decides how to move. It has no inventory code.
- `inventory.py` has the rules for items and containers. It does not open the
  connection.
- `config.py` holds values you might want to change, such as search radius,
  timeouts, and block IDs.

`__init__.py` marks `my_bot` as a package (a folder Python can import from).

### Pass the connection in

Open one connection at the outer edge of your program (in `main()`), and pass
it to the functions that need it. Then it is clear who opens and closes the
connection, and the functions are easy to test.

```python
from minecraft_remote import MinecraftRemote


def nearest_block(mc: MinecraftRemote, block_id: str, radius: int = 6) -> dict | None:
    matches = [block for block in mc.scan_blocks(radius) if block["id"] == block_id]
    return min(matches, key=lambda block: block["distance"], default=None)


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        print(nearest_block(mc, "minecraft:oak_log"))


if __name__ == "__main__":
    main()
```

`mc.nearest_block("oak_log", radius=6)` already does this exact job. The
example shows the pattern, which you can reuse for your own rules.

Do not hide a shared connection in a variable at the top of a helper file (a
global). A global connection makes clean-up and testing harder.

### Keep decisions apart from actions

A pure function only works with the values you give it. It does not talk to
Minecraft and does not change anything. Pure functions are easy to test
without Minecraft running:

```python
from minecraft_remote import MinecraftRemote


def closest(blocks: list[dict], allowed_ids: set[str]) -> dict | None:
    candidates = [block for block in blocks if block["id"] in allowed_ids]
    return min(candidates, key=lambda block: block["distance"], default=None)


def main() -> None:
    with MinecraftRemote() as mc:
        blocks = mc.scan_blocks(radius=6)
        print(closest(blocks, {"minecraft:oak_log", "minecraft:birch_log"}))


if __name__ == "__main__":
    main()
```

The part that talks to the game calls `scan_blocks()`, gives the result to
`closest()`, and then decides whether to move. Most of a bot's logic can be
tested with ordinary dictionaries.

### Keep the main sequence readable

Write `main()` so it reads like what the program should do:

```python
from minecraft_remote import MinecraftRemote


def observe_target(mc: MinecraftRemote) -> dict | None:
    logs = mc.find_nearby_blocks("minecraft:oak_log", radius=6)
    return min(logs, key=lambda block: block["distance"], default=None)


def approach_target(mc: MinecraftRemote, target: dict) -> None:
    mc.walk_to_block(target["x"], target["y"], target["z"], stop_distance=2.5)


def collect_target(mc: MinecraftRemote, target: dict) -> None:
    mc.look_at(target["x"], target["y"], target["z"])
    print("Ready to collect:", target["id"])


def run(mc: MinecraftRemote) -> None:
    target = observe_target(mc)
    if target is None:
        print("No oak log found")
        return
    approach_target(mc, target)
    collect_target(mc, target)


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        run(mc)


if __name__ == "__main__":
    main()
```

`find_nearby_blocks()` already returns the nearest block first, so
`logs[0]` would also work when the list is not empty.

For each helper that changes something in the game, write down in a comment
or docstring: its timeout, what it expects at the start (for example, "the
player is standing next to the tree"), and what it cleans up.

### Add a project file

A small bot can get the SDK straight from GitHub or from a folder on your
computer. Describe the project in `pyproject.toml`:

```toml
[project]
name = "my-minecraft-bot"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
    "minecraft-remote @ https://github.com/nahakiole/minecraft-remote/archive/refs/tags/v0.9.2.zip",
]

[project.scripts]
my-bot = "my_bot.main:main"

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"
```

With the `src/my_bot/main.py` layout, `uv run my-bot` starts the program after
it is installed. `[project.scripts]` creates that `my-bot` command.

Pin a version: use a fixed tag (such as `v0.9.2`) or commit, so the program
behaves the same every time. Update on purpose, after testing with a matching
mod version.

### Give data a clear shape

Minecraft's answers arrive as dictionaries. Inside your own code, a small
class can be clearer. A `dataclass` is a short way to write one:

```python
from dataclasses import dataclass

from minecraft_remote import MinecraftRemote


@dataclass(frozen=True, slots=True)
class BlockTarget:
    id: str
    x: int
    y: int
    z: int
    distance: float


def as_target(block: dict) -> BlockTarget:
    return BlockTarget(
        id=block["id"],
        x=int(block["x"]),
        y=int(block["y"]),
        z=int(block["z"]),
        distance=float(block["distance"]),
    )


def main() -> None:
    with MinecraftRemote() as mc:
        blocks = mc.scan_blocks(radius=4)
        if blocks:
            print(as_target(min(blocks, key=lambda block: block["distance"])))
        else:
            print("No blocks found")


if __name__ == "__main__":
    main()
```

Convert once, right after you read from the game, instead of writing
`int(...)` and `block["x"]` all over your movement code. `frozen=True` means
the values cannot be changed later.

The `Block` and `Entity` values that `scan_blocks()`, `nearest_block()`, and
similar commands return already let you write `block.x` and `block.name`, and
they are still dictionaries too. A dataclass of your own is worth it when you
want only the fields your program uses, or your own methods.

### Test decisions without Minecraft

```python
import unittest

from minecraft_remote import MinecraftRemote


def closest(blocks: list[dict], allowed_ids: set[str]) -> dict | None:
    candidates = [block for block in blocks if block["id"] in allowed_ids]
    return min(candidates, key=lambda block: block["distance"], default=None)


class ClosestTests(unittest.TestCase):
    def test_returns_nearest_allowed_block(self) -> None:
        blocks = [
            {"id": "minecraft:stone", "distance": 1.0},
            {"id": "minecraft:oak_log", "distance": 4.0},
            {"id": "minecraft:oak_log", "distance": 2.0},
        ]

        result = closest(blocks, {"minecraft:oak_log"})

        self.assertIsNotNone(result)
        self.assertEqual(result["distance"], 2.0)


def main() -> None:
    with MinecraftRemote() as mc:
        print("Minecraft connection:", mc.ping())
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ClosestTests)
    unittest.TextTestRunner(verbosity=2).run(suite)


if __name__ == "__main__":
    main()
```

The test builds a few fake blocks as plain dictionaries and checks the answer.
In a real project, the test class goes in its own file under `tests/`.

Use a stand-in for the connection (a mock) only to test the thin functions
that talk to the game. Keep most of your code for choosing targets,
geometry, recipes, and when to stop as pure functions.

### Keep settings in one place

Put the values that control safety together:

```python
from dataclasses import dataclass

from minecraft_remote import MinecraftRemote


@dataclass(frozen=True)
class BotConfig:
    scan_radius: int = 8
    movement_timeout: float = 10.0
    minimum_health: float = 8.0
    maximum_targets: int = 20


def main() -> None:
    with MinecraftRemote() as mc:
        config = BotConfig()
        blocks = mc.scan_blocks(config.scan_radius)
        print(f"Observed {len(blocks)} blocks with {config=}")


if __name__ == "__main__":
    main()
```

Passing one settings object around makes each test case clear, and stops
"magic numbers" (unexplained numbers typed straight into the code) from
slowly changing in different files.

## Next

- [Python tips](python-tips.md): functions, `None` checks, and more.
- [Keep your programs safe](safe-automation.md): limits, checks, and error
  handling.
- [Examples](../examples/index.md): complete programs to read and change.
