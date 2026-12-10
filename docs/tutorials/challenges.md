# Challenges

These challenges mix the ideas from the [lessons](index.md). Each one has a
goal, a list of the lessons it builds on, a hint, and one complete program
that solves it. The newer ones also say what you need in your world or
inventory. Try it yourself first. Open the hint if you get stuck, and
only open the solution when you have had a good go.

There is no single right answer. If your program does the job, it is a good
program, even if it looks different from the one here.

!!! warning "Practice world and the stop button"

    Use a single-player practice world for every challenge. Some of them
    place or break blocks. Press **Escape** in Minecraft to stop a program.
    The solutions wait with `mc.wait(...)`, which notices Escape too, so even
    a program that only waits and chats stops.

!!! tip "Getting blocks for the building challenges"

    The building challenges need blocks in your inventory. In creative mode,
    take them from the inventory screen. With cheats on, use `/give`, for
    example `/give @s oak_planks 64`. Block names are on the
    [coordinates page](../concepts/coordinates.md#block-names).

Every solution starts with `from minecraft_remote.easy import mc`, like the
lessons. Replace the code in `main.py` with it and run `uv run main.py`.

## Starter challenges

These use walking, turning, looking, and chat. Nothing in your world changes.

### 1. Walk a triangle

Walk in a triangle and end up roughly where you started.

**Builds on:** [lesson 2](02-walk-a-square.md).

??? tip "Hint"

    A square has 4 sides and 4 turns of 90 degrees. A triangle has 3 sides.
    All the turns of any shape add up to one full circle, 360 degrees. So
    each turn of a triangle is 360 divided by 3.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    SIDE_LENGTH = 4

    mc.resume_game()
    mc.chat("Walking a triangle")

    for side in range(3):
        mc.walk_forward(SIDE_LENGTH)
        mc.turn_right(120)

    mc.chat("Back where I started, roughly")
    ```

### 2. A spiral that grows

Walk a square spiral: each side is one block longer than the one before.

**Builds on:** [lesson 2](02-walk-a-square.md).

??? tip "Hint"

    Use the loop number to work out the length of each side. `range(8)`
    counts 0 to 7, so `side + 1` is 1 to 8. Find a big open area first. The
    last side is 8 blocks long.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    SIDES = 8

    mc.resume_game()
    mc.chat("Walking a spiral")

    for side in range(SIDES):
        length = side + 1
        print("Side", side + 1, "is", length, "blocks long")
        mc.walk_forward(length)
        mc.turn_right(90)

    mc.chat("Spiral finished")
    ```

### 3. Dance routine

Make your player dance: jump, turn, sneak, and look around, a few times in a
row.

**Builds on:** [lesson 2](02-walk-a-square.md).

??? tip "Hint"

    Put a few moves inside a `for` loop. Useful moves are `mc.jump()`,
    `mc.turn_left(90)`, `mc.turn_around()`, `mc.sneak(0.5)`,
    `mc.look_up(30)`, and `mc.look_straight()`. Press **F5** in Minecraft to
    watch from outside your player.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    ROUNDS = 3

    mc.resume_game()
    mc.chat("Let's dance")

    for dance_round in range(ROUNDS):
        mc.jump()
        mc.turn_left(90)
        mc.jump()
        mc.turn_right(90)
        mc.sneak(0.5)
        mc.turn_around()
        mc.look_up(30)
        mc.look_straight()

    mc.chat("Thank you, thank you")
    ```

### 4. How far did I walk?

Store your position, walk forward five blocks, then work out how much your X
and Z numbers changed.

**Builds on:** [lesson 1](01-say-hello.md), [coordinates](../concepts/coordinates.md).

??? tip "Hint"

    Store the first position: `start = mc.player_position`. Store the second
    one in `end`. Then `end.x - start.x` is how much X changed. Only one of X
    and Z changes much, depending on which way you face.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    DISTANCE = 5

    mc.resume_game()

    start = mc.player_position
    mc.walk_forward(DISTANCE)
    end = mc.player_position

    x_change = round(end.x - start.x, 1)
    z_change = round(end.z - start.z, 1)

    mc.chat("X changed by", x_change)
    mc.chat("Z changed by", z_change)
    print("Start:", start)
    print("End:", end)
    ```

### 5. Look around

Turn in a full circle in four steps. After each turn, say in chat what is
under the crosshair.

**Builds on:** [lesson 2](02-walk-a-square.md), [lesson 3](03-what-am-i-looking-at.md).

??? tip "Hint"

    Put lesson 3's `if`/`elif`/`else` inside lesson 2's `for` loop. Read
    `mc.looking_at` again in every round, because the answer changes after
    each turn. Stand near some blocks or animals so there is something to
    see.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    mc.resume_game()

    for turn in range(4):
        target = mc.looking_at
        if target["type"] == "block":
            mc.chat("Turn", turn + 1, "- I see a block:", target["name"])
        elif target["type"] == "entity":
            mc.chat("Turn", turn + 1, "- I see a creature:", target["name"])
        else:
            mc.chat("Turn", turn + 1, "- I see nothing close")
        mc.turn_right(90)
    ```

### 6. Tree counter

Count how many tree logs are within 16 blocks of you, and say how far away the
nearest one is.

**Builds on:** [lesson 4](04-find-a-tree.md).

??? tip "Hint"

    `mc.find_nearby_blocks("*_log", radius=16)` gives a list of every log,
    nearest first. `len(logs)` is how many items the list has. Remember that
    one tree has several logs, so this counts logs, not trees.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    mc.resume_game()

    logs = mc.find_nearby_blocks("*_log", radius=16)
    mc.chat("I can find", len(logs), "logs within 16 blocks")

    if logs:
        nearest = logs[0]
        mc.chat("The nearest is", nearest.name, round(nearest.distance), "blocks away")
    ```

### 7. Adventure checklist

Check your inventory for a list of things you want on an adventure. Chat what
is packed and what is missing.

**Builds on:** [lesson 9](09-what-do-i-have.md).

??? tip "Hint"

    Make a list of item names. Wildcards work, so `"*_pickaxe"` means any
    pickaxe. Loop over the list and use `mc.has(item)`. Keep a counter of
    missing things, like the log counter in lesson 5.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    CHECKLIST = ["*_pickaxe", "*_sword", "torch", "bread"]

    mc.resume_game()

    missing = 0
    for item in CHECKLIST:
        if mc.has(item):
            mc.chat("Packed:", item)
        else:
            mc.chat("Missing:", item)
            missing = missing + 1

    if missing == 0:
        mc.chat("Ready for an adventure")
    else:
        mc.chat("Not ready yet.", missing, "things are missing")
    ```

### 8. Clock tower

Chat the time once a minute, five times.

**Builds on:** [lesson 2](02-walk-a-square.md).

??? tip "Hint"

    Add `import time` at the top. `time.strftime("%H:%M")` gives the time on
    your computer, such as `"16:05"`. This is the real time, not the time in
    Minecraft. `mc.wait(60)` waits 60 seconds. The program runs for five
    minutes. Press **Escape** in Minecraft to stop it early.

??? example "One way to solve it"

    ```python
    import time

    from minecraft_remote.easy import mc

    MINUTES = 5

    mc.resume_game()

    for minute in range(MINUTES):
        now = time.strftime("%H:%M")
        mc.chat("Bong! The time is", now)
        mc.wait(60)

    mc.chat("The clock tower is going to sleep")
    ```

### 9. Health report

Read your health and chat a different message depending on how healthy you
are.

**Builds on:** [lesson 3](03-what-am-i-looking-at.md), [lesson 9](09-what-do-i-have.md).

??? tip "Hint"

    `mc.state()` returns a dictionary, like `mc.looking_at` does. Read
    `mc.state()["health"]`. Full health is `20`, and each heart is 2. Use
    `if`, `elif`, and `else` to pick a message. `>=` means "greater than or
    equal to".

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    mc.resume_game()

    state = mc.state()
    health = state["health"]
    food = state["food"]
    mc.chat("Health:", health, "out of 20. Food:", food, "out of 20")

    if health >= 18:
        mc.chat("Feeling great")
    elif health >= 10:
        mc.chat("A bit hurt. Be careful")
    else:
        mc.chat("Badly hurt. Eat something and rest")
    ```

## Builder challenges

These place or break blocks. Every new block must touch a block that is
already there, cannot go where you stand, and must be within about four
blocks of you. [Lesson 7](07-build-a-tower.md#rules-for-placing-blocks) has
the full rules.

### 10. Lighthouse

Build a tower with a different block on top, such as glowstone.

**Builds on:** [lesson 7](07-build-a-tower.md).

??? tip "Hint"

    Build the tower like lesson 7. After the loop, the next free spot on top
    is `mc.position_ahead(1, up=HEIGHT)`, because the levels used were `0`
    to `HEIGHT - 1`. Check you have both kinds of block first.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    HEIGHT = 4
    TOWER_BLOCK = "stone_bricks"
    LIGHT_BLOCK = "glowstone"

    mc.resume_game()

    if not mc.has(TOWER_BLOCK, HEIGHT):
        mc.chat("I need", HEIGHT, TOWER_BLOCK)
    elif not mc.has(LIGHT_BLOCK):
        mc.chat("I need one", LIGHT_BLOCK, "for the top")
    else:
        for level in range(HEIGHT):
            mc.place_block(mc.position_ahead(1, up=level), block=TOWER_BLOCK)
        mc.place_block(mc.position_ahead(1, up=HEIGHT), block=LIGHT_BLOCK)
        mc.chat("The lighthouse is shining")
    ```

### 11. A staircase you can climb

Build stairs in front of you: one block high, then two, then three, then
four. Then climb them yourself.

**Builds on:** [lesson 7](07-build-a-tower.md), [lesson 8](08-build-a-wall.md).

??? tip "Hint"

    Each step is a small tower. Step 0 is 1 block high, step 1 is 2 blocks
    high, and so on, so the inner loop is `range(step + 1)`. Build each step
    from the bottom up, so every block sits on the one below. The last step
    is 4 blocks away and 4 high, which is near the edge of your reach.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    STEPS = 4
    BLOCK = "oak_planks"

    mc.resume_game()

    needed = 0
    for step in range(STEPS):
        needed = needed + step + 1

    if not mc.has(BLOCK, needed):
        mc.chat("The staircase needs", needed, BLOCK)
    else:
        for step in range(STEPS):
            # Each step is a column. Step 0 is 1 block high, step 1 is 2 high...
            for level in range(step + 1):
                spot = mc.position_ahead(step + 1, up=level)
                mc.place_block(spot, block=BLOCK)
        mc.chat("The staircase is ready. Jump up the steps")
    ```

### 12. Fence around you

Build a square fence, 5 by 5, around where you stand. Leave a gap in front of
you so you can get out.

**Builds on:** [lesson 8](08-build-a-wall.md).

??? tip "Hint"

    Loop `forward` and `right` from -2 to 2 with `range(-2, 3)`. Negative
    `forward` is behind you, negative `right` is to your left. A spot is on
    the edge when either number is -2 or 2. `abs()` removes the minus sign,
    so `abs(-2)` is `2`. You need 15 oak fences. The whole fence is within
    reach, so you do not need to move.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    BLOCK = "oak_fence"

    mc.resume_game()
    mc.chat("Building a fence around me")

    for forward in range(-2, 3):
        for right in range(-2, 3):
            on_the_edge = abs(forward) == 2 or abs(right) == 2
            is_the_gate = forward == 2 and right == 0
            if on_the_edge and not is_the_gate:
                mc.place_block(mc.position_ahead(forward, right=right), block=BLOCK)

    mc.chat("Done. The gap in front of you is the way out")
    ```

### 13. A 5 by 5 floor

Build a flat square platform of 5 by 5 blocks in front of you.

**Builds on:** [lesson 8](08-build-a-wall.md).

??? tip "Hint"

    The far side is too far to reach from where you start, so the player has
    to move. A push or a bump can still move you a little, so work out all
    25 positions **before** you move, and store them in a list. Then walk to the far end and build
    the rows from far to near while walking backward. That way you never
    stand where a block has to go, and never have to climb onto the
    platform. `mc.build(spots, block=BLOCK)` places a whole row at once. You
    need open, flat ground about 7 blocks ahead.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    SIZE = 5
    BLOCK = "smooth_stone"

    mc.resume_game()

    if not mc.has(BLOCK, SIZE * SIZE):
        mc.chat("The floor needs", SIZE * SIZE, BLOCK)
    else:
        # Work out every position first, before moving. The positions stay the
        # same even if something bumps the player later.
        rows = []
        for row in range(SIZE):
            spots = []
            for column in range(SIZE):
                spots.append(mc.position_ahead(2 + row, right=column - 2))
            rows.append(spots)

        # Walk to the far end, then build the rows from far to near while
        # walking backward, so the player never stands on the new floor.
        mc.walk_forward(SIZE - 1)
        for row in range(SIZE - 1, -1, -1):
            mc.build(rows[row], block=BLOCK)
            mc.walk_back(1)

        mc.chat("The floor is finished")
    ```

### 14. Stepped pyramid

Build the front of a pyramid: a row of 7 blocks, then 5 on top, then 3, then 1.

**Builds on:** [lesson 8](08-build-a-wall.md).

??? tip "Hint"

    Each layer is two blocks shorter, one from each end. With
    `range(-3 + layer, 4 - layer)`, layer 0 goes from -3 to 3 and layer 3 is
    only 0. Why not only the outline, with a hollow middle? The blocks on the
    sloped edge would only touch the layer below at a corner, and a block
    that only touches at a corner would float.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    LAYERS = 4
    BLOCK = "sandstone"

    mc.resume_game()

    for layer in range(LAYERS):
        # Layer 0 goes from -3 to 3, layer 1 from -2 to 2, and so on.
        for right in range(-3 + layer, 4 - layer):
            mc.place_block(mc.position_ahead(2, up=layer, right=right), block=BLOCK)

    mc.chat("The pyramid is finished")
    ```

### 15. Pixel-art smiley

Build a smiley face on a wall, using yellow and black wool. Store the picture
as a list of strings.

**Builds on:** [lesson 8](08-build-a-wall.md), [lesson 9](09-what-do-i-have.md).

??? tip "Hint"

    Each string is one row of the picture, and each letter is one block.
    `line[column]` reads one letter from a string. Write the picture top row
    first, so it looks right in your code, but build the bottom row first:
    `PICTURE[HEIGHT - 1 - row]` reads the picture from the bottom. Every spot
    gets a block, so nothing floats.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    # Top row first, like a picture. Y is yellow, B is black.
    PICTURE = [
        "YYYYY",
        "YBYBY",
        "YYYYY",
        "BYYYB",
        "YBBBY",
    ]

    HEIGHT = len(PICTURE)
    WIDTH = len(PICTURE[0])

    mc.resume_game()

    if not mc.has("yellow_wool", 18) or not mc.has("black_wool", 7):
        mc.chat("I need 18 yellow_wool and 7 black_wool")
    else:
        for row in range(HEIGHT):
            # Build from the bottom up: row 0 uses the last line of the picture.
            line = PICTURE[HEIGHT - 1 - row]
            for column in range(WIDTH):
                if line[column] == "B":
                    block = "black_wool"
                else:
                    block = "yellow_wool"
                spot = mc.position_ahead(2, up=row, right=column - 2)
                mc.place_block(spot, block=block)
        mc.chat("Smile")
    ```

### 16. Your initials in blocks

Write your initials on a wall, in one block on a background of another.

**Builds on:** [lesson 6](06-animal-spotter.md), [lesson 8](08-build-a-wall.md).

??? tip "Hint"

    Use the same idea as the smiley, but look up each letter in a
    dictionary: `BLOCKS = {"#": "black_wool", ".": "white_wool"}`. The
    background matters: a letter block above a gap would float. Keep the wall
    7 wide and 4 high, so it stays in reach. The example needs 17 black and
    11 white wool.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    # The letters H and I. Change the picture to your own initials.
    PICTURE = [
        "#.#.###",
        "###..#.",
        "#.#..#.",
        "#.#.###",
    ]
    BLOCKS = {"#": "black_wool", ".": "white_wool"}

    HEIGHT = len(PICTURE)
    WIDTH = len(PICTURE[0])

    mc.resume_game()

    for row in range(HEIGHT):
        line = PICTURE[HEIGHT - 1 - row]
        for column in range(WIDTH):
            block = BLOCKS[line[column]]
            spot = mc.position_ahead(2, up=row, right=column - 3)
            mc.place_block(spot, block=block)

    mc.chat("Signed")
    ```

### 17. Gap-filling path

Walk forward 8 blocks. Before each step, if there is a hole in the ground just
ahead, fill it with a block.

**Builds on:** [lesson 5](05-chop-a-tree.md), [lesson 7](07-build-a-tower.md).

??? tip "Hint"

    `mc.position_ahead(1, up=-1)` is the ground one block in front of you.
    `mc.block_at(spot).is_air` is `True` when there is a hole there. Only
    place a block then. Try it over a small ditch first. Do not try it next
    to lava or a cliff.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    LENGTH = 8
    BLOCK = "cobblestone"

    mc.resume_game()

    if not mc.has(BLOCK, LENGTH):
        mc.chat("Bring at least", LENGTH, BLOCK)
    else:
        filled = 0
        for step in range(LENGTH):
            # One block forward and one down: the ground you are about to step on.
            spot = mc.position_ahead(1, up=-1)
            if mc.block_at(spot).is_air:
                mc.place_block(spot, block=BLOCK)
                filled = filled + 1
            mc.walk_forward(1)
        mc.chat("Path done. I filled", filled, "holes")
    ```

    A hole filled with water is not air, so this program walks into it. Try
    changing the test to `mc.block_at(spot).name in ["air", "water"]`.

### 18. Tunnel entrance

Dig a tunnel 2 blocks high and 3 blocks deep into a hillside.

**Builds on:** [lesson 5](05-chop-a-tree.md), [lesson 7](07-build-a-tower.md).

!!! warning "This breaks blocks"

    Only dig in a practice world. Sand and gravel above the tunnel can fall
    in.

??? tip "Hint"

    `mc.mine_block(...)` also takes a position from `position_ahead`. Mine
    `up=1` and `up=0` one block ahead, then walk forward one block, three
    times. If a spot is already empty, `mine_block` raises
    `MinecraftRemoteTargetError`, so catch it. Hold a pickaxe if you have
    one.

??? example "One way to solve it"

    ```python
    from minecraft_remote import MinecraftRemoteTargetError
    from minecraft_remote.easy import mc

    LENGTH = 3

    mc.resume_game()

    if mc.has("*_pickaxe"):
        mc.hold("*_pickaxe")

    for step in range(LENGTH):
        for level in [1, 0]:
            spot = mc.position_ahead(1, up=level)
            try:
                mc.mine_block(spot)
            except MinecraftRemoteTargetError:
                print("Nothing to mine at", spot)
        mc.look_straight()
        mc.walk_forward(1)

    mc.chat("The tunnel entrance is", LENGTH, "blocks deep")
    ```

## Explorer challenges

These search the world, watch it over time, or both.

### 19. Ore radar

Find the nearest ore. Chat its name, how far away it is, and whether it is
mostly north, south, east, or west of you.

**Builds on:** [lesson 4](04-find-a-tree.md), [coordinates](../concepts/coordinates.md).

??? tip "Hint"

    Subtract your position from the ore's position. A bigger X means further
    east, a smaller X means west. A bigger Z means further south, a smaller Z
    means north. Whichever difference is bigger, ignoring the minus sign with
    `abs()`, is the main direction. Ores are usually underground, so try it
    in a cave.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    mc.resume_game()

    ore = mc.nearest_block("*_ore", radius=16)

    if ore is None:
        mc.chat("No ore within 16 blocks")
    else:
        me = mc.player_position
        east = ore.x - me.x
        south = ore.z - me.z
        up = ore.y - me.y

        if abs(east) > abs(south):
            if east > 0:
                direction = "east"
            else:
                direction = "west"
        else:
            if south > 0:
                direction = "south"
            else:
                direction = "north"

        if up > 1:
            height = "above you"
        elif up < -1:
            height = "below you"
        else:
            height = "at your level"

        mc.chat("Nearest ore:", ore.name)
        mc.chat(round(ore.distance), "blocks away, mostly", direction + ",", height)
    ```

### 20. Hot and cold

The program picks a secret spot near you. You walk around, and it chats
"warmer" or "colder" until you find it.

**Builds on:** [lesson 3](03-what-am-i-looking-at.md), [lesson 6](06-animal-spotter.md).

??? tip "Hint"

    `import random` and use `random.randint(-10, 10)` to pick the spot. Once
    a second, work out your distance to it. Python's distance formula is
    `((x1 - x2) ** 2 + (z1 - z2) ** 2) ** 0.5`. Compare the new distance with
    the last one. Only chat when it changed by more than a block, so the chat
    does not fill up. `mc.wait(1)` waits a second between checks. Stop after
    120 checks so the game always ends.

??? example "One way to solve it"

    ```python
    import random

    from minecraft_remote.easy import mc

    CHECKS = 120

    mc.resume_game()

    start = mc.player_position
    target_x = start.x + random.randint(-10, 10)
    target_z = start.z + random.randint(-10, 10)


    def distance_to_target():
        here = mc.player_position
        return ((here.x - target_x) ** 2 + (here.z - target_z) ** 2) ** 0.5


    mc.chat("I hid a treasure within 10 blocks. Walk around to find it")
    last = distance_to_target()
    found = False

    for check in range(CHECKS):
        mc.wait(1)
        distance = distance_to_target()
        if distance < 1.5:
            found = True
            break
        if distance < last - 1:
            mc.chat("Warmer")
            last = distance
        elif distance > last + 1:
            mc.chat("Colder")
            last = distance

    if found:
        mc.chat("You found it")
    else:
        mc.chat("Time is up. It was at x =", round(target_x), "z =", round(target_z))
    ```

### 21. Creature census

Count everything around you in three groups: animals, monsters, and other
things such as dropped items.

**Builds on:** [lesson 6](06-animal-spotter.md), [lesson 9](09-what-do-i-have.md).

??? tip "Hint"

    `mc.find_nearby_entities(radius=32)` gives everything, not only animals.
    Each one has `.is_animal` and `.is_monster`, which are `True` or `False`.
    Use three counters and an `if`/`elif`/`else`.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    RADIUS = 32

    mc.resume_game()

    animals = 0
    monsters = 0
    other = 0

    for creature in mc.find_nearby_entities(radius=RADIUS):
        if creature.is_animal:
            animals = animals + 1
        elif creature.is_monster:
            monsters = monsters + 1
        else:
            other = other + 1

    mc.chat("Census within", RADIUS, "blocks:")
    mc.chat("Animals:", animals)
    mc.chat("Monsters:", monsters)
    mc.chat("Other things:", other)
    if monsters > animals:
        mc.chat("More monsters than animals. Stay safe")
    ```

### 22. Follow the sheep

Follow the nearest sheep for 20 seconds.

**Builds on:** [lesson 4](04-find-a-tree.md), [lesson 5](05-chop-a-tree.md).

??? tip "Hint"

    `import time`. `time.monotonic()` is a clock in seconds, so
    `time.monotonic() + 20` is the time to stop. Search for the sheep again in
    every round, because it moves. `walk_to` can fail when the sheep is hard
    to reach, so catch `MinecraftRemoteNavigationError` and
    `MinecraftRemoteTimeoutError`. Keep a `range(...)` limit too, so the loop
    always ends.

??? example "One way to solve it"

    ```python
    import time

    from minecraft_remote import MinecraftRemoteNavigationError, MinecraftRemoteTimeoutError
    from minecraft_remote.easy import mc

    SECONDS = 20

    mc.resume_game()
    end_time = time.monotonic() + SECONDS

    for attempt in range(30):
        if time.monotonic() > end_time:
            break
        sheep = mc.nearest_entity("sheep", radius=16)
        if sheep is None:
            mc.chat("I lost the sheep")
            break
        try:
            mc.walk_to(sheep)
        except (MinecraftRemoteNavigationError, MinecraftRemoteTimeoutError):
            mc.chat("The sheep is hard to reach. Trying again")
        mc.wait(0.5)

    mc.chat("Done following")
    ```

### 23. Say hello to every cow

Look at each cow nearby in turn, up to five of them, and chat how far away
each one is.

**Builds on:** [lesson 6](06-animal-spotter.md).

??? tip "Hint"

    `mc.find_nearby_entities("cow", radius=16)` gives only cows. `cows[:5]`
    keeps the first five of the list. Use `mc.look_at(cow)` and wait a moment
    with `mc.wait(1)` so you can see each one.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    MOST = 5

    mc.resume_game()

    cows = mc.find_nearby_entities("cow", radius=16)

    if not cows:
        mc.chat("No cows nearby")
    else:
        mc.chat("I can see", len(cows), "cows")
        number = 0
        for cow in cows[:MOST]:
            number = number + 1
            mc.look_at(cow)
            mc.chat("Cow number", number, "is", round(cow.distance), "blocks away")
            mc.wait(1)
    ```

### 24. Health watcher

Watch your health for a minute and chat whenever it goes down or up.

**Builds on:** [challenge 9](#9-health-report), [lesson 2](02-walk-a-square.md).

??? tip "Hint"

    Check once a second, 60 times. `mc.wait(1)` waits a second and then gives
    back the same dictionary as `mc.state()`, so `mc.wait(1)["health"]` is your
    health after the wait. Remember the last value you saw, and compare the
    new one with it. To test it in survival mode, jump down a
    few blocks.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    CHECKS = 60

    mc.resume_game()
    mc.chat("Health watcher is on for", CHECKS, "seconds")

    last = mc.state()["health"]

    for check in range(CHECKS):
        health = mc.wait(1)["health"]
        if health < last:
            mc.chat("Ouch! Health is down to", health)
        elif health > last:
            mc.chat("Healing. Health is", health)
        last = health

    mc.chat("Health watcher is off")
    ```

### 25. Collect and count

Chop a few logs, pick them up, and report how many new logs you have.

**Builds on:** [lesson 5](05-chop-a-tree.md), [lesson 9](09-what-do-i-have.md).

!!! warning "This breaks blocks"

    Use a practice world, and play in survival mode. In creative mode,
    broken blocks do not drop anything.

??? tip "Hint"

    Count the logs with `mc.count("*_log")` before and after. Broken logs
    drop as items, and you only pick them up when you walk over them.
    `mc.move_forward(1)` holds the forward key for one second, which is
    usually enough to walk over to them.

??? example "One way to solve it"

    ```python
    from minecraft_remote import MinecraftRemoteTargetError
    from minecraft_remote.easy import mc

    MAX_LOGS = 3

    mc.resume_game()
    before = mc.count("*_log")

    log = mc.nearest_block("*_log", radius=12)
    if log is None:
        mc.chat("No tree nearby")
    else:
        mc.walk_to(log)
        for round_number in range(MAX_LOGS):
            log = mc.nearest_block("*_log", radius=4)
            if log is None:
                break
            try:
                mc.mine_block(log)
            except MinecraftRemoteTargetError:
                break

        # Walk into the spot where the logs fell, to pick them up.
        mc.look_straight()
        mc.move_forward(1)

        after = mc.count("*_log")
        mc.chat("I had", before, "logs. Now I have", after)
        mc.chat("That is", after - before, "new logs")
    ```

### 26. Which way am I facing?

Chat whether you are facing north, south, east, or west.

**Builds on:** [lesson 7](07-build-a-tower.md), [coordinates](../concepts/coordinates.md).

??? tip "Hint"

    `mc.position_ahead(0)` is the block where your feet are, and
    `mc.position_ahead(1)` is the one in front of you. Each is three numbers,
    `(x, y, z)`. `spot[0]` is X and `spot[2]` is Z. Compare them: Z going
    down means north, Z going up means south, X going up means east.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    mc.resume_game()

    here = mc.position_ahead(0)
    ahead = mc.position_ahead(1)
    east = ahead[0] - here[0]
    south = ahead[2] - here[2]

    if south == -1:
        facing = "north"
    elif south == 1:
        facing = "south"
    elif east == 1:
        facing = "east"
    else:
        facing = "west"

    mc.chat("You are facing", facing)
    ```

### 27. Flower tour

Find up to three flowers nearby and walk to each one.

**Builds on:** [lesson 4](04-find-a-tree.md), [lesson 9](09-what-do-i-have.md).

??? tip "Hint"

    `mc.find_nearby_blocks(...)` takes a list of names, so you can search for
    several kinds of flower at once. Loop over the first three results.
    Catch navigation errors, so one flower that is hard to reach does not end
    the tour.

??? example "One way to solve it"

    ```python
    from minecraft_remote import MinecraftRemoteNavigationError, MinecraftRemoteTimeoutError
    from minecraft_remote.easy import mc

    FLOWERS = ["dandelion", "poppy", "cornflower", "oxeye_daisy", "azure_bluet"]
    MOST = 3

    mc.resume_game()

    flowers = mc.find_nearby_blocks(FLOWERS, radius=16)

    if not flowers:
        mc.chat("No flowers nearby")
    else:
        for flower in flowers[:MOST]:
            mc.chat("Visiting:", flower.name)
            try:
                mc.walk_to(flower)
            except (MinecraftRemoteNavigationError, MinecraftRemoteTimeoutError):
                mc.chat("I could not get to that one")
        mc.chat("Flower tour finished")
    ```

## Crafting and checking challenges

These use the newer helpers: `mc.craft`, `mc.recipes`, `mc.block_at`, and
`mc.build`. The [cheat sheet](../cheat-sheet.md) lists them all.

### 28. Recipe browser

Chat every recipe that has a word you choose in its name, such as `birch`.

**Builds on:** [lesson 9](09-what-do-i-have.md).

??? tip "Hint"

    `mc.recipes()` gives a list of every name `mc.craft` knows. `WORD in name`
    is `True` when the text `WORD` appears somewhere inside `name`. Chat at
    most 10 names, so the chat does not fill up.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    WORD = "birch"
    MOST = 10

    mc.resume_game()

    found = []
    for name in mc.recipes():
        if WORD in name:
            found.append(name)

    mc.chat("I can craft", len(found), "things with", WORD, "in the name")
    for name in found[:MOST]:
        mc.chat(name)
    ```

### 29. From tree to tool

Turn logs you chopped into a wooden pickaxe: planks, then sticks, then a
crafting table, then the pickaxe. Then hold it.

**Builds on:** [lesson 5](05-chop-a-tree.md), [lesson 9](09-what-do-i-have.md),
[challenge 25](#25-collect-and-count).

??? tip "Hint"

    Chop 3 logs first, for example with challenge 25. Each log makes 4
    planks with `mc.craft("planks")`. The pickaxe needs 3 planks and 2
    sticks, one stick craft takes 2 planks, and a crafting table takes 4: that
    is 9 planks. Planks, sticks and the crafting table need no table. The
    pickaxe does: place the crafting table 2 blocks ahead with
    `mc.place_block`, and `mc.craft` opens it for you. Skip the table if one
    is already within 4 blocks.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    LOGS_NEEDED = 3

    mc.resume_game()

    logs = mc.count("*_log")
    if logs < LOGS_NEEDED:
        mc.chat("I need", LOGS_NEEDED, "logs but you have", logs)
        mc.chat("Chop some first, then run me again")
    else:
        mc.craft("planks", count=LOGS_NEEDED)
        mc.chat("Planks:", mc.count("*_planks"))
        mc.craft("stick")
        mc.chat("Sticks:", mc.count("stick"))

        if mc.nearest_block("crafting_table", radius=4) is None:
            mc.craft("crafting_table")
            mc.place_nearby("crafting_table")

        mc.craft("wooden_pickaxe")
        mc.hold("wooden_pickaxe")
        mc.chat("From tree to tool: the pickaxe is in your hand")
    ```

### 30. Harvest checker

Find the wheat near you and chat how many plants are ready to harvest, and
where the first few are.

**Builds on:** [lesson 4](04-find-a-tree.md), [lesson 9](09-what-do-i-have.md).

??? tip "Hint"

    `mc.find_nearby_blocks("wheat", radius=8)` finds the wheat plants, but a
    search does not say how big they are. Ask `mc.block_at(crop)` for each one:
    its `is_fully_grown` is `True` when the wheat is ready. Plant some seeds on
    farmland, and come back later, to test it.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    MOST = 3

    mc.resume_game()

    wheat = mc.find_nearby_blocks("wheat", radius=8)
    ripe = []
    for crop in wheat:
        if mc.block_at(crop).is_fully_grown:
            ripe.append(crop)

    if not wheat:
        mc.chat("No wheat growing near you")
    else:
        mc.chat(len(ripe), "of", len(wheat), "wheat plants are ready")
        for crop in ripe[:MOST]:
            mc.chat("Ready at", crop.x, crop.y, crop.z)
        if ripe:
            mc.look_at(ripe[0])
    ```

### 31. Door watcher

Look at a door and run the program. For one minute, it chats whenever the
door opens or closes.

**Builds on:** [lesson 3](03-what-am-i-looking-at.md), [challenge 24](#24-health-watcher).

??? tip "Hint"

    `mc.looking_at` tells you which block the crosshair is on. Its `"id"`
    ends with `"_door"` for every kind of door. `mc.block_at(target)` gives
    that block, and its `properties` dictionary has `"open"`, which is the
    text `"true"` or `"false"`. Use `.get("open")`, which gives `None`
    instead of failing when a detail is missing. Check once a second with
    `mc.wait(1)`, 60 times, and compare with the last value, like the health
    watcher. Open and close the door yourself to test it.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    CHECKS = 60

    mc.resume_game()

    target = mc.looking_at
    if target["type"] != "block" or not target["id"].endswith("_door"):
        mc.chat("Look at a door, then run me again")
    else:
        last = mc.block_at(target).properties.get("open")
        mc.chat("Watching the door for", CHECKS, "seconds")
        for check in range(CHECKS):
            mc.wait(1)
            now = mc.block_at(target).properties.get("open")
            if now != last:
                if now == "true":
                    mc.chat("Someone opened the door")
                else:
                    mc.chat("The door is closed again")
                last = now
        mc.chat("Door watcher is off")
    ```

### 32. Stone arch

Build an arch two blocks in front of you: two pillars, 3 blocks high, with a
row of 5 blocks across the top. Walk through it when it is done.

**Builds on:** [lesson 8](08-build-a-wall.md).

??? tip "Hint"

    Make one list of every spot, then call `mc.build(arch, block=BLOCK)`
    once. You can put the top row first in the list: `build` works out that
    the pillars must come first, because a block can only go where it
    touches another one. The top corners are at the edge of your reach, so
    stand on flat ground and do not make the arch bigger.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    BLOCK = "stone_bricks"

    mc.resume_game()

    arch = []
    # The top row comes first in the list. build() still starts with the
    # pillars, because the top blocks need something to touch.
    for right in range(-2, 3):
        arch.append(mc.position_ahead(2, up=3, right=right))
    for up in range(3):
        arch.append(mc.position_ahead(2, up=up, right=-2))
        arch.append(mc.position_ahead(2, up=up, right=2))

    if not mc.has(BLOCK, len(arch)):
        mc.chat("The arch needs", len(arch), BLOCK)
    else:
        placed = mc.build(arch, block=BLOCK)
        mc.chat("Placed", placed, "blocks. Walk through the arch")
    ```

## Speed and helper challenges

These use helpers that save you work: sprinting, picking up items, and
placing a block on a free spot near you.

### 33. Walk or sprint?

Walk 12 blocks and time it. Turn around, sprint the same 12 blocks back, and
time that too. Which was faster, and by how much?

**Builds on:** [lesson 2](02-walk-a-square.md), [challenge 22](#22-follow-the-sheep).

**You need:** a flat, open stretch of about 13 blocks. Your food bar must be
more than 6, because Minecraft does not let a hungry player sprint.

??? tip "Hint"

    `import time`. Store `start = time.monotonic()` before a walk. After the
    walk, `time.monotonic() - start` is how many seconds it took.
    `mc.walk_forward(12, sprint=True)` sprints. `mc.state()["food"]` is your
    food, where 20 is full.

??? example "One way to solve it"

    ```python
    import time

    from minecraft_remote.easy import mc

    DISTANCE = 12

    mc.resume_game()

    if mc.state()["food"] <= 6:
        mc.chat("You are too hungry to sprint. Eat something first")
    else:
        start = time.monotonic()
        mc.walk_forward(DISTANCE)
        walk_time = round(time.monotonic() - start, 1)

        mc.turn_around()

        start = time.monotonic()
        mc.walk_forward(DISTANCE, sprint=True)
        sprint_time = round(time.monotonic() - start, 1)

        mc.chat("Walking", DISTANCE, "blocks took", walk_time, "seconds")
        mc.chat("Sprinting took", sprint_time, "seconds")
        if sprint_time < walk_time:
            mc.chat("Sprinting was faster by", round(walk_time - sprint_time, 1), "seconds")
    ```

### 34. Whole-tree lumberjack

Walk to the nearest tree, chop every log you can reach, then collect
everything that fell on the ground. Chat how many new logs you have.

**Builds on:** [lesson 5](05-chop-a-tree.md), [challenge 25](#25-collect-and-count).

**You need:** survival mode (in creative mode, broken blocks drop nothing) and
a tree within 16 blocks. An axe is faster, but not needed.

!!! warning "This breaks blocks"

    Use a practice world.

??? tip "Hint"

    Search again before every chop with `mc.nearest_block("*_log",
    radius=4)`, because the nearest log changes each time one breaks. Logs
    high up or hidden behind leaves cannot be reached: `mine_block` raises
    `MinecraftRemoteTargetError`, so stop there. `mc.pick_up_items(radius=8)`
    walks to every item lying nearby and says how many piles it reached.

??? example "One way to solve it"

    ```python
    from minecraft_remote import MinecraftRemoteTargetError
    from minecraft_remote.easy import mc

    MOST_LOGS = 10

    mc.resume_game()
    before = mc.count("*_log")

    tree = mc.nearest_block("*_log", radius=16)
    if tree is None:
        mc.chat("No tree within 16 blocks")
    else:
        if mc.has("*_axe"):
            mc.hold("*_axe")
        mc.walk_to(tree)

        for chop in range(MOST_LOGS):
            log = mc.nearest_block("*_log", radius=4)
            if log is None:
                break
            try:
                mc.mine_block(log)
            except MinecraftRemoteTargetError:
                mc.chat("The rest of the tree is out of reach")
                break

        piles = mc.pick_up_items(radius=8)
        mc.chat("Item piles I walked to:", piles)
        mc.chat("New logs:", mc.count("*_log") - before)
    ```

### 35. Tidy-up robot

Items lying on the ground make a mess. Count the piles of items near you,
pick them all up, and chat how many are left.

**Builds on:** [challenge 21](#21-creature-census).

**You need:** some items on the ground. Throw a few out of your hotbar with
the **Q** key, in different places. Keep some free space in your inventory.

??? tip "Hint"

    A dropped item is an entity called `"item"`, so
    `mc.find_nearby_entities("item", radius=10)` lists the piles.
    `mc.pick_up_items(radius=10, timeout=30)` walks to them for at most 30
    seconds. Items you have just thrown cannot be picked up for a moment, so
    wait a few seconds before you run the program.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    RADIUS = 10

    mc.resume_game()

    items = mc.find_nearby_entities("item", radius=RADIUS)
    if not items:
        mc.chat("Nothing to tidy up. The floor is clean")
    else:
        mc.chat("I see", len(items), "piles of items. Tidying up")
        reached = mc.pick_up_items(radius=RADIUS, timeout=30)
        left = mc.find_nearby_entities("item", radius=RADIUS)
        mc.chat("I reached", reached, "piles.", len(left), "are left on the ground")
    ```

### 36. Instant camp

Turn 3 logs into a camp: craft a crafting table and a chest, and place both
on the ground next to you.

**Builds on:** [challenge 29](#29-from-tree-to-tool).

**You need:** at least 3 logs of any tree in your inventory.

??? tip "Hint"

    3 logs make 12 planks. A crafting table takes 4 planks and a chest takes
    8. A chest needs a crafting table close by, so place the table first.
    `mc.place_nearby("crafting_table")` finds a free spot on the ground near
    you, even on bumpy ground, and gives back where it put the block.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    LOGS_NEEDED = 3

    mc.resume_game()

    logs = mc.count("*_log")
    if logs < LOGS_NEEDED:
        mc.chat("I need", LOGS_NEEDED, "logs. You have", logs)
    else:
        mc.craft("planks", count=LOGS_NEEDED)

        mc.craft("crafting_table")
        table = mc.place_nearby("crafting_table")
        mc.chat("Crafting table at", table)

        mc.craft("chest")
        chest = mc.place_nearby("chest")
        mc.chat("Chest at", chest)
        mc.chat("Camp is ready")
    ```

## More building and crafting challenges

These build bigger shapes with `mc.build`, or craft several things in a row.

### 37. Checkerboard rug

Build a rug, 5 blocks wide and 3 deep, in two colors, like a checkerboard.

**Builds on:** [lesson 8](08-build-a-wall.md), [challenge 15](#15-pixel-art-smiley).

**You need:** flat ground in front of you, 8 white wool and 7 black wool.

??? tip "Hint"

    Number the rows and columns. On a checkerboard, a square is light when
    `row + column` is even. `%` gives the remainder after dividing, so
    `(row + column) % 2 == 0` is `True` for even numbers. Put the spots in
    two lists, one per color, and call `mc.build` once for each list. Rows 2,
    3, and 4 blocks ahead stay within reach.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    ROWS = 3
    COLUMNS = 5
    LIGHT = "white_wool"
    DARK = "black_wool"

    mc.resume_game()

    light_spots = []
    dark_spots = []
    for row in range(ROWS):
        for column in range(COLUMNS):
            spot = mc.position_ahead(2 + row, right=column - 2)
            if (row + column) % 2 == 0:
                light_spots.append(spot)
            else:
                dark_spots.append(spot)

    if not mc.has(LIGHT, len(light_spots)) or not mc.has(DARK, len(dark_spots)):
        mc.chat("I need", len(light_spots), LIGHT, "and", len(dark_spots), DARK)
    else:
        mc.build(light_spots, block=LIGHT)
        mc.build(dark_spots, block=DARK)
        mc.chat("The checkerboard is ready")
    ```

### 38. Tiny hut

Build a closed hut in front of you, 5 blocks wide, 3 deep and 3 high, with a
room inside and a doorway in the middle of the front wall. Then walk in.

**Builds on:** [lesson 8](08-build-a-wall.md), [challenge 32](#32-stone-arch).

**You need:** flat, open ground in front of you and 37 oak planks.

??? tip "Hint"

    Think of the hut as a solid block of 5 by 3 by 3 spots, then leave some
    out. Use three loops: `forward` from 2 to 4, `right` from -2 to 2, and
    `up` from 0 to 2. The room is the spots with `forward == 3`, `right`
    between -1 and 1, and `up` 0 or 1. The doorway is `forward == 2`,
    `right == 0`, and `up` 0 or 1. Every other spot gets a block.
    `mc.build` works out the order, so the roof waits for the walls.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    BLOCK = "oak_planks"

    mc.resume_game()

    hut = []
    for forward in range(2, 5):
        for right in range(-2, 3):
            for up in range(3):
                room = forward == 3 and abs(right) <= 1 and up <= 1
                doorway = forward == 2 and right == 0 and up <= 1
                if not room and not doorway:
                    hut.append(mc.position_ahead(forward, up=up, right=right))

    if not mc.has(BLOCK, len(hut)):
        mc.chat("The hut needs", len(hut), BLOCK)
    else:
        placed = mc.build(hut, block=BLOCK)
        mc.chat("Placed", placed, "blocks. The doorway is straight ahead")
    ```

    The back corners of the roof are near the edge of your reach. If
    `build` says a spot is too far away, step one block closer and run the
    program again: spots that already have a block are skipped.

### 39. Ladder maker

Turn planks into sticks, and sticks into ladders. Then hold the ladders.

**Builds on:** [challenge 29](#29-from-tree-to-tool).

**You need:** at least 4 planks, and a crafting table within 4 blocks.

??? tip "Hint"

    One ladder craft needs 7 sticks and makes 3 ladders. One stick craft
    turns 2 planks into 4 sticks. Do not craft more sticks than you need:
    check `mc.count("stick")` first, and craft only while you have fewer than
    7. A loop with `range(2)` is enough, because two stick crafts make 8.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    STICKS_NEEDED = 7

    mc.resume_game()

    if mc.nearest_block("crafting_table", radius=4) is None:
        mc.chat("Stand next to a crafting table first")
    elif not mc.has("*_planks", 4):
        mc.chat("I need 4 planks")
    else:
        for attempt in range(2):
            if mc.count("stick") < STICKS_NEEDED:
                mc.craft("stick")
        mc.chat("Sticks:", mc.count("stick"))

        mc.craft("ladder")
        mc.hold("ladder")
        mc.chat("Ladders:", mc.count("ladder"))
    ```

### 40. Wooden toolkit

Craft a full set of wooden tools: a pickaxe, an axe, a shovel, a sword, and a
hoe. Chat which ones worked.

**Builds on:** [lesson 9](09-what-do-i-have.md), [challenge 29](#29-from-tree-to-tool).

**You need:** at least 17 planks (5 logs make 20 with
`mc.craft("planks", count=5)`), and a crafting table within 4 blocks.

??? tip "Hint"

    The tools need 9 sticks between them, so craft sticks 3 times first.
    Then loop over a list of tool names. Put each `mc.craft(tool)` inside
    `try`/`except MinecraftRemoteTargetError`, so one tool that fails does
    not stop the rest. `except MinecraftRemoteTargetError as error` keeps
    the message, and `mc.chat(error)` shows it.

??? example "One way to solve it"

    ```python
    from minecraft_remote import MinecraftRemoteTargetError
    from minecraft_remote.easy import mc

    TOOLS = ["wooden_pickaxe", "wooden_axe", "wooden_shovel", "wooden_sword", "wooden_hoe"]

    mc.resume_game()

    if mc.nearest_block("crafting_table", radius=4) is None:
        mc.chat("Stand next to a crafting table first")
    elif not mc.has("*_planks", 17):
        mc.chat("I need 17 planks. You have", mc.count("*_planks"))
    else:
        if mc.count("stick") < 9:
            mc.craft("stick", count=3)

        made = 0
        for tool in TOOLS:
            try:
                mc.craft(tool)
                mc.chat("Made a", tool)
                made = made + 1
            except MinecraftRemoteTargetError as error:
                mc.chat(error)

        mc.chat("Toolkit:", made, "of", len(TOOLS), "tools")
    ```

## Looking-closely challenges

These read animals, the crosshair, and block details.

### 41. Zoo keeper

Write a zoo report: how many animals of each kind live near you, and how far
away the nearest one of each kind is. Then look at the most common animal.

**Builds on:** [lesson 6](06-animal-spotter.md), [challenge 23](#23-say-hello-to-every-cow).

**You need:** some animals within 32 blocks. A normal world with grass
usually has some.

??? tip "Hint"

    `mc.find_animals(radius=32)` gives the animals, nearest first. Use two
    dictionaries: one counts each kind, the other keeps the first animal of
    each kind you meet. Because the list is nearest first, that is the
    nearest one. `max(counts, key=counts.get)` gives the name with the
    biggest count.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    RADIUS = 32

    mc.resume_game()

    animals = mc.find_animals(radius=RADIUS)
    counts = {}
    nearest = {}
    for animal in animals:
        if animal.name in counts:
            counts[animal.name] = counts[animal.name] + 1
        else:
            counts[animal.name] = 1
            nearest[animal.name] = animal

    if not animals:
        mc.chat("The zoo is empty. No animals within", RADIUS, "blocks")
    else:
        mc.chat("Zoo report:", len(animals), "animals of", len(counts), "kinds")
        for name in counts:
            closest = nearest[name]
            mc.chat(name + ":", counts[name], "- the nearest is", round(closest.distance), "blocks away")
        most_common = max(counts, key=counts.get)
        mc.chat("The most common animal is the", most_common)
        mc.look_at(nearest[most_common])
    ```

### 42. Eye spy

A game for you: the program names a kind of block, such as "some leaves", and
you have 15 seconds to point your crosshair at one. Three rounds, one point
each.

**Builds on:** [lesson 3](03-what-am-i-looking-at.md), [challenge 20](#20-hot-and-cold).

**You need:** a place with varied blocks: trees, grass, stone, and sand.

??? tip "Hint"

    Store the goals in a dictionary from what to say to the end of the block
    ID: `"a log": "_log"`. `random.choice(list(GOALS))` picks one of the
    keys. Check `mc.looking_at` once a second with `mc.wait(1)`. A block's
    `"id"` looks like `"minecraft:oak_log"`, and `.endswith("_log")` is
    `True` for every log. The crosshair only reaches about 5 blocks, so walk
    close to things.

??? example "One way to solve it"

    ```python
    import random

    from minecraft_remote.easy import mc

    GOALS = {
        "a log": "_log",
        "some leaves": "_leaves",
        "a grass block": "grass_block",
        "some stone": "stone",
        "some sand": "sand",
    }
    ROUNDS = 3
    SECONDS = 15

    mc.resume_game()
    score = 0

    for round_number in range(ROUNDS):
        goal = random.choice(list(GOALS))
        mc.chat("Round", round_number + 1, "- look at", goal, "within", SECONDS, "seconds")
        found = False
        for second in range(SECONDS):
            mc.wait(1)
            target = mc.looking_at
            if target["type"] == "block" and target["id"].endswith(GOALS[goal]):
                found = True
                break
        if found:
            score = score + 1
            mc.chat("Yes,", target["name"], "counts")
        else:
            mc.chat("Time is up")

    mc.chat("You scored", score, "out of", ROUNDS)
    ```

### 43. The ripest wheat

Find the wheat plant near you that has grown the most, chat how far it has
grown, and look at it.

**Builds on:** [challenge 30](#30-harvest-checker).

**You need:** some wheat growing within 8 blocks. Young plants are fine.

??? tip "Hint"

    `mc.block_at(crop).properties` is a dictionary of details. For wheat,
    `"age"` goes from `"0"` (just planted) to `"7"` (ripe). It is text, so
    turn it into a number with `int(...)`. Keep the best plant so far in a
    variable, and swap it when you find an older one.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    mc.resume_game()

    best = None
    best_age = -1
    for crop in mc.find_nearby_blocks("wheat", radius=8):
        age = int(mc.block_at(crop).properties.get("age", "0"))
        if age > best_age:
            best = crop
            best_age = age

    if best is None:
        mc.chat("No wheat near you")
    else:
        mc.chat("The ripest wheat is at stage", best_age, "of 7")
        mc.look_at(best)
        if best_age == 7:
            mc.chat("It is ready to harvest")
    ```

## Cheat-world challenges

These use `mc.command(...)`, which runs a Minecraft command as if you typed
it in chat with `/`. Commands only work in a world with cheats on. To turn
cheats on in an open world, open the pause menu, choose **Open to LAN**, and
switch **Allow Cheats** on. Minecraft answers a command in the chat. Your
program can read that answer in `mc.command(...)["answer"]`, and these
programs also check the result in the world.

### 44. Builder's kit

Fill your inventory with a building kit in one go, then check that it
arrived.

**Builds on:** [lesson 6](06-animal-spotter.md), [lesson 9](09-what-do-i-have.md).

**You need:** a world with cheats on, and free space in your inventory.

??? tip "Hint"

    Keep the kit in a dictionary from item name to how many. The command for
    one item is text such as `"give @s glass 32"`. `@s` means "me". Build it
    with `+`, and turn the number into text with `str(...)`. After a short
    wait, `mc.count(item)` tells you whether the items arrived. If an item
    shows 0, cheats are probably off.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    KIT = {"oak_planks": 64, "stone_bricks": 64, "glass": 32, "torch": 16}

    mc.resume_game()

    for item in KIT:
        mc.command("give @s " + item + " " + str(KIT[item]))

    mc.wait(1)

    missing = 0
    for item in KIT:
        have = mc.count(item)
        mc.chat(item + ":", have)
        if have == 0:
            missing = missing + 1

    if missing > 0:
        mc.chat("Some items did not arrive. Are cheats on in this world?")
    ```

### 45. Sky show

Put on a show: morning, rain, thunder, night, clear sky, and morning again,
with a chat message for each part.

**Builds on:** [lesson 2](02-walk-a-square.md), [lesson 9](09-what-do-i-have.md).

**You need:** a world with cheats on.

??? tip "Hint"

    The commands are `time set day`, `time set night`, `weather rain`,
    `weather thunder`, and `weather clear`. Store the show as a list of
    pairs: `("weather rain", "Here comes the rain")`. A pair in round
    brackets is called a tuple. `for command, message in SHOW:` takes each
    pair apart into two variables.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    SHOW = [
        ("time set day", "Good morning"),
        ("weather rain", "Here comes the rain"),
        ("weather thunder", "Thunder"),
        ("time set night", "Night falls"),
        ("weather clear", "The sky clears"),
        ("time set day", "And the sun is back"),
    ]

    mc.resume_game()

    for command, message in SHOW:
        mc.chat(message)
        mc.command(command)
        mc.wait(4)

    mc.chat("The show is over")
    ```

    Lightning can start fires, and monsters come out at night. Run the show
    on **Peaceful** difficulty, or keep it short.

### 46. Reset my test area

Clear the area around you, 5 blocks in every direction, and lay fresh grass
under it, so you can test your building programs again and again.

**Builds on:** [challenge 44](#44-builders-kit), [coordinates](../concepts/coordinates.md).

**You need:** a world with cheats on. Do this only in a practice world.

!!! warning "`fill` changes the world for good"

    `fill` replaces every block in a box, without asking. Anything inside
    the box is gone, including chests and what is in them. There is no undo.
    Stand somewhere empty before you run it.

??? tip "Hint"

    `fill` takes two corners of a box and a block name:
    `fill x1 y1 z1 x2 y2 z2 air`. A `~` means "where I am", so `~-5` means
    "5 less than where I am". The first command fills the box from your
    feet up to 6 blocks high with air. The second one lays grass blocks in
    the layer under your feet. Afterward, check the spot in front of you with
    `mc.block_at(...)`. `mc.command(...)["answer"]` also tells you what
    Minecraft said, such as how many blocks it filled.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    CLEAR = "fill ~-5 ~ ~-5 ~5 ~6 ~5 air"
    GROUND = "fill ~-5 ~-1 ~-5 ~5 ~-1 ~5 grass_block"

    mc.resume_game()
    mc.chat("Resetting the test area")

    mc.command(CLEAR)
    mc.command(GROUND)
    mc.wait(1)

    ahead = mc.block_at(mc.position_ahead(2))
    ground = mc.block_at(mc.position_ahead(2, up=-1))
    if ahead.is_air and ground.name == "grass_block":
        mc.chat("The test area is clean")
    else:
        mc.chat("Something is still there. Are cheats on in this world?")
    ```

## Thinking challenges

These are about planning the program more than about Minecraft.

### 47. Patrol with a plan

Walk a patrol around four corners, twice. At each corner, look around and
report any monster nearby. Write it as a **state machine**: one variable says
what the player is doing now, and each step decides what comes next.

**Builds on:** [lesson 6](06-animal-spotter.md), [challenge 21](#21-creature-census),
[patrol example](../examples/patrol.md).

**You need:** flat, open ground of about 8 by 8 blocks. A Superflat world
works well.

??? tip "Hint"

    Make the corners from your starting spot: `x, y, z = mc.position_ahead(0)`
    takes the three numbers apart. Keep a list of corners and a number
    `stop` for the next one. `mode` is `"walk"`, `"look"`, or `"next"`. In
    `"next"`, `(stop + 1) % len(corners)` goes to the next corner and back
    to 0 after the last. Each corner takes three steps, so the loop needs
    `len(corners) * ROUNDS * 3` steps.

??? example "One way to solve it"

    ```python
    from minecraft_remote import MinecraftRemoteNavigationError, MinecraftRemoteTimeoutError
    from minecraft_remote.easy import mc

    ROUNDS = 2
    SIZE = 6

    mc.resume_game()

    x, y, z = mc.position_ahead(0)
    corners = [(x + SIZE, y, z), (x + SIZE, y, z + SIZE), (x, y, z + SIZE), (x, y, z)]

    mode = "walk"
    stop = 0
    for step in range(len(corners) * ROUNDS * 3):
        if mode == "walk":
            try:
                mc.walk_to(corners[stop])
                mode = "look"
            except (MinecraftRemoteNavigationError, MinecraftRemoteTimeoutError):
                mc.chat("Corner", stop + 1, "is blocked. Skipping it")
                mode = "next"
        elif mode == "look":
            monsters = []
            for creature in mc.find_nearby_entities(radius=12):
                if creature.is_monster:
                    monsters.append(creature.name)
            if monsters:
                mc.chat("Corner", stop + 1, "- watch out:", monsters)
            else:
                mc.chat("Corner", stop + 1, "- all quiet")
            mc.turn_around()
            mode = "next"
        elif mode == "next":
            stop = (stop + 1) % len(corners)
            mode = "walk"

    mc.chat("Patrol finished")
    ```

    `walk_to` stops about 2 blocks before each corner, so the path is a
    little smaller than the square. Add a fourth mode, such as `"rest"` with
    `mc.wait(2)`, and see how few lines change.

## Talking and watching challenges

These ask the player questions, read the time of day, use a chest, and
notice when you sneak. See [Observe the world](../guides/observing-world.md#time-of-day-and-weather)
and [Use a chest](../guides/inventory-crafting.md#use-a-chest).

### 48. Ask me anything

Ask the player what to build: a tower or a wall. Then build it.

**Builds on:** [lesson 7](07-build-a-tower.md), [lesson 8](08-build-a-wall.md).

**You need:** flat, open ground in front of you, and at least 15 cobblestone
(or a creative world).

??? tip "Hint"

    `mc.ask("What should I build? Type tower or wall", timeout=60)` shows the
    question and waits. Press **T**, type your answer, and press **Enter**.
    The answer is `None` when nobody typed anything in time, so check that
    first. `answer.strip().lower()` turns `"Tower "` into `"tower"`. Make
    the list of spots with `position_ahead(...)`, and build them all with
    `mc.build(...)`.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    BLOCK = "cobblestone"

    mc.resume_game()
    answer = mc.ask("What should I build? Type tower or wall", timeout=60)

    if answer is None:
        mc.chat("No answer, so I build nothing")
    else:
        choice = answer.strip().lower()
        if choice == "tower":
            spots = [mc.position_ahead(2, up=row) for row in range(4)]
            placed = mc.build(spots, block=BLOCK)
            mc.chat("Tower done:", placed, "blocks")
        elif choice == "wall":
            spots = [mc.position_ahead(2, up=row, right=column) for row in range(3) for column in range(-2, 3)]
            placed = mc.build(spots, block=BLOCK)
            mc.chat("Wall done:", placed, "blocks")
        else:
            mc.chat("I do not know how to build", answer)
    ```

    Add a third choice, such as `"stairs"`, with its own list of spots.

### 49. Quiz master

Ask three quiz questions. The player types the answers, and the program
keeps score.

**Builds on:** [lesson 9](09-what-do-i-have.md), [challenge 45](#45-sky-show).

**You need:** nothing special.

??? tip "Hint"

    Store the quiz as a list of pairs, a question and its answer:
    `("Which animal gives wool?", "sheep")`. `for question, right in QUIZ:`
    takes each pair apart, like in challenge 45. Write the right answers in small letters, and compare them
    with `answer.strip().lower()`. Remember that `answer` can be `None`.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    QUIZ = [
        ("How many planks does one log make?", "4"),
        ("Which animal gives wool?", "sheep"),
        ("Which monster hisses before it explodes?", "creeper"),
    ]

    mc.resume_game()
    mc.chat("Quiz time. Press T to type each answer")
    score = 0

    for question, right in QUIZ:
        answer = mc.ask(question, timeout=30)
        if answer is None:
            mc.chat("Too slow. The answer was", right)
        elif answer.strip().lower() == right:
            score = score + 1
            mc.chat("Right")
        else:
            mc.chat("Not quite. The answer was", right)

    mc.chat("You scored", score, "out of", len(QUIZ))
    ```

### 50. Sunset alarm

Wait until the sun goes down, then warn the player that night is coming.
Stop watching after 10 minutes, even if it is still day.

**Builds on:** [lesson 5](05-chop-a-tree.md), [challenge 24](#24-health-watcher).

**You need:** nothing special. To test it quickly in a world with cheats on,
type `/time set 11500` in the chat first: that is just before sunset.

??? tip "Hint"

    `mc.is_day` is `True` from sunrise until the evening. Check it every 10
    seconds with `mc.wait(10)`, in a loop with `range(60)`: 60 checks of 10
    seconds are 10 minutes. `break` leaves the loop as soon as it is night.
    `mc.clock` gives the time as text, such as `"18:30"`.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    CHECK_SECONDS = 10
    MAX_CHECKS = 60

    mc.resume_game()

    if not mc.is_day:
        mc.chat("It is already night. The time is", mc.clock)
    else:
        mc.chat("It is", mc.clock, "- I will tell you when the sun sets")
        night = False
        for check in range(MAX_CHECKS):
            mc.wait(CHECK_SECONDS)
            if not mc.is_day:
                night = True
                break

        if night:
            mc.chat("Sunset alarm. It is", mc.clock, "- time to go inside")
            if mc.is_raining:
                mc.chat("And it is raining, too")
        else:
            mc.chat("No sunset yet. I stopped watching at", mc.clock)
    ```

    Turn it into a weather reporter: check `mc.is_raining` and
    `mc.is_thundering` in the same loop, and chat when the weather changes.

### 51. Treasure chest

Put all your treasure into a chest: diamonds, emeralds, gold, iron, and coal.
Chat how many of each went in.

**Builds on:** [lesson 9](09-what-do-i-have.md), [challenge 25](#25-collect-and-count).

**You need:** a chest within 4 blocks, with nothing on top of it, and some of
the treasure items in your inventory.

??? tip "Hint"

    `mc.open_chest()` opens the nearest chest. `mc.put_in_chest(item)` moves
    every stack of that item and gives back how many items moved. Add them
    up in a variable. `mc.chest_items()` lists the stacks in the chest, so
    `len(...)` counts them. Close the chest with `mc.close_screen()` at the
    end.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    TREASURE = ["diamond", "emerald", "gold_ingot", "iron_ingot", "coal"]

    mc.resume_game()
    mc.open_chest()

    total = 0
    for item in TREASURE:
        moved = mc.put_in_chest(item)
        if moved > 0:
            mc.chat("Stored", moved, item)
        total = total + moved

    mc.chat("Stored", total, "treasure items")
    mc.chat("The chest now holds", len(mc.chest_items()), "stacks")
    mc.close_screen()
    ```

    If the chest is full, fewer items move than you carry. Compare `moved`
    with `mc.count(item)` before and after to find out.

### 52. Ladder up the wall

Build a wall 3 blocks wide and 4 high, then put a ladder up its front so you
can climb it.

**Builds on:** [lesson 8](08-build-a-wall.md), [challenge 39](#39-ladder-maker).

**You need:** flat, open ground 4 blocks in front of you, 12 cobblestone, and
4 ladders (or a creative world).

??? tip "Hint"

    Build the wall 3 blocks ahead with `mc.build(...)`. A ladder hangs on a
    wall, so each ladder goes 2 blocks ahead, right in front of the wall:
    `mc.position_ahead(2, up=row)`. Place them from the bottom up with
    `mc.place_block(..., block="ladder")`. Check `mc.has("ladder", HEIGHT)`
    first.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    HEIGHT = 4

    mc.resume_game()

    if not mc.has("ladder", HEIGHT):
        mc.chat("I need", HEIGHT, "ladders. You have", mc.count("ladder"))
    else:
        wall = [mc.position_ahead(3, up=row, right=column) for row in range(HEIGHT) for column in range(-1, 2)]
        mc.build(wall, block="cobblestone")

        for row in range(HEIGHT):
            mc.place_block(mc.position_ahead(2, up=row), block="ladder")

        mc.chat("Ladder ready. Climb up")
    ```

    Put a torch on the wall next to the ladder:
    `mc.place_block(mc.position_ahead(2, up=2, right=1), block="torch")`.

### 53. Sneak detector

For 30 seconds, walk around yourself. Every time you sneak, the program saves
the spot you stand on as a checkpoint. At the end it lists them.

**Builds on:** [lesson 9](09-what-do-i-have.md), [challenge 26](#26-which-way-am-i-facing).

**You need:** some room to walk around.

??? tip "Hint"

    `mc.is_sneaking` is `True` while you hold the sneak key (usually
    **Shift**). Check it twice a second: `mc.wait(0.5)` in a loop with
    `range(60)`. `mc.position_ahead(0)` is the block you stand in. Keep a
    list of spots, and only add a spot that is `not in` the list yet, so
    holding Shift for a moment saves it once.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    SECONDS = 30

    mc.resume_game()
    mc.chat("Walk around and sneak to save a checkpoint. You have", SECONDS, "seconds")

    checkpoints = []
    for check in range(SECONDS * 2):
        mc.wait(0.5)
        if mc.is_sneaking:
            spot = mc.position_ahead(0)
            if spot not in checkpoints:
                checkpoints.append(spot)
                mc.chat("Checkpoint", len(checkpoints), "at", spot)

    mc.chat("Time is up. Checkpoints saved:", len(checkpoints))
    for number, spot in enumerate(checkpoints):
        print("Checkpoint", number + 1, spot)
    ```

    The program does not move you; you walk yourself. Make it walk back
    along the checkpoints afterwards with `mc.walk_to(spot)`, like the
    [Path recorder](project-ideas.md#path-recorder) idea.

## Smart walking challenges

`mc.walk_to(...)` can break leaves, dig dirt, and place blocks from your
inventory to get somewhere (see
[Smart walking](../guides/movement-looking.md#smart-walking-break-dig-and-build-on-the-way)).
These challenges build a small test scene with `fill` commands, then watch
the walker deal with it. Each program builds its own scene around you, with
`~` coordinates, so it runs anywhere flat in a world with cheats on (see
[Cheat-world challenges](#cheat-world-challenges)). Every program first faces
south with `mc.set_look(0, 0)`, so "ahead" is always `+z` and the `~`
coordinates line up with it.

!!! warning "`fill` replaces blocks for good"

    These scenes replace everything in a box around you, about 12 blocks
    across, with stone, air, or leaves. Run them only in a practice world, on
    open ground away from anything you built.

### 54. Out of the pit

Drop yourself into a pit 3 blocks deep and let the walker get you out. Then
report how many blocks it placed.

**Builds on:** [lesson 4](04-find-a-tree.md), [challenge 46](#46-reset-my-test-area).

**You need:** a world with cheats on, open flat ground.

??? tip "Hint"

    Make the ground solid stone first, then cut a 3 by 3 hole, 3 deep, right
    under your feet: `fill ~-1 ~-3 ~-1 ~1 ~-1 ~1 air`. You fall to the
    bottom, which does no damage. Work out the goal spot **before** you fall,
    with `mc.position_ahead(6)`. Give yourself some dirt, so the walker has
    something to build with. `result["blocks_placed"]` says how many it used.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    mc.resume_game()
    mc.set_look(0, 0)
    goal = mc.position_ahead(6)

    mc.command("give @s dirt 16")
    mc.command("fill ~-3 ~ ~-3 ~3 ~3 ~8 air")
    mc.command("fill ~-3 ~-5 ~-3 ~3 ~-1 ~8 stone")
    mc.command("fill ~-1 ~-3 ~-1 ~1 ~-1 ~1 air")
    mc.wait(1)
    mc.chat("I am in the pit. Getting out")

    result = mc.walk_to(goal, timeout=40)
    mc.chat("Out of the pit. Blocks placed:", result["blocks_placed"])
    ```

    The walker jumps and places a block under itself, again and again, like
    a player building a pillar. In the game, a pit 3 deep took 2 blocks: the
    last step up is a normal jump. Try a pit 4 deep with `~-4` in the last
    `fill` (and `~-6` in the stone one).

### 55. Through the hedge

Plant a thick hedge of leaves across your path and walk through it. Count
how many leaves the walker broke.

**Builds on:** [challenge 54](#54-out-of-the-pit).

**You need:** a world with cheats on, open flat ground.

??? tip "Hint"

    Leaves placed with `fill` disappear by themselves after a while, because
    no tree is near. `oak_leaves[persistent=true]` makes leaves that stay.
    Make the hedge wide, 41 blocks, so walking around it is much longer than
    walking through. Around a short hedge the walker simply walks around. `result["blocks_broken"]` is the number of blocks the
    walk broke.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    mc.resume_game()
    mc.set_look(0, 0)
    goal = mc.position_ahead(7)

    mc.command("fill ~-21 ~ ~-2 ~21 ~3 ~9 air")
    mc.command("fill ~-21 ~-1 ~-2 ~21 ~-1 ~9 stone")
    mc.command("fill ~-20 ~ ~3 ~20 ~2 ~4 oak_leaves[persistent=true]")
    mc.wait(1)
    mc.chat("A hedge 2 leaves thick is in my way")

    result = mc.walk_to(goal, timeout=40)
    mc.chat("Through the hedge. Leaves broken:", result["blocks_broken"])
    ```

    The player is 2 blocks tall, so a hedge 2 thick needs a hole 2 high and
    2 deep: in the game, that was 4 leaves. The top row of the hedge stays.

### 56. Careful walker

Build a small stone fort around a courtyard, then try to walk into it twice:
first with smart walking switched off, then with it on. Catch the error of
the first try and chat it.

**Builds on:** [lesson 5](05-chop-a-tree.md), [challenge 54](#54-out-of-the-pit).

**You need:** a world with cheats on, open flat ground.

??? tip "Hint"

    Build a solid stone box 3 high, then fill its inside with air. That
    leaves walls all around a courtyard, too high to jump. With
    `break_leaves=False, dig_earth=False, place_blocks=False` the walker has
    no way in, so `walk_to` raises `MinecraftRemoteNavigationError`. Import
    it from `minecraft_remote` and catch it with `try`/`except`.
    `str(error)` is the message as text.

??? example "One way to solve it"

    ```python
    from minecraft_remote import MinecraftRemoteNavigationError
    from minecraft_remote.easy import mc

    mc.resume_game()
    mc.set_look(0, 0)
    goal = mc.position_ahead(6)

    mc.command("give @s dirt 16")
    mc.command("fill ~-5 ~ ~-2 ~5 ~4 ~11 air")
    mc.command("fill ~-5 ~-1 ~-2 ~5 ~-1 ~11 stone")
    mc.command("fill ~-3 ~ ~3 ~3 ~2 ~9 stone")
    mc.command("fill ~-2 ~ ~4 ~2 ~2 ~8 air")
    mc.wait(1)

    mc.chat("Try 1: careful, no building")
    try:
        mc.walk_to(goal, break_leaves=False, dig_earth=False, place_blocks=False)
        mc.chat("I got in without building")
    except MinecraftRemoteNavigationError as error:
        mc.chat("The walker said:", str(error))

    mc.wait(2)
    mc.chat("Try 2: smart walking on")
    result = mc.walk_to(goal, timeout=60)
    mc.chat("I am in the fort. Blocks placed:", result["blocks_placed"])
    ```

    The second walk builds up the wall, crosses the top, and comes down
    inside. In the game, a stone wall 3 high took 3 blocks. That is why the
    careful version matters: near a friend's fort, you would want try 1.

### 57. Square dance

Step around a square, one block at a time, and end where you started. Then
check how close you came.

**Builds on:** [lesson 2](02-walk-a-square.md), [challenge 26](#26-which-way-am-i-facing).

**You need:** a world with cheats on, open flat ground.

??? tip "Hint"

    `mc.walk_forward(1)` waits until the player stands still, and moves
    almost exactly one block. Do 3 steps, turn right, and repeat 4 times.
    Save `mc.player_position` before and after. The distance between the two
    is `math.hypot(end.x - start.x, end.z - start.z)`, with `import math` at
    the top.

??? example "One way to solve it"

    ```python
    import math

    from minecraft_remote.easy import mc

    STEPS = 3

    mc.resume_game()
    mc.set_look(0, 0)
    mc.command("fill ~-5 ~ ~-5 ~5 ~3 ~5 air")
    mc.command("fill ~-5 ~-1 ~-5 ~5 ~-1 ~5 stone")
    mc.wait(1)

    start = mc.player_position
    for side in range(4):
        for step in range(STEPS):
            mc.walk_forward(1)
        mc.turn_right()
    end = mc.player_position

    gap = math.hypot(end.x - start.x, end.z - start.z)
    mc.chat("I ended", round(gap, 2), "blocks from where I started")
    ```

    Each step takes about a second, so the dance takes about 12 seconds. Try
    `STEPS = 1` for a tiny square, or `turn_left()` for the other way round.
    Short walks need the current mod; if the gap is large, run
    `uv run minecraft-remote install`.

## Survival challenges

These use the helpers from
[Survive: eat, sleep, smelt, fight, trade](../guides/survival.md) and
[Advancements with Python](../guides/advancements.md). Most of them set up
what they need with `mc.command(...)`, so they need a world with cheats on
(see [Cheat-world challenges](#cheat-world-challenges)). Play in
**survival mode**: in creative mode you never get hungry.

### 58. Lunch break

Wait until you are hungry, then eat until your food bar is full again.

**Builds on:** [lesson 9](09-what-do-i-have.md), [challenge 50](#50-sunset-alarm),
[Eat](../guides/survival.md#eat).

**You need:** a world with cheats on, in survival mode, on **Easy**
difficulty or harder. On Peaceful your food bar never goes down. The program
gives you bread and makes you hungry with Minecraft's Hunger effect.

??? tip "Hint"

    `mc.wait_until(lambda: mc.food <= 14, timeout=60)` waits until the food
    bar is at 14 or less, and gives `False` if that does not happen within a
    minute. `effect clear @s hunger` stops the Hunger effect again. Then eat
    in a `for` loop with a limit, and `break` as soon as `mc.is_hungry` is
    `False`.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    mc.resume_game()
    mc.command("give @s bread 8")
    mc.command("effect give @s hunger 30 100")
    mc.chat("Food bar:", mc.food, "- waiting until I am hungry")

    hungry = mc.wait_until(lambda: mc.food <= 14, timeout=60)
    mc.command("effect clear @s hunger")

    if not hungry:
        mc.chat("Still not hungry. Is the difficulty set to Peaceful?")
    else:
        mc.chat("Lunch break. Food bar:", mc.food)
        for bite in range(6):
            if not mc.is_hungry:
                break
            result = mc.eat("bread")
            mc.chat("Ate bread. Food bar:", result["food"])
        mc.chat("Full again")
    ```

    Without a name, `mc.eat()` picks the best food you carry. Give yourself
    some cooked beef too, and see what it picks.

### 59. Tidy pockets

Throw away the junk in your inventory: dirt, gravel, and rotten flesh. Keep
everything else, and say how many items went.

**Builds on:** [lesson 9](09-what-do-i-have.md),
[Throw things away](../guides/survival.md#throw-things-away).

**You need:** a world with cheats on. The program gives you some junk first.
Face open ground, so the items have somewhere to land.

??? tip "Hint"

    Keep the junk in a list. For each item, `mc.count(item)` says how many
    you carry. When it is more than 0, `mc.drop(item, "all")` throws every
    one away and gives back how many. Add them up.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    JUNK = ["dirt", "gravel", "rotten_flesh"]

    mc.resume_game()
    mc.command("give @s dirt 20")
    mc.command("give @s gravel 10")
    mc.command("give @s rotten_flesh 3")
    mc.wait(1)

    total = 0
    for item in JUNK:
        if mc.count(item) > 0:
            dropped = mc.drop(item, "all")
            mc.chat("Dropped", dropped, item)
            total = total + dropped

    mc.chat("Threw away", total, "items in all")
    ```

    The items land in front of you. If you walk over them, you pick them up
    again. Try `mc.drop("dirt", 5)` to keep some dirt for building.

### 60. Knight

Craft a full set of iron armor and put it on, one piece after the other.

**Builds on:** [challenge 40](#40-wooden-toolkit),
[Put on armor](../guides/survival.md#put-on-armor).

**You need:** a world with cheats on, and some free space on the ground
around you. The program gives you 24 iron ingots and a crafting table.

??? tip "Hint"

    A helmet takes 5 ingots, a chestplate 8, leggings 7, and boots 4: 24 in
    all. Armor needs a crafting table, so place one with
    `mc.place_nearby("crafting_table")` if none is within 4 blocks. Then, for
    each piece in a list, `mc.craft(piece)` and `mc.equip(piece)`.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    ARMOR = ["iron_helmet", "iron_chestplate", "iron_leggings", "iron_boots"]

    mc.resume_game()
    mc.command("give @s iron_ingot 24")
    mc.command("give @s crafting_table")
    mc.wait(1)

    if mc.nearest_block("crafting_table", radius=4) is None:
        mc.place_nearby("crafting_table")

    for piece in ARMOR:
        mc.craft(piece)
        result = mc.equip(piece)
        mc.chat("Wearing", result["item"], "on my", result["slot"])

    if mc.has_advancement("Suit Up"):
        mc.chat("Advancement: Suit Up")
    ```

    Add a shield: it takes 6 planks and 1 iron ingot, and `mc.equip("shield")`
    puts it in your off-hand.

### 61. Blacksmith

Smelt raw iron into iron ingots, then craft a bucket from them.

**Builds on:** [challenge 60](#60-knight),
[Smelt and cook](../guides/survival.md#smelt-and-cook).

**You need:** a world with cheats on, and some free space on the ground
around you. The program gives you raw iron, coal, a furnace, and a crafting
table.

??? tip "Hint"

    `mc.smelt("raw_iron", 3)` places the furnace from your inventory when
    there is none close by, uses the coal, and waits until all three are
    done. That takes about 30 seconds. A bucket needs 3 iron ingots and a
    crafting table.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    mc.resume_game()
    mc.command("give @s raw_iron 3")
    mc.command("give @s coal 1")
    mc.command("give @s furnace")
    mc.command("give @s crafting_table")
    mc.wait(1)

    if mc.nearest_block("crafting_table", radius=4) is None:
        mc.place_nearby("crafting_table")

    mc.chat("Smelting. This takes about 30 seconds")
    ingots = mc.smelt("raw_iron", 3)
    mc.chat("Got", ingots, "iron ingots")

    mc.craft("bucket")
    mc.chat("Made a bucket. Buckets:", mc.count("bucket"))
    ```

    With 9 raw iron, make the bucket and an iron pickaxe. That earns
    "Acquire Hardware" and "Isn't It Iron Pick".

### 62. Good night

Wait until it is dark enough to sleep, then sleep until morning.

**Builds on:** [challenge 50](#50-sunset-alarm),
[Sleep through the night](../guides/survival.md#sleep-through-the-night).

**You need:** a world with cheats on, and a bed within 4 blocks of you. Get
one with `/give @s red_bed` and place it by hand. Play on **Peaceful**, or
make sure no monsters are near: they stop you from sleeping.

??? tip "Hint"

    `time set 12000` jumps to sunset. Minecraft lets you sleep from about
    `12600` on. `mc.wait_until(lambda: mc.time_of_day >= 12600, timeout=60)`
    waits for that, but never longer than a minute. Then call
    `mc.sleep_in_bed()`.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    mc.resume_game()
    mc.command("time set 12000")
    mc.chat("Sunset. Waiting until it is dark enough to sleep")

    dark = mc.wait_until(lambda: mc.time_of_day >= 12600, timeout=60, every=2)
    if dark:
        result = mc.sleep_in_bed()
        mc.chat("Good morning. It is", result["clock"])
    else:
        mc.chat("It did not get dark. Is the daylight cycle switched off?")
    ```

    The first good night earns "Sweet Dreams". Without `time set`, the
    program can wait for a real sunset: give `wait_until` a `timeout` of
    `1200`, which is one whole Minecraft day.

### 63. Farmer

Make farmland with a hoe, plant a wheat seed, and help it grow with bone
meal until it is ripe.

**Builds on:** [challenge 43](#43-the-ripest-wheat),
[Use an item on a block or an animal](../guides/survival.md#use-an-item-on-a-block-or-an-animal).

**You need:** a world with cheats on. The program gives you a hoe, seeds,
and bone meal, and clears a small patch of ground around you with `fill`.
Do this only in a practice world: `fill` replaces blocks for good.

??? tip "Hint"

    The ground block 2 ahead is `mc.position_ahead(2, up=-1)`, and the spot
    above it, where the wheat grows, is `mc.position_ahead(2)`.
    `mc.use_on(ground, "*_hoe")` makes farmland, and
    `mc.use_on(ground, "wheat_seeds")` plants on it. Then use bone meal on
    the crop in a loop, until `mc.block_at(crop).is_fully_grown` is `True`.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    mc.resume_game()
    mc.command("give @s iron_hoe")
    mc.command("give @s wheat_seeds 4")
    mc.command("give @s bone_meal 16")
    mc.command("fill ~-2 ~ ~-2 ~2 ~1 ~2 air")
    mc.command("fill ~-2 ~-1 ~-2 ~2 ~-1 ~2 dirt")
    mc.wait(1)

    ground = mc.position_ahead(2, up=-1)
    crop = mc.position_ahead(2)

    mc.use_on(ground, "*_hoe")
    mc.wait(0.5)
    if mc.block_at(ground).name != "farmland":
        mc.chat("The hoe did not make farmland. Is something on top?")
    else:
        mc.use_on(ground, "wheat_seeds")
        mc.wait(0.5)
        for step in range(12):
            if mc.block_at(crop).is_fully_grown:
                break
            mc.use_on(crop, "bone_meal")
            mc.wait(0.5)

        if mc.block_at(crop).is_fully_grown:
            mc.chat("The wheat is ripe")
        else:
            mc.chat("Still growing. Run out of bone meal?")
    ```

    Planting the seed earns "A Seedy Place". Make it bigger: hoe and plant a
    row of 3 spots with `mc.position_ahead(2, up=-1, right=column)`.

### 64. Trader

Look at a villager's trades, and buy bread if it sells any.

**Builds on:** [lesson 9](09-what-do-i-have.md),
[Trade with villagers](../guides/survival.md#trade-with-villagers).

**You need:** a world with cheats on. The program gives you 5 emeralds and
brings a farmer villager 2 blocks away. With `NoAI:1b` it stands still.

??? tip "Hint"

    `mc.open_trades()` gives a list of trades. `trade.result` is the name of
    what a trade gives, such as `"bread"`. Close the screen with
    `mc.close_screen()`. `mc.trade("bread")` opens the villager again,
    buys, and gives back how many items you got.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    BREAD_TRADE = '{buy:{id:"minecraft:emerald",count:1},sell:{id:"minecraft:bread",count:6},maxUses:16}'
    FARMER = (
        '{VillagerData:{profession:"minecraft:farmer",level:1,type:"minecraft:plains"},'
        "NoAI:1b,Offers:{Recipes:[" + BREAD_TRADE + "]}}"
    )

    mc.resume_game()
    mc.command("give @s emerald 5")
    mc.command("summon villager ~ ~ ~2 " + FARMER)
    mc.wait(1)

    sells_bread = False
    for trade in mc.open_trades():
        mc.chat(trade)
        if trade.result == "bread":
            sells_bread = True
    mc.close_screen()

    if sells_bread:
        got = mc.trade("bread")
        mc.chat("Bought", got, "bread")
    else:
        mc.chat("This farmer sells no bread. Summon another one and try again")
    ```

    A new farmer picks two of five trades by chance, so not every farmer
    sells bread. Your first trade earns "What a Deal!".

### 65. Advancement report

Count your advancements for each tab of the Advancements screen: how many
are done, and how many are still to go.

**Builds on:** [lesson 6](06-animal-spotter.md),
[Advancements with Python](../guides/advancements.md).

**You need:** nothing special. Any world works.

??? tip "Hint"

    `mc.advancements()` lists the advancements on your screen. `adv.tab` is
    the tab, such as `"story"` or `"nether"`, and `adv.done` is `True` or
    `False`. Keep two dictionaries from tab to a number, start each at 0,
    and add 1 in the right one.

??? example "One way to solve it"

    ```python
    from minecraft_remote.easy import mc

    TABS = {
        "story": "Minecraft",
        "nether": "Nether",
        "end": "The End",
        "adventure": "Adventure",
        "husbandry": "Husbandry",
    }

    done = {}
    left = {}
    for tab in TABS:
        done[tab] = 0
        left[tab] = 0

    for adv in mc.advancements():
        if adv.tab not in TABS:
            continue
        if adv.done:
            done[adv.tab] = done[adv.tab] + 1
        else:
            left[adv.tab] = left[adv.tab] + 1

    for tab in TABS:
        mc.chat(TABS[tab] + ":", done[tab], "done,", left[tab], "to go")
    ```

    The list only has what your Advancements screen shows, so "to go" grows
    as you play. Add a line that names the next advancement for each tab.

## More ideas

- Bigger, open-ended projects: [Project ideas](project-ideas.md).
- Every command on one page: [Cheat sheet](../cheat-sheet.md).
- Back to the end of the lessons: [Your own ideas](10-your-own-ideas.md).
