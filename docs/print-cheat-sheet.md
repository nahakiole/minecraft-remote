---
hide:
  - toc
---

# Cheat sheet to print

Two pages to put next to your keyboard: one for **Python**, one for
**Minecraft Remote**.

[Open the PDF to print it](assets/minecraft-remote-cheat-sheet.pdf){ .md-button .md-button--primary }

Print it on A4 or Letter paper, turned sideways (landscape). Below is the same
content to read on screen.

<section class="pcs-page">
<h2 class="pcs-heading">Python cheat sheet <span>Minecraft Remote</span></h2>
<div class="pcs-columns">
<div class="pcs-col">
<div class="pcs-card"><h3>Start of every program</h3>
<pre>from minecraft_remote.easy import mc
mc.resume_game()
mc.chat("Hello!")</pre>
<p>Run it: <code>uv run my_program.py</code>. Press <kbd>Esc</kbd> in Minecraft to stop a program.</p></div>
<div class="pcs-card"><h3>Variables: boxes with a name</h3>
<pre>logs = 3              # a whole number
speed = 1.5           # a decimal number
name = "Alex"         # text (a string)
is_ready = True       # True or False
logs = logs + 1       # now logs is 4</pre></div>
<div class="pcs-card"><h3>Show and ask</h3>
<pre>print("I have", logs, "logs")   # terminal
mc.chat("I have", logs, "logs") # game chat
print(f"{name} has {logs} logs")
answer = mc.ask("How many?")    # typed in chat
number = int(answer)            # text → number</pre></div>
<div class="pcs-card"><h3>Maths</h3>
<pre>7 + 2   →  9      7 - 2   →  5
7 * 2   →  14     7 / 2   →  3.5
7 // 2  →  3      7 % 2   →  1  (the rest)
abs(-4) →  4      round(2.6) → 3
min(3, 8) → 3     max(3, 8)  → 8</pre></div>
</div>
<div class="pcs-col">
<div class="pcs-card"><h3>Compare (gives True or False)</h3>
<pre>a == b   equal        a != b   not equal
a &lt; b    smaller      a &lt;= b   smaller or equal
a &gt; b    bigger       a &gt;= b   bigger or equal
x in (1, 2, 3)        one of these
A and B   both        A or B    at least one
not A     the opposite</pre></div>
<div class="pcs-card"><h3>if: decide</h3>
<pre>if logs &gt;= 4:
    mc.chat("Enough wood")
elif logs &gt; 0:
    mc.chat("A little wood")
else:
    mc.chat("No wood")</pre>
<p>The lines inside are moved in by <strong>4 spaces</strong>. Do not forget the colon <code>:</code>.</p></div>
<div class="pcs-card"><h3>for: repeat a known number of times</h3>
<pre>for step in range(4):        # 0 1 2 3
for step in range(2, 6):     # 2 3 4 5
for step in range(1, 8, 2):  # 1 3 5 7
for step in range(-2, 3):    # -2 -1 0 1 2
for side in range(4):
    mc.walk_forward(3)
    mc.turn_right()</pre></div>
<div class="pcs-card"><h3>Loop in a loop</h3>
<pre>for row in range(3):          # 3 rows
    for column in range(5):   # 5 in each row
        mc.chat(row, column)  # runs 15 times</pre></div>
</div>
<div class="pcs-col">
<div class="pcs-card"><h3>while: repeat as long as it is true</h3>
<pre>while mc.count("oak_log") &lt; 5:
    log = mc.nearest_block("*_log")
    if log is None:
        break             # leave the loop
    mc.mine_block(log)</pre></div>
<div class="pcs-card"><h3>Lists</h3>
<pre>tools = ["axe", "pickaxe", "shovel"]
tools[0]          →  "axe"   (count from 0)
len(tools)        →  3
tools.append("hoe")
for tool in tools:
    mc.chat(tool)
"axe" in tools    →  True</pre></div>
<div class="pcs-card"><h3>Functions: your own commands</h3>
<pre>def walk_square(size):
    for side in range(4):
        mc.walk_forward(size)
        mc.turn_right()

walk_square(3)
walk_square(5)</pre></div>
<div class="pcs-card"><h3>When something goes wrong</h3>
<pre>from minecraft_remote import MinecraftRemoteError
try:
    mc.mine_block(log)
except MinecraftRemoteError as problem:
    mc.chat("That did not work:", problem)</pre></div>
</div>
</div>
<div class="pcs-card pcs-wide"><h3>What the red messages mean</h3>
<table class="pcs-table">
<tr><td><code>SyntaxError</code></td><td>A typo: a missing <code>:</code>, bracket or quote. Look at the line it names, and the line above.</td></tr>
<tr><td><code>IndentationError</code></td><td>The spaces at the start of a line are wrong. Lines inside <code>if</code>, <code>for</code>, <code>while</code>, <code>def</code> need 4 more spaces.</td></tr>
<tr><td><code>NameError</code></td><td>Python does not know that name. Spelled differently? Made after you used it?</td></tr>
<tr><td><code>TypeError</code></td><td>Wrong kind of thing, such as text where a number is needed. Use <code>int("5")</code>.</td></tr>
</table></div>
</section>

