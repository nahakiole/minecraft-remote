# 2. Walk a square

Your player walks forward, turns right, and does that four times. That makes
a square. You only write the walking and turning once, and a loop
repeats it for you.

## What you will learn

The **`for` loop** and **indentation**. A loop runs the same lines several
times. This saves you from copying the same lines again and again.

## The program

```python
--8<-- "examples/beginner/02_walk_a_square.py"
```

## Run it

Stand somewhere flat with open space around you. Replace the code in `main.py`
with the program above, save it, and run:

```sh
uv run main.py
```

If you saved it as its own file, run `uv run 02_walk_a_square.py` instead.

Your player should walk a square and end up where it started, or very close
to it. Short walks are exact: `walk_forward(3)` moves 3 blocks and the player
stands still before the next line runs. A block or an animal in the way can
still push you off.

!!! warning "Escape is your stop button"

    Press **Escape** if your player walks somewhere you do not want it to go.

## What the code does

1. `SIDE_LENGTH = 3` makes a **variable**: a name that stores a value. Here
   `SIDE_LENGTH` stores the number 3.
2. `SIDES = 4` stores how many sides the square has. Names written in capital
   letters near the top are settings you can change.
3. `mc.chat("Walking a square")` tells you the program has started.
4. `for side in range(SIDES):` starts the loop. `range(4)` counts `0`, `1`,
   `2`, `3`. Each time round, `side` holds the next number.
5. The three lines under `for` start with four spaces. They are the **loop
   body**, and they run once for every number.
6. `print("Walking side", side + 1)` shows which side you are on. It adds 1
   because people count from 1, but `range` counts from 0.
7. `mc.walk_forward(SIDE_LENGTH)` walks three blocks forward.
8. `mc.turn_right(90)` turns a quarter of a full circle to the right.
9. `mc.chat("Done walking")` has no spaces in front, so it is not part of the
   loop. It runs once, after the loop has finished.

## Indentation

The spaces at the start of a line are called **indentation**. Python uses them
to see which lines belong together. The line that ends with a colon `:` opens a
block, and every line indented under it belongs to that block.

| Line | Spaces | Belongs to |
| --- | --- | --- |
| `for side in range(SIDES):` | 0 | the program |
| `print("Walking side", side + 1)` | 4 | the loop |
| `mc.walk_forward(SIDE_LENGTH)` | 4 | the loop |
| `mc.turn_right(90)` | 4 | the loop |
| `mc.chat("Done walking")` | 0 | the program, after the loop |

Use four spaces for each step in. Most code editors add them for you when you
press Enter after a colon.

## Try changing it

1. Make the square bigger by changing `SIDE_LENGTH` to `5`.
2. Change `SIDES` to `3` and `turn_right(90)` to `turn_right(120)`. What shape
   do you get?
3. Use `mc.turn_left(90)` instead. Which way does the square go now?
4. Add `mc.jump()` inside the loop, so your player jumps at every corner.
5. Indent `mc.chat("Done walking")` by four spaces. What happens now, and why?

## If something goes wrong

1. **The player bumps into something and the shape is wrong:** move to an
   open, flat area. A Superflat world works well.
2. **The program stops with `MinecraftRemoteNavigationError`:** the short
   message shows the `mc.walk_forward(...)` line, then something like
   `I only walked 1.3 of 4 blocks. oak_log is in the way.`
   Something taller than one block blocked the path. (A single one-block step
   is hopped over.) Clear the way and try again. If it says
   `MinecraftRemoteTimeoutError` and `because it took too long`, the player
   was too slow, for example in water.
3. **`IndentationError`:** a line has the wrong number of spaces at the start.
   Line it up with the lines around it.
4. **Only the first side runs, or the chat message appears four times:** check
   which lines are indented under `for`. Every line of the loop body needs the
   same four spaces, and the last chat line needs none.

## Next

[Lesson 3: What am I looking at?](03-what-am-i-looking-at.md)
