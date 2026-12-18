"""A small kinematic stand-in for Minecraft, used to test walking code.

Nobody can run the real game in CI, so walking is tested against this model:
a block world, one player with Minecraft's walking numbers (acceleration,
friction, jumping, gravity, a 0.6-wide hitbox, 0.6 step-up), a camera that
eases like ``LookController``, and a virtual clock. The fake client plugs in
at :meth:`MinecraftRemote.call`, so everything above the socket is the real
SDK code.

Blocks are strings such as ``"minecraft:stone"`` or
``"minecraft:oak_door[open=true,facing=east]"``; the bracket part chooses the
collision shape the same way a block state does in the game.
"""

from __future__ import annotations

import math
import random
import types
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable
from unittest.mock import patch

import minecraft_remote.client as client_module
from minecraft_remote.client import MinecraftRemote

Box = tuple[float, float, float, float, float, float]  # min x, y, z, max x, y, z
FULL: tuple[Box, ...] = ((0.0, 0.0, 0.0, 1.0, 1.0, 1.0),)
NO_COLLISION_IDS = {
    "minecraft:air", "minecraft:short_grass", "minecraft:tall_grass", "minecraft:short_dry_grass",
    "minecraft:tall_dry_grass", "minecraft:sugar_cane", "minecraft:water", "minecraft:lava",
    "minecraft:poppy", "minecraft:dandelion", "minecraft:torch", "minecraft:seagrass",
    "minecraft:stone_pressure_plate", "minecraft:fire", "minecraft:vine", "minecraft:fern",
}
TICK = 0.05
TICK_PHASE = 0.023  # seconds between a game tick and the client's clock
CUTOFF = True
# Seconds to break a block by hand (Minecraft: hardness * 1.5, or * 5 when
# the block needs a tool to drop anything). Anything else counts as stone.
BREAK_SECONDS = {
    "minecraft:dirt": 0.75, "minecraft:grass_block": 0.9, "minecraft:coarse_dirt": 0.75,
    "minecraft:rooted_dirt": 0.75, "minecraft:podzol": 0.75, "minecraft:mycelium": 0.9,
    "minecraft:mud": 0.75, "minecraft:dirt_path": 0.975, "minecraft:farmland": 0.9,
    "minecraft:clay": 0.9, "minecraft:snow_block": 1.0, "minecraft:sand": 0.75, "minecraft:gravel": 0.9,
    "minecraft:oak_log": 3.0, "minecraft:glass": 0.45,
}
SHOVEL_SPEED = {"wooden": 2, "stone": 4, "iron": 6, "diamond": 8, "netherite": 9, "golden": 12}
DROPS = {"minecraft:grass_block": "minecraft:dirt", "minecraft:mycelium": "minecraft:dirt",
         "minecraft:podzol": "minecraft:dirt", "minecraft:dirt_path": "minecraft:dirt",
         "minecraft:farmland": "minecraft:dirt"}
NOT_BLOCK_ITEMS = ("_sword", "_shovel", "_pickaxe", "_axe", "_hoe", "stick", "apple", "shears")
REPLACEABLE = {"minecraft:air", "minecraft:water", "minecraft:lava", "minecraft:short_grass",
               "minecraft:tall_grass", "minecraft:fern", "minecraft:vine"}


def break_seconds(block: str | None, tool: str | None = None) -> float:
    name = parse(block)[0] or "minecraft:air"
    if name.endswith("_leaves"):
        return 0.3
    seconds = BREAK_SECONDS.get(name, 7.5)
    if tool and tool.endswith("_shovel") and name in BREAK_SECONDS and name != "minecraft:oak_log":
        seconds /= SHOVEL_SPEED.get(tool.split(":")[-1].split("_")[0], 1)
    return seconds


def parse(block: str | None) -> tuple[str | None, dict[str, str]]:
    if block is None or "[" not in block:
        return block, {}
    name, _, rest = block.partition("[")
    props = dict(part.split("=", 1) for part in rest.rstrip("]").split(",") if part)
    return name, props


# Blocks loaded from real nav_scan payloads, keyed "id[nav=N]": their
# collision boxes and fluid come from the game, not from the rules below.
SCANNED: dict[str, dict[str, Any]] = {}


