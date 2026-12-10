# 3. What am I looking at?

Point your crosshair at something in Minecraft, run the program, and it tells
you in chat what you are looking at. The program has to decide what to say,
because the answer is different for a block, a creature, or empty sky.

## What you will learn

**Variables** and **`if`/`else`**. A variable is a name that stores a value so
you can use it later. `if`/`else` lets a program choose between different
actions.

## The program

```python
--8<-- "examples/beginner/03_what_am_i_looking_at.py"
```

## Run it

Look at a block in Minecraft, such as grass or a tree. Replace the code in
`main.py` with the program above, save it, and run:

```sh
uv run main.py
```

If you saved it as its own file, run `uv run 03_what_am_i_looking_at.py`
instead. The chat should say something like `You are looking at: Grass Block`.

## What the code does

1. `target = mc.looking_at` asks Minecraft what is under the crosshair and
   stores the answer in the variable `target`.
2. The answer is a **dictionary**: a collection of labels, each with a value.
   `target["type"]` reads the value with the label `"type"`.
3. `kind = target["type"]` stores that value in a new variable, `kind`. It is
   `"block"`, `"entity"` (a creature or object), or something else such as
   `"miss"` when you look at the sky.
4. `if kind == "block":` checks whether `kind` is exactly `"block"`. Two equals
   signs `==` mean "is the same as". One equals sign `=` means "store this".
5. When it is a block, `target["name"]` holds a readable name such as
   `"Oak Log"`. The program puts it in chat and prints the block's X, Y, and Z
   in the terminal.
6. `elif` means "else, if". It is checked only when the first test was false.
   When you look at a creature, `target["name"]` holds its name, such as
   `"Cow"`, and the program puts that in chat.
7. `else:` catches everything that is left over.

Only one of the three chat lines runs each time. The lines indented under the
test that matched run, and the others are skipped.

## Try changing it

1. Look at the sky and run the program. Then look at an animal and run it
   again.
2. Use `target["id"]` instead of `target["name"]`. What does the full ID look
   like?
3. Add another check inside the `block` part: if the block's `name` is
   `"Oak Log"`, chat `"That is a tree"`. Hint: put `if name == "Oak Log":`
   under `name = target["name"]`, and indent the chat line under it by four
   more spaces.
4. Store your own message in a variable, such as `greeting = "Look here: "`,
   and use `greeting + name` in the chat line.

## If something goes wrong

1. **It always says "nothing nearby":** the block is too far away. Walk closer
   so the crosshair is within a few blocks of it.
2. **`KeyError: 'x'`:** you read a label that this kind of target does not
   have. Creatures have a `name`, but not the block labels `x`, `y`, and `z`.
   Only read block labels inside the `if kind == "block":` part.
3. **The message is about the wrong block:** the program reads the crosshair
   when it starts. Aim first, then run it.

## Next

[Lesson 4: Find a tree](04-find-a-tree.md)