<section class="pcs-page">
<h2 class="pcs-heading">Minecraft Remote cheat sheet <span>every line starts with mc.</span></h2>
<div class="pcs-columns">
<div class="pcs-col">
<div class="pcs-card"><h3>Walk</h3>
<pre>mc.walk_forward(3)
mc.walk_back(1)
mc.walk_forward(10, sprint=True)
mc.jump()
mc.sneak(2)               # seconds
mc.walk_to(block)         # finds a safe way
mc.walk_to_block(10, 64, -3)</pre></div>
<div class="pcs-card"><h3>Turn and look</h3>
<pre>mc.turn_left()      mc.turn_right()
mc.turn_around()    mc.turn_right(45)
mc.look_up()        mc.look_down()
mc.look_straight()
mc.look_at(block)</pre></div>
<div class="pcs-card"><h3>Where am I? What is there?</h3>
<pre>x, y, z = mc.player_position
mc.looking_at()               # at the crosshair
mc.block_at(spot).name
mc.nearest_block("*_log", radius=8)
mc.nearest_animal("cow")
mc.biome     mc.light     mc.dimension
mc.is_day    mc.clock     # "14:30"</pre>
<p>Nothing found gives <code>None</code>: check with <code>if log is None:</code></p></div>
<div class="pcs-card"><h3>Positions near you</h3>
<pre>mc.position_ahead(2)             # 2 ahead
mc.position_ahead(2, up=1)       # and 1 up
mc.position_ahead(2, right=-1)   # and 1 left
mc.position_ahead(1, up=-1)      # the ground</pre>
<p>x: east is bigger. y: up is bigger. z: south is bigger.</p></div>
<div class="pcs-card"><h3>Talk</h3>
<pre>mc.chat("Hello", name)
answer = mc.ask("Which block?")
lines = mc.read_chat()
mc.command("time set day")   # needs cheats</pre></div>
</div>
<div class="pcs-col">
<div class="pcs-card"><h3>Mine and place by hand</h3>
<pre>mc.mine_block(block)
mc.mine_block(10, 64, -3)
mc.place_block(spot, block="oak_planks")
mc.place_block(spot, block="stone",
               replace=True)
mc.place_nearby("crafting_table")
mc.build(spots, block="cobblestone")
mc.place_seconds = 0.6    # slower</pre>
<p>By hand you reach about 4 blocks.</p></div>
<div class="pcs-card"><h3>Build like in creative mode</h3>
<pre>mc.create_block(spot, block="glowstone")
mc.fill(a, b, "stone", hollow=True)
mc.clear_area(a, b)
mc.replace_blocks(a, b, "dirt", "sand")
mc.create_blocks(shape, "glass")
mc.remove_blocks(shape)</pre>
<p>Needs cheats: Game Menu → Open to LAN → Allow Commands: ON.</p></div>
<div class="pcs-card"><h3>Shapes for create_blocks</h3>
<pre>mc.box(a, b, hollow=True)
mc.line(a, b)
mc.sphere(center, 6, hollow=True)
mc.dome(center, 6)
mc.circle(center, 5)
mc.cylinder(center, 3, 8)   # radius, height
mc.pyramid(center, 7)</pre></div>
<div class="pcs-card"><h3>Chests</h3>
<pre>mc.open_chest(chest)
mc.chest_items()
mc.put_in_chest("cobblestone", "all")
mc.take_from_chest("torch", 8)</pre></div>
</div>
<div class="pcs-col">
<div class="pcs-card"><h3>Inventory and crafting</h3>
<pre>mc.has("oak_log")         # True / False
mc.count("oak_log")       # how many
mc.hold("*_pickaxe")      # best one
mc.craft("oak_planks", 4)
mc.craft("crafting_table")
mc.craftable_now()        # what could I make?
mc.drop("rotten_flesh", "all")
mc.equip("iron_helmet")</pre>
<p><code>*</code> means anything: <code>"*_log"</code> is every kind of log.</p></div>
<div class="pcs-card"><h3>Survive</h3>
<pre>mc.health   mc.food   mc.is_hungry
mc.eat()                 # best food you have
mc.smelt("raw_iron", 2)
mc.sleep_in_bed()
mc.fight(mc.nearest_entity("zombie"))
mc.advancements_left()</pre></div>
<div class="pcs-card"><h3>Block and item names</h3>
<pre>stone  cobblestone  dirt  grass_block  sand
oak_log  oak_planks  glass  torch  ladder
stone_bricks  gold_block  glowstone  air
wooden_pickaxe  stone_axe  iron_sword
crafting_table  furnace  chest  bread</pre>
<p>Small letters, <code>_</code> for spaces. Press <kbd>F3</kbd>+<kbd>H</kbd> in the game to see names on items.</p></div>
<div class="pcs-card pcs-stacked"><h3>When Minecraft says no</h3>
<table class="pcs-table">
<tr><td>I could not find Minecraft …</td><td>Open Minecraft with the Fabric profile and enter a single-player world. Check: <code>uv run minecraft-remote doctor</code></td></tr>
<tr><td>You have no … in your inventory</td><td>Read the list of similar things in the message. Check first with <code>mc.has(...)</code>.</td></tr>
<tr><td>Game is paused</td><td>Click into the Minecraft window, or start the program with <code>mc.resume_game()</code>.</td></tr>
</table></div>
</div>
</div>
</section>