def shape(block: str | None) -> tuple[Box, ...]:
    """Collision boxes of one block in block-local coordinates."""

    if block in SCANNED:
        return tuple(tuple(box) for box in SCANNED[block]["boxes"])  # type: ignore[misc]
    name, props = parse(block)
    if name is None or name in NO_COLLISION_IDS:
        return ()
    facing = props.get("facing", "east")
    along_x = facing in ("east", "west")
    if name.endswith("_carpet"):
        return ((0, 0, 0, 1, 0.0625, 1),)
    if name == "minecraft:snow":
        height = (int(props.get("layers", "1")) - 1) / 8
        return ((0, 0, 0, 1, height, 1),) if height > 0 else ()
    if name in ("minecraft:dirt_path", "minecraft:farmland"):
        return ((0, 0, 0, 1, 0.9375, 1),)
    if name.endswith("_slab"):
        kind = props.get("type", "bottom")
        return FULL if kind == "double" else ((0, 0.5 if kind == "top" else 0, 0, 1, 1 if kind == "top" else 0.5, 1),)
    if name.endswith("_stairs"):
        upper = {
            "east": (0.5, 0.5, 0, 1, 1, 1), "west": (0, 0.5, 0, 0.5, 1, 1),
            "south": (0, 0.5, 0.5, 1, 1, 1), "north": (0, 0.5, 0, 1, 1, 0.5),
        }[facing]
        return ((0, 0, 0, 1, 0.5, 1), upper)
    if name.endswith("_fence_gate"):
        if props.get("open") == "true":
            return ()
        return ((0.375, 0, 0, 0.625, 1.5, 1),) if along_x else ((0, 0, 0.375, 1, 1.5, 0.625),)
    if name.endswith(("_fence", "_wall")):
        return ((0, 0, 0, 1, 1.5, 1),)
    if name.endswith("_door"):
        closed_thin_x = along_x
        thin_x = closed_thin_x != (props.get("open") == "true")
        return ((0, 0, 0, 0.1875, 1, 1),) if thin_x else ((0, 0, 0, 1, 1, 0.1875),)
    if name == "minecraft:cactus":
        return ((0.0625, 0, 0.0625, 0.9375, 1, 0.9375),)
    return FULL


def fluid(block: str | None) -> str:
    if block in SCANNED:
        return str(SCANNED[block].get("fluid") or "")
    name, props = parse(block)
    if name in ("minecraft:water", "minecraft:seagrass") or props.get("waterlogged") == "true":
        return "water"
    return "lava" if name == "minecraft:lava" else ""


class Clock:
    """Replacement for the ``time`` module inside ``minecraft_remote.client``."""

    def __init__(self, sim: "Sim") -> None:
        self.sim = sim
        self.now = 1000.0

    def monotonic(self) -> float:
        return self.now

    time = perf_counter = monotonic

    def sleep(self, seconds: float) -> None:
        self.sim.advance(max(0.0, seconds))


