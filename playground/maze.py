"""Build a maze in front of you and put your player at the start.

Then open ``maze_escape.py`` and write the program that finds the way out.

You stand on the green block. The way out is the opening in the outside wall
with the gold block behind it. Every run builds a different maze, unless you
set SEED to a number.

Needs a world with cheats allowed (Game Menu, Open to LAN, Allow Commands: ON).
It changes the world and there is no undo, so use a practice world.
"""

import random

from minecraft_remote.easy import mc

WIDTH = 6            # rooms from left to right
DEPTH = 6            # rooms from front to back
WALL_HEIGHT = 3      # too high to jump over
SEED = None          # a number such as 7 gives the same maze every time
SHOW_MAP = True      # print the maze in the terminal (set False for no spoilers)

WALL = "stone_bricks"
FLOOR = "smooth_stone"
START_FLOOR = "emerald_block"
EXIT_FLOOR = "gold_block"
DISTANCE = 3         # blocks between you and the maze when it is built


def make_maze(width, depth, seed=None):
    """Plan a maze. Returns (walls, start, exit).

    The maze is a grid of squares, 2 * width + 1 across and 2 * depth + 1 deep.
    Rooms sit on the odd squares; the squares between them are walls or doors.
    ``walls`` is the set of (across, forward) squares that are wall. ``start``
    is the room you begin in and ``exit`` is the gold square just outside.
    There is exactly one way from every room to every other room.
    """

    chooser = random.Random(seed)
    walls = {(across, forward) for across in range(2 * width + 1) for forward in range(2 * depth + 1)}
    start_room = (width // 2, 0)
    walls.discard((2 * start_room[0] + 1, 1))
    visited = {start_room}
    trail = [start_room]
    while trail:                       # dig until every room has been visited
        room_across, room_forward = trail[-1]
        neighbours = [
            (room_across + step_across, room_forward + step_forward)
            for step_across, step_forward in ((1, 0), (-1, 0), (0, 1), (0, -1))
            if 0 <= room_across + step_across < width
            and 0 <= room_forward + step_forward < depth
            and (room_across + step_across, room_forward + step_forward) not in visited
        ]
        if not neighbours:
            trail.pop()                # dead end: go back one room
            continue
        next_across, next_forward = chooser.choice(neighbours)
        walls.discard((room_across + next_across + 1, room_forward + next_forward + 1))   # the door between them
        walls.discard((2 * next_across + 1, 2 * next_forward + 1))                        # the new room
        visited.add((next_across, next_forward))
        trail.append((next_across, next_forward))

    exit_room = chooser.randrange(width)
    walls.discard((2 * exit_room + 1, 2 * depth))          # the opening in the far wall
    start = (2 * start_room[0] + 1, 1)
    exit_square = (2 * exit_room + 1, 2 * depth + 1)
    return walls, start, exit_square


def draw_map(walls, start, exit_square, width, depth):
    """The maze as text. S is the start, E is the exit; the far side is on top."""

    lines = []
    for forward in range(2 * depth + 1, -1, -1):
        line = ""
        for across in range(2 * width + 1):
            if (across, forward) == start:
                line += "S "
            elif (across, forward) == exit_square:
                line += "E "
            elif (across, forward) in walls:
                line += "██"
            else:
                line += "  "
        lines.append(line)
    return "\n".join(lines)


def main():
    mc.resume_game()
    walls, start, exit_square = make_maze(WIDTH, DEPTH, SEED)

    # Work out where "forward" and "right" are for the way you are looking.
    here = mc.position_ahead(0)
    one_forward = mc.position_ahead(1)
    one_right = mc.position_ahead(0, right=1)
    forward = (one_forward[0] - here[0], one_forward[2] - here[2])
    right = (one_right[0] - here[0], one_right[2] - here[2])
    ground = here[1] - 1

    def spot(across, forward_steps, up=0):
        """Turn a maze square into a real block position in the world."""
        sideways = across - start[0]                 # the start room is straight ahead of you
        ahead = DISTANCE + forward_steps
        return (
            here[0] + forward[0] * ahead + right[0] * sideways,
            ground + up,
            here[2] + forward[1] * ahead + right[1] * sideways,
        )

    last_across, last_forward = 2 * WIDTH, 2 * DEPTH + 2
    mc.chat("Building a maze of", WIDTH, "by", DEPTH, "rooms...")
    mc.clear_area(spot(-1, -1, 1), spot(last_across + 1, last_forward, WALL_HEIGHT + 2))
    mc.fill(spot(-1, -1), spot(last_across + 1, last_forward), FLOOR)
    wall_blocks = [
        spot(across, forward_steps, up)
        for across, forward_steps in walls
        for up in range(1, WALL_HEIGHT + 1)
    ]
    mc.create_blocks(wall_blocks, WALL)
    mc.create_block(spot(*start), block=START_FLOOR)
    mc.create_block(spot(*exit_square), block=EXIT_FLOOR)

    # Put the player in the middle of the start room, looking into the maze.
    turns = {(0, 1): 0, (-1, 0): 90, (0, -1): 180, (1, 0): -90}
    x, y, z = spot(*start, 1)
    mc.command(f"tp @s {x + 0.5} {y} {z + 0.5} {turns[forward]} 0")

    if SHOW_MAP:
        print(draw_map(walls, start, exit_square, WIDTH, DEPTH))
    mc.chat("You are in the maze. Now run maze_escape.py to find the gold block!")


if __name__ == "__main__":
    main()
