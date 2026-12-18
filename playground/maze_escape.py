"""Find the way out of the maze. This is YOUR program.

1. Run maze.py first. It builds a maze and puts you on the green block.
2. Run this program. Your player must reach the gold block.

Your tools:

    step()          walk into the next room (only when there is no wall ahead!)
    mc.turn_left()  turn a quarter turn to the left
    mc.turn_right() turn a quarter turn to the right
    wall_ahead()    True when a wall is right in front of you
    wall_left()     True when a wall is on your left
    wall_right()    True when a wall is on your right
    at_exit()       True when you stand on the gold block

The program below is a first try. It walks until it hits a wall and then
turns right. Run it and watch: where does it get stuck, and why?

Ideas to make it better:

- Look left and right in every room, not only when you hit a wall.
- Trick from real mazes: keep your right hand on the wall the whole time.
  In code: if there is no wall on your right, turn right and step. Otherwise,
  if there is no wall ahead, step. Otherwise turn left.
- Count your steps and tell them in chat at the end.
"""

from minecraft_remote.easy import mc

from maze_tools import at_exit, step, wall_ahead, wall_left, wall_right

MAX_MOVES = 60        # stop after this many moves, so a stuck program ends

mc.resume_game()
moves = 0

while not at_exit() and moves < MAX_MOVES:
    if wall_ahead():
        mc.turn_right()
    else:
        step()
    moves = moves + 1

if at_exit():
    mc.chat("I am out! It took", moves, "moves.")
else:
    mc.chat("I gave up after", moves, "moves. Left wall:", wall_left(), "Right wall:", wall_right())
