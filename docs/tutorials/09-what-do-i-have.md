# 9. What do I have?

The program looks in your inventory and tells you in chat how many of some
useful items you are carrying. Then it puts the best pickaxe you have into
your hand.

## What you will learn

**Lists** and **`elif`**. A list keeps several values in order, so a loop can
go through them. `elif` lets a program choose between more than two
possibilities.

## The program

```python
--8<-- "examples/beginner/09_what_do_i_have.py"
```

## Run it

Put a few things in your inventory first: some logs, a pickaxe or two. In
creative mode you can take them from the inventory screen. Close the inventory
screen before you run the program.

Replace the code in `main.py` with the program above, save it, and run:

```sh
uv run main.py
```

If you saved it as its own file, run `uv run 09_what_do_i_have.py` instead.
The chat should show one line for each item, such as `oak_log 12`, and then
say which pickaxe you are holding.

This program does not move your player or change your world.

## What the code does

1. `ITEMS = [...]` makes a **list**. The square brackets hold several values,
   separated by commas. Here every value is the name of an item.
2. `for item in ITEMS:` goes through the list in order. Each round, `item`
   holds the next name: first `"oak_log"`, then `"oak_planks"`, and so on.
3. `mc.count(item)` counts how many of that item are in your whole inventory,
   including the hotbar. If you have none, it gives `0`.
4. `mc.has("diamond_pickaxe")` is `True` when you have at least one diamond
   pickaxe.
5. `mc.hold("diamond_pickaxe")` puts it in your hand. If it is on the hotbar,
   that slot is selected. If it is further back in the inventory, it is
   swapped into the slot you are using.
6. The `if`/`elif`/`else` chain tries the pickaxes from best to worst. Python
   checks each test in order and runs the first one that is true. After that,
   it skips the rest of the chain.
7. `else:` runs only when none of the tests were true: you have no pickaxe.

Only one pickaxe is ever held. If you have both a diamond and an iron pickaxe,
the diamond test comes first, so the diamond one wins.

## Item names

Item names are written the same way as block names: lowercase, with `_`
instead of spaces. Press **F3 + H** in Minecraft to turn on advanced tooltips.
When you hover over an item, its full name appears, such as
`minecraft:oak_log`. You can leave out the `minecraft:` part.

The `*` wildcard from lesson 4 works here too:

| You write | What it counts |
| --- | --- |
| `mc.count("oak_log")` | Oak logs only |
| `mc.count("*_log")` | Logs from every kind of tree |
| `mc.has("*_pickaxe")` | Any pickaxe at all |
| `mc.hold("*_sword")` | Puts your best sword in your hand |

## Try changing it

1. Add your own items to the list, such as `"bread"` or `"diamond"`.
2. Only chat about items you have: inside the loop, put `if number > 0:` above
   the chat line.
3. Change the pickaxe chain to pick the best sword instead.
4. Add a total: make `total = 0` before the loop, add `total = total + number`
   inside it, and chat the total after the loop.
5. Replace the whole `if`/`elif`/`else` chain with one line:
   `mc.hold("*_pickaxe")`. With a `*` in the name, `hold` picks the best
   match by itself: netherite, then diamond, iron, stone, golden, and wooden
   last. The chain in this lesson is still a good way to learn `elif`, and
   it lets you chat a different message for each pickaxe.

## If something goes wrong

1. **Every number is `0`:** check the spelling of the names. Use `oak_log`,
   not `Oak Log`.
2. **The program stops with "Close the open screen before calling hold()":**
   the inventory or a chest is open. Close it and run the program again.
3. **The program stops with "You have no ... in your inventory":** you called
   `mc.hold(...)` for an item you do not have. Check with `mc.has(...)` first,
   like the program does. With a `*`, the message is
   `You have nothing matching *_pickaxe in your inventory.`

## Next

[Lesson 10: Your own ideas](10-your-own-ideas.md)
