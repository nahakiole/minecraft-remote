"""Creative building: put blocks anywhere with commands, and make shapes.

These helpers use Minecraft's ``/setblock`` and ``/fill`` commands. They need
a world where cheats are allowed. Blocks appear at once, cost nothing, and can
be far away or floating in the air::

    from minecraft_remote.easy import mc

    here = mc.position_ahead(5)
    mc.create_blocks(mc.sphere(here, 4, hollow=True), "glass")

The shape helpers (:meth:`CreativeHelpers.box`, ``sphere``, ``line`` and so
on) only make lists of positions. You can also hand such a list to ``build()``
to place the blocks by hand in survival.
"""

from __future__ import annotations

import math
import re
import time
from typing import Any, Callable, Iterable

from . import client as _client  # Errors are read at call time: client.py imports this module.
from .models import block_coordinates

Position = tuple[int, int, int]

#: Minecraft refuses a single /fill larger than this many blocks.
FILL_LIMIT = 32768
#: create_blocks and fill refuse more than this unless you raise ``limit``.
DEFAULT_BLOCK_LIMIT = 200_000

#: Chat answers that mean one /fill or /setblock is finished.
_DONE_ANSWERS = ("successfully filled", "changed the block", "no blocks were filled", "could not set the block")
_FIRST_ANSWER_WAIT = 2.0   # seconds to wait for the very first answer
_ANSWER_WAIT = 5.0         # seconds without any new answer before giving up waiting

#: Blocks a player can stand in: they do not count as "in the way".
_SOFT = ("air", "grass", "fern", "flower", "snow", "vine", "torch", "litter", "carpet", "sapling", "bush", "water")
_NOT_SOLID = ("air", "water", "torch", "ladder", "carpet", "pane", "bars", "fence", "banner", "lantern", "rod", "door")

_BLOCK_NAME = re.compile(r"^[a-z0-9_.:\-]+(\[[a-z0-9_=,\-]*\])?$")


def _target(message: str) -> Exception:
    return _client.MinecraftRemoteTargetError(message)


def _block_name(block: str) -> str:
    name = str(block).strip().casefold().replace(" ", "_")
    if not _BLOCK_NAME.match(name):
        raise _target(f'"{block}" does not look like a block name. Use a name such as "stone" or "oak_planks".')
    return name


def _corners(first: Any, second: Any) -> tuple[Position, Position]:
    a, b = block_coordinates(first), block_coordinates(second)
    low = (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]))
    high = (max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2]))
    return low, high


def _split_box(low: Position, high: Position, limit: int = FILL_LIMIT) -> list[tuple[Position, Position]]:
    """Cut a box into pieces that one /fill command accepts."""

    size = [high[i] - low[i] + 1 for i in range(3)]
    if size[0] * size[1] * size[2] <= limit:
        return [(low, high)]
    axis = size.index(max(size))
    middle = low[axis] + size[axis] // 2
    first_high = list(high)
    first_high[axis] = middle - 1
    second_low = list(low)
    second_low[axis] = middle
    return _split_box(low, tuple(first_high), limit) + _split_box(tuple(second_low), high, limit)  # type: ignore[arg-type]


def merge_into_boxes(positions: Iterable[Position]) -> list[tuple[Position, Position]]:
    """Group single positions into boxes, so a few /fill commands do the work."""

    cells = set(positions)
    # Runs along x.
    runs: dict[tuple[int, int, int, int], None] = {}
    for x, y, z in sorted(cells, key=lambda cell: (cell[1], cell[2], cell[0])):
        if (x - 1, y, z) in cells:
            continue
        end = x
        while (end + 1, y, z) in cells:
            end += 1
        runs[(x, end, y, z)] = None
    # Stack equal runs along z, then equal slabs along y.
    slabs: dict[tuple[int, int, int, int, int], None] = {}
    for x0, x1, y, z in sorted(runs, key=lambda run: (run[2], run[0], run[1], run[3])):
        if (x0, x1, y, z - 1) in runs:
            continue
        end = z
        while (x0, x1, y, end + 1) in runs:
            end += 1
        slabs[(x0, x1, y, z, end)] = None
    boxes: list[tuple[Position, Position]] = []
    for x0, x1, y, z0, z1 in sorted(slabs, key=lambda slab: (slab[0], slab[1], slab[3], slab[4], slab[2])):
        if (x0, x1, y - 1, z0, z1) in slabs:
            continue
        end = y
        while (x0, x1, end + 1, z0, z1) in slabs:
            end += 1
        boxes.append(((x0, y, z0), (x1, end, z1)))
    boxes.sort(key=lambda box: (box[0][1], box[0][2], box[0][0]))
    return boxes


