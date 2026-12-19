---
hide:
  - navigation
  - toc
---

# Practice

<div class="pp-panel" id="quiz" data-name="Speed quiz" markdown>

## Speed quiz

Have you not programmed for a while? This quiz brings it back in a few
minutes. You get 10 quick questions. Answer before the time bar runs out.

<div id="python-quiz">
<noscript>This page needs JavaScript to run the quiz.</noscript>
</div>

### Good to know

- Every round starts with easy warm-up questions and gets trickier.
- A question you miss is explained **step by step**: you see what Python does
  on every line, or an example that works. Then **it comes back** until you
  get it right, with other numbers, so you have to understand it and cannot
  just remember the answer. You finish the round when all 10 are solved.
- The topic **Write the code** has no clock. It tells you in plain words what
  to write, and you type the Python yourself. If it is not right yet, you get
  a pointer to the line to look at.
- Fast answers and answers in a row give more points.
- Turn your sound on: the quiz beeps, buzzes and plays a tune when you win.

### How to get a high score

1. Start with the speed **Calm** and one topic. Read the whole program before
   you answer.
2. When you get 3 stars (all 10 right on the first try), pick a faster speed.
3. At the end, read the questions you missed once more. They are the ones to
   practise.

Not sure about something? The [cheat sheet to print](../print-cheat-sheet.md)
has every idea from the quiz on one page.

</div>

<div class="pp-panel" id="predict" data-name="Predict the blocks" markdown>

## Predict the blocks

Read the program, then click the squares where it puts its blocks.

<div id="block-practice">
<noscript>This page needs JavaScript to show the exercises.</noscript>
</div>

### Good to know

1. Read the program. Go through the loop in your head, one round at a time.
2. Click the squares where blocks belong. Click a block again to take it away.
3. Press **Check my blocks**. Green blocks are right, red ones are wrong.
4. Stuck? **Give me a hint** explains the idea. **Show me step by step** runs
   the program slowly and shows the line and the variables for every block.
5. The numbers in a program change every time you open it. **New numbers**
   gives you the same exercise again with other numbers.

A green number means you solved that exercise. Your browser remembers it.

### How to read the pictures

The programs use `mc.position_ahead(forward, up, right)`, the same helper as
in [Build a tower](07-build-a-tower.md) and [Build a wall](08-build-a-wall.md):

| Number | Meaning |
| --- | --- |
| `forward` | How many steps in front of you. The first number in the brackets. |
| `up` | How high above the ground. `up=0` stands on the ground. |
| `right` | How far to your right. A negative number is to your left. |

The pictures come in three kinds:

- **Seen from above**: the little figure is your player. Up the page is
  `forward`, to the right is `right`.
- **Seen from where you stand**: you look at a wall in front of you. Up the
  page is `up`, to the right is `right`.
- **Seen from the side**: the little figure is your player, looking to the right.
  To the right is `forward`, up the page is `up`.

The exercises marked **3D** build in all three directions. There you place
one height at a time:

- Pick a height with the `up=0`, `up=1`, ... buttons above the picture.
- The picture shows that layer from above. Faint blocks are the layer below.
- **Your build in 3D** shows everything you placed so far. **Turn** looks at
  it from another side.

### Try it for real

Every exercise is a complete program. Copy one into a file, give yourself the
blocks, and run it in Minecraft. This is exercise 9:

```python
from minecraft_remote.easy import mc

for row in range(3):
    for column in range(-2, 3):
        spot = mc.position_ahead(3, up=row, right=column)
        mc.place_block(spot, block="stone")
```

`place_block` needs something to build on, and your player walks closer when a
spot is out of reach. For the bigger pictures, swap the two lines inside the loop for
`mc.create_block(spot, block="stone")`, which works like creative mode. See
[Build: by hand and like in creative mode](../guides/building.md).

</div>

<div class="pp-panel" id="finish" data-name="Finish the program" markdown>

## Finish the program

Here the picture comes first. The program has gaps: fill them so it builds
the goal.

