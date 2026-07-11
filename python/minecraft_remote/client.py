from __future__ import annotations

import itertools
import json
import math
import os
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Iterable, Iterator, TextIO

from websocket import WebSocketTimeoutException, create_connection

from .navigation import NavigationGrid, Node, plan_path


class MinecraftRemoteError(RuntimeError):
    """Base class for all errors raised by the Minecraft Remote client."""

    pass


class MinecraftRemoteConnectionError(MinecraftRemoteError):
    """Raised when the WebSocket cannot connect, send, or receive."""


class MinecraftRemoteTimeoutError(MinecraftRemoteError, TimeoutError):
    """Raised when a socket operation or blocking helper reaches its deadline."""


class MinecraftRemoteProtocolError(MinecraftRemoteError):
    """Raised when the mod returns an invalid response envelope."""


class MinecraftRemoteCommandError(MinecraftRemoteError):
    """Raised when the mod rejects a valid command.

    Attributes:
        code: Machine-readable error code returned by the mod.
        message: Human-readable error message returned by the mod.
    """

    def __init__(self, message: str, *, code: str = "command_failed") -> None:
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


class MinecraftRemotePauseError(MinecraftRemoteCommandError):
    """Raised when the Game Menu stops an input-related command."""


class MinecraftRemoteNavigationError(MinecraftRemoteError):
    """Raised when safe navigation cannot find or make progress on a route."""


class MinecraftRemoteTargetError(MinecraftRemoteError):
    """Raised when a requested block or entity is not the actionable target."""


@dataclass(frozen=True, slots=True)
class PlayerPosition:
    """Immutable player coordinates returned by :attr:`MinecraftRemote.player_position`.

    Named fields support clear attribute access, and the value can also be
    unpacked with ``x, y, z = mc.player_position``.
    """

    x: float
    y: float
    z: float

    def __iter__(self) -> Iterator[float]:
        """Yield X, Y, and Z in coordinate order."""

        yield self.x
        yield self.y
        yield self.z


