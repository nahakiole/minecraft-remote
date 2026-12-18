"""Build a castle that fits the hill you stand on.

The program first looks at the ground around you. Then it plans a castle for
exactly that place:

- the hilltop is made a little smoother, but it stays a hill
- the walls follow the edge of the hilltop, and step up and down with it
- round towers stand where the hilltop sticks out the most
- the gate is where the way up is the least steep, with stairs down the hill
- the keep (the big tower) stands on the highest spot with enough room
- you walk to a safe spot in the courtyard before anything is built

Needs a world with cheats allowed (Game Menu, Open to LAN, Allow Commands: ON).
Stand on top of a hill and run it. Set PREVIEW = True to only print a map of
the plan. There is no undo.
"""

import math
import random

from minecraft_remote import MinecraftRemoteError
from minecraft_remote.easy import mc

PREVIEW = False
REACH = 13          # how far from you the castle may go (the scan sees 16 blocks)
FLATTEN = 2         # how many blocks the ground may be raised or lowered. 0 = leave the hill alone
WALL_HEIGHT = 5
KEEP_HEIGHT = 12

# Blocks that are not ground: plants, trees and snow lying on top.
NOT_GROUND = ("leaves", "log", "short_grass", "tall_grass", "fern", "flower", "bush", "snow", "vine", "litter",
              "sapling", "mushroom", "dandelion", "poppy", "tulip", "orchid", "allium", "bluet", "daisy", "torch")
EARTH = ("grass_block", "dirt", "podzol", "coarse_dirt", "mycelium", "rooted_dirt", "moss_block")
SIDES = [(1, 0), (-1, 0), (0, 1), (0, -1)]
AROUND = SIDES + [(1, 1), (1, -1), (-1, 1), (-1, -1)]
FACING = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}
AIRY = ("air", "water", "torch", "ladder", "carpet", "pane", "bars", "fence", "banner", "lantern", "rod", "door")


def back(direction):
    """The opposite direction."""
    return (-direction[0], -direction[1])


def toward(start, goal):
    """North, east, south or west: the main direction from start to goal."""
    dx, dz = goal[0] - start[0], goal[1] - start[1]
    return (1 if dx > 0 else -1, 0) if abs(dx) >= abs(dz) else (0, 1 if dz > 0 else -1)


# ---------------------------------------------------------------- looking

def read_ground():
    """Scan the blocks around the player.

    Gives two dictionaries: {(x, z): height of the ground} and
    {(x, z): name of the block on top}.
    """
    ground, tops = {}, {}
    for block in mc.scan_blocks(radius=16):
        name = block.id.split(":")[-1]
        if name == "air" or any(word in name for word in NOT_GROUND):
            continue
        if block.y > ground.get((block.x, block.z), -999):
            ground[(block.x, block.z)] = block.y
            tops[(block.x, block.z)] = name
    return ground, tops


# --------------------------------------------------------------- planning

def hilltop(ground, center):
    """The cells around the center that are nearly as high as the center."""
    cx, cz = center
    peak = ground[center]
    best = set()
    for drop in range(3, 11):
        area, todo = {center}, [center]
        while todo:
            x, z = todo.pop()
            for dx, dz in SIDES:
                cell = (x + dx, z + dz)
                near = math.dist(cell, center) <= REACH
                if cell not in area and near and ground.get(cell, -999) >= peak - drop:
                    area.add(cell)
                    todo.append(cell)
        best = area
        if len(area) >= 220:
            break
    # Smooth the edge: fill small dents, cut off thin spikes.
    for _ in range(2):
        grown = set(best)
        for x in range(cx - REACH, cx + REACH + 1):
            for z in range(cz - REACH, cz + REACH + 1):
                cell = (x, z)
                friends = sum((x + dx, z + dz) in best for dx, dz in AROUND)
                if cell not in best and friends >= 5 and cell in ground and math.dist(cell, center) <= REACH:
                    grown.add(cell)
                if cell in best and friends <= 3 and cell != center:
                    grown.discard(cell)
        best = grown
    return best