@dataclass
class Sim:
    world: dict[tuple[int, int, int], str]
    x: float
    y: float
    z: float
    yaw: float = 0.0
    pitch: float = 0.0
    rtt: float = 0.02
    scan_cost: float = 0.15
    nav_scan: bool = True
    jump_place: bool = True  # False acts like a mod from before that command
    easing: bool = True
    auto_jump: bool | None = None
    lies: dict[tuple[int, int, int], str] = field(default_factory=dict)
    pause_after: float | None = None  # open the Game Menu after this many seconds
    vx: float = 0.0
    vy: float = -0.0784  # a standing player is always pulled down a little
    vz: float = 0.0
    on_ground: bool = True
    sprinting: bool = False
    jump_delay: int = 0
    auto_jump_next: bool = False
    keys: set[str] = field(default_factory=set)
    releases: dict[str, float] = field(default_factory=dict)
    anim: tuple | None = None
    log: Counter = field(default_factory=Counter)
    trace: list[tuple[float, float, float, float, float]] = field(default_factory=list)
    # Inventory: slot number -> (item id, count). Slots 0-8 are the hotbar.
    slots: dict[int, tuple[str, int]] = field(default_factory=dict)
    selected: int = 0
    falls: list[float] = field(default_factory=list)  # height of every landing after a fall
    placed: list[tuple[int, int, int]] = field(default_factory=list)
    broken: list[tuple[tuple[int, int, int], str]] = field(default_factory=list)
    selections: list[int] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.clock = Clock(self)
        self.started = self.clock.now
        # Game ticks do not line up with the client's clock: start them
        # part-way, so key presses never land exactly on a tick boundary.
        self.tick_time = self.clock.now - TICK_PHASE
        self._shapes: dict[str | None, tuple[Box, ...]] = {}
        self.slots = {int(k): (v[0] if ":" in v[0] else "minecraft:" + v[0], int(v[1])) for k, v in self.slots.items()}
        self._air_peak: float | None = None
        self._mining: tuple[tuple[int, int, int], float] | None = None

    def count(self, item: str) -> int:
        item = item if ":" in item else "minecraft:" + item
        return sum(n for name, n in self.slots.values() if name == item)

    @property
    def held(self) -> str | None:
        entry = self.slots.get(self.selected)
        return entry[0] if entry else None

    # --- collision
    def boxes(self, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float):
        for bx in range(math.floor(x0), math.floor(x1) + 1):
            for by in range(math.floor(y0) - 1, math.floor(y1) + 1):
                for bz in range(math.floor(z0), math.floor(z1) + 1):
                    block = self.world.get((bx, by, bz))
                    if block is None:
                        continue
                    boxes = self._shapes.get(block)
                    if boxes is None:
                        boxes = self._shapes[block] = shape(block)
                    for a in boxes:
                        yield (bx + a[0], by + a[1], bz + a[2], bx + a[3], by + a[4], bz + a[5])

    def clip(self, axis: int, delta: float, x: float, y: float, z: float) -> float:
        if delta == 0:
            return 0.0
        me = [x - 0.3, y, z - 0.3, x + 0.3, y + 1.8, z + 0.3]
        lo, hi = me[axis], me[axis + 3]
        reach = list(me)
        reach[axis] += min(delta, 0)
        reach[axis + 3] += max(delta, 0)
        eps = 1e-7
        for box in self.boxes(reach[0], reach[3], reach[1], reach[4], reach[2], reach[5]):
            if any(not (me[i] < box[i + 3] - eps and me[i + 3] > box[i] + eps) for i in range(3) if i != axis):
                continue
            if delta > 0 and box[axis] >= hi - eps:
                delta = min(delta, box[axis] - hi)
            elif delta < 0 and box[axis + 3] <= lo + eps:
                delta = max(delta, box[axis + 3] - lo)
        return delta

    def move(self, dx: float, dy: float, dz: float) -> None:
        wanted_dy = dy
        dy = self.clip(1, dy, self.x, self.y, self.z)
        self.y += dy
        self.on_ground = wanted_dy < 0 and dy > wanted_dy + 1e-9
        if dy != wanted_dy:
            self.vy = 0.0
        cx = self.clip(0, dx, self.x, self.y, self.z)
        cz = self.clip(2, dz, self.x + cx, self.y, self.z)
        blocked = abs(cx - dx) > 1e-9 or abs(cz - dz) > 1e-9
        if blocked and self.on_ground:
            up = self.clip(1, 0.6, self.x, self.y, self.z)
            sx = self.clip(0, dx, self.x, self.y + up, self.z)
            sz = self.clip(2, dz, self.x + sx, self.y + up, self.z)
            down = self.clip(1, -up, self.x + sx, self.y + up, self.z + sz)
            if sx * sx + sz * sz > cx * cx + cz * cz + 1e-9:
                self.y += up + down
                cx, cz = sx, sz
                self.log["auto_steps"] += 1
        still_blocked = abs(cx - dx) > 1e-9 or abs(cz - dz) > 1e-9
        if still_blocked:
            self.log["wall_contact_ticks"] += 1
            self.sprinting = False
            if self.auto_jump and self.on_ground and "forward" in self.keys:
                # Vanilla auto-jump hops onto an obstacle at most one block high.
                if self.clip(1, 1.25, self.x, self.y, self.z) >= 1.0:
                    self.auto_jump_next = True
        if abs(cx - dx) > 1e-9:
            self.vx = 0.0
        if abs(cz - dz) > 1e-9:
            self.vz = 0.0
        self.x += cx
        self.z += cz

    # --- one game tick
    def tick(self) -> None:
        t = self.tick_time
        for key, at in list(self.releases.items()):
            if at <= t:
                self.keys.discard(key)
                del self.releases[key]
        if self.anim:
            start, duration, yaw0, dyaw, pitch0, dpitch, linear = self.anim
            p = min(1.0, (t - start) / duration)
            s = p if linear else p * p * (3 - 2 * p)
            self.yaw, self.pitch = yaw0 + dyaw * s, pitch0 + dpitch * s
            if p >= 1:
                self.anim = None
        # Minecraft drops tiny speeds to zero at the start of each tick.
        if abs(self.vx) < 0.003 and CUTOFF:
            self.vx = 0.0
        if abs(self.vz) < 0.003 and CUTOFF:
            self.vz = 0.0
        forward = ("forward" in self.keys) - ("back" in self.keys)
        sneak = "sneak" in self.keys
        if forward <= 0 or sneak:
            self.sprinting = False
        elif "sprint" in self.keys:
            self.sprinting = True
        boost = 1.3 if self.sprinting else 1.0
        accel = (0.1 if self.on_ground else 0.02) * boost
        impulse = 0.98 * forward * (0.3 if sneak else 1.0)
        r = math.radians(self.yaw)
        self.vx += -math.sin(r) * impulse * accel
        self.vz += math.cos(r) * impulse * accel
        wants_jump = "jump" in self.keys or self.auto_jump_next
        if not wants_jump:
            self.jump_delay = 0
        if wants_jump and self.on_ground and self.jump_delay == 0:
            self.vy = 0.42
            self.jump_delay = 10
            self.log["jumps"] += 1
            if self.auto_jump_next and "jump" not in self.keys:
                self.log["auto_jumps"] += 1
            if self.sprinting:
                self.vx += -math.sin(r) * 0.2
                self.vz += math.cos(r) * 0.2
        self.auto_jump_next = False
        if self.jump_delay:
            self.jump_delay -= 1
        was_on_ground = self.on_ground
        ground_y = self.y
        self.move(self.vx, self.vy, self.vz)
        if not self.on_ground:
            if was_on_ground or self._air_peak is None:
                self._air_peak = max(ground_y, self.y)
            self._air_peak = max(self._air_peak, self.y)
        elif self._air_peak is not None:
            self.falls.append(self._air_peak - self.y)
            self._air_peak = None
        self.mine_tick()
        friction = 0.546 if self.on_ground else 0.91
        self.vx *= friction
        self.vz *= friction
        self.vy = (self.vy - 0.08) * 0.98
        self.log["ticks"] += 1
        self.trace.append((t, self.x, self.y, self.z, self.yaw))

    def advance(self, seconds: float) -> None:
        self.clock.now += seconds
        while self.tick_time + TICK <= self.clock.now + 1e-9:
            self.tick_time += TICK
            self.tick()

    # --- looking and mining
    def eye(self) -> tuple[float, float, float]:
        return self.x, self.y + 1.62, self.z

    def raycast(self, reach: float = 4.5) -> tuple[int, int, int] | None:
        ex, ey, ez = self.eye()
        yaw, pitch = math.radians(self.yaw), math.radians(self.pitch)
        dx, dy, dz = -math.sin(yaw) * math.cos(pitch), -math.sin(pitch), math.cos(yaw) * math.cos(pitch)
        steps = int(reach / 0.05)
        last = None
        for i in range(1, steps + 1):
            t = i * 0.05
            px, py, pz = ex + dx * t, ey + dy * t, ez + dz * t
            cell = (math.floor(px), math.floor(py), math.floor(pz))
            if cell == last:
                continue
            last = cell
            block = self.world.get(cell)
            name = parse(block)[0]
            if name is None or name in ("minecraft:air", "minecraft:water", "minecraft:lava"):
                continue
            for box in shape(block) or ((0, 0, 0, 1, 1, 1),):
                if (cell[0] + box[0] <= px <= cell[0] + box[3] and cell[1] + box[1] <= py <= cell[1] + box[4]
                        and cell[2] + box[2] <= pz <= cell[2] + box[5]):
                    return cell
        return None

    def mine_tick(self) -> None:
        if "attack" not in self.keys:
            self._mining = None
            return
        cell = self.raycast()
        if cell is None:
            self._mining = None
            return
        if self._mining is None or self._mining[0] != cell:
            self._mining = (cell, 0.0)
        done = self._mining[1] + TICK
        block = self.world.get(cell)
        if done + 1e-9 >= break_seconds(block, self.held):
            name = parse(block)[0] or ""
            del self.world[cell]
            self.broken.append((cell, name))
            self.log["broken"] += 1
            drop = DROPS.get(name, name if name in BREAK_SECONDS and name != "minecraft:glass" else None)
            if drop and not name.endswith("_leaves"):
                self.give(drop, 1)  # the player walks over the item and picks it up
            self._mining = None
        else:
            self._mining = (cell, done)

    def give(self, item: str, count: int) -> None:
        for slot in range(36):
            entry = self.slots.get(slot)
            if entry and entry[0] == item and entry[1] < 64:
                self.slots[slot] = (item, entry[1] + count)
                return
        for slot in range(36):
            if slot not in self.slots:
                self.slots[slot] = (item, count)
                return

    def place(self, x: int, y: int, z: int) -> dict[str, Any]:
        item = self.held
        if item is None or item.endswith(NOT_BLOCK_ITEMS):
            return {"placed": False, "reason": "not_holding_block"}
        current = self.world.get((x, y, z))
        if current is not None and parse(current)[0] not in REPLACEABLE:
            return {"placed": False, "reason": "occupied", "id": parse(current)[0]}
        ex, ey, ez = self.eye()
        if math.dist((ex, ey, ez), (x + 0.5, y + 0.5, z + 0.5)) > 4.5 + 0.5:
            return {"placed": False, "reason": "too_far"}
        neighbours = ((0, -1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0), (0, 1, 0))
        if not any(
            self.world.get((x + a, y + b, z + c)) is not None
            and parse(self.world.get((x + a, y + b, z + c)))[0] not in REPLACEABLE
            for a, b, c in neighbours
        ):
            return {"placed": False, "reason": "no_support"}
        eps = 1e-7
        if (x < self.x + 0.3 - eps and self.x - 0.3 + eps < x + 1 and y < self.y + 1.8 - eps
                and self.y + eps < y + 1 and z < self.z + 0.3 - eps and self.z - 0.3 + eps < z + 1):
            return {"placed": False, "reason": "blocked"}
        self.world[(x, y, z)] = item
        name, count = self.slots[self.selected]
        if count > 1:
            self.slots[self.selected] = (name, count - 1)
        else:
            del self.slots[self.selected]
        self.placed.append((x, y, z))
        self.log["placed"] += 1
        return {"placed": True, "id": item}

    # --- the WebSocket API, as far as walking needs it
    def state(self) -> dict[str, Any]:
        result = {
            "position": {"x": self.x, "y": self.y, "z": self.z},
            "block_x": math.floor(self.x), "block_y": math.floor(self.y + 1e-6), "block_z": math.floor(self.z),
            "yaw": self.yaw, "pitch": self.pitch, "on_ground": self.on_ground,
            "pause_screen": self.paused, "looking_at": {"type": "miss"},
            "selected_hotbar": self.selected,
        }
        cell = self.raycast()
        if cell is not None:
            result["looking_at"] = {"type": "block", "x": cell[0], "y": cell[1], "z": cell[2],
                                    "id": parse(self.world.get(cell))[0]}
        if self.auto_jump is not None:
            result["auto_jump"] = self.auto_jump
        return result

    def scan_cube(self, radius: int):
        cx, cy, cz = math.floor(self.x), math.floor(self.y + 1e-6), math.floor(self.z)
        for y in range(cy - radius, cy + radius + 1):
            for z in range(cz - radius, cz + radius + 1):
                for x in range(cx - radius, cx + radius + 1):
                    yield (x, y, z), self.lies.get((x, y, z), self.world.get((x, y, z)))

    def nav_scan_payload(self, radius: int) -> dict[str, Any]:
        palette = [{"id": "minecraft:air", "top": 0.0, "collides": False, "fluid": "", "boxes": []}]
        indices: dict[str, int] = {}
        cells = []
        for _, block in self.scan_cube(radius):
            if block is None:
                cells.append(0)
                continue
            if block not in indices:
                boxes = shape(block)
                indices[block] = len(palette)
                palette.append({
                    "id": parse(block)[0], "top": max((b[4] for b in boxes), default=0.0),
                    "collides": bool(boxes), "fluid": fluid(block), "boxes": [list(b) for b in boxes],
                })
            cells.append(indices[block])
        cx, cy, cz = math.floor(self.x), math.floor(self.y + 1e-6), math.floor(self.z)
        return {
            "origin": {"x": cx - radius, "y": cy - radius, "z": cz - radius},
            "size": 2 * radius + 1, "palette": palette, "cells": cells,
        }

    def call(self, method: str, **params: Any) -> dict[str, Any]:
        self.log["call:" + method] += 1
        self.advance(self.rtt / 2)
        try:
            return self._execute(method, params)
        finally:
            self.advance(self.rtt / 2)

    @property
    def paused(self) -> bool:
        return self.pause_after is not None and self.clock.now - self.started >= self.pause_after

    def _execute(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        if self.paused and method in ("key", "set_look", "attack", "place_block", "jump_place", "select_hotbar"):
            self.keys.clear()  # the mod releases every input when it refuses
            self.releases.clear()
            raise MinecraftRemote._command_error({"code": "command_failed", "message": "Game is paused"})
        if method == "state":
            return self.state()
        if method == "key":
            key = {"w": "forward", "space": "jump", "shift": "sneak"}.get(params["key"], params["key"])
            self.releases.pop(key, None)
            if params.get("down", True):
                if key not in self.keys:
                    self.log[f"press:{key}"] += 1
                self.keys.add(key)
                if params.get("seconds", 0) > 0:
                    self.releases[key] = self.clock.now + params["seconds"]
            else:
                self.keys.discard(key)
            return {"ok": True}
        if method == "release_all":
            self.keys.clear()
            self.releases.clear()
            self.anim = None
            return {"ok": True}
        if method == "set_look":
            self.log[f"easing:{params.get('easing')}"] += 1
            duration = params.get("seconds", 0)
            pitch = params.get("pitch", self.pitch)
            dyaw = (params["yaw"] - self.yaw + 180) % 360 - 180
            linear = self.easing and params.get("easing") == "linear"
            if duration <= 0:
                self.yaw += dyaw
                self.pitch = pitch
                self.anim = None
            else:
                self.anim = (self.clock.now, duration, self.yaw, dyaw, self.pitch, pitch - self.pitch, linear)
            return self.state()
        if method == "inventory":
            slots = []
            for slot in range(41):
                entry = self.slots.get(slot)
                slots.append({"slot": slot, "empty": True} if entry is None
                             else {"slot": slot, "empty": False, "item": entry[0], "count": entry[1]})
            return {"slots": slots, "selected_hotbar": self.selected}
        if method == "select_hotbar":
            self.selected = max(0, min(8, int(params["slot"])))
            self.selections.append(self.selected)
            return self.state()
        if method == "click_slot":
            assert params.get("click_type") == "swap"
            source, hotbar = int(params["slot"]), int(params.get("button", 0))
            a, b = self.slots.pop(source, None), self.slots.pop(hotbar, None)
            if a:
                self.slots[hotbar] = a
            if b:
                self.slots[source] = b
            return {"slots": []}
        if method == "place_block":
            return self.place(int(params["x"]), int(params["y"]), int(params["z"]))
        if method == "jump_place" and self.jump_place:
            # Like the mod: watch every tick, place once the feet are out of the cell.
            cell = (int(params["x"]), int(params["y"]), int(params["z"]))
            self.keys.add("jump")
            self.log["press:jump"] += 1
            try:
                for ticks in range(1, 31):
                    if self.y >= cell[1] + 1.0 - 1e-3:
                        self.keys.discard("jump")
                        result = self.place(*cell)
                        if result.get("reason") != "blocked":
                            return {**result, "ticks": ticks}
                    elif ticks > 2 and self.vy > 0:
                        self.keys.discard("jump")
                    elif ticks > 6 and self.on_ground:
                        break
                    self.advance(TICK)
                return {"placed": False, "reason": "no_jump"}
            finally:
                self.keys.discard("jump")
        if method == "attack":
            return self.state()
        if method == "block_at":
            p = (int(params["x"]), int(params["y"]), int(params["z"]))
            return {"id": parse(self.world.get(p))[0] or "minecraft:air", "x": p[0], "y": p[1], "z": p[2]}
        if method == "scan_blocks":
            self.advance(self.scan_cost)
            return {"blocks": [
                {"id": parse(block)[0], "x": p[0], "y": p[1], "z": p[2], "distance": 0.0}
                for p, block in self.scan_cube(min(16, max(1, int(params.get("radius", 4)))))
                if block is not None
            ]}
        if method == "find_blocks":
            from fnmatch import fnmatchcase

            self.advance(self.scan_cost)
            radius = min(256, max(1, int(params.get("radius", 8))))
            found = [
                {"id": parse(block)[0], "x": p[0], "y": p[1], "z": p[2],
                 "distance": math.dist(p, (math.floor(self.x), math.floor(self.y + 1e-6), math.floor(self.z)))}
                for p, block in self.world.items()
                if block is not None and all(abs(a - b) <= radius for a, b in zip(
                    p, (math.floor(self.x), math.floor(self.y + 1e-6), math.floor(self.z))))
                and any(fnmatchcase(parse(block)[0], wanted) for wanted in params["ids"])
            ]
            return {"blocks": sorted(found, key=lambda block: block["distance"])}
        if method == "nav_scan" and self.nav_scan:
            self.advance(self.scan_cost)
            return self.nav_scan_payload(min(16, max(1, int(params.get("radius", 8)))))
        raise MinecraftRemote._command_error({"code": "unknown_method", "message": f"Unknown method: {method}"})


class SimRemote(MinecraftRemote):
    """The real SDK client, talking to a :class:`Sim` instead of a socket."""

    def __init__(self, sim: Sim) -> None:
        super().__init__()
        self.sim = sim

    def call(self, method: str, **params: Any) -> dict[str, Any]:
        return self.sim.call(method, **params)


@dataclass
class Result:
    sim: Sim
    value: Any
    error: BaseException | None
    elapsed: float

    @property
    def position(self) -> tuple[float, float, float]:
        return self.sim.x, self.sim.y, self.sim.z

    def distance_to_block(self, x: int, z: int) -> float:
        return math.hypot(self.sim.x - (x + 0.5), self.sim.z - (z + 0.5))

    @property
    def jumps(self) -> int:
        return self.sim.log["jumps"]

    @property
    def jump_presses(self) -> int:
        return self.sim.log["press:jump"]

    @property
    def sneaks(self) -> int:
        return self.sim.log["press:sneak"]

    @property
    def wall_contact_ticks(self) -> int:
        return self.sim.log["wall_contact_ticks"]

    @property
    def stationary_ticks(self) -> int:
        """Ticks without horizontal movement between the first and last moving tick."""

        steps = [math.hypot(b[1] - a[1], b[3] - a[3]) for a, b in zip(self.sim.trace, self.sim.trace[1:])]
        moving = [i for i, step in enumerate(steps) if step >= 0.02]
        if not moving:
            return 0
        return sum(1 for step in steps[moving[0]:moving[-1] + 1] if step < 0.02)

    @property
    def turn_direction_changes(self) -> int:
        """How often the camera reverses its turning direction (wobble)."""

        yaws = [entry[4] for entry in self.sim.trace]
        changes, sign = 0, 0
        for a, b in zip(yaws, yaws[1:]):
            delta = b - a
            if abs(delta) < 0.5:
                continue
            new_sign = 1 if delta > 0 else -1
            if sign and new_sign != sign:
                changes += 1
            sign = new_sign
        return changes


def run(
    world: dict[tuple[int, int, int], str],
    start: tuple[float, float, float],
    action: Callable[[MinecraftRemote], Any],
    *,
    yaw: float = 0.0,
    settle: float = 1.0,
    **options: Any,
) -> Result:
    """Run ``action(mc)`` against a fresh simulated player and collect metrics."""

    sim = Sim(world, *start, yaw=yaw, **options)
    mc = SimRemote(sim)
    value, error = None, None
    with patch.object(client_module, "time", types.SimpleNamespace(
        monotonic=sim.clock.monotonic, time=sim.clock.monotonic,
        perf_counter=sim.clock.monotonic, sleep=sim.clock.sleep,
    )):
        try:
            value = action(mc)
        except Exception as caught:  # The test inspects the error.
            error = caught
        elapsed = sim.clock.now - sim.started
        sim.advance(settle)
    return Result(sim, value, error, elapsed)


# --- terrain builders ------------------------------------------------------
GROUND = 63
START = (0.5, 64.0, 0.5)


def flat(radius: int = 40, ground: int = GROUND, top: str = "minecraft:grass_block") -> dict:
    world = {}
    for x in range(-radius, radius + 1):
        for z in range(-radius, radius + 1):
            for y in range(ground - 2, ground + 1):
                world[(x, y, z)] = top if y == ground else "minecraft:dirt"
    return world


def staircase(world: dict, x0: int, steps: int, tread: int = 1, block: str = "minecraft:stone", length: int = 6) -> dict:
    """Full-block steps rising toward +x; step ``i`` starts at ``x0 + (i-1)*tread``."""

    for i in range(1, steps + 1):
        end = x0 + i * tread if i < steps else x0 + i * tread + length
        for x in range(x0 + (i - 1) * tread, end):
            for z in range(-40, 41):
                for y in range(GROUND + 1, GROUND + i + 1):
                    world[(x, y, z)] = block
    return world


def wall(world: dict, x: int, height: int = 3, gaps: tuple[int, ...] = (), block: str = "minecraft:stone") -> dict:
    for z in range(-40, 41):
        if z not in gaps:
            for y in range(GROUND + 1, GROUND + 1 + height):
                world[(x, y, z)] = block
    return world


def tree(world: dict, x: int, z: int, height: int = 5) -> dict:
    for y in range(GROUND + 1, GROUND + 1 + height):
        world[(x, y, z)] = "minecraft:oak_log"
    for lx in range(x - 2, x + 3):
        for lz in range(z - 2, z + 3):
            for y in (GROUND + height - 1, GROUND + height):
                world.setdefault((lx, y, lz), "minecraft:oak_leaves")
    return world


def terrace(world: dict, x_edge: int, drop: int) -> dict:
    """Raise everything with ``x < x_edge`` by ``drop`` blocks."""

    for x in range(-40, x_edge):
        for z in range(-40, 41):
            for y in range(GROUND + 1, GROUND + drop + 1):
                world[(x, y, z)] = "minecraft:grass_block" if y == GROUND + drop else "minecraft:dirt"
    return world


def trench(world: dict, x: int, width: int = 1, depth: int = 2) -> dict:
    for tx in range(x, x + width):
        for z in range(-40, 41):
            for y in range(GROUND - depth + 1, GROUND + 1):
                world.pop((tx, y, z), None)
    return world


def road(world: dict, x0: int, x1: int, z: int = 0, block: str = "minecraft:dirt_path") -> dict:
    """A road along x: a path replaces the ground, a slab sits on top of it."""

    for x in range(x0, x1 + 1):
        if block.split("[")[0].endswith("_slab"):
            world[(x, GROUND + 1, z)] = block
        else:
            world[(x, GROUND, z)] = block
    return world


def door_wall(world: dict, x: int, z: int = 0, open: bool = True, kind: str = "door") -> dict:
    wall(world, x, height=3)
    state = f"[open={'true' if open else 'false'},facing=east]"
    if kind == "door":
        world[(x, GROUND + 1, z)] = "minecraft:oak_door" + state
        world[(x, GROUND + 2, z)] = "minecraft:oak_door" + state
    else:
        world[(x, GROUND + 1, z)] = "minecraft:oak_fence_gate" + state
        world.pop((x, GROUND + 2, z), None)
    return world


def row(world: dict, x: int, block: str, height: int = 1) -> dict:
    for z in range(-40, 41):
        for y in range(GROUND + 1, GROUND + 1 + height):
            world[(x, y, z)] = block
    return world


def scatter(world: dict, block: str, share: float, seed: int = 1, radius: int = 20) -> dict:
    rng = random.Random(seed)
    for x in range(-radius, radius + 1):
        for z in range(-radius, radius + 1):
            if (x, z) != (0, 0) and rng.random() < share:
                world.setdefault((x, GROUND + 1, z), block)
    return world


def hedge(world: dict, x: int, height: int = 2, z0: int = -40, z1: int = 40, block: str = "minecraft:oak_leaves") -> dict:
    """A row of leaves (or any block) across the way, ``height`` blocks high."""

    for z in range(z0, z1 + 1):
        for y in range(GROUND + 1, GROUND + 1 + height):
            world[(x, y, z)] = block
    return world


def bank(world: dict, x0: int, width: int, height: int, block: str = "minecraft:dirt", z0: int = -40, z1: int = 40) -> dict:
    """A bank of earth (or any block) ``width`` blocks thick along x."""

    for x in range(x0, x0 + width):
        for z in range(z0, z1 + 1):
            for y in range(GROUND + 1, GROUND + 1 + height):
                world[(x, y, z)] = block
    return world


def pit(world: dict, x0: int, z0: int, size: int, depth: int, wall: str = "minecraft:stone") -> dict:
    """A square pit ``size`` wide and ``depth`` deep in stone; its floor is at ``GROUND - depth``."""

    for x in range(x0 - 3, x0 + size + 3):
        for z in range(z0 - 3, z0 + size + 3):
            for y in range(GROUND - depth - 2, GROUND + 1):
                world[(x, y, z)] = wall
    for x in range(x0, x0 + size):
        for z in range(z0, z0 + size):
            for y in range(GROUND - depth + 1, GROUND + 1):
                world.pop((x, y, z), None)
    return world


def gap(world: dict, x: int, width: int, depth: int = 10, bottom: str | None = None) -> dict:
    """A gap across the way, ``width`` blocks wide; ``bottom`` fills its lowest level (lava, water)."""

    for tx in range(x, x + width):
        for z in range(-40, 41):
            for y in range(GROUND - depth + 1, GROUND + 1):
                world.pop((tx, y, z), None)
            if bottom is not None:
                world[(tx, GROUND - depth + 1, z)] = bottom
    return world


def cliff_plateau(world: dict, height: int = 4) -> dict:
    """A plateau ``height`` blocks high (x -8..10, z -9..11, stone under
    grass) with a straight cliff on its north side (z = -10) and slopes of
    one block per step on the other three sides."""

    for x in range(-40, 41):
        for z in range(-40, 41):
            if z <= -10:
                continue
            out = max(-8 - x, x - 10, z - 11, 0)
            top = GROUND + max(0, height - out)
            for y in range(GROUND + 1, top + 1):
                world[(x, y, z)] = "minecraft:grass_block" if y == top else "minecraft:stone"
    return world


def world_from_scans(scans: list[dict[str, Any]], floor: str = "minecraft:bedrock", pad: int = 24) -> dict:
    """One world from raw ``nav_scan`` payloads (later scans win where they
    overlap). Below the lowest scanned layer of each column there is
    ``floor``, so nothing falls out of the world. ``pad`` blocks around the
    scanned rectangle repeat its edge columns; further out is air."""

    world: dict[tuple[int, int, int], str] = {}
    keys: dict[str, str] = {}
    lowest: dict[tuple[int, int], int] = {}
    for scan in scans:
        names = []
        for entry in scan["palette"]:
            if entry["id"] == "minecraft:air" and not entry.get("fluid"):
                names.append(None)
                continue
            signature = repr((entry["id"], entry.get("fluid"), entry.get("boxes"), entry.get("top"), entry.get("collides")))
            if signature not in keys:
                keys[signature] = f"{entry['id']}[nav={len(keys)}]"
                SCANNED[keys[signature]] = dict(entry)
            names.append(keys[signature])
        origin, size = scan["origin"], int(scan["size"])
        ox, oy, oz = int(origin["x"]), int(origin["y"]), int(origin["z"])
        index = 0
        for y in range(oy, oy + size):
            for z in range(oz, oz + size):
                for x in range(ox, ox + size):
                    name = names[scan["cells"][index]]
                    index += 1
                    if name is None:
                        world.pop((x, y, z), None)
                    else:
                        world[(x, y, z)] = name
        for z in range(oz, oz + size):
            for x in range(ox, ox + size):
                lowest[(x, z)] = min(lowest.get((x, z), oy), oy)
    for (x, z), y in lowest.items():
        world.setdefault((x, y - 1, z), floor)
    if pad:
        # Past the scanned area the game has terrain too: repeat the
        # nearest scanned column, so the border is not a cliff into nothing.
        xs = [x for x, _ in lowest]
        zs = [z for _, z in lowest]
        x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
        columns: dict[tuple[int, int], list[tuple[int, str]]] = {}
        for (x, y, z), name in world.items():
            if x in (x0, x1) or z in (z0, z1):
                columns.setdefault((x, z), []).append((y, name))
        for x in range(x0 - pad, x1 + pad + 1):
            for z in range(z0 - pad, z1 + pad + 1):
                if x0 <= x <= x1 and z0 <= z <= z1:
                    continue
                source = (min(max(x, x0), x1), min(max(z, z0), z1))
                for y, name in columns.get(source, ()):
                    world[(x, y, z)] = name
    return world