@dataclass(slots=True)
class MinecraftRemote:
    """Synchronous client for the Minecraft Remote WebSocket API.

    Use the client as a context manager so the socket is always closed. This
    complete script is also safe to import because it opens the connection only
    from ``main()``::

        from minecraft_remote import MinecraftRemote


        def main() -> None:
            with MinecraftRemote() as mc:
                mc.resume_game()
                print(mc.state())


        if __name__ == "__main__":
            main()

    Individual request/response pairs on one instance are serialized, so
    concurrent calls cannot consume each other's responses. Coordinate
    higher-level actions yourself when multiple threads control the game.

    Args:
        url: WebSocket URL exposed by the Fabric mod.
        timeout: Socket connection and receive timeout in seconds.
        debug: Write socket and movement trace records as JSON lines. The
            ``MINECRAFT_REMOTE_DEBUG=1`` environment variable also enables it.
        debug_stream: Destination for debug records. Defaults to stderr.
        debug_max_length: Maximum serialized payload length in a trace record.
            Set to zero to keep complete large scan responses.
    """

    url: str = "ws://127.0.0.1:8765"
    timeout: float = 10.0
    debug: bool = False
    debug_stream: TextIO | None = field(default=None, repr=False)
    debug_max_length: int = 10_000
    _ids: Iterator[int] = field(init=False, repr=False)
    _ws: Any | None = field(init=False, default=None, repr=False)
    _call_lock: threading.RLock = field(init=False, repr=False)
    _debug_started: float = field(init=False, repr=False)
    _connection_failed: bool = field(init=False, default=False, repr=False)

    def __post_init__(self) -> None:
        if self.timeout <= 0:
            raise ValueError("timeout must be greater than zero")
        self.debug = self.debug or os.environ.get("MINECRAFT_REMOTE_DEBUG", "").lower() in {
            "1", "true", "yes", "on",
        }
        self._ids = itertools.count(1)
        self._call_lock = threading.RLock()
        self._debug_started = time.monotonic()

    def _trace(self, event: str, **details: Any) -> None:
        if not self.debug:
            return
        record = {
            "elapsed": round(time.monotonic() - self._debug_started, 6),
            "thread": threading.current_thread().name,
            "event": event,
            **details,
        }
        encoded = json.dumps(record, ensure_ascii=False, default=str, separators=(",", ":"))
        if self.debug_max_length > 0 and len(encoded) > self.debug_max_length:
            encoded = json.dumps(
                {
                    "elapsed": record["elapsed"],
                    "thread": record["thread"],
                    "event": event,
                    "truncated": True,
                    "original_length": len(encoded),
                    "preview": encoded[: self.debug_max_length],
                },
                ensure_ascii=False,
                separators=(",", ":"),
            )
        stream = self.debug_stream or sys.stderr
        print(f"[minecraft-remote] {encoded}", file=stream, flush=True)

    def __enter__(self) -> "MinecraftRemote":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def connect(self) -> None:
        """Open the WebSocket connection if it is not already open."""

        with self._call_lock:
            if self._ws is None:
                started = time.monotonic()
                self._trace("connection.opening", url=self.url, timeout=self.timeout)
                try:
                    self._ws = create_connection(self.url, timeout=self.timeout)
                except Exception as error:
                    self._connection_failed = True
                    self._trace(
                        "connection.failed",
                        url=self.url,
                        duration=round(time.monotonic() - started, 6),
                        error=repr(error),
                    )
                    raise self._transport_error(error, "connect") from error
                self._connection_failed = False
                self._trace(
                    "connection.opened",
                    url=self.url,
                    duration=round(time.monotonic() - started, 6),
                )

    def close(self) -> None:
        """Close the WebSocket connection.

        Calling this method more than once is safe.
        """

        with self._call_lock:
            if self._ws is not None:
                self._trace("connection.closing", url=self.url)
                try:
                    self._ws.close()
                finally:
                    self._ws = None
                    self._connection_failed = False
                    self._trace("connection.closed", url=self.url)

    def _fail_connection(self, phase: str, error: Exception) -> None:
        websocket = self._ws
        self._ws = None
        self._connection_failed = True
        self._trace("connection.discarded", phase=phase, error=repr(error))
        if websocket is not None:
            try:
                try:
                    websocket.close(timeout=0)
                except TypeError:  # Small test doubles and alternate clients may omit this keyword.
                    websocket.close()
            except Exception as close_error:
                self._trace("connection.discard_failed", error=repr(close_error))

    @staticmethod
    def _transport_error(error: Exception, phase: str) -> MinecraftRemoteError:
        if isinstance(error, MinecraftRemoteError):
            return error
        if isinstance(error, (TimeoutError, WebSocketTimeoutException)):
            return MinecraftRemoteTimeoutError(f"WebSocket {phase} timed out")
        return MinecraftRemoteConnectionError(f"WebSocket {phase} failed: {error}")

    @staticmethod
    def _command_error(error: dict[str, Any]) -> MinecraftRemoteCommandError:
        code = str(error.get("code") or "command_failed")
        message = str(error.get("message") or "Minecraft rejected the command")
        if message.strip().casefold() == "game is paused":
            return MinecraftRemotePauseError(message, code=code)
        return MinecraftRemoteCommandError(message, code=code)

    @staticmethod
    def _raise_if_paused(state: dict[str, Any]) -> None:
        if state.get("pause_screen"):
            raise MinecraftRemotePauseError("Game is paused")

    def _movement_cleanup(self) -> None:
        if self._connection_failed:
            self._trace(
                "movement.cleanup_skipped",
                reason="socket_failed; server releases inputs when the connection closes",
            )
            return
        handling_error = sys.exc_info()[0] is not None
        try:
            self.release_all()
        except Exception as error:
            self._trace("movement.cleanup_failed", error=repr(error))
            self._fail_connection("cleanup", error)
            if not handling_error:
                raise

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
            MinecraftRemoteCommandError: If the mod rejects the command.
            MinecraftRemoteTimeoutError: If a socket operation times out.
            MinecraftRemoteConnectionError: If the WebSocket fails.
            MinecraftRemoteProtocolError: If the response is malformed.
        """

        with self._call_lock:
            request_id = next(self._ids)
            payload = {"id": request_id, "method": method, "params": params}
            started = time.monotonic()
            self._trace("request.started", id=request_id, method=method)
            try:
                self.connect()
            except Exception as error:
                self._trace(
                    "request.failed",
                    id=request_id,
                    method=method,
                    duration=round(time.monotonic() - started, 6),
                    phase="connect",
                    error=repr(error),
                )
                raise
            websocket = self._ws
            if websocket is None:  # Defensive: connect() either succeeds or raises.
                raise MinecraftRemoteConnectionError("WebSocket connection is not available")
            message = json.dumps(payload, separators=(",", ":"))
            self._trace("socket.send", id=request_id, method=method, message=payload)
            try:
                websocket.send(message)
            except Exception as error:
                self._trace(
                    "request.failed",
                    id=request_id,
                    method=method,
                    duration=round(time.monotonic() - started, 6),
                    phase="send",
                    error=repr(error),
                )
                self._fail_connection("send", error)
                raise self._transport_error(error, "send") from error

            while True:
                try:
                    raw_response = websocket.recv()
                except Exception as error:
                    self._trace(
                        "request.failed",
                        id=request_id,
                        method=method,
                        duration=round(time.monotonic() - started, 6),
                        phase="receive",
                        error=repr(error),
                    )
                    self._fail_connection("receive", error)
                    raise self._transport_error(error, "receive") from error
                try:
                    response = json.loads(raw_response)
                except (TypeError, json.JSONDecodeError) as error:
                    self._trace(
                        "socket.receive_invalid",
                        id=request_id,
                        method=method,
                        raw=raw_response,
                        error=repr(error),
                    )
                    self._fail_connection("invalid_json", error)
                    raise MinecraftRemoteProtocolError("Server returned invalid JSON") from error
                self._trace("socket.receive", id=request_id, method=method, message=response)
                if not isinstance(response, dict):
                    raise MinecraftRemoteProtocolError("Server returned a non-object response")
                if response.get("id") != request_id:
                    self._trace(
                        "response.ignored",
                        id=request_id,
                        method=method,
                        response_id=response.get("id"),
                    )
                    continue
                if "error" in response:
                    error = response["error"]
                    self._trace(
                        "request.rejected",
                        id=request_id,
                        method=method,
                        duration=round(time.monotonic() - started, 6),
                        error=error,
                    )
                    if isinstance(error, dict):
                        raise self._command_error(error)
                    raise MinecraftRemoteProtocolError("Server returned an invalid error object")
                result = response.get("result", {})
                if not isinstance(result, dict):
                    raise MinecraftRemoteProtocolError("Server returned a non-object result")
                self._trace(
                    "request.completed",
                    id=request_id,
                    method=method,
                    duration=round(time.monotonic() - started, 6),
                )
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
            MinecraftRemotePauseError: If the game remains paused through the
                deadline.
            MinecraftRemoteError: If another client or server error occurs.
        """

        deadline = time.monotonic() + timeout
        state: dict[str, Any] = {}
        while time.monotonic() <= deadline:
            self.focus()
            state = self.state()
            if not state.get("pause_screen"):
                return state
            time.sleep(poll_seconds)
        raise MinecraftRemotePauseError(
            "Open Minecraft and close the pause menu, then run the command again"
        )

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

    @property
    def player_position(self) -> PlayerPosition:
        """Return a fresh snapshot of the player's precise X, Y, Z position.

        This property performs one :meth:`state` request. Save the result when
        several coordinates must describe the same moment in time.
        """

        position = self.state()["position"]
        return PlayerPosition(
            x=float(position["x"]),
            y=float(position["y"]),
            z=float(position["z"]),
        )

    @property
    def player_x(self) -> float:
        """Return the player's current precise X coordinate."""

        return self.player_position.x

    @property
    def player_y(self) -> float:
        """Return the player's current precise Y coordinate."""

        return self.player_position.y

    @property
    def player_z(self) -> float:
        """Return the player's current precise Z coordinate."""

        return self.player_position.z

    @property
    def looking_at(self) -> dict[str, Any]:
        """Return a fresh block, entity, or miss snapshot from the crosshair.

        Check ``type`` before reading fields specific to blocks or entities.
        This property performs one :meth:`state` request.
        """

        target = self.state()["looking_at"]
        if not isinstance(target, dict):
            raise MinecraftRemoteProtocolError("Minecraft returned an invalid crosshair target")
        return target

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
            MinecraftRemoteTimeoutError: If blocking movement does not reach the
                requested displacement before the deadline.
            MinecraftRemotePauseError: If the Game Menu is opened while walking.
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
                self._raise_if_paused(result)
                moved = self._horizontal_distance(start_position, result["position"])
                if moved >= target:
                    return result
            raise MinecraftRemoteTimeoutError(
                f"walk_forward timed out after moving {moved:.2f}/{distance:.2f} blocks"
            )
        finally:
            self._trace("walk_forward.cleanup", key=key, sprint=sprint)
            self._movement_cleanup()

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
        pathfinding: bool = True,
        scan_radius: int = 12,
        max_drop: int = 1,
        avoid_cliffs: bool = True,
        avoid_water: bool = True,
        avoid_hazards: bool = True,
        avoid_caves: bool = True,
    ) -> dict[str, Any]:
        """Walk smoothly toward a block, using safe local pathfinding by default.

        Blocking mode delegates to :meth:`navigate_to_block` unless
        ``pathfinding`` is false. The navigator scans nearby terrain, avoids
        unsafe drops, water, and hazards, prefers open terrain over cave-like
        covered routes, and replans when needed. Forward input stays held while
        following each route, so movement does not stop at every waypoint.

        Non-blocking mode cannot observe or replan safely. It keeps the legacy
        behavior of aiming once and scheduling one estimated movement interval.

        Args:
            x: Target block X coordinate.
            y: Target block Y coordinate used when aiming.
            z: Target block Z coordinate.
            stop_distance: Desired horizontal distance from the block center.
            tolerance: Additional distance accepted as complete.
            sprint: Hold sprint during continuous forward movement.
            timeout: Maximum duration in blocking mode.
            step_seconds: Approximate steering interval. Forward remains held
                between steering updates.
            blocking: Poll, correct, and wait for completion.
            async_: Alias that forces a single non-blocking movement estimate.
            pathfinding: Use :meth:`navigate_to_block` in blocking mode. Set
                false for smooth direct steering with lightweight recovery.
            scan_radius: Local navigation scan radius, clamped to ``2..16``.
            max_drop: Largest downward step accepted by the planner.
            avoid_cliffs: Keep a one-cell safety margin from open drops that
                are deeper than ``max_drop``.
            avoid_water: Treat water as blocked terrain.
            avoid_hazards: Avoid lava, fire, cactus, magma, and similar blocks.
            avoid_caves: Add a soft cost to roofed and descending routes.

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

        if pathfinding:
            return self.navigate_to_block(
                x,
                y,
                z,
                stop_distance=stop_distance,
                tolerance=tolerance,
                sprint=sprint,
                timeout=timeout,
                steering_seconds=max(0.03, min(0.15, step_seconds / 3.0)),
                scan_radius=scan_radius,
                max_drop=max_drop,
                avoid_cliffs=avoid_cliffs,
                avoid_water=avoid_water,
                avoid_hazards=avoid_hazards,
                avoid_caves=avoid_caves,
            )

        return self._walk_direct_smooth(
            x,
            y,
            z,
            stop_distance=stop_distance,
            tolerance=tolerance,
            sprint=sprint,
            timeout=timeout,
            steering_seconds=max(0.03, min(0.15, step_seconds / 3.0)),
        )

    def navigate_to_block(
        self,
        x: int,
        y: int,
        z: int,
        stop_distance: float = 1.25,
        tolerance: float = 0.25,
        sprint: bool = False,
        timeout: float = 30.0,
        steering_seconds: float = 0.1,
        scan_radius: int = 12,
        max_drop: int = 1,
        avoid_cliffs: bool = True,
        avoid_water: bool = True,
        avoid_hazards: bool = True,
        avoid_caves: bool = True,
        cave_penalty: float = 4.0,
        waypoint_tolerance: float = 0.6,
        stuck_seconds: float = 1.5,
    ) -> dict[str, Any]:
        """Navigate smoothly using a conservative local terrain map and A*.

        The helper builds standing cells from ``scan_blocks()``. A valid cell
        has solid support and two blocks of body clearance. Cardinal routes may
        step up one block or descend no farther than ``max_drop``. Water and
        dangerous blocks are excluded by default. Cave avoidance is a soft
        heuristic: covered and descending cells cost more, so an open route is
        preferred when one is available.

        Forward remains held while a planned segment is followed. The helper
        only pauses briefly to rescan at the edge of the local map or after it
        detects that movement has stalled.

        Args:
            x: Target block X coordinate.
            y: Target block Y coordinate. Route completion is horizontal, as
                with :meth:`walk_to_block`.
            z: Target block Z coordinate.
            stop_distance: Desired horizontal distance from the block center.
            tolerance: Additional distance accepted as complete.
            sprint: Hold sprint along planned segments. Walking is safer near
                tight corners and drops.
            timeout: Maximum total navigation duration.
            steering_seconds: Duration of each smooth camera correction.
            scan_radius: Half-size of each terrain scan, clamped to ``2..16``.
            max_drop: Largest downward block transition. Zero refuses all
                downward steps; one accepts normal one-block drops.
            avoid_cliffs: Keep planned standing cells away from nearby open
                drops deeper than ``max_drop``.
            avoid_water: Treat water and bubble columns as blocked.
            avoid_hazards: Reject cells next to lava, fire, cactus, magma,
                powder snow, berry bushes, wither roses, and campfires.
            avoid_caves: Prefer cells without a nearby solid roof and penalize
                descent below the current planning height.
            cave_penalty: Extra A* cost for a roofed standing cell.
            waypoint_tolerance: Horizontal distance at which a waypoint is
                considered reached. A waypoint is also complete after the
                player safely passes its perpendicular plane inside a narrow
                corridor, which prevents circling around missed corners.
            stuck_seconds: Time without meaningful progress toward the active
                waypoint before a rescan and replan.

        Raises:
            MinecraftRemoteNavigationError: If no safe progress route is
                visible or the target remains unreachable.
            MinecraftRemoteTimeoutError: If the navigation deadline expires.
            MinecraftRemotePauseError: If the Game Menu is opened while walking.
        """

        scan_radius = max(2, min(16, int(scan_radius)))
        max_drop = max(0, int(max_drop))
        target: Node = (int(x), int(y), int(z))
        target_position = {"x": x + 0.5, "y": y + 0.5, "z": z + 0.5}
        accepted_distance = stop_distance + tolerance
        deadline = time.monotonic() + timeout
        result = self.state()
        previous_endpoint_distance = math.inf
        stalled_plans = 0
        self._trace(
            "navigation.started",
            target={"x": x, "y": y, "z": z},
            stop_distance=accepted_distance,
            scan_radius=scan_radius,
            max_drop=max_drop,
            avoid_cliffs=avoid_cliffs,
            avoid_water=avoid_water,
            avoid_hazards=avoid_hazards,
            avoid_caves=avoid_caves,
        )

        try:
            while time.monotonic() < deadline:
                result = self.state()
                self._raise_if_paused(result)
                distance = self._horizontal_distance(result["position"], target_position)
                if distance <= accepted_distance:
                    self._trace("navigation.completed", distance=distance, reason="already_within_distance")
                    return result

                center = self._state_block_node(result)
                blocks = self.scan_blocks(radius=scan_radius)
                planning_started = time.monotonic()
                grid = NavigationGrid.from_scan(
                    center,
                    scan_radius,
                    blocks,
                    max_drop=max_drop,
                    avoid_cliffs=avoid_cliffs,
                    avoid_water=avoid_water,
                    avoid_hazards=avoid_hazards,
                    avoid_caves=avoid_caves,
                    cave_penalty=max(0.0, cave_penalty),
                )
                plan = plan_path(grid, center, target, accepted_distance)
                if plan is None or len(plan.path) < 2:
                    self._trace(
                        "navigation.no_route",
                        center=center,
                        target=target,
                        scanned_blocks=len(blocks),
                        planning_duration=round(time.monotonic() - planning_started, 6),
                    )
                    raise MinecraftRemoteNavigationError(
                        "navigate_to_block found no safe route in the current scan; "
                        "the target may be blocked, across a cliff, or outside reachable terrain"
                    )
                self._trace(
                    "navigation.plan",
                    center=center,
                    target=target,
                    scanned_blocks=len(blocks),
                    planning_duration=round(time.monotonic() - planning_started, 6),
                    reaches_target=plan.reaches_target,
                    endpoint_distance=round(plan.endpoint_distance, 4),
                    waypoints=plan.path,
                )

                if not plan.reaches_target and plan.endpoint_distance >= previous_endpoint_distance - 0.25:
                    stalled_plans += 1
                else:
                    stalled_plans = 0
                previous_endpoint_distance = plan.endpoint_distance
                if stalled_plans >= 2:
                    self._trace(
                        "navigation.stalled",
                        target=target,
                        endpoint_distance=plan.endpoint_distance,
                        stalled_plans=stalled_plans,
                    )
                    raise MinecraftRemoteNavigationError(
                        f"navigate_to_block could not make safe progress toward ({x}, {y}, {z})"
                    )

                result, segment_finished = self._follow_navigation_path(
                    plan.path,
                    target_position,
                    accepted_distance=accepted_distance,
                    sprint=sprint,
                    steering_seconds=max(0.02, steering_seconds),
                    waypoint_tolerance=max(0.15, waypoint_tolerance),
                    stuck_seconds=max(0.4, stuck_seconds),
                    deadline=deadline,
                )
                if self._horizontal_distance(result["position"], target_position) <= accepted_distance:
                    self._trace(
                        "navigation.completed",
                        distance=self._horizontal_distance(result["position"], target_position),
                        reason="target_reached",
                    )
                    return result
                if not segment_finished:
                    stalled_plans += 1
                    self._trace(
                        "navigation.replanning",
                        reason="segment_stalled",
                        position=result.get("position"),
                        stalled_plans=stalled_plans,
                    )
                else:
                    self._trace(
                        "navigation.replanning",
                        reason="local_segment_finished",
                        position=result.get("position"),
                    )

            final_state = self.state()
            self._raise_if_paused(final_state)
            final_distance = self._horizontal_distance(final_state["position"], target_position)
            self._trace("navigation.timeout", distance=final_distance, target=target)
            raise MinecraftRemoteTimeoutError(
                f"navigate_to_block timed out {final_distance:.2f} blocks from target ({x}, {y}, {z})"
            )
        finally:
            self._trace("navigation.finished")

    def _walk_direct_smooth(
        self,
        x: int,
        y: int,
        z: int,
        *,
        stop_distance: float,
        tolerance: float,
        sprint: bool,
        timeout: float,
        steering_seconds: float,
    ) -> dict[str, Any]:
        target = {"x": x + 0.5, "y": y + 0.5, "z": z + 0.5}
        deadline = time.monotonic() + timeout
        best_distance = math.inf
        stuck_count = 0
        correction_yaws = (35.0, -35.0, 65.0, -65.0, 100.0, -100.0, 180.0)
        result = self.state()
        last_position = result["position"]
        last_progress = time.monotonic()
        self._trace(
            "direct_walk.started",
            target={"x": x, "y": y, "z": z},
            stop_distance=stop_distance + tolerance,
            sprint=sprint,
        )

        try:
            initial_yaw, _ = self._look_angles(result["position"], target)
            result = self._align_heading(
                initial_yaw,
                result,
                steering_seconds=steering_seconds,
                deadline=deadline,
            )
            if sprint:
                self.key("sprint", True, blocking=False)
            self.key("forward", True, blocking=False)
            while time.monotonic() < deadline:
                result = self.state()
                self._raise_if_paused(result)
                distance = self._horizontal_distance(result["position"], target)
                if distance <= stop_distance + tolerance:
                    self._trace("direct_walk.completed", distance=distance)
                    return result

                yaw, _ = self._look_angles(result["position"], target)
                moved = self._horizontal_distance(last_position, result["position"])
                if moved >= 0.08 or distance < best_distance - 0.08:
                    best_distance = min(best_distance, distance)
                    stuck_count = 0
                    last_position = result["position"]
                    last_progress = time.monotonic()
                elif time.monotonic() - last_progress >= 0.9:
                    stuck_count += 1
                    last_progress = time.monotonic()
                    self._trace(
                        "direct_walk.stalled",
                        position=result.get("position"),
                        distance=distance,
                        recovery_attempt=stuck_count,
                    )

                desired_yaw = yaw
                if stuck_count:
                    desired_yaw += correction_yaws[(stuck_count - 1) % len(correction_yaws)]
                    if stuck_count % 2 == 0:
                        self.key("jump", True, seconds=0.2, blocking=False)
                self._steer_toward(desired_yaw, 0.0, steering_seconds, result)

            final_state = self.state()
            self._raise_if_paused(final_state)
            final_distance = self._horizontal_distance(final_state["position"], target)
            self._trace("direct_walk.timeout", distance=final_distance)
            raise MinecraftRemoteTimeoutError(
                f"walk_to_block timed out {final_distance:.2f} blocks from target ({x}, {y}, {z})"
            )
        finally:
            self._trace("direct_walk.cleanup")
            self._movement_cleanup()

    def _follow_navigation_path(
        self,
        path: tuple[Node, ...],
        target: dict[str, float],
        *,
        accepted_distance: float,
        sprint: bool,
        steering_seconds: float,
        waypoint_tolerance: float,
        stuck_seconds: float,
        deadline: float,
    ) -> tuple[dict[str, Any], bool]:
        result = self.state()
        waypoint_index = 1
        last_progress = time.monotonic()
        best_waypoint_distance = math.inf
        recovery_attempts = 0
        jumped_waypoints: set[int] = set()
        self._trace("navigation.segment_started", waypoints=path, sprint=sprint)

        try:
            first_waypoint = path[waypoint_index]
            first_position = {
                "x": first_waypoint[0] + 0.5,
                "y": first_waypoint[1],
                "z": first_waypoint[2] + 0.5,
            }
            initial_yaw, _ = self._look_angles(result["position"], first_position, eye_height=0.0)
            result = self._align_heading(
                initial_yaw,
                result,
                steering_seconds=steering_seconds,
                deadline=deadline,
            )
            if sprint:
                self.key("sprint", True, blocking=False)
            self.key("forward", True, blocking=False)

            while waypoint_index < len(path) and time.monotonic() < deadline:
                result = self.state()
                self._raise_if_paused(result)
                if self._horizontal_distance(result["position"], target) <= accepted_distance:
                    return result, True

                waypoint = path[waypoint_index]
                waypoint_position = {
                    "x": waypoint[0] + 0.5,
                    "y": waypoint[1],
                    "z": waypoint[2] + 0.5,
                }
                distance = self._horizontal_distance(result["position"], waypoint_position)
                previous_waypoint = path[waypoint_index - 1]
                passed_waypoint = self._passed_waypoint(
                    result["position"],
                    previous_waypoint,
                    waypoint,
                    waypoint_tolerance,
                )
                progress, lateral_distance = self._waypoint_progress(
                    result["position"],
                    previous_waypoint,
                    waypoint,
                )
                corridor = max(0.75, waypoint_tolerance * 1.5)
                if progress >= 1.0 and lateral_distance > corridor:
                    self._trace(
                        "navigation.segment_deviated",
                        waypoint=waypoint,
                        waypoint_index=waypoint_index,
                        position=result.get("position"),
                        lateral_distance=lateral_distance,
                        corridor=corridor,
                    )
                    return result, False
                if distance <= waypoint_tolerance or passed_waypoint:
                    self._trace(
                        "navigation.waypoint_reached",
                        waypoint=waypoint,
                        waypoint_index=waypoint_index,
                        distance=distance,
                        reason="passed" if passed_waypoint and distance > waypoint_tolerance else "distance",
                    )
                    waypoint_index += 1
                    best_waypoint_distance = math.inf
                    last_progress = time.monotonic()
                    recovery_attempts = 0
                    if waypoint_index < len(path):
                        next_waypoint = path[waypoint_index]
                        next_position = {
                            "x": next_waypoint[0] + 0.5,
                            "y": next_waypoint[1],
                            "z": next_waypoint[2] + 0.5,
                        }
                        next_yaw, _ = self._look_angles(
                            result["position"],
                            next_position,
                            eye_height=0.0,
                        )
                        heading_error = abs(self._shortest_angle_delta(float(result["yaw"]), next_yaw))
                        if heading_error > 45.0:
                            stop_for_turn = heading_error > 120.0
                            self._trace(
                                "navigation.corner_alignment",
                                waypoint=next_waypoint,
                                waypoint_index=waypoint_index,
                                heading_error=heading_error,
                                action="stop" if stop_for_turn else "sneak",
                            )
                            if stop_for_turn:
                                self.key("forward", False, blocking=False)
                            else:
                                self.key("sneak", True, blocking=False)
                            result = self._align_heading(
                                next_yaw,
                                result,
                                steering_seconds=steering_seconds,
                                deadline=deadline,
                            )
                            if stop_for_turn:
                                self.key("forward", True, blocking=False)
                            else:
                                self.key("sneak", False, blocking=False)
                    continue

                if distance <= best_waypoint_distance - 0.05:
                    best_waypoint_distance = distance
                    last_progress = time.monotonic()
                elif time.monotonic() - last_progress >= stuck_seconds:
                    if recovery_attempts == 0:
                        recovery_attempts += 1
                        best_waypoint_distance = distance
                        last_progress = time.monotonic()
                        self._trace(
                            "navigation.segment_recovery",
                            waypoint=waypoint,
                            waypoint_index=waypoint_index,
                            position=result.get("position"),
                            action="jump",
                        )
                        self.key("jump", True, seconds=0.25, blocking=False)
                    else:
                        self._trace(
                            "navigation.segment_stalled",
                            waypoint=waypoint,
                            waypoint_index=waypoint_index,
                            position=result.get("position"),
                            seconds_without_progress=time.monotonic() - last_progress,
                        )
                        return result, False

                if (
                    waypoint[1] > self._state_block_node(result)[1]
                    and waypoint_index not in jumped_waypoints
                ):
                    self.key("jump", True, seconds=0.22, blocking=False)
                    jumped_waypoints.add(waypoint_index)

                yaw, _ = self._look_angles(result["position"], waypoint_position, eye_height=0.0)
                self._steer_toward(yaw, 0.0, steering_seconds, result)

            finished = waypoint_index >= len(path)
            self._trace(
                "navigation.segment_finished",
                finished=finished,
                waypoint_index=waypoint_index,
                waypoint_count=len(path),
                position=result.get("position"),
            )
            return result, finished
        finally:
            self._trace("navigation.segment_cleanup")
            self._movement_cleanup()

    @staticmethod
    def _passed_waypoint(
        position: dict[str, Any],
        previous: Node,
        waypoint: Node,
        tolerance: float,
    ) -> bool:
        """Return whether a player passed a waypoint inside its safe corridor."""

        progress, lateral_distance = MinecraftRemote._waypoint_progress(position, previous, waypoint)
        corridor = max(0.75, tolerance * 1.5)
        return progress >= 1.0 and lateral_distance <= corridor

    @staticmethod
    def _waypoint_progress(
        position: dict[str, Any],
        previous: Node,
        waypoint: Node,
    ) -> tuple[float, float]:
        """Return progress along a segment and horizontal distance from it."""

        start_x = previous[0] + 0.5
        start_z = previous[2] + 0.5
        segment_x = waypoint[0] - previous[0]
        segment_z = waypoint[2] - previous[2]
        length_squared = segment_x * segment_x + segment_z * segment_z
        if length_squared <= 0:
            return 0.0, math.inf

        relative_x = float(position["x"]) - start_x
        relative_z = float(position["z"]) - start_z
        progress = (relative_x * segment_x + relative_z * segment_z) / length_squared
        lateral_distance = abs(relative_x * segment_z - relative_z * segment_x) / math.sqrt(length_squared)
        return progress, lateral_distance

    @staticmethod
    def _state_block_node(state: dict[str, Any]) -> Node:
        if all(key in state for key in ("block_x", "block_y", "block_z")):
            return int(state["block_x"]), int(state["block_y"]), int(state["block_z"])
        position = state["position"]
        return (
            math.floor(float(position["x"])),
            math.floor(float(position["y"])),
            math.floor(float(position["z"])),
        )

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
            steps: Deprecated compatibility parameter. The mod now controls
                interpolation cadence on the Minecraft client thread.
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
            steps: Deprecated compatibility parameter. The mod now controls
                interpolation cadence.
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
            steps: Deprecated compatibility parameter. The mod now controls
                interpolation cadence.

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

    def mine_block(
        self,
        x: int | None = None,
        y: int | None = None,
        z: int | None = None,
        *,
        timeout: float = 10.0,
        poll_seconds: float = 0.1,
        look_seconds: float = 0.2,
    ) -> dict[str, Any]:
        """Mine one block and wait until that exact block is gone.

        With no coordinates, this mines the block currently under the
        crosshair. When coordinates are supplied, all three are required; the
        camera aims at the block and verifies that it is reachable first. The
        helper always releases managed input, including after an error.

        Args:
            x: Optional block X coordinate.
            y: Optional block Y coordinate.
            z: Optional block Z coordinate.
            timeout: Maximum seconds to wait for the block to break.
            poll_seconds: Delay between crosshair state checks.
            look_seconds: Camera animation duration for explicit coordinates.

        Returns:
            The first state snapshot in which the target block is gone.

        Raises:
            ValueError: If coordinates are incomplete or timing values invalid.
            MinecraftRemoteTargetError: If no requested block is under the
                crosshair.
            MinecraftRemotePauseError: If the Game Menu is opened while mining.
            MinecraftRemoteTimeoutError: If the block is not gone by the deadline.
        """

        coordinates = (x, y, z)
        supplied = tuple(value is not None for value in coordinates)
        if any(supplied) and not all(supplied):
            raise ValueError("x, y, and z must be supplied together")
        if timeout <= 0:
            raise ValueError("timeout must be greater than zero")
        if poll_seconds <= 0:
            raise ValueError("poll_seconds must be greater than zero")
        if look_seconds < 0:
            raise ValueError("look_seconds cannot be negative")

        if all(supplied):
            target_coordinates = (int(x), int(y), int(z))
            state = self.look_at(*target_coordinates, seconds=look_seconds)
        else:
            state = self.state()
            visible = state.get("looking_at", {})
            if not isinstance(visible, dict) or visible.get("type") != "block":
                raise MinecraftRemoteTargetError("Look at a block before calling mine_block()")
            target_coordinates = (
                int(visible["x"]),
                int(visible["y"]),
                int(visible["z"]),
            )

        visible = state.get("looking_at", {})
        if not self._is_block_target(visible, target_coordinates):
            tx, ty, tz = target_coordinates
            raise MinecraftRemoteTargetError(
                f"Block ({tx}, {ty}, {tz}) is not reachable under the crosshair"
            )

        deadline = time.monotonic() + timeout
        target_record = {
            "x": target_coordinates[0],
            "y": target_coordinates[1],
            "z": target_coordinates[2],
        }
        self._trace(
            "mining.started",
            target=target_record,
            block=visible.get("id"),
            timeout=timeout,
        )
        try:
            self.key("attack", True, blocking=False)
            state = self.attack()
            while self._is_block_target(state.get("looking_at", {}), target_coordinates):
                if state.get("pause_screen"):
                    raise MinecraftRemotePauseError("Game is paused")
                if time.monotonic() >= deadline:
                    self._trace("mining.timeout", target=target_record)
                    raise MinecraftRemoteTimeoutError(
                        f"mine_block timed out while breaking block "
                        f"({target_coordinates[0]}, {target_coordinates[1]}, {target_coordinates[2]})"
                    )
                time.sleep(poll_seconds)
                state = self.state()
            self._trace("mining.completed", target=target_record)
            return state
        finally:
            self._trace("mining.cleanup")
            self._movement_cleanup()

    @staticmethod
    def _is_block_target(target: Any, coordinates: tuple[int, int, int]) -> bool:
        return (
            isinstance(target, dict)
            and target.get("type") == "block"
            and target.get("x") == coordinates[0]
            and target.get("y") == coordinates[1]
            and target.get("z") == coordinates[2]
        )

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

        # ``steps`` and ``start_state`` remain in the private signature so
        # public compatibility parameters do not break callers. Interpolation
        # now happens continuously in the mod rather than through socket frames.
        _ = steps, start_state
        started = time.monotonic()
        self.call("set_look", yaw=yaw, pitch=pitch, seconds=seconds)
        # Allow one scheduler frame for the mod to apply the exact final angle
        # before returning the state to synchronous Python callers.
        remaining = seconds + 0.02 - (time.monotonic() - started)
        if remaining > 0:
            time.sleep(remaining)
        return self.state()

    def _steer_toward(
        self,
        yaw: float,
        pitch: float,
        seconds: float,
        state: dict[str, Any],
        turn_rate: float = 240.0,
    ) -> dict[str, Any]:
        """Rate-limit one steering update instead of sending animation frames."""

        started = time.monotonic()
        seconds = max(0.0, seconds)
        max_change = max(4.0, turn_rate * max(seconds, 1 / 20))
        start_yaw = float(state["yaw"])
        start_pitch = float(state["pitch"])
        yaw_delta = self._shortest_angle_delta(start_yaw, yaw)
        pitch_delta = pitch - start_pitch
        next_yaw = start_yaw + max(-max_change, min(max_change, yaw_delta))
        next_pitch = self._clamp_pitch(start_pitch + max(-max_change, min(max_change, pitch_delta)))
        self._trace(
            "navigation.steer",
            from_yaw=start_yaw,
            to_yaw=next_yaw,
            requested_yaw=yaw,
            from_pitch=start_pitch,
            to_pitch=next_pitch,
        )
        result = self.call("set_look", yaw=next_yaw, pitch=next_pitch, seconds=seconds)
        remaining = seconds - (time.monotonic() - started)
        if remaining > 0:
            time.sleep(remaining)
        return result

    def _align_heading(
        self,
        yaw: float,
        state: dict[str, Any],
        *,
        steering_seconds: float,
        deadline: float,
        tolerance: float = 12.0,
        turn_rate: float = 240.0,
    ) -> dict[str, Any]:
        """Finish a large turn before forward movement can amplify its error."""

        yaw_error = self._shortest_angle_delta(float(state["yaw"]), yaw)
        pitch_error = -float(state["pitch"])
        if abs(yaw_error) <= tolerance and abs(pitch_error) <= tolerance:
            return state

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return state
        duration = max(steering_seconds, abs(yaw_error) / max(1.0, turn_rate))
        duration = min(duration, remaining)
        self._trace(
            "navigation.aligning",
            from_yaw=float(state["yaw"]),
            to_yaw=yaw,
            yaw_error=yaw_error,
            duration=duration,
        )
        result = self.set_look(yaw, 0.0, seconds=duration)
        self._raise_if_paused(result)
        return result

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
    def _clamp_pitch(pitch: float) -> float:
        return max(-90.0, min(90.0, pitch))