def flatten(ground, tops, area):
    """Make the hilltop a little smoother. Gives the jobs and the new heights.

    Every spot moves toward the average height of the spots around it, but
    never more than FLATTEN blocks. So bumps and holes go away, and the hill
    keeps its shape.
    """
    before = {cell: ground[cell] for cell in area}
    after = dict(before)
    for _ in range(3):
        smooth = {}
        for x, z in area:
            near = [after[(x + dx, z + dz)] for dx in range(-2, 3) for dz in range(-2, 3) if (x + dx, z + dz) in after]
            wish = round(sum(near) / len(near))
            smooth[(x, z)] = max(before[(x, z)] - FLATTEN, min(before[(x, z)] + FLATTEN, wish))
        after = smooth
    jobs = []
    for (x, z), new in after.items():
        old = before[(x, z)]
        top = tops.get((x, z), "stone")
        # Take away plants first, and the ground that is too high.
        jobs.append(([(x, y, z) for y in range(new + 1, max(old, new) + 4)], "air"))
        if new != old:
            under = "dirt" if top in EARTH else top
            jobs.append(([(x, y, z) for y in range(old + 1, new)], under))
            jobs.append(([(x, new, z)], top))
    return jobs, after


def plan_castle(ground, center, tops=None):
    """Decide where everything goes. Gives a list of (positions, block) jobs and a map."""
    random.seed(7)
    jobs = []
    ground = dict(ground)
    area = hilltop(ground, center)
    if FLATTEN:
        jobs, smoother = flatten(ground, tops or {}, area)
        ground.update(smoother)
    wall = {cell for cell in area if any((cell[0] + dx, cell[1] + dz) not in area for dx, dz in AROUND)}
    yard = area - wall
    mid = (sum(x for x, _ in area) / len(area), sum(z for _, z in area) / len(area))

    def old_stone(cells):
        """Stone bricks with some mossy and cracked ones mixed in."""
        mixed = {"stone_bricks": [], "mossy_stone_bricks": [], "cracked_stone_bricks": []}
        for cell in cells:
            pick = random.random()
            name = "mossy_stone_bricks" if pick < 0.13 else "cracked_stone_bricks" if pick < 0.21 else "stone_bricks"
            mixed[name].append(cell)
        for name, some in mixed.items():
            jobs.append((some, name))

    def stair(facing, upside_down=False, kind="stone_brick"):
        """A stair block. You climb it walking in the direction `facing`."""
        return f"{kind}_stairs[facing={FACING[facing]},half={'top' if upside_down else 'bottom'}]"

    # Walls: every piece stands on its own ground. The top follows the hill.
    wall_top = {}
    for x, z in wall:
        near = [ground[cell] for cell in wall if abs(cell[0] - x) <= 2 and abs(cell[1] - z) <= 2]
        wall_top[(x, z)] = max(round(sum(near) / len(near)) + WALL_HEIGHT, ground[(x, z)] + 3)
    old_stone([(x, y, z) for (x, z), top in wall_top.items() for y in range(ground[(x, z)] + 1, top + 1)])
    jobs.append(([(x, top + 1, z) for (x, z), top in wall_top.items() if (x + z) % 2 == 0], "stone_bricks"))
    # Upside-down stairs under the battlements make the wall top stick out.
    for (x, z), top in wall_top.items():
        for out in SIDES:
            cell = (x + out[0], z + out[1])
            if cell not in area and ground.get(cell, -999) < top - 1:
                jobs.append(([(cell[0], top, cell[1])], stair(back(out), upside_down=True)))
    walkway = []
    for x, z in yard:
        tops_near = [wall_top[(x + dx, z + dz)] for dx, dz in SIDES if (x + dx, z + dz) in wall_top]
        if tops_near and min(tops_near) - 1 > ground[(x, z)] + 2:
            walkway.append((x, min(tops_near) - 1, z))
    jobs.append((walkway, "spruce_planks"))

    # Towers: split the wall into slices like a cake. In each slice the
    # tower goes where the wall is furthest from the middle.
    slices = max(3, min(7, round(len(wall) / 16)))
    towers = []
    for index in range(slices):
        in_slice = [
            cell for cell in wall
            if int((math.atan2(cell[1] - mid[1], cell[0] - mid[0]) + math.pi) / (2 * math.pi) * slices) % slices == index
        ]
        for cell in sorted(in_slice, key=lambda cell: -math.dist(cell, mid)):
            if all(math.dist(cell, other) >= 7 for other in towers):
                towers.append(cell)
                break

    # Gate: the wall piece where the ground outside drops the least.
    def steepness(cell):
        length = math.dist(cell, mid) or 1
        ux, uz = (cell[0] - mid[0]) / length, (cell[1] - mid[1]) / length
        outside = [ground.get((round(cell[0] + ux * step), round(cell[1] + uz * step)), -999) for step in (2, 3, 4, 5)]
        return ground[cell] - min(outside)

    choices = [cell for cell in wall if all(math.dist(cell, tower) >= 5 for tower in towers)]
    gate = min(choices or wall, key=lambda cell: (steepness(cell), math.dist(cell, mid)))
    gx, gz = gate
    out = toward(mid, gate)
    side = (out[1], out[0])                      # the direction along the wall
    floor = ground[gate]

    def gate_cell(along, deep):
        return gx + side[0] * along + out[0] * deep, gz + side[1] * along + out[1] * deep

    house, passage, bars = [], [], []
    for along in range(-2, 3):
        for deep in range(-1, 2):
            x, z = gate_cell(along, deep)
            house += [(x, y, z) for y in range(floor - 6, floor + 8)]
            if abs(along) <= 1:
                passage += [(x, y, z) for y in range(floor + 1, floor + (5 if along == 0 else 4))]
                if deep == 1:
                    bars.append((x, floor + 4 if along == 0 else floor + 3, z))
    old_stone(house)
    jobs.append(([(x, floor + 8, z) for x, y, z in house if y == floor and (x + z) % 2 == 0], "stone_bricks"))
    jobs.append((passage, "air"))
    jobs.append((bars, "iron_bars"))
    x, z = gate_cell(0, 0)
    jobs.append(([(x, floor + 4, z)], "lantern[hanging=true]"))
    for along in (-2, 2):                        # two banners on the front
        x, z = gate_cell(along, 2)
        jobs.append(([(x, floor + 5, z)], f"red_wall_banner[facing={FACING[out]}]"))
    for deep in range(2, 7):                     # stairs down to the hill outside
        for along in range(-1, 2):
            x, z = gate_cell(along, deep)
            top = floor - (deep - 2)
            if top <= ground.get((x, z), -999):
                continue
            jobs.append(([(x, y, z) for y in range(ground.get((x, z), top) + 1, top)], "stone_bricks"))
            jobs.append(([(x, top, z)], stair(back(out))))
            jobs.append(([(x, y, z) for y in range(top + 1, top + 5)], "air"))

    # Towers are built after the walls, so they stand in front of them.
    for tx, tz in towers:
        base = ground[(tx, tz)]
        low = min(ground.get((tx + dx, tz + dz), base) for dx in range(-3, 4) for dz in range(-3, 4))
        top = max(wall_top[(tx, tz)], base + WALL_HEIGHT) + 5
        old_stone(mc.cylinder((tx, low, tz), 2.6, top - low + 1, hollow=True))
        jobs.append((mc.cylinder((tx, low, tz), 1.6, base - low + 1), "stone"))
        jobs.append((mc.cylinder((tx, base + 1, tz), 1.6, top - base - 1), "air"))
        jobs.append((mc.circle((tx, top, tz), 2), "spruce_planks"))
        jobs.append(([(tx, base, tz)], "glowstone"))
        for step, radius in enumerate((3.6, 2.6, 1.6, 0.6)):
            jobs.append((mc.circle((tx, top + 1 + step, tz), radius), "deepslate_tiles"))
        jobs.append(([(tx, top + 5, tz)], "lightning_rod"))
        # A doorway toward the middle of the castle, and a window looking out.
        length = math.dist((tx, tz), mid) or 1
        ux, uz = (mid[0] - tx) / length, (mid[1] - tz) / length
        door = {(round(tx + ux * step), round(tz + uz * step)) for step in (2, 3)}
        jobs.append(([(x, y, z) for x, z in door for y in (base + 1, base + 2)], "air"))
        jobs.append(([(round(tx - ux * 2.6), y, round(tz - uz * 2.6)) for y in (top - 3, top - 2)], "glass"))

    # Keep: the highest spot that has enough room around it.
    keep, square, path_cells = None, [], set()
    for half in (3, 2):
        room = [
            cell for cell in yard
            if all((cell[0] + dx, cell[1] + dz) in yard for dx in range(-half - 1, half + 2) for dz in range(-half - 1, half + 2))
            and math.dist(cell, gate) > half + 4
        ]
        if room:
            keep = max(room, key=lambda cell: (ground[cell], -math.dist(cell, mid)))
            break
    if keep:
        kx, kz = keep
        square = [(kx + dx, kz + dz) for dx in range(-half, half + 1) for dz in range(-half, half + 1)]
        base = max(ground[cell] for cell in square)
        top = base + KEEP_HEIGHT
        edge = [(x, z) for x, z in square if max(abs(x - kx), abs(z - kz)) == half]
        inside = [cell for cell in square if cell not in edge]
        to_gate = toward(keep, gate)              # the door looks toward the gate
        across = (to_gate[1], to_gate[0])

        def room_cell(forward, sideways):
            """A spot in the keep: `forward` is toward the door, `sideways` is across."""
            return kx + to_gate[0] * forward + across[0] * sideways, kz + to_gate[1] * forward + across[1] * sideways

        jobs.append(([(x, y, z) for x, z in square for y in range(ground[(x, z)] + 1, base + 1)], "stone_bricks"))
        old_stone([(x, y, z) for x, z in edge for y in range(base + 1, top + 1)])
        jobs.append(([(x, y, z) for x, z in inside for y in range(base + 1, top)], "air"))
        for level in (base + 4, base + 8):
            jobs.append(([(x, level, z) for x, z in inside], "oak_planks"))
            jobs.append(([(kx, level, kz)], "glowstone"))
        jobs.append(([(x, top, z) for x, z in inside], "stone_bricks"))
        jobs.append(([(kx, top, kz)], "glowstone"))
        jobs.append(([(x, top + 1, z) for x, z in edge if (x + z) % 2 == 0], "stone_bricks"))
        for direction in SIDES:                  # the top sticks out, like on the walls
            for offset in range(-half, half + 1):
                x = kx + direction[0] * (half + 1) + direction[1] * offset
                z = kz + direction[1] * (half + 1) + direction[0] * offset
                jobs.append(([(x, top, z)], stair(back(direction), upside_down=True)))
        # A real door, and a ladder in the back corner through all floors.
        door = room_cell(half, 0)
        jobs.append(([(door[0], base + 2, door[1])], "air"))
        jobs.append(([(door[0], base + 1, door[1])], f"oak_door[half=lower,facing={FACING[back(to_gate)]}]"))
        jobs.append(([(door[0], base + 2, door[1])], f"oak_door[half=upper,facing={FACING[back(to_gate)]}]"))
        ladder = room_cell(-(half - 1), half - 1)
        jobs.append(([(ladder[0], y, ladder[1]) for y in range(base + 1, top + 1)], f"ladder[facing={FACING[to_gate]}]"))
        windows = []
        for level in (base + 2, base + 6, base + 10):
            for sign in (-1, 1):
                x, z = room_cell(0, half * sign)
                windows.append((x, level, z))
            if level > base + 2:
                windows.append((door[0], level, door[1]))
        jobs.append((windows, "glass_pane"))
        # Furniture. Ground floor: a throne and a red carpet.
        x, z = room_cell(-(half - 1), 0)
        jobs.append(([(x, base + 1, z)], stair(back(to_gate), kind="quartz")))
        jobs.append(([(*room_cell(step, 0)[:1], base + 1, room_cell(step, 0)[1]) for step in range(-(half - 2), half)], "red_carpet"))
        if half == 3:
            # First floor: a library and a workshop.
            shelves = [room_cell(-2, -2), room_cell(-2, -1), room_cell(-1, -2)]
            jobs.append(([(x, y, z) for x, z in shelves for y in (base + 5, base + 6)], "bookshelf"))
            x, z = room_cell(1, -2)
            jobs.append(([(x, base + 5, z)], "crafting_table"))
            x, z = room_cell(2, -2)
            jobs.append(([(x, base + 5, z)], "barrel"))
            # Second floor: a bedroom.
            foot, head = room_cell(-1, -2), room_cell(-2, -2)
            jobs.append(([(foot[0], base + 9, foot[1])], f"red_bed[part=foot,facing={FACING[back(to_gate)]}]"))
            jobs.append(([(head[0], base + 9, head[1])], f"red_bed[part=head,facing={FACING[back(to_gate)]}]"))
            x, z = room_cell(1, -2)
            jobs.append(([(x, base + 9, z)], f"chest[facing={FACING[across]}]"))
            jobs.append(([(*room_cell(0, 0)[:1], base + 9, room_cell(0, 0)[1])], "red_carpet"))
        # Stairs from the door down to the yard, then a gravel path to the gate.
        for step in range(1, 6):
            x, z = room_cell(half + step, 0)
            top_step = base + 1 - step
            if (x, z) in yard and top_step > ground[(x, z)]:
                jobs.append(([(x, y, z) for y in range(ground[(x, z)] + 1, top_step)], "stone_bricks"))
                jobs.append(([(x, top_step, z)], stair(back(to_gate))))
                path_cells.add((x, z))
        path = mc.line((*room_cell(half + 1, 0)[:1], 0, room_cell(half + 1, 0)[1]), (gx - out[0] * 2, 0, gz - out[1] * 2))
        for x, _, z in path:
            for wide in (0, 1):
                cell = (x + side[0] * wide, z + side[1] * wide)
                if cell in yard and cell not in square and cell not in path_cells:
                    jobs.append(([(cell[0], ground[cell], cell[1])], "gravel" if random.random() < 0.7 else "cobblestone"))
                    path_cells.add(cell)
        # The flag.
        jobs.append(([(kx, y, kz) for y in range(top + 1, top + 8)], "oak_fence"))
        jobs.append(([(kx + across[0] * i, y, kz + across[1] * i) for i in (1, 2, 3) for y in (top + 6, top + 7)], "red_wool"))

    # A well, hay and barrels in the courtyard.
    busy = set(square) | path_cells
    open_yard = [
        cell for cell in yard
        if all((cell[0] + dx, cell[1] + dz) in yard and (cell[0] + dx, cell[1] + dz) not in busy
               for dx in range(-2, 3) for dz in range(-2, 3))
        and all(math.dist(cell, tower) > 5 for tower in towers) and math.dist(cell, gate) > 5
    ]
    well = None
    if open_yard:
        well = min(open_yard, key=lambda cell: math.dist(cell, mid))
        wx, wz = well
        rim = [(wx + dx, wz + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1)]
        level = max(ground[cell] for cell in rim) + 1
        jobs.append(([(x, y, z) for x, z in rim for y in range(ground[(x, z)] + 1, level + 1)], "mossy_cobblestone"))
        jobs.append(([(wx, level, wz)], "water"))
        corners = [(wx + dx, wz + dz) for dx in (-1, 1) for dz in (-1, 1)]
        jobs.append(([(x, y, z) for x, z in corners for y in (level + 1, level + 2)], "spruce_fence"))
        jobs.append(([(x, level + 3, z) for x, z in rim], "spruce_slab"))
        busy |= {(wx + dx, wz + dz) for dx in range(-2, 3) for dz in range(-2, 3)}
    corners_of_yard = [
        cell for cell in sorted(yard) if cell not in busy
        and sum((cell[0] + dx, cell[1] + dz) in wall for dx, dz in SIDES) >= 1
        and all(math.dist(cell, tower) > 4 for tower in towers) and math.dist(cell, gate) > 4
    ]
    random.shuffle(corners_of_yard)
    for (x, z), thing in zip(corners_of_yard, ("hay_block", "hay_block", "barrel", "barrel", "hay_block", "composter")):
        jobs.append(([(x, ground[(x, z)] + 1, z)], thing))
        busy.add((x, z))

    lamps = sorted(wall_top, key=lambda cell: math.atan2(cell[1] - mid[1], cell[0] - mid[0]))[::6]
    jobs.append(([(x, wall_top[(x, z)] + 2, z) for x, z in lamps if (x + z) % 2 == 0], "lantern"))

    parts = {
        "area": area, "wall": wall, "yard": yard, "towers": towers, "gate": gate, "keep": keep, "well": well,
        "square": set(square), "busy": busy, "wall_top": wall_top, "ground": ground,
    }
    return jobs, parts


