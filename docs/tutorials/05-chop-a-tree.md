# 5. Chop a tree

Now your player walks to a tree and chops a few logs. Sometimes the next log
is hidden behind another block or too high to reach. Instead of crashing, the program
notices the problem, says so in chat, and stops politely.

## What you will learn

**`try`/`except`** and **loops that stop**. `try` runs some lines, and
`except` says what to do if one of them fails. A loop with a fixed limit, plus
`break` to leave early, makes sure the program can never run forever.

## The program

```python
--8<-- "examples/beginner/05_chop_a_tree.py"
```

## Run it

Stand near a small tree. An axe in your hand makes it faster, but it works
with an empty hand too. Replace the code in `main.py` with the program above,
save it, and run:

```sh
uv run main.py
```

If you saved it as its own file, run `uv run 05_chop_a_tree.py` instead. Your
player should walk to the tree and mine some of its logs, usually starting
with the lowest ones.

!!! warning "This program breaks blocks"

    Use a practice world. Press **Escape** to stop the program at any time.

## What the code does

1. The first line imports `MinecraftRemoteTargetError`. This is the name of
   the error Minecraft Remote uses when it cannot reach a block. Python needs
   to know the name before `except` can use it.
2. `MAX_LOGS = 4` is the most logs the program will try to chop.
3. The first `nearest_block` search, the check for `None`, and `walk_to` work
   like lesson 4. Everything after that is indented under `else:`, so it only
   runs when there is a tree.
4. `chopped = 0` makes a **counter**: a variable that starts at zero and goes
   up by one each time a log breaks.
5. `for round_number in range(MAX_LOGS):` runs the loop at most four times.
   This is a **bounded loop**: it has a limit, so it always ends.
6. Each round, `nearest_block("*_log", radius=4)` searches again, but only
   close by. After a log breaks, the next nearest log is a different one.
7. `break` leaves the loop straight away. The program uses it when there are
   no more logs nearby.
8. `try:` starts the lines that might fail. `mc.walk_to(log)` steps up to
   this log first, because the next log is often a little further away than
   the last one. Then `mc.mine_block(log)` aims at the log, checks that it is
   really under the crosshair and within reach, then holds the attack button
   until it breaks.
9. `chopped = chopped + 1` adds one to the counter. It only runs if mining
   worked.
10. `except MinecraftRemoteTargetError:` runs if `mine_block` could not reach
    the log, for example because it was too high or another log was in the
    way. A few leaves in front are not a problem: `mine_block` breaks them
    first. The program chats a
    message and uses `break` to stop. Without `try`, the program would stop
    with an error message instead.
11. After the loop, the program tells you how many logs it chopped.

## Try changing it

1. Change `MAX_LOGS` to `1` so it chops only one log. Then try `8`.
2. Search for `"oak_log"` instead of `"*_log"` in both places, so it only
   chops oak.
3. Change the polite message in the `except` part to your own words.
4. After the loop, add an `if`: when `chopped` is `0`, chat a different
   message, such as `"This tree was too tricky"`.
5. Add `mc.chat("You now have", mc.count("*_log"), "logs")` at the end. Lesson
   9 explains `count`.

## If something goes wrong

1. **It stops with "I cannot reach the next log":** the log is hidden or too
   high. Move to a clearer spot, or pick a smaller tree.
2. **The program stops with `MinecraftRemoteTimeoutError` at the
   `mc.mine_block(log)` line:** the message says
   `Breaking the block at (x, y, z) took too long. Try holding a better tool.`
   Put `mc.hold("*_axe")` before the loop if you have an axe.
3. **It mines a log from a different tree:** the search finds the nearest log,
   which is not always on the same tree. Try a tree with space around it.

## Next

[Lesson 6: Animal spotter](06-animal-spotter.md)
