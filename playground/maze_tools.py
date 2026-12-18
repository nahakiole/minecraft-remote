"""Helpers for walking through the maze that ``maze.py`` builds.

Use them in your own program::

    from maze_tools import step, wall_ahead, wall_left, wall_right, at_exit

Your player always stands in the middle of a room. A room is one block big,
and the next room is two blocks away, because a wall or a door is in between.
"""

from minecraft_remote.easy import mc

ROOM_STEP = 2                 # blocks from one room to the next
EXIT_FLOOR = "gold_block"


def _is_wall(forward, right):
    """True when the block at foot height, that many blocks away, is solid."""

    return not mc.block_at(mc.position_ahead(forward, right=right)).is_air


def wall_ahead():
    """True when there is a wall right in front of you."""

    return _is_wall(1, 0)


def wall_left():
    """True when there is a wall on your left."""

    return _is_wall(0, -1)


def wall_right():
    """True when there is a wall on your right."""

    return _is_wall(0, 1)


def at_exit():
    """True when you stand on the gold block: you are out!"""

    floor = mc.block_at(mc.position_ahead(0, up=-1))
    return floor.id.endswith(EXIT_FLOOR)


def step():
    """Walk straight ahead into the next room. Check wall_ahead() first.

    It aims at the exact middle of the next room, so small walking mistakes
    do not add up over a long way.
    """

    target_x, _, target_z = mc.position_ahead(ROOM_STEP)
    x, _, z = mc.player_position
    distance = max(abs(target_x + 0.5 - x), abs(target_z + 0.5 - z))
    mc.walk_forward(distance)