def safe_spot(jobs, parts, ground_before, player):
    """A place in the courtyard where nothing will be built: stand there while the castle appears."""
    solid = set()
    for positions, block in jobs:
        hard = not any(word in block for word in AIRY)
        for cell in positions:
            (solid.add if hard else solid.discard)(tuple(cell))
    after = parts["ground"]
    good = []
    for x, z in parts["yard"] - parts["busy"]:
        # Do not stand where the ground is raised, or where a block appears at your feet or head.
        raised = after[(x, z)] > ground_before[(x, z)]
        if not raised and not any((x, after[(x, z)] + up, z) in solid for up in (1, 2, 3)):
            good.append((x, z))
    if not good:
        return None
    x, z = min(good, key=lambda cell: math.dist(cell, player))
    return (x, ground_before[(x, z)] + 1, z)


def draw_map(ground, center, parts):
    """Print the plan from above. Numbers show how far the ground is below you."""
    cx, cz = center
    keep = parts["keep"]
    for z in range(cz - 16, cz + 17):
        row = ""
        for x in range(cx - 16, cx + 17):
            cell = (x, z)
            if any(math.dist(cell, tower) <= 2.6 for tower in parts["towers"]):
                row += "O"
            elif math.dist(cell, parts["gate"]) <= 1.5:
                row += "G"
            elif cell in parts["square"]:
                row += "K"
            elif parts.get("well") and math.dist(cell, parts["well"]) <= 1.5:
                row += "w"
            elif cell in parts["wall"]:
                row += "#"
            elif cell in parts["area"]:
                row += "."
            elif cell in ground:
                row += str(min(9, max(0, ground[center] - ground[cell])))
            else:
                row += " "
        print(row)


# --------------------------------------------------------------- building

def main():
    mc.resume_game()
    px, _, pz = (math.floor(value) for value in mc.player_position)
    ground, tops = read_ground()
    center = (px, pz)
    if center not in ground:
        mc.chat("I cannot see the ground under you. Stand on the hill and try again.")
        return
    jobs, parts = plan_castle(ground, center, tops)
    draw_map(ground, center, parts)
    print(f"{len(parts['wall'])} wall pieces, {len(parts['towers'])} towers, keep: {parts['keep']}")
    if PREVIEW:
        return
    spot = safe_spot(jobs, parts, ground, center)
    if spot:
        mc.chat("Walking to a safe spot in the courtyard...")
        try:
            mc.walk_to_block(*spot, stop_distance=0.4, place_blocks=False, dig_earth=False)
        except MinecraftRemoteError:
            pass    # Building still moves you out of the way of every block.
    mc.chat("Building a castle that fits this hill...")
    total = 0
    for positions, block in jobs:
        if positions:
            total += mc.create_blocks(positions, block)
    mc.chat(f"The castle is ready! {total} blocks.")


if __name__ == "__main__":
    main()
