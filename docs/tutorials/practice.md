---
hide:
  - toc
---

# Practice: predict the blocks

Read the program, then click the squares where it puts its blocks. No
Minecraft needed.

??? tip "How it works"

    1. Read the program. Go through the loop in your head, one round at a time.
    2. Click the squares where blocks belong. Click a block again to take it away.
    3. Press **Check my blocks**. Green blocks are right, red ones are wrong.
    4. Stuck? **Give me a hint** explains the idea. **Show me step by step** runs
       the program slowly and shows the line and the variables for every block.
    5. The numbers in a program change every time you open it. **New numbers**
       gives you the same exercise again with other numbers.

    A green number means you solved that exercise. Your browser remembers it.

<div id="block-practice">
<noscript>This page needs JavaScript to show the exercises.</noscript>
</div>

## How to read the pictures

The programs use `mc.position_ahead(forward, up, right)`, the same helper as
in [Build a tower](07-build-a-tower.md) and [Build a wall](08-build-a-wall.md):

| Number | Meaning |
| --- | --- |
| `forward` | How many steps in front of you. The first number in the brackets. |
| `up` | How high above the ground. `up=0` stands on the ground. |
| `right` | How far to your right. A negative number is to your left. |

The pictures come in three kinds:

- **Seen from above**: the blue arrow is your player. Up the page is
  `forward`, to the right is `right`.
- **Seen from where you stand**: you look at a wall in front of you. Up the
  page is `up`, to the right is `right`.
- **Seen from the side**: the blue arrow is your player, looking to the right.
  To the right is `forward`, up the page is `up`.

The exercises marked **3D** build in all three directions. There you place
one height at a time:

- Pick a height with the `up=0`, `up=1`, ... buttons above the picture.
- The picture shows that layer from above. Faint blocks are the layer below.
- **Your build in 3D** shows everything you placed so far. **Turn** looks at
  it from another side.

## Try it for real

Every exercise is a complete program. Copy one into a file, give yourself the
blocks, and run it in Minecraft. This is exercise 9:

```python
from minecraft_remote.easy import mc

for row in range(3):
    for column in range(-2, 3):
        spot = mc.position_ahead(3, up=row, right=column)
        mc.place_block(spot, block="stone")
```

`place_block` only reaches about 4 blocks and needs something to build on. For
the bigger pictures, swap the two lines inside the loop for
`mc.create_block(spot, block="stone")`, which works like creative mode. See
[Build: by hand and like in creative mode](../guides/building.md).
