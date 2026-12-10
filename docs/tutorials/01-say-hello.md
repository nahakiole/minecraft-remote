# 1. Say hello

Your first program puts a message in the Minecraft chat and prints where your
player is standing. It does not move anything, so it is a safe way to check
that everything works.

## What you will learn

How to **run a program**, and what the first line of every program in this
track does. A program is a list of instructions. The computer follows them
from top to bottom, one line at a time.

## The program

```python
--8<-- "examples/beginner/01_say_hello.py"
```

## Run it

1. Open your `minecraft-python` folder in your code editor. If you do not have
   a `main.py` yet, make one by running `uv run minecraft-remote new` in the
   terminal.
2. Replace the code in `main.py` with the program above and save the file.
3. Open a single-player world. A flat practice world is best.
4. In the terminal, inside the `minecraft-python` folder, run:

```sh
uv run main.py
```

You can also save the program in a new file, such as `01_say_hello.py`, and
run `uv run 01_say_hello.py` instead.

You should see `Hello from Python!` in the Minecraft chat. The terminal should
show three numbers, something like this:

```text
You are standing at:
x = 12
y = -60
z = -4
```

## The first line

Every program in this track starts with the same line:

```text
from minecraft_remote.easy import mc
```

It brings in `mc`, your connection to Minecraft. Every command that talks to
the game starts with `mc.`, such as `mc.chat(...)` or `mc.walk_forward(...)`.
The word for bringing in a tool like this is [import](../glossary.md#import).

`mc` connects to Minecraft the first time you use it. When the program ends,
it lets go of every key and disconnects for you, so you do not have to.

The next line, `mc.resume_game()`, closes the pause menu so the game can react.
Programs that do something in the game start with it.

After that come **your own commands**. Python runs them in order, from the top
of the file to the bottom, and stops after the last one.

## What the code does

1. `mc.resume_game()` makes sure Minecraft is not paused.
2. `mc.chat("Hello from Python!")` shows a message in chat. Only you can see
   it.
3. `position = mc.player_position` asks Minecraft where you are and stores the
   answer under the name `position`.
4. `print("You are standing at:")` writes text in the terminal, not in
   Minecraft.
5. `print("x =", round(position.x))` prints your X position. `round()` turns a
   number such as `12.3017` into a whole number such as `12`.
6. The next two lines do the same for Y (how high you are) and Z. The
   [coordinates page](../concepts/coordinates.md) explains what the three
   numbers mean.

## Try changing it

1. Change the chat message to your own text. Keep the quote marks around it.
2. Add a second `mc.chat(...)` line under the first one.
3. Move the `mc.chat(...)` line to the very end of the program. Run it again.
   The message now appears after the numbers are printed, because Python runs
   the lines in order.
4. Remove `round(` and its closing `)` from one line. What changes in the
   numbers?
5. Walk somewhere in Minecraft, then run the program again. Which numbers
   changed?

## If something goes wrong

When Minecraft cannot do something, the program stops and prints a short
message like this:

```text
Your program stopped. Here is what went wrong:
It happened at line 3 of main.py:
    mc.resume_game()
MinecraftRemoteConnectionError: I could not find Minecraft at ...
```

The second and third lines tell you which line of your program was running.
The last line says what went wrong.

1. **"I could not find Minecraft":** Minecraft is not running with the Fabric
   profile, or no world is open. The message lists what to check. You can also
   run `uv run minecraft-remote doctor`, which checks your setup step by step.
2. **"Stopped: the pause menu is open in Minecraft.":** the game stayed paused.
   Click into the Minecraft window and run the program again.
3. **`SyntaxError` or `NameError` with a longer message:** these come from
   Python itself, not from Minecraft. Check the line it names for a missing
   quote mark or bracket, or a misspelled word.

## Next

[Lesson 2: Walk a square](02-walk-a-square.md)