class CreativeHelpers:
    """Creative building methods of :class:`~minecraft_remote.MinecraftRemote`."""

    __slots__ = ()

    # -- placing with commands -------------------------------------------

    def _step_aside(self, block: str, inside: Callable[[Position], bool]) -> None:
        """Walk out of the way when blocks are about to appear where the player stands.

        ``inside(cell)`` says whether a cell is part of what gets built. The
        player walks to the nearest free spot. If walking does not work, the
        player is moved there with a command, so nobody ends up stuck in a wall.
        """

        if not getattr(self, "step_aside", True) or any(word in block for word in _NOT_SOLID):
            return
        try:
            px, py, pz = self.player_position  # type: ignore[attr-defined]
        except _client.MinecraftRemoteError:
            return

        def body(x: float, y: float, z: float) -> set[Position]:
            return {
                (math.floor(x + dx), math.floor(y + 0.01) + up, math.floor(z + dz))
                for dx in (-0.3, 0.3) for dz in (-0.3, 0.3) for up in (0, 1)
            }

        if not any(inside(cell) for cell in body(px, py, pz)):
            return
        filled = {
            (found.x, found.y, found.z)
            for found in self.scan_blocks(radius=8)  # type: ignore[attr-defined]
            if not any(word in found.id.split(":")[-1] for word in _SOFT if word != "grass")
            and not found.id.endswith(("short_grass", "tall_grass", "seagrass"))
        }
        fx, fy, fz = math.floor(px), math.floor(py + 0.01), math.floor(pz)
        spots = []
        for dx in range(-8, 9):
            for dz in range(-8, 9):
                for dy in range(-4, 5):
                    x, y, z = fx + dx, fy + dy, fz + dz
                    free = all((x, y + up, z) not in filled and not inside((x, y + up, z)) for up in (0, 1))
                    if free and (x, y - 1, z) in filled and not any(
                        inside(cell) for cell in body(x + 0.5, y, z + 0.5)
                    ):
                        spots.append((dx * dx + dz * dz + 4 * dy * dy, x, y, z))
        spots.sort()
        for _, x, y, z in spots[:3]:
            try:
                self.walk_to_block(  # type: ignore[attr-defined]
                    x, y, z, stop_distance=0.4, timeout=12.0, place_blocks=False, dig_earth=False, break_leaves=False
                )
            except _client.MinecraftRemoteError:
                continue
            if not any(inside(cell) for cell in body(*self.player_position)):  # type: ignore[attr-defined]
                return
        # Walking did not get the player out. Move them, so they are not stuck inside the new blocks.
        if spots:
            _, x, y, z = spots[0]
        else:
            x, y, z = fx, fy, fz
            while y < fy + 80 and any(inside((x, y + up, z)) or (x, y + up, z) in filled for up in (0, 1)):
                y += 1
        self.call("command", command=f"tp @s {x + 0.5} {y} {z + 0.5}")  # type: ignore[attr-defined]
        time.sleep(0.3)

    def _run_building(self, commands: list[str]) -> None:
        """Send building commands, then wait until Minecraft has answered every one.

        Minecraft works through commands a little later than they are sent.
        Waiting for its answers means the blocks really are there when this
        returns, and problems in any command are explained.
        """

        if not commands:
            return
        self._chat_new_lines()  # type: ignore[attr-defined]  # Forget older chat lines.
        answered = 0
        last_news = time.monotonic()

        def read() -> None:
            nonlocal answered, last_news
            for line in self._chat_new_lines():  # type: ignore[attr-defined]
                low = line.casefold()
                if any(done in low for done in _DONE_ANSWERS):
                    answered += 1
                    last_news = time.monotonic()
                    continue
                self._explain_building_problem(line)

        for index, command in enumerate(commands):
            self.call("command", command=command)  # type: ignore[attr-defined]
            if index % 20 == 19:
                read()
        # No answer at all for a while means command answers are switched off
        # in this world (gamerule), so there is nothing to wait for.
        while answered < len(commands):
            quiet = time.monotonic() - last_news
            if quiet > (_ANSWER_WAIT if answered else _FIRST_ANSWER_WAIT):
                break
            time.sleep(0.05)
            read()

    @staticmethod
    def _explain_building_problem(answer: str) -> None:
        low = answer.casefold()
        if "unknown block" in low or "unknown item" in low:
            raise _target(f"Minecraft does not know that block. It said: {answer}")
        if "not loaded" in low or "outside of the world" in low or "out of the world" in low:
            raise _target("That place is too far away: the world is not loaded there. Go closer first.")
        if "too many blocks" in low:
            raise _target(f"That is too many blocks for one command. Minecraft said: {answer}")
        if "unknown or incomplete" in low or "permission" in low or "incorrect argument" in low or "<--[here]" in low:
            raise _target(
                "Minecraft did not accept the building command. Creative building needs a world with "
                f"cheats allowed (Game Menu, Open to LAN, Allow Commands: ON). Minecraft said: {answer}"
            )

    def create_block(
        self, x: Any, y: Any = None, z: Any = None, *, block: str = "stone", replace: bool = True
    ) -> Position:
        """Make one block appear at a position, like in creative mode.

        Needs a world with cheats allowed. The block costs nothing and may
        float or be far away::

            mc.create_block(mc.position_ahead(3, up=2), block="glowstone")

        Args:
            replace: A block that is already there is replaced. With
                ``replace=False`` it stays and only empty spots are set.

        Returns:
            The position ``(x, y, z)`` of the new block.
        """

        position = block_coordinates(x, y, z)
        mode = "" if replace else " keep"
        self._step_aside(_block_name(block), lambda cell: cell == position)
        self._run_building([f"setblock {position[0]} {position[1]} {position[2]} {_block_name(block)}{mode}"])
        return position

    def remove_block(self, x: Any, y: Any = None, z: Any = None) -> Position:
        """Make the block at a position disappear (turn it into air). Needs cheats."""

        return self.create_block(x, y, z, block="air")

    def remove_blocks(self, positions: Iterable[Any], *, limit: int = DEFAULT_BLOCK_LIMIT) -> int:
        """Make the blocks at many positions disappear, for example a whole shape. Needs cheats."""

        return self.create_blocks(positions, "air", limit=limit)

    def replace_blocks(
        self,
        corner: Any,
        other_corner: Any,
        old_block: str,
        new_block: str,
        *,
        limit: int = DEFAULT_BLOCK_LIMIT,
    ) -> int:
        """Swap one kind of block for another inside a box between two corners.

        Other blocks in the box stay as they are. Needs cheats::

            a = mc.position_ahead(1, up=-1, right=-10)
            b = mc.position_ahead(20, up=-1, right=10)
            mc.replace_blocks(a, b, "grass_block", "sand")   # a beach

        Returns:
            How many blocks are in the box that was searched.
        """

        low, high = _corners(corner, other_corner)
        count = (high[0] - low[0] + 1) * (high[1] - low[1] + 1) * (high[2] - low[2] + 1)
        self._check_limit(count, limit)
        old, new = _block_name(old_block), _block_name(new_block)
        self._run_building([
            f"fill {a[0]} {a[1]} {a[2]} {b[0]} {b[1]} {b[2]} {new} replace {old}" for a, b in _split_box(low, high)
        ])
        return count

    def fill(
        self,
        corner: Any,
        other_corner: Any,
        block: str = "stone",
        *,
        hollow: bool = False,
        replace: bool = True,
        limit: int = DEFAULT_BLOCK_LIMIT,
    ) -> int:
        """Fill a whole box between two corners with one kind of block.

        Needs a world with cheats allowed. Big boxes are split into several
        commands for you::

            a = mc.position_ahead(3)
            b = mc.position_ahead(12, up=5, right=9)
            mc.fill(a, b, "stone_bricks", hollow=True)   # an empty hall

        Args:
            corner: One corner of the box.
            other_corner: The opposite corner.
            block: Block name. ``"air"`` removes everything in the box.
            hollow: Only build the outside and fill the inside with air.
            replace: Blocks that are already there are replaced. With
                ``replace=False`` they stay and only empty spots are filled.
            limit: Safety limit for the number of blocks.

        Returns:
            How many blocks are in the box.
        """

        low, high = _corners(corner, other_corner)
        count = (high[0] - low[0] + 1) * (high[1] - low[1] + 1) * (high[2] - low[2] + 1)
        self._check_limit(count, limit)
        name = _block_name(block)
        mode = "" if replace else " keep"

        def in_fill(cell: Position) -> bool:
            if not all(low[i] <= cell[i] <= high[i] for i in range(3)):
                return False
            return not hollow or any(cell[i] in (low[i], high[i]) for i in range(3))

        self._step_aside(name, in_fill)
        if hollow:
            inner_low = (low[0] + 1, low[1] + 1, low[2] + 1)
            inner_high = (high[0] - 1, high[1] - 1, high[2] - 1)
            pieces = [(piece, name) for piece in _split_box(low, high)]
            if all(inner_low[i] <= inner_high[i] for i in range(3)):
                pieces += [(piece, "air") for piece in _split_box(inner_low, inner_high) if replace]
        else:
            pieces = [(piece, name) for piece in _split_box(low, high)]
        self._run_building([
            f"fill {a[0]} {a[1]} {a[2]} {b[0]} {b[1]} {b[2]} {piece_block}{mode}" for (a, b), piece_block in pieces
        ])
        return count

    def clear_area(self, corner: Any, other_corner: Any, *, limit: int = DEFAULT_BLOCK_LIMIT) -> int:
        """Remove every block in a box between two corners (fill it with air)."""

        return self.fill(corner, other_corner, "air", limit=limit)

    def create_blocks(
        self,
        positions: Iterable[Any],
        block: str = "stone",
        *,
        replace: bool = True,
        limit: int = DEFAULT_BLOCK_LIMIT,
    ) -> int:
        """Make blocks appear at many positions at once, like in creative mode.

        Use it with the shape helpers to build large things with a few lines.
        Needs a world with cheats allowed::

            center = mc.position_ahead(12, up=8)
            mc.create_blocks(mc.sphere(center, 6), "glass")

        Args:
            positions: Positions, for example from :meth:`sphere`, :meth:`box`
                or your own list of ``(x, y, z)``.
            block: Block name such as ``"stone"``. ``"air"`` removes blocks.
            replace: Blocks that are already there are replaced. With
                ``replace=False`` they stay and only empty spots are set.
            limit: Safety limit for the number of blocks.

        Returns:
            How many positions were set.
        """

        cells = {block_coordinates(position) for position in positions}
        self._check_limit(len(cells), limit)
        name = _block_name(block)
        mode = "" if replace else " keep"
        self._step_aside(name, cells.__contains__)
        boxes = [piece for box in merge_into_boxes(cells) for piece in _split_box(*box)]
        self._run_building([
            f"setblock {a[0]} {a[1]} {a[2]} {name}{mode}" if a == b
            else f"fill {a[0]} {a[1]} {a[2]} {b[0]} {b[1]} {b[2]} {name}{mode}"
            for a, b in boxes
        ])
        return len(cells)

    @staticmethod
    def _check_limit(count: int, limit: int) -> None:
        if count > limit:
            raise _target(
                f"That would be {count} blocks, more than the safety limit of {limit}. "
                "Make it smaller, or pass a bigger limit=... if you really want this."
            )

    # -- shapes: lists of positions ---------------------------------------

    @staticmethod
    def box(corner: Any, other_corner: Any, *, hollow: bool = False) -> list[Position]:
        """Positions of a box between two corners. ``hollow=True`` gives only the outside."""

        low, high = _corners(corner, other_corner)
        return [
            (x, y, z)
            for y in range(low[1], high[1] + 1)
            for z in range(low[2], high[2] + 1)
            for x in range(low[0], high[0] + 1)
            if not hollow or x in (low[0], high[0]) or y in (low[1], high[1]) or z in (low[2], high[2])
        ]

    @staticmethod
    def line(start: Any, end: Any) -> list[Position]:
        """Positions of a straight line of blocks from ``start`` to ``end``."""

        a, b = block_coordinates(start), block_coordinates(end)
        steps = max(abs(b[i] - a[i]) for i in range(3))
        if steps == 0:
            return [a]
        seen: dict[Position, None] = {}
        for step in range(steps + 1):
            seen[tuple(round(a[i] + (b[i] - a[i]) * step / steps) for i in range(3))] = None  # type: ignore[index]
        return list(seen)

    @staticmethod
    def sphere(center: Any, radius: float, *, hollow: bool = False) -> list[Position]:
        """Positions of a ball around ``center``. ``hollow=True`` gives only the shell."""

        return CreativeHelpers._round_shape(center, radius, hollow, flat=False, dome=False)

    @staticmethod
    def dome(center: Any, radius: float, *, hollow: bool = True) -> list[Position]:
        """Positions of the top half of a ball: a dome standing on ``center``'s level."""

        return CreativeHelpers._round_shape(center, radius, hollow, flat=False, dome=True)

    @staticmethod
    def circle(center: Any, radius: float, *, hollow: bool = False) -> list[Position]:
        """Positions of a flat disc on the ground level of ``center``. ``hollow=True`` gives a ring."""

        return CreativeHelpers._round_shape(center, radius, hollow, flat=True, dome=False)

    @staticmethod
    def _round_shape(center: Any, radius: float, hollow: bool, flat: bool, dome: bool) -> list[Position]:
        cx, cy, cz = block_coordinates(center)
        radius = float(radius)
        if radius < 0:
            raise _target("The radius must be 0 or more.")
        reach = math.ceil(radius)
        outer = (radius + 0.5) ** 2
        inner = (radius - 0.5) ** 2
        heights = [0] if flat else range(0 if dome else -reach, reach + 1)
        cells = []
        for dy in heights:
            for dz in range(-reach, reach + 1):
                for dx in range(-reach, reach + 1):
                    distance = dx * dx + dy * dy + dz * dz
                    if distance < outer and (not hollow or distance >= inner):
                        cells.append((cx + dx, cy + dy, cz + dz))
        return cells

    @staticmethod
    def cylinder(center: Any, radius: float, height: int, *, hollow: bool = False) -> list[Position]:
        """Positions of a round tower: circles stacked ``height`` blocks high from ``center`` up."""

        base = CreativeHelpers.circle(center, radius, hollow=hollow)
        return [(x, y + level, z) for level in range(max(0, int(height))) for x, y, z in base]

    @staticmethod
    def pyramid(center: Any, height: int, *, hollow: bool = False) -> list[Position]:
        """Positions of a square pyramid ``height`` blocks tall with ``center`` under its tip."""

        cx, cy, cz = block_coordinates(center)
        height = max(0, int(height))
        cells = []
        for level in range(height):
            half = height - 1 - level
            for dz in range(-half, half + 1):
                for dx in range(-half, half + 1):
                    if not hollow or max(abs(dx), abs(dz)) == half:
                        cells.append((cx + dx, cy + level, cz + dz))
        return cells
