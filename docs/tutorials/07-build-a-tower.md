# 7. Build a tower

Your player places blocks one on top of another, right in front of you, until
there is a small tower. Before it starts, the program checks that you have
enough blocks.

## What you will learn

**`range()` with a variable** and **arguments by name**. You used `range()` in
lesson 2. This time the loop number is used inside the loop, to say how high
each block goes. You will also see commands where you write the name of a
setting, such as `up=level`, so it is clear what each number means.

## Before you start: get some blocks

Placing a block uses a block from your [inventory](../glossary.md#inventory),
just like when you build by hand. You need at least four oak planks.

- **Creative mode:** press **E** to open the inventory, search for
  "oak planks", and drag a stack into your hotbar.
- **Cheats on:** type `/give @s oak_planks 64` in chat. This works in creative
  or survival mode, as long as the world allows cheats.
- **Survival without cheats:** chop a tree (lesson 5) and turn the logs into
  planks in your crafting grid by hand.

## The program

```python
--8<-- "examples/beginner/07_build_a_tower.py"
```

## Run it

Stand on flat ground with nothing in front of you. Replace the code in
`main.py` with the program above, save it, and run:

```sh
uv run main.py
```

If you saved it as its own file, run `uv run 07_build_a_tower.py` instead. A
tower four blocks high should appear one block in front of you.

!!! warning "This program changes your world"

    It places blocks. Use a practice world, and press **Escape** to stop it at
    any time.

## What the code does

1. `HEIGHT = 4` is how many blocks high the tower will be. `BLOCK` is the name
   of the block to use.
2. `mc.has(BLOCK, HEIGHT)` asks: do I have at least four oak planks? The
   answer is `True` or `False`.
3. `if not mc.has(...)` is true when you do **not** have enough. Then the
   program chats how many you have, with `mc.count(BLOCK)`, and tells you how
   to get more. The `else:` part is skipped, so nothing is built.
4. `for level in range(HEIGHT):` counts `0`, `1`, `2`, `3`. This time the
   number in `level` is used inside the loop.
5. `mc.position_ahead(1, up=level)` works out the position of a block in
   front of you. The first number, `1`, means one block forward. `up=level`
   means that many blocks above your feet. On the first round `level` is `0`,
   so the block is at your feet. On the next round it is one higher, and so
   on.
6. `mc.place_block(spot, block=BLOCK)` puts an oak plank in your hand and
   places it at `spot`.

## Arguments by name

The values you put between the brackets of a command are called
[arguments](../glossary.md#argument). You can give them in order, or by name:

| You write | What it means |
| --- | --- |
| `mc.position_ahead(1)` | 1 block forward, at feet level |
| `mc.position_ahead(1, up=2)` | 1 block forward, 2 blocks up |
| `mc.position_ahead(2, up=0, right=1)` | 2 blocks forward, at feet level, 1 to the right |
| `mc.place_block(spot, block="oak_planks")` | Place an oak plank at `spot` |

Writing `up=` and `block=` makes the line easier to read. You can tell what
each value is for without looking it up.

## Rules for placing blocks

Minecraft has the same rules for your program as for you:

- A new block must **touch a block that is already there**. The ground counts.
  That is why the tower starts at your feet and grows upward: each block sits
  on the one below it.
- The spot must be **empty**, and **not where you are standing**.
- The spot must be **within reach**, about four blocks from you. Your player
  walks closer when a spot is too far away, but it cannot reach higher. Do not
  make the tower much higher than 5 blocks.

## Try changing it

1. Change `HEIGHT` to `5`. Do you have enough planks?
2. Use a different block, such as `"cobblestone"` or `"glass"`. You need that
   block in your inventory.
3. Use `mc.position_ahead(2, up=level)` so the tower is two blocks away.
4. After the loop, place one more block of a different kind on top with
   `mc.place_block(mc.position_ahead(1, up=HEIGHT), block="glowstone")`.
5. Run the program twice without moving. What happens the second time, and
   why?
6. Before placing, check the spot with `mc.block_at(spot).is_air`. It is
   `True` when the spot is empty. Put the `place_block` line under
   `if mc.block_at(spot).is_air:`, indented four more spaces. Now run the
   program twice. What happens the second time?

## If something goes wrong

If Minecraft cannot place a block, the program stops with a short message.
The last line explains why, for example:

```text
Your program stopped. Here is what went wrong:
It happened at line 16 of main.py:
    mc.place_block(spot, block=BLOCK)
MinecraftRemoteTargetError: There is already a block at (12, -60, -3): oak_planks.
```

1. **"There is already a block at ...":** something is in the way. Turn to
   face an empty spot, or remove the old tower.
2. **"Is something standing there, maybe you?":** you are standing too close
   to the spot. Step back a little, so you are in the middle of your block, and
   try again.
3. **"would float":** there is no block underneath, for example because you
   stand at the edge of a hole. Move to flat ground.
4. **"is too far away":** the tower is too high to reach. Use a smaller
   `HEIGHT`.
5. **"You have no oak_planks in your inventory":** get some planks first, as
   shown at the top of this page.
6. **"The Minecraft Remote mod in your game is too old":** placing blocks needs a newer version of the mod. Run
   `uv run minecraft-remote install` and restart Minecraft.

## Next

[Lesson 8: Build a wall](08-build-a-wall.md)
