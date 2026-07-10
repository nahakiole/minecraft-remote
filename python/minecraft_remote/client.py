from __future__ import annotations

import itertools
import json
import math
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Iterable, Iterator

from websocket import create_connection


class MinecraftRemoteError(RuntimeError):
    """Raised when Minecraft rejects a command or a client helper fails."""

    pass


@dataclass(slots=True)
class MinecraftRemote:
    """Synchronous client for the Minecraft Remote WebSocket API.

    Use the client as a context manager so the socket is always closed::

        with MinecraftRemote() as mc:
            mc.resume_game()
            print(mc.state())

    Individual request/response pairs on one instance are serialized, so
    concurrent calls cannot consume each other's responses. Coordinate
    higher-level actions yourself when multiple threads control the game.

    Args:
        url: WebSocket URL exposed by the Fabric mod.
        timeout: Socket connection and receive timeout in seconds.
    """

    url: str = "ws://127.0.0.1:8765"
    timeout: float = 10.0
    _ids: Iterator[int] = field(init=False, repr=False)
    _ws: Any | None = field(init=False, default=None, repr=False)
    _call_lock: threading.RLock = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._ids = itertools.count(1)
        self._call_lock = threading.RLock()

    def __enter__(self) -> "MinecraftRemote":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def connect(self) -> None:
        """Open the WebSocket connection if it is not already open."""

        with self._call_lock:
            if self._ws is None:
                self._ws = create_connection(self.url, timeout=self.timeout)

    def close(self) -> None:
        """Close the WebSocket connection.

        Calling this method more than once is safe.
        """

        with self._call_lock:
            if self._ws is not None:
                self._ws.close()
                self._ws = None

    def call(self, method: str, **params: Any) -> dict[str, Any]:
        """Call a raw WebSocket API method.

        Most programs should use the named methods below. This method is useful
        for experimenting with a newly added server command.

        Args:
            method: Server method name.
            **params: JSON-serializable command parameters.

        Returns:
            The command's result object.

        Raises:
            MinecraftRemoteError: If the server returns an error response.
        """

        with self._call_lock:
            self.connect()
            request_id = next(self._ids)
            payload = {"id": request_id, "method": method, "params": params}
            websocket = self._ws
            if websocket is None:  # Defensive: connect() either succeeds or raises.
                raise MinecraftRemoteError("WebSocket connection is not available")
            websocket.send(json.dumps(payload))

            while True:
                response = json.loads(websocket.recv())
                if not isinstance(response, dict):
                    raise MinecraftRemoteError("Server returned a non-object response")
                if response.get("id") != request_id:
                    continue
                if "error" in response:
                    error = response["error"]
                    if isinstance(error, dict):
                        raise MinecraftRemoteError(f"{error.get('code')}: {error.get('message')}")
                    raise MinecraftRemoteError(str(error))
                result = response.get("result", {})
                if not isinstance(result, dict):
                    raise MinecraftRemoteError("Server returned a non-object result")
                return result

    def ping(self) -> dict[str, Any]:
        """Check that the mod is reachable."""

        return self.call("ping")

    def focus(self) -> dict[str, Any]:
        """Focus Minecraft and close the single-player pause screen.

        Returns:
            Window focus, pause, and open-screen state. This command does not
            require an open world.
        """

        return self.call("focus")

    def resume_game(self, timeout: float = 3.0, poll_seconds: float = 0.1) -> dict[str, Any]:
        """Focus Minecraft and wait until the game is no longer paused.

        Args:
            timeout: Maximum number of seconds to wait.
            poll_seconds: Delay between state checks.

        Returns:
            The first state response for which ``pause_screen`` is false.

        Raises:
            MinecraftRemoteError: If the game remains paused through the
                deadline or a server command fails.
        """

        deadline = time.monotonic() + timeout
        state: dict[str, Any] = {}
        while time.monotonic() <= deadline:
            self.focus()
            state = self.state()
            if not state.get("pause_screen"):
                return state
            time.sleep(poll_seconds)
        raise MinecraftRemoteError("Open Minecraft and close the pause menu, then run the command again.")

    def chat(self, message: str) -> dict[str, Any]:
        """Show a local system message in the Minecraft chat HUD.

        This does not send a multiplayer chat message.

        Args:
            message: Text to display locally.
        """

        return self.call("chat", message=message)

    def state(self) -> dict[str, Any]:
        """Return player, screen, and crosshair state.

        The result includes position, camera angles, health, hunger, selected
        hotbar slot, pause/screen state, and a polymorphic ``looking_at``
        object. Optional screen and target fields depend on live game state.
        """

        return self.call("state")

    def scan_blocks(self, radius: int = 4) -> list[dict[str, Any]]:
        """Return non-air blocks in a cube around the player.

        The server clamps ``radius`` to the range 1 through 16. Results include
        blocks behind walls; this is not a visibility query.

        Args:
            radius: Half-size of the scan cube around the player's block.

        Returns:
            Non-air block dictionaries containing ``id``, integer coordinates,
            and distance from the player's block position.
        """

        return self.call("scan_blocks", radius=radius)["blocks"]

    def scan_entities(self, radius: float = 8.0) -> list[dict[str, Any]]:
        """Return nearby entities, excluding the local player.

        The server clamps ``radius`` to the range 1 through 64.

        Args:
            radius: Distance used to inflate the player's search bounds.

        Returns:
            Entity dictionaries containing runtime ID, namespaced type,
            position, distance, and display name. The local player is excluded.
        """

        return self.call("scan_entities", radius=radius)["entities"]

    def inventory(self) -> dict[str, Any]:
        """Return the player's logical inventory and selected hotbar slot.

        This is distinct from :meth:`container`, whose indices describe the
        currently active Minecraft menu.
        """

        return self.call("inventory")

    def container(self) -> dict[str, Any]:
        """Return slots for the currently active container or inventory menu.

        Each slot contains a menu index, backing-container index, UI position,
        and item-stack fields. Slot indices can change when the screen changes.
        """

        return self.call("container")

    def click_slot(self, slot: int, button: int = 0, click_type: str = "pickup") -> dict[str, Any]:
        """Click a menu slot using Minecraft's container input handling.

        Args:
            slot: Index from the current :meth:`container` response.
            button: Minecraft click button number; normally 0 for left and 1
                for right.
            click_type: One of ``pickup``, ``quick_move``/``shift``, ``swap``,
                ``clone``, ``throw``/``drop``, ``quick_craft``/``drag``, or
                ``pickup_all``.

        Returns:
            A fresh container snapshot after the click is submitted.
        """

        return self.call("click_slot", slot=slot, button=button, click_type=click_type)

    def drag_slots(self, source: int, target: int, over: Iterable[int] = (), button: int = 0) -> dict[str, Any]:
        """Move the cursor stack through a sequence of container slots.

        Args:
            source: Initial menu slot to pick up.
            target: Final menu slot to click.
            over: Intermediate menu slots clicked in order.
            button: Minecraft click button number.

        Returns:
            A fresh container snapshot after the sequence is submitted.

        Note:
            This is a low-level pickup sequence, not a guarantee that Minecraft
            will distribute a stack evenly.
        """

        return self.call("drag_slots", source=source, target=target, over=list(over), button=button)

    def key(
        self,
        key: str,
        down: bool = True,
        seconds: float = 0.0,
        blocking: bool = True,
        async_: bool = False,
    ) -> dict[str, Any]:
        """Set a Minecraft key state, optionally with a timed release.

        A timed key blocks the Python caller by default. Set ``blocking=False``
        or ``async_=True`` to return after the server schedules the release.
        A key with ``down=True`` and ``seconds=0`` stays held until released.

        Args:
            key: Canonical key name or supported alias.
            down: True to press/hold and false to release.
            seconds: Server-side timed-release delay. Zero leaves a pressed key
                held until an explicit release.
            blocking: Wait for ``seconds`` in Python when pressing a timed key.
            async_: Alias that forces non-blocking behavior. This method is not
                an ``asyncio`` coroutine.
        """

        blocking = blocking and not async_
        result = self.call("key", key=key, down=down, seconds=seconds)
        if blocking and down and seconds > 0:
            time.sleep(seconds)
        return result

    def press(self, key: str, seconds: float = 0.1, blocking: bool = True, async_: bool = False) -> dict[str, Any]:
        """Press a key and schedule its release after ``seconds``.

        Args:
            key: Canonical key name or supported alias.
            seconds: Hold duration.
            blocking: Wait for the hold duration before returning.
            async_: Alias that forces non-blocking behavior.
        """

        return self.key(key, True, seconds=seconds, blocking=blocking, async_=async_)

    def release(self, key: str) -> dict[str, Any]:
        """Release one Minecraft key."""

        return self.key(key, False)

    def release_all(self) -> dict[str, Any]:
        """Cancel timed releases and release every supported key mapping."""

        return self.call("release_all")

    def move_forward(
        self,
        seconds: float = 1.0,
        sprint: bool = False,
        blocking: bool = True,
        async_: bool = False,
    ) -> dict[str, Any]:
        """Hold the forward key for a fixed number of seconds.

        This is time-based movement. Use :meth:`walk_forward` when measured
        horizontal displacement matters.
        """

        blocking = blocking and not async_
        if sprint:
            self.key("sprint", True, seconds=seconds, blocking=False)
        return self.key("forward", True, seconds=seconds, blocking=blocking)

    def walk_forward(
        self,
        blocks: float,
        sprint: bool = False,
        tolerance: float = 0.15,
        timeout: float | None = None,
        poll_seconds: float = 0.1,
        blocking: bool = True,
        async_: bool = False,
    ) -> dict[str, Any]:
        """Walk forward or backward by an approximate horizontal distance.

        Positive values walk forward and negative values walk backward. In
        blocking mode, player state is polled until the requested distance is
        reached or the helper times out.

        Args:
            blocks: Signed target horizontal displacement.
            sprint: Hold sprint while walking forward.
            tolerance: Distance shortfall accepted as complete.
            timeout: Maximum blocking duration. When omitted, a duration is
                estimated from the requested distance.
            poll_seconds: Delay between state checks.
            blocking: Measure movement and wait for completion.
            async_: Alias that forces non-blocking estimated movement.

        Raises:
            MinecraftRemoteError: If blocking movement does not reach the
                requested displacement before the deadline.
        """

        blocking = blocking and not async_
        distance = abs(blocks)
        if distance <= tolerance:
            return self.state()

        speed = 5.6 if sprint else 4.3
        estimate = distance / speed
        key = "forward" if blocks >= 0 else "back"
        if not blocking:
            if sprint and blocks >= 0:
                self.key("sprint", True, seconds=estimate, blocking=False)
            return self.key(key, True, seconds=estimate, blocking=False)

        deadline = time.monotonic() + (timeout if timeout is not None else max(2.0, estimate * 3.0 + 1.0))
        start_state = self.state()
        start_position = start_state["position"]
        target = max(0.0, distance - tolerance)

        try:
            if sprint and blocks >= 0:
                self.key("sprint", True, blocking=False)
            self.key(key, True, blocking=False)
            result = start_state
            moved = 0.0
            while time.monotonic() < deadline:
                time.sleep(poll_seconds)
                result = self.state()
                moved = self._horizontal_distance(start_position, result["position"])
                if moved >= target:
                    return result
            raise MinecraftRemoteError(f"walk_forward timed out after moving {moved:.2f}/{distance:.2f} blocks")
        finally:
            self.release(key)
            if sprint:
                self.release("sprint")

    def walk_to_block(
        self,
        x: int,
        y: int,
        z: int,
        stop_distance: float = 1.25,
        tolerance: float = 0.25,
        sprint: bool = False,
        timeout: float = 20.0,
        step_seconds: float = 0.35,
        blocking: bool = True,
        async_: bool = False,
    ) -> dict[str, Any]:
        """Walk toward the center of a block with lightweight stuck recovery.

        This is a convenience helper, not a general pathfinder. In non-blocking
        mode it aims once and schedules one estimated movement interval.

        Args:
            x: Target block X coordinate.
            y: Target block Y coordinate used when aiming.
            z: Target block Z coordinate.
            stop_distance: Desired horizontal distance from the block center.
            tolerance: Additional distance accepted as complete.
            sprint: Hold sprint during forward pulses.
            timeout: Maximum duration in blocking mode.
            step_seconds: Duration of each movement pulse.
            blocking: Poll, correct, and wait for completion.
            async_: Alias that forces a single non-blocking movement estimate.

        Raises:
            MinecraftRemoteError: If the target is not approached before the
                deadline or a state/input command fails.
        """

        blocking = blocking and not async_
        if not blocking:
            state = self.state()
            distance = self._horizontal_distance(state["position"], {"x": x + 0.5, "z": z + 0.5})
            if distance <= stop_distance + tolerance:
                return state
            self.look_at(x, y, z, seconds=0.2)
            return self.move_forward(seconds=max(0.1, (distance - stop_distance) / 4.3), sprint=sprint, blocking=False)

        target = {"x": x + 0.5, "y": y + 0.5, "z": z + 0.5}
        deadline = time.monotonic() + timeout
        best_distance = math.inf
        stuck_count = 0
        correction_yaws = (35.0, -35.0, 65.0, -65.0, 100.0, -100.0, 180.0)
        result = self.state()

        try:
            while time.monotonic() < deadline:
                result = self.state()
                distance = self._horizontal_distance(result["position"], target)
                if distance <= stop_distance + tolerance:
                    return result

                yaw, pitch = self._look_angles(result["position"], target)
                self.set_look(yaw, pitch, seconds=min(0.2, step_seconds / 2.0))
                before = distance
                self._movement_pulse("forward", step_seconds, sprint=sprint)

                result = self.state()
                distance = self._horizontal_distance(result["position"], target)
                if distance < before - 0.12 or distance < best_distance - 0.12:
                    best_distance = min(best_distance, distance)
                    stuck_count = 0
                    continue

                stuck_count += 1
                offset = correction_yaws[(stuck_count - 1) % len(correction_yaws)]
                self.set_look(yaw + offset, 0.0, seconds=0.1)
                if stuck_count % 3 == 0:
                    self.key("jump", True, seconds=min(0.25, step_seconds), blocking=False)
                self._movement_pulse("forward", min(0.45, step_seconds + 0.1), sprint=sprint)

            final_distance = self._horizontal_distance(self.state()["position"], target)
            raise MinecraftRemoteError(
                f"walk_to_block timed out {final_distance:.2f} blocks from target ({x}, {y}, {z})"
            )
        finally:
            self.release_all()

    def jump(self, seconds: float = 0.2, blocking: bool = True, async_: bool = False) -> dict[str, Any]:
        """Press the jump key for a short interval."""

        return self.press("jump", seconds=seconds, blocking=blocking, async_=async_)

    def look(
        self,
        yaw: float = 0.0,
        pitch: float = 0.0,
        seconds: float = 0.25,
        steps: int | None = None,
    ) -> dict[str, Any]:
        """Turn relative to the current yaw and pitch.

        Args:
            yaw: Relative horizontal rotation in degrees.
            pitch: Relative vertical rotation in degrees.
            seconds: Animation duration; zero applies the final angle directly.
            steps: Number of interpolation frames. Defaults to approximately
                20 frames per second.
        """

        state = self.state()
        target_yaw = float(state["yaw"]) + yaw
        target_pitch = self._clamp_pitch(float(state["pitch"]) + pitch)
        return self._animate_look(target_yaw, target_pitch, seconds=seconds, steps=steps, start_state=state)

    def set_look(
        self,
        yaw: float,
        pitch: float,
        seconds: float = 0.25,
        steps: int | None = None,
    ) -> dict[str, Any]:
        """Turn to an absolute yaw and pitch.

        Args:
            yaw: Absolute horizontal rotation in degrees.
            pitch: Absolute vertical rotation, clamped to ``-90..90``.
            seconds: Animation duration; zero applies the angle directly.
            steps: Number of interpolation frames.
        """

        return self._animate_look(yaw, self._clamp_pitch(pitch), seconds=seconds, steps=steps)

    def look_at(
        self,
        x: float,
        y: float,
        z: float,
        seconds: float = 0.4,
        center: bool = True,
        eye_height: float = 1.62,
        steps: int | None = None,
    ) -> dict[str, Any]:
        """Aim at a world coordinate or the center of a block.

        Args:
            x: Target X coordinate.
            y: Target Y coordinate.
            z: Target Z coordinate.
            seconds: Animation duration.
            center: Add 0.5 to every coordinate to target a block center.
            eye_height: Camera height above the returned player position.
            steps: Number of interpolation frames.

        Note:
            Geometric aim does not guarantee line of sight. Inspect
            ``state()[\"looking_at\"]`` before a destructive interaction.
        """

        state = self.state()
        position = state["position"]
        target_x = x + 0.5 if center else x
        target_y = y + 0.5 if center else y
        target_z = z + 0.5 if center else z

        dx = target_x - float(position["x"])
        dy = target_y - (float(position["y"]) + eye_height)
        dz = target_z - float(position["z"])
        horizontal = math.hypot(dx, dz)
        yaw = math.degrees(math.atan2(-dx, dz))
        pitch = -math.degrees(math.atan2(dy, horizontal))
        return self._animate_look(yaw, self._clamp_pitch(pitch), seconds=seconds, steps=steps, start_state=state)

    def attack(self) -> dict[str, Any]:
        """Attack the entity or start breaking the block under the crosshair."""

        return self.call("attack")

    def use(self) -> dict[str, Any]:
        """Use the selected hotbar item."""

        return self.call("use")

    def interact_block(self, x: int, y: int, z: int) -> dict[str, Any]:
        """Use the selected item on a block position.

        Args:
            x: Block X coordinate.
            y: Block Y coordinate.
            z: Block Z coordinate.
        """

        return self.call("interact_block", x=x, y=y, z=z)

    def interact_entity(self, entity_id: int) -> dict[str, Any]:
        """Interact with an entity returned by :meth:`scan_entities`.

        Args:
            entity_id: Live runtime entity ID. IDs can become stale when an
                entity unloads or the world changes.
        """

        return self.call("interact_entity", id=entity_id)

    def select_hotbar(self, slot: int) -> dict[str, Any]:
        """Select a zero-based hotbar slot; the server clamps it to 0 through 8."""

        return self.call("select_hotbar", slot=slot)

    def find_inventory_item(self, item_id: str) -> list[dict[str, Any]]:
        """Return inventory slots containing an exact namespaced item ID.

        Args:
            item_id: Namespaced item ID such as ``minecraft:oak_log``.
        """

        return [
            slot for slot in self.inventory()["slots"]
            if not slot.get("empty") and slot.get("item") == item_id
        ]

    def find_nearby_blocks(self, block_id: str, radius: int = 8) -> list[dict[str, Any]]:
        """Return nearby blocks matching an exact namespaced block ID.

        Args:
            block_id: Namespaced block ID such as ``minecraft:oak_log``.
            radius: Block scan radius, clamped by the server to ``1..16``.
        """

        return [block for block in self.scan_blocks(radius=radius) if block["id"] == block_id]

    def _animate_look(
        self,
        yaw: float,
        pitch: float,
        seconds: float,
        steps: int | None,
        start_state: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if seconds <= 0:
            return self.call("set_look", yaw=yaw, pitch=pitch)

        state = start_state if start_state is not None else self.state()
        start_yaw = float(state["yaw"])
        start_pitch = float(state["pitch"])
        yaw_delta = self._shortest_angle_delta(start_yaw, yaw)
        pitch_delta = pitch - start_pitch
        frame_count = steps if steps is not None else max(2, round(seconds * 20))
        frame_count = max(1, frame_count)
        delay = seconds / frame_count

        result = state
        for frame in range(1, frame_count + 1):
            progress = self._smoothstep(frame / frame_count)
            result = self.call(
                "set_look",
                yaw=start_yaw + yaw_delta * progress,
                pitch=start_pitch + pitch_delta * progress,
            )
            if frame < frame_count:
                time.sleep(delay)
        return result

    def _movement_pulse(self, key: str, seconds: float, sprint: bool = False) -> None:
        try:
            if sprint:
                self.key("sprint", True, blocking=False)
            self.key(key, True, blocking=False)
            time.sleep(seconds)
        finally:
            self.release(key)
            if sprint:
                self.release("sprint")

    @staticmethod
    def _horizontal_distance(a: dict[str, Any], b: dict[str, Any]) -> float:
        return math.hypot(float(a["x"]) - float(b["x"]), float(a["z"]) - float(b["z"]))

    @staticmethod
    def _look_angles(origin: dict[str, Any], target: dict[str, Any], eye_height: float = 1.62) -> tuple[float, float]:
        dx = float(target["x"]) - float(origin["x"])
        dy = float(target["y"]) - (float(origin["y"]) + eye_height)
        dz = float(target["z"]) - float(origin["z"])
        horizontal = math.hypot(dx, dz)
        yaw = math.degrees(math.atan2(-dx, dz))
        pitch = -math.degrees(math.atan2(dy, horizontal))
        return yaw, MinecraftRemote._clamp_pitch(pitch)

    @staticmethod
    def _shortest_angle_delta(start: float, target: float) -> float:
        return (target - start + 180.0) % 360.0 - 180.0

    @staticmethod
    def _smoothstep(value: float) -> float:
        return value * value * (3.0 - 2.0 * value)

    @staticmethod
    def _clamp_pitch(pitch: float) -> float:
        return max(-90.0, min(90.0, pitch))
