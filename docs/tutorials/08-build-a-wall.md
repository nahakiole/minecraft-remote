# 8. Build a wall

A tower is one column of blocks. A wall is several columns side by side. The
program builds it row by row, starting at the bottom, two blocks in front of
you.

## What you will learn

**Nested loops** and **constants**. A nested loop is a loop inside another
loop. A constant is a setting at the top of the program that does not change
while it runs.

## The program

```python
--8<-- "examples/beginner/08_build_a_wall.py"
```

## Run it

You need at least 12 cobblestone in your inventory. In creative mode, take
some from the inventory. With cheats on, type `/give @s cobblestone 64`.
[Lesson 7](07-build-a-tower.md#before-you-start-get-some-blocks) has more ways
to get blocks.

Stand on flat ground with about five blocks of open space in front of you and
to your right. Replace the code in `main.py` with the program above, save it,
and run:

```sh
uv run main.py
```

If you saved it as its own file, run `uv run 08_build_a_wall.py` instead. A
wall four blocks wide and three blocks high should appear, starting straight
ahead of you and going to your right.

!!! warning "This program changes your world"

    It places blocks. Use a practice world, and press **Escape** to stop it at
    any time.

## What the code does

1. `WIDTH`, `HEIGHT`, and `BLOCK` are **constants**. Python does not treat
   them in any special way. Writing their names in capital letters tells
   people reading the program: this is a setting, change it here at the top.
2. `needed = WIDTH * HEIGHT` works out how many blocks the wall needs. `*`
   means multiply, so `4 * 3` is `12`.
3. `if not mc.has(BLOCK, needed):` checks there are enough blocks, like the
   tower did.
4. `for row in range(HEIGHT):` is the **outer loop**. It runs once for each
   row: `0` (the bottom), `1`, then `2`.
5. `for column in range(WIDTH):` is the **inner loop**. It is indented under
   the outer loop, so it runs completely for every row. Each time, it counts
   `0`, `1`, `2`, `3`.
6. `mc.position_ahead(2, up=row, right=column)` is two blocks in front of you,
   `row` blocks up, and `column` blocks to the right.
7. `print("Finished row", row + 1)` is indented under the outer loop, but not
   under the inner one. It runs once after each row is done.

Here is the order the blocks go in, seen from where you stand. Each number is
the order of one block:

```text
row 2:   9  10  11  12
row 1:   5   6   7   8
row 0:   1   2   3   4
       you are here, facing the wall
```

The inner loop finishes a whole row before the outer loop moves up. That
matters: every new block must touch a block that is already there. The bottom
row sits on the ground, and every block above sits on the row below.

!!! tip "Why two blocks ahead?"

    One block ahead is right next to you, and the end of a long wall could
    cut into the spot where you stand. Two blocks ahead leaves a gap, so the
    wall never touches you. Your reach is about four blocks. For a wider
    wall your player walks closer to the far end on its own.

## Try changing it

1. Change `WIDTH` to `5` and `HEIGHT` to `2`. How many blocks does it need?
2. Make the wall start on your left: use `right=column - 2`. Which column is
   straight in front of you now?
3. Swap the two `for` lines, so `column` is the outer loop. The wall is built
   column by column. Does it still work? Why?
4. Use a different block for the top row. Hint: inside the inner loop, use
   `if row == HEIGHT - 1:` to pick `"glass"`, and `else:` for `BLOCK`.
5. Once you know how the loops work, there is a shortcut. `mc.build(spots,
   block=BLOCK)` places a whole list of spots and works out the order by
   itself, and it skips spots that are already full. Make the list with the
   same two loops: start with `spots = []`, and in the inner loop write
   `spots.append(mc.position_ahead(2, up=row, right=column))` instead of
   `place_block`. After both loops, call `mc.build(spots, block=BLOCK)`.

## If something goes wrong

The program stops with a short message when a block cannot be placed. The
last line says why.

1. **"There is already a block at ...":** the space in front of you is not
   empty. Turn to face an open area, or break the old wall.
2. **"is too far away":** the wall is too high, or something blocks the way
   to its far end. Make `HEIGHT` smaller or build on open ground.
3. **"would float":** the ground under the wall is lower in one spot, so a
   bottom block has nothing to sit on. Build on flat ground.
4. **The wall is in a different place than you expected:**
   `position_ahead` uses the direction you face most: north, east, south, or
   west. If you look diagonally, it picks the closest one. Face straight ahead
   before you run the program. Placing a block may turn your player or walk
   it closer. That does not matter: the wall is counted from where you stood
   when the program started, so it stays in one line.

## Next

[Lesson 9: What do I have?](09-what-do-i-have.md)
