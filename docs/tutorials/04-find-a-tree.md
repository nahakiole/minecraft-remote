# 4. Find a tree

The program searches the blocks around you for the nearest tree log. If it
finds one, your player turns to face it and walks over. If there is no tree
nearby, the program says so instead.

## What you will learn

**`None` and checking results**. Some commands do not always find an answer.
When a search finds nothing, Python gives you the special value `None`, which
means "nothing here". A careful program checks for `None` before it uses the
result.

## The program

```python
--8<-- "examples/beginner/04_find_a_tree.py"
```

## Run it

Stand within about 12 blocks of a tree. Replace the code in `main.py` with the
program above, save it, and run:

```sh
uv run main.py
```

If you saved it as its own file, run `uv run 04_find_a_tree.py` instead. Your
player should turn toward the tree and walk until it is about two blocks away.

!!! tip "Trees in a flat world"

    A Superflat world has no trees. Plant a few saplings and use bone meal on
    them, or try this lesson in a normal world.

## What the code does

1. `SEARCH_RADIUS = 12` sets how far to look, in blocks.
2. `mc.nearest_block("*_log", radius=SEARCH_RADIUS)` searches for the closest
   block whose name ends in `_log`. The `*` is a **wildcard**: it matches any
   text, so `"*_log"` finds oak logs, birch logs, spruce logs, and the rest.
3. The result is stored in `log`. It is either a block or `None`.
4. `if log is None:` checks whether the search found nothing. Use `is` to
   compare with `None`. When it is `None`, the program chats a message, and
   the `else:` part is skipped. The program has nothing left to do, so it
   ends.
5. The lines under `else:` only run when a log was found, so they can safely
   use it.
6. `print("Found", log)` prints something like
   `Found Block('oak_log' at 3, 64, -2)`.
7. `log.distance` is how far away the log was, and `round(...)` removes the
   decimals. Like `print`, `mc.chat` takes several values separated by commas
   and puts a space between them.
8. `mc.look_at(log)` turns the camera toward the log.
9. `mc.walk_to(log)` walks to the log and stops about two blocks in front.

!!! info "Good to know"

    To get to the tree, `walk_to` may break leaves, dig through dirt, or place
    a block of dirt or cobblestone from your inventory, when that is much
    shorter than walking around. To keep the world as it is and keep your
    blocks, write
    `mc.walk_to(log, break_leaves=False, dig_earth=False, place_blocks=False)`.
    Do that near your own builds or a friend's house.

## Try changing it

1. Search for `"birch_log"` instead of `"*_log"`. Now it only finds birch
   trees.
2. Make `SEARCH_RADIUS` smaller, such as `4`, and stand far from any tree. You
   should see the "No tree nearby" message.
3. Look for something else, such as `"dandelion"`, `"water"`, or
   `"crafting_table"`. Change the chat messages to match.
4. Add `print(log.x, log.y, log.z)` under `else:` to see where the log is.
   What happens if you put it above the `if` instead, and no tree is nearby?

## If something goes wrong

1. **"No tree nearby" even though you can see one:** the tree is further away
   than `SEARCH_RADIUS`. Walk closer, or raise the number. The highest useful
   value is 16.
2. **The program stops with `MinecraftRemoteNavigationError` or
   `MinecraftRemoteTimeoutError`:** the short message points at the
   `mc.walk_to(log)` line, and a message such as
   `I could not find a safe way to walk to (12, 64, -3). ...`. The program
   could not find a safe path to the tree, for example across water or up a
   cliff. If the message says `you have no dirt or cobblestone to place`, a
   few blocks would have made a way. Move to flatter ground and try again.
3. **`AttributeError: 'NoneType' object has no attribute ...`:** the program
   used `log` when it was `None`. Keep every line that uses `log` under
   `else:`.
4. **It walks to a log you cannot see:** the search sees through walls and
   leaves. It finds the nearest log even if it is behind something.

## Next

[Lesson 5: Chop a tree](05-chop-a-tree.md)
