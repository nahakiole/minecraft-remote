# 10. Your own ideas

You have finished the lessons. You now know enough Python to invent your own
Minecraft programs.

## What you learned

| Idea | Lesson |
| --- | --- |
| Running a program, top to bottom | [1. Say hello](01-say-hello.md) |
| `for` loops and indentation | [2. Walk a square](02-walk-a-square.md) |
| Variables and `if`/`else` | [3. What am I looking at?](03-what-am-i-looking-at.md) |
| `None` and checking results | [4. Find a tree](04-find-a-tree.md) |
| `try`/`except` and loops that stop | [5. Chop a tree](05-chop-a-tree.md) |
| Functions and dictionaries | [6. Animal spotter](06-animal-spotter.md) |
| `range()` with a variable, arguments by name | [7. Build a tower](07-build-a-tower.md) |
| Nested loops and constants | [8. Build a wall](08-build-a-wall.md) |
| Lists and `elif` | [9. What do I have?](09-what-do-i-have.md) |

## Where to go next

- **[Challenges](challenges.md):** 65 short tasks in twelve groups, from
  walking a triangle to a quiz that reads your typed answers, a walker
  that climbs out of a pit, and a farmer that grows wheat. Each has a hint
  and a full solution.
- **[Project ideas](project-ideas.md):** bigger projects with no solution to
  copy, such as a house builder or a "Simon says" game.
- **[Cheat sheet](../cheat-sheet.md):** every command from the lessons on one
  page.
- **Guides:** more commands and more detail.
    - [Movement and looking](../guides/movement-looking.md)
    - [Observe the world](../guides/observing-world.md)
    - [Mine blocks](../guides/mining.md)
    - [Inventory and crafting](../guides/inventory-crafting.md)
    - [Python tips and tricks](../guides/python-tips.md)
    - [From easy mode to a real program](../guides/project-structure.md)

## Quick ideas

Not sure where to start? Try one of these. Each one changes a lesson program
a little.

1. **Signature tower:** change lesson 7 so each level of the tower uses a
   different block from a list.
2. **Square patrol:** walk the square from lesson 2, and at every corner chat
   what you are looking at, like lesson 3.
3. **Pickaxe, then dig:** use lesson 9 to hold your best pickaxe, then mine
   the block under your crosshair with `mc.mine_block()`.
4. **Animal greeter:** find the nearest animal like lesson 6, walk to it like
   lesson 4, and chat "Hello" with its name.
5. **Planks from your logs:** after lesson 5, add `mc.craft("planks")` at the
   end and chat how many planks you have with `mc.count("*_planks")`.
6. **Night or day?** Chat the time with `mc.clock`, and a warning when
   `mc.is_day` is `False`.

## Let the player choose

Your programs can ask you a question while they run. `mc.ask(...)` shows the
question in the chat and waits. You press **T**, type the answer, and press
**Enter**. Here the player picks how tall the tower from lesson 7 should be:

```python
from minecraft_remote.easy import mc

mc.resume_game()
answer = mc.ask("How tall should the tower be? Type 1, 2, 3, or 4", timeout=60)

if answer is None:
    mc.chat("No answer, so no tower")
elif answer.strip() in ["1", "2", "3", "4"]:
    height = int(answer.strip())
    for level in range(height):
        mc.place_block(mc.position_ahead(2, up=level), block="cobblestone")
    mc.chat("Built a tower", height, "blocks tall")
else:
    mc.chat("I can only build 1 to 4 blocks high")
```

`ask` gives back the text you typed, or `None` when nobody answered within
`timeout` seconds. Text is not a number, so `int(...)` turns `"3"` into `3`.
The `in` check makes sure the answer is one of the numbers the tower can
reach. Try asking for the block too.

## Make it yours

Here is a good way to plan your own program:

1. Say in one sentence what the player should do.
2. Split it into small steps: find, walk, look, check, act.
3. Match each step to a command you already know. The
   [cheat sheet](../cheat-sheet.md) helps here.
4. Write it one step at a time, running the program after each step.

!!! tip "Work in small steps"

    Add one or two lines, run the program, and check what happened. It is
    much easier to find a mistake in two new lines than in twenty.

!!! warning "Escape is your stop button"

    Press **Escape** whenever a program does something you did not expect.
    Keep using a practice world, and give every loop a limit.