<div id="cp-blanks">
<noscript>This page needs JavaScript to show the exercises.</noscript>
</div>

### Good to know

- Pick something for every gap, then press **Run my program**. The right
  picture shows what your program builds.
- Not the goal? Change a gap and run it again. Trying things out is fine, and
  programmers do it all day.
- Sometimes more than one answer builds the goal. Every one of them counts.
- **New numbers** gives you the same exercise with another goal.
- The pictures work like in [Predict the blocks](#how-to-read-the-pictures).
- A green number means you solved that exercise. Your browser remembers it.

</div>

<div class="pp-panel" id="fix" data-name="Fix the broken build" markdown>

## Fix the broken build

Each program has **one** wrong line. Find it, then pick the line that makes
the program build the right picture.

<div id="cp-bugs">
<noscript>This page needs JavaScript to show the exercises.</noscript>
</div>

### Good to know

- The left picture is what the program **should** build. The right picture is
  what it builds now.
- First click the line with the mistake. Then pick a better line. The right
  picture shows at once what your choice builds.
- **Show the difference** marks the squares where the two pictures differ.
- Programmers call a mistake in a program a **bug**, and finding it
  **debugging**. Comparing "what I wanted" with "what I got" is how they do it,
  too.
- The pictures work like in [Predict the blocks](#how-to-read-the-pictures).
- A green number means you solved that exercise. Your browser remembers it.

</div>

<div class="pp-panel" id="walk" data-name="Walk to the gold block" markdown>

## Walk to the gold block

Type a real Python program that walks your player to the gold block. The
first maps need only a few commands. The later ones need loops. The last six
are explorer maps: they are new every time, so your program has to look around.

<div id="cp-walk">
<noscript>This page needs JavaScript to show the exercises.</noscript>
</div>

### Good to know

These commands work here. They are the same as in Minecraft:

| Command | What it does |
| --- | --- |
| `mc.walk_forward(3)` | Walks 3 squares the way your player looks. |
| `mc.turn_left()` | Turns a quarter turn to the left. |
| `mc.turn_right()` | Turns a quarter turn to the right. |
| `mc.turn_around()` | Turns to look the other way. |
| `for step in range(3):` | Repeats the indented lines below it 3 times. |

- Stone and water stop you. The page tells you which line walked into them.
- The lines under a `for` line start with 4 spaces. The **Tab** key types
  them for you.
- Inside a loop you can use its variable as a number: `mc.walk_forward(step)`.
- Some maps allow only a few lines. Empty lines and the `import` line do not
  count.
- The buttons under the box add a line, if you do not want to type it.
- Your program stays in the box when you come back later.

#### Explorer maps

Maps 13 to 18 are made new for every run: a hallway of unknown length, a wall
with one gap, a winding path, a maze, emeralds to count and a path through
lava. Counting squares does not work there. Your program has to look at the
blocks around your player and decide what to do.

| Command | What it does |
| --- | --- |
| `mc.position_ahead(1)` | The square ahead of your player. |
| `mc.position_ahead(0, right=1)` | The square on its right. `right=-1` is the left. |
| `mc.position_ahead(1, up=-1)` | The floor of the square ahead. |
| `mc.block_at(spot)` | The block at that spot. |
| `block.is_air` | `True` when nothing is there, so you can walk in. |
| `block.name` | The name of the block, like `"lava"` or `"emerald_block"`. |
| `while test:` | Repeats the lines below it as long as the test is true. |
| `if test:`, `elif test:`, `else:` | Runs the lines below it only in that case. |
| `mc.chat(count)` | Shows a value in the chat. |

- Your program must reach the gold block on 3 different maps in a row.
- On the path, the maze and the lava map the run stops by itself on the gold
  block, so `while True:` is fine there. On the others your program has to
  end on the gold block.
- Lava does not stand in your way, it lies in the floor. Look at the floor
  before you step.
- **New map** shows another map without running your program.

Your program runs in Minecraft just as you typed it. Stand on flat ground with
some room around you, copy it into a file, and run it.
[Say hello](01-say-hello.md) shows how.

</div>

<div class="pp-panel" id="computer" data-name="Be the computer" markdown>

## Be the computer

Python runs a program one line at a time and remembers its variables. Here
**you** do that job: for every line, say what happens.

<div id="cp-trace">
<noscript>This page needs JavaScript to show the exercises.</noscript>
</div>

### Good to know

- The yellow line is the one that runs now. The page asks what it does.
- A line like `count = count + 2` first works out the right side with the old
  value, then stores the result.
- For an `if` or `while` line, say if its test is `True` or `False`. That
  decides which line runs next.
- For `mc.chat(...)`, type the text that shows up in the chat.
- In programs with a function, the page sometimes asks **which line runs
  next**. Type the number or click the line. A call jumps into the function,
  and `return` jumps back to the line that called it.
- **What is %?** and buttons like it explain a sign or word of the program,
  show examples, and ask you three quick questions.
- You can answer with the keyboard: **T** for True, **F** for False, **Enter**
  for OK and to go on. Just start typing to fill in an answer.
- **Python remembers** shows every variable and its newest value. Use it:
  real programmers look up values the same way.
- Two wrong tries and the page shows the answer. The number only turns green
  when you got every answer yourself.

</div>

<div class="pp-panel" id="playground" data-name="Playground" markdown>

## Playground

Type any program you like. The picture shows at once which blocks it places.
Or pick a numbered challenge and build what it shows.

<div id="pg-playground">
<noscript>This page needs JavaScript to show the playground.</noscript>
</div>

### Good to know

In **Free play** there is no task and nothing to solve. Change a number,
look at the picture, change it again.

The numbers are **challenges**, from a row of stone to a fountain, a
lighthouse and a castle:

- A challenge has two pictures side by side. **The goal** shows the finished
  build. **Your build** shows what your program places. They turn together
  when you drag one.
- In your build, see-through blocks show what is still missing.
- The program starts with one line for each kind of block you need, so you
  have the right block names. Change the spots and add your loops.
- A block that does not belong gets a red edge.
- **Hide missing blocks** takes the see-through blocks and red edges away, so
  you see only your own build. **Show missing blocks** brings them back.
- The line under the program counts how many blocks are right.
- Any program that builds the right blocks solves it. There is more than one
  way.
- A green number means you solved that challenge.

Your programs stay in your browser, one for free play and one for each
challenge.

While you type, a small list shows what fits: the commands after `mc.`,
the block names inside quotes, and your own variables. The arrow keys choose,
Enter or Tab takes the marked line, Esc closes the list.

**Step by step** runs your program one line at a time. It helps when a
program does something you did not expect:

- The orange line number is the line that runs next.
- **Next** runs that line. **Back** goes one step back. The left and right
  arrow keys do the same.
- Under the buttons you see every variable and its value. A variable that
  just changed has an orange edge.
- The picture shows the blocks placed so far.
- **Play** runs the steps one after another. The list next to it sets the
  speed: slow, normal or fast.
- Click a line number to set a **stop point**. It gets a red dot. Play stops
  when it reaches that line. Click the number again to take the dot away.
- **Stop Play when** takes a condition, for example `row == 2`. Play stops at
  the step where it turns true.
- The speed **To the next stop** jumps straight to the next stop point or to
  the step where your condition turns true.

**Start again** in a challenge asks first when you changed the program. If
you press it by mistake, Ctrl + Z (Cmd + Z on a Mac) brings your program
back.

These commands work in the playground. They are the same as in Minecraft:

| Command | What it does |
| --- | --- |
| `mc.position_ahead(2, up=1, right=3)` | A spot 2 blocks ahead, 1 up and 3 to the right |
| `mc.create_block(spot, block="stone")` | Puts a block on the spot. In the game it needs cheats |
| `mc.place_block(spot, block="stone")` | The same here. In the game your player places it by hand |
| `mc.remove_block(spot)` | Takes the block away again |
| `mc.walk_forward(2)`, `mc.walk_back(1)` | Moves your player |
| `mc.turn_left()`, `mc.turn_right()`, `mc.turn_around()` | Turns your player |
| `mc.chat("Hi")`, `print("Hi")` | Shows a text under the picture |

The creative commands for many blocks at once work too:

| Command | What it does |
| --- | --- |
| `mc.box(a, b)`, `mc.line(a, b)` | The spots of a box or a straight line between two spots |
| `mc.sphere(spot, 4)`, `mc.dome(spot, 4)`, `mc.circle(spot, 4)` | The spots of a ball, a half ball or a flat disc |
| `mc.cylinder(spot, 3, 6)`, `mc.pyramid(spot, 5)` | The spots of a round tower or a pyramid |
| `mc.create_blocks(spots, "glass")` | Puts a block on every spot of a shape |
| `mc.remove_blocks(spots)` | Takes the blocks of a shape away |
| `mc.build(spots, block="stone")` | Like `create_blocks`, but leaves blocks that are already there |
| `mc.fill(a, b, "stone")`, `mc.clear_area(a, b)` | Fills or empties the whole box between two spots |
| `mc.replace_blocks(a, b, "stone", "bricks")` | Swaps one kind of block for another inside a box |
| `spot.up(2)`, `spot.down()`, `spot.north()`, `spot.east(3)` | A spot next to another spot |
| `mc.offset(spot, forward=2, right=1)` | A spot counted from another spot, the way you look |
| `spot + (1, 0, 2)`, `spot - (0, 1, 0)` | A spot moved by x, y and z |
| `spot_a - spot_b`, `spot * 2`, `-spot` | Maths with spots: the way from one to the other, twice as far, the other way |
| `spot.distance_to(other)`, `spot.length` | How far apart two spots are |
| `spot.x`, `spot.y`, `spot.z`, `spot[0]` | The three numbers of a spot |

Add `hollow=True` to a shape or to `mc.fill` for only the outside. A shape is
a list of spots, so `len(mc.sphere(spot, 4))` tells you how many blocks it
needs. Press the **Shapes** example to see them at work.

From Python you can use variables, maths, `if`, `elif`, `else`, `for`,
`while`, `break`, `continue`, lists, `range`, `len`, `int`, `str`, `abs`,
`min` and `max`. `def` does not work here yet, and neither does a list written
with `for` inside the brackets.

The playground can draw these blocks:

- **Building blocks:** `stone`, `cobblestone`, `mossy_cobblestone`,
  `stone_bricks`, `bricks`, `dirt`, `grass_block`, `sand`, `clay`,
  `terracotta`, `oak_planks`, `birch_planks`, `spruce_planks`, `oak_log`,
  `birch_log`, `oak_leaves`, `glass`, `ice`, `snow_block`, `obsidian`,
  `netherrack`, `quartz_block`, `bookshelf`, `crafting_table`, `hay_block`,
  `pumpkin`, `melon`, `tnt`, `water` and `lava`.
- **Shiny blocks:** `gold_block`, `iron_block`, `diamond_block`,
  `emerald_block`, `redstone_block`, `lapis_block` and `glowstone`.
- **Wool:** `white`, `red`, `orange`, `yellow`, `lime`, `green`, `blue`,
  `light_blue`, `purple`, `pink` and `black`, for example `red_wool`.
- **Other things:** `oak_door`, `iron_door`, `torch`, `lantern`, `oak_fence`,
  `glass_pane`, `iron_bars`, `ladder`, `oak_slab`, `stone_slab`, `red_carpet`,
  `white_carpet`, `chest`, `red_bed`, `cake`, `cactus`, `poppy`, `dandelion`
  and `oak_sapling`.

A door is 2 blocks tall. Doors, fences, panes and ladders turn with your
player: they stand across the way your player looks when you place them.

The playground is simpler than the game. It stops at 4000 blocks. Blocks can float, your player walks
through blocks, and nothing needs to be in your inventory. When a build looks
right here, [try it in Minecraft](01-say-hello.md).

</div>
