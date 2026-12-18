"""One way out of the maze: keep your right hand on the wall.

Spoiler! Try maze_escape.py yourself first.

Why it works: the walls of this maze are all joined together. If you never
let go of the wall on your right, you walk along every wall once and must
pass the opening. It is not the shortest way, but it always arrives.
"""

from minecraft_remote.easy import mc

from maze_tools import at_exit, step, wall_ahead, wall_right

MAX_MOVES = 500


def escape():
    """Follow the right wall to the gold block. Returns the number of steps."""

    steps = 0
    moves = 0
    while not at_exit() and moves < MAX_MOVES:
        if not wall_right():
            mc.turn_right()        # a door on the right: take it
            step()
            steps = steps + 1
        elif not wall_ahead():
            step()                 # keep following the wall
            steps = steps + 1
        else:
            mc.turn_left()         # dead end or corner: turn away from the wall
        moves = moves + 1
    return steps


def main():
    mc.resume_game()
    steps = escape()
    if at_exit():
        mc.chat("I am out! I walked through", steps, "rooms.")
    else:
        mc.chat("I did not find the exit. Did you run maze.py first?")


if __name__ == "__main__":
    main()
