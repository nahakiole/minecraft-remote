from __future__ import annotations

import itertools
import json
import math
import os
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Iterable, Iterator, Mapping, TextIO

from websocket import WebSocketTimeoutException, create_connection

from .models import Block, Entity, Position, block_coordinates, full_id, name_matcher, short_name, tool_rank
from .creative import CreativeHelpers
from .survival import SurvivalHelpers, similar_items_hint
from .navigation import (
    DEFAULT_SCAFFOLD_BLOCKS,
    EARTH_IDS,
    FALLING_IDS,
    BreakRules,
    NavAction,
    NavigationGrid,
    NavigationPlan,
    Node,
    Route,
    breaking_seconds,
    horizontal_distance,
    plan_path,
    smooth_path,
)

SHOVEL_SPEEDS = {"wooden": 2, "stone": 4, "copper": 5, "iron": 6, "diamond": 8, "netherite": 9, "golden": 12}


class _NavigationActionFailed(Exception):
    """Breaking or building on the way did not work; the walk plans around it."""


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


class PlayerPosition(Position):
    """Player coordinates returned by :attr:`MinecraftRemote.player_position`.

    A :class:`Position` with decimals: read ``.x``, ``.y`` and ``.z``, unpack
    it with ``x, y, z = mc.player_position``, or calculate with it.
    """

    __slots__ = ()


def _blocks(count: int) -> str:
    return "1 block" if count == 1 else f"{count} blocks"


@dataclass(slots=True)
class MinecraftRemote(SurvivalHelpers, CreativeHelpers):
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
        place_seconds: How long placing one block takes. The player turns
            to look at the spot first. ``0`` places instantly without turning.
        step_aside: Before creative building puts blocks where the player
            stands, the player walks out of the way. ``False`` switches that off.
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
    place_seconds: float = 0.25
    step_aside: bool = True
    _ids: Iterator[int] = field(init=False, repr=False)
    _ws: Any | None = field(init=False, default=None, repr=False)
    _call_lock: threading.RLock = field(init=False, repr=False)
    _debug_started: float = field(init=False, repr=False)
    _connection_failed: bool = field(init=False, default=False, repr=False)
    _chat_seen: int | None = field(init=False, default=None, repr=False)
    # False once the mod turned out to be too old for find_blocks.
    _mod_finds_blocks: bool = field(init=False, default=True, repr=False)
    # False once the mod turned out to be too old for jump_place.
    _mod_jump_places: bool = field(init=False, default=True, repr=False)
    # What "ahead" meant before placing blocks, and where placing left the player: see _keep_ahead.
    _ahead_kept: tuple[Any, int, Any, int] | None = field(init=False, default=None, repr=False)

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
        # Let go of every key before leaving, so the player never keeps
        # walking or mining after the program ends.
        if self._ws is not None and not self._connection_failed:
            try:
                self.release_all()
            except Exception as error:
                self._trace("exit.release_failed", error=repr(error))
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
                    raise self._connect_error(error) from error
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

    def _connect_error(self, error: Exception) -> MinecraftRemoteError:
        if isinstance(error, MinecraftRemoteError):
            return error
        checklist = (
            "Check these things, then run your program again:\n"
            "  1. Is Minecraft open, started with the Fabric profile?\n"
            "  2. Is a single-player world open? Open a world, not only the title screen.\n"
            "  3. Did the chat show \"Minecraft Remote v... loaded\" when you entered the world?\n"
            "     If not, run: uv run minecraft-remote install\n"
            f"(Technical detail: {type(error).__name__}: {error})"
        )
        if isinstance(error, (TimeoutError, WebSocketTimeoutException)):
            return MinecraftRemoteTimeoutError(
                f"Minecraft did not answer at {self.url} within {self.timeout:g} seconds.\n{checklist}"
            )
        return MinecraftRemoteConnectionError(
            f"I could not find Minecraft at {self.url}.\n{checklist}"
        )

    @staticmethod
    def _transport_error(error: Exception, phase: str) -> MinecraftRemoteError:
        if isinstance(error, MinecraftRemoteError):
            return error
        if isinstance(error, (TimeoutError, WebSocketTimeoutException)):
            return MinecraftRemoteTimeoutError(
                f"Minecraft took too long to answer (WebSocket {phase} timed out). "
                "Is the game still running and not frozen?"
            )
        return MinecraftRemoteConnectionError(
            f"The connection to Minecraft was lost (WebSocket {phase} failed: {error}). "
            "Did the game or the world close? Open the world again and rerun your program."
        )

    @staticmethod
    def _command_error(error: dict[str, Any]) -> MinecraftRemoteCommandError:
        code = str(error.get("code") or "command_failed")
        message = str(error.get("message") or "Minecraft rejected the command")
        if message.strip().casefold() == "game is paused":
            return MinecraftRemotePauseError(message, code=code)
        if message.startswith("Unknown method:"):
            method = message.split(":", 1)[1].strip()
            return MinecraftRemoteCommandError(
                f"The Minecraft Remote mod in your game is too old to understand '{method}'. "
                "Close Minecraft, run: uv run minecraft-remote install, then start Minecraft again.",
                code="mod_too_old",
            )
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
        pending = sys.exc_info()[1]
        handling_error = pending is not None
        try:
            self.release_all()
        except Exception as error:
            self._trace("movement.cleanup_failed", error=repr(error))
            self._fail_connection("cleanup", error)
            if not handling_error:
                raise
            return
        if handling_error and not isinstance(pending, MinecraftRemotePauseError):
            self._land_after_error()

    def _land_after_error(self) -> None:
        """Before an error reaches the program, let a jump or fall end, so
        the player is standing (and nothing is pressed) when it is shown."""

        try:
            until = time.monotonic() + 1.5
            while time.monotonic() < until:
                state = self.state()
                if state.get("pause_screen") or state.get("on_ground", True):
                    return
                time.sleep(0.05)
        except Exception as error:  # the error being raised matters more
            self._trace("movement.landing_wait_failed", error=repr(error))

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
            "The game is still paused. Open Minecraft, close the pause menu, then run your program again."
        )

    def chat(self, message: object = "", *more: object) -> dict[str, Any]:
        """Show a local system message in the Minecraft chat HUD.

        This does not send a multiplayer chat message. Like ``print()``, it
        accepts several values and joins them with spaces::

            mc.chat("Chopped", 3, "logs")

        Args:
            message: Text or any other value to display locally.
            *more: More values to add after ``message``.
        """

        text = " ".join(str(part) for part in (message, *more))
        return self.call("chat", message=text)

    def state(self) -> dict[str, Any]:
        """Return player, screen, and crosshair state.

        The result includes position, camera angles, health, hunger, selected
        hotbar slot, pause/screen state, and a polymorphic ``looking_at``
        object. Optional screen and target fields depend on live game state.
        """

        return self.call("state")

    @property
    def time_of_day(self) -> int:
        """Minecraft time as a number from 0 to 23999.

        0 is sunrise, 6000 is noon, 12000 is sunset, and 18000 is midnight.
        """

        return int(self._state_value("time_of_day"))

    @property
    def clock(self) -> str:
        """Minecraft time as a clock, such as ``"06:00"`` at sunrise."""

        ticks = self.time_of_day
        minutes = (ticks * 60) // 1000
        return f"{(6 + minutes // 60) % 24:02d}:{minutes % 60:02d}"

    @property
    def is_day(self) -> bool:
        """True from sunrise until the evening, when monsters do not appear outside."""

        return self.time_of_day < 12500

    @property
    def is_raining(self) -> bool:
        """True while it rains or snows."""

        return bool(self._state_value("raining"))

    @property
    def is_thundering(self) -> bool:
        """True during a thunderstorm."""

        return bool(self._state_value("thundering"))

    @property
    def is_sneaking(self) -> bool:
        """True while the player sneaks (holds the sneak key)."""

        return bool(self._state_value("sneaking"))

    def _state_value(self, key: str) -> Any:
        state = self.state()
        if key not in state:
            raise MinecraftRemoteCommandError(
                "The Minecraft Remote mod in your game is too old to tell me that. "
                "Close Minecraft, run: uv run minecraft-remote install, then start Minecraft again.",
                code="mod_too_old",
            )
        return state[key]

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
        if target.get("type") == "entity" and "entity_type" in target:
            # Older mods report only the type ID. Fill in the readable fields.
            entity_type = str(target["entity_type"])
            target.setdefault("id", entity_type)
            target.setdefault("name", entity_type.split(":", 1)[-1].replace("_", " ").title())
        return target

    def scan_blocks(self, radius: int = 4) -> list[Block]:
        """Return non-air blocks in a cube around the player.

        The server clamps ``radius`` to the range 1 through 16, because this
        sends every block in the cube. To look for certain blocks further
        away, use :meth:`find_nearby_blocks`, which reaches 256 blocks. Results
        include blocks behind walls; this is not a visibility query.

        Args:
            radius: Half-size of the scan cube around the player's block.

        Returns:
            :class:`Block` values. Each one is a dictionary containing ``id``,
            integer coordinates, and distance from the player's block
            position, and also offers ``block.name``, ``block.x``,
            ``block.y``, ``block.z``, and ``block.distance``.
        """

        return [Block(block) for block in self.call("scan_blocks", radius=radius)["blocks"]]

    def scan_entities(self, radius: float = 8.0) -> list[Entity]:
        """Return nearby entities, excluding the local player.

        The server clamps ``radius`` to the range 1 through 64.

        Args:
            radius: Distance used to inflate the player's search bounds.

        Returns:
            :class:`Entity` values. Each one is a dictionary containing
            runtime ID, namespaced type, position, distance, and display
            name, and also offers ``entity.name``, ``entity.x``,
            ``entity.y``, ``entity.z``, and ``entity.distance``. The local
            player is excluded.
        """

        return [Entity(entity) for entity in self.call("scan_entities", radius=radius)["entities"]]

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
        blocking mode, player state is polled and the key is let go early
        enough that the player's slide ends close to the requested distance.
        A single one-block step straight ahead is hopped over.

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
            MinecraftRemoteNavigationError: If something blocks the way and
                the player stops moving.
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

        deadline = time.monotonic() + (timeout if timeout is not None else max(2.0, estimate * 3.0 + 1.5))
        start_state = self.state()
        self._raise_if_paused(start_state)
        start_position = start_state["position"]
        poll_seconds = max(0.02, poll_seconds)
        heading = math.radians(float(start_state.get("yaw", 0.0)))
        sign = 1.0 if blocks >= 0 else -1.0
        unit = (-math.sin(heading) * sign, math.cos(heading) * sign)

        def along(state: dict[str, Any]) -> float:
            position = state["position"]
            return (float(position["x"]) - float(start_position["x"])) * unit[0] + (
                float(position["z"]) - float(start_position["z"])
            ) * unit[1]

        if distance <= 3.0 or (distance <= 8.0 and not (sprint and blocks >= 0)):
            # Short walks use key presses of an exact number of game ticks.
            try:
                return self._precise_walk(key, distance, along, deadline)
            finally:
                self._trace("walk_forward.cleanup", key=key, sprint=sprint)
                self._movement_cleanup()
        short = False
        first_goal = distance
        try:
            if sprint and blocks >= 0:
                self.key("sprint", True, blocking=False)
            self.key(key, True, blocking=False)
            result = start_state
            moved = 0.0
            samples: list[tuple[float, float]] = [(time.monotonic(), 0.0)]
            anchor_moved, anchor_time = 0.0, time.monotonic()
            measured_speed = 0.0
            latency = 0.03
            hopped = False
            while True:
                if time.monotonic() >= deadline:
                    raise MinecraftRemoteTimeoutError(
                        f"I only walked {moved:.1f} of {distance:g} blocks because it took too long. "
                        "Something may be in the way."
                    )
                time.sleep(poll_seconds)
                asked = time.monotonic()
                result = self.state()
                now = time.monotonic()
                latency = 0.5 * latency + 0.5 * (now - asked)
                self._raise_if_paused(result)
                moved = self._horizontal_distance(start_position, result["position"])
                samples.append((now, moved))
                while len(samples) > 2 and now - samples[1][0] >= 0.15:
                    samples.pop(0)
                if now - samples[0][0] > 0.04:
                    measured_speed = max(0.0, (moved - samples[0][1]) / (now - samples[0][0]))
                remaining = first_goal - moved
                slack = remaining - self._stop_lead(measured_speed, latency)
                if remaining <= tolerance or slack <= measured_speed * poll_seconds:
                    if slack > 0 and measured_speed > 0.5:
                        time.sleep(slack / measured_speed)
                    self.key(key, False, blocking=False)
                    if sprint:
                        self.key("sprint", False, blocking=False)
                    break
                if moved - anchor_moved >= 0.1:
                    anchor_moved, anchor_time = moved, now
                elif now - anchor_time >= 0.5:
                    obstacle, can_hop = self._obstacle_ahead(result, backward=blocks < 0)
                    if can_hop and not hopped:
                        self._trace("walk_forward.hop", position=result.get("position"), obstacle=obstacle)
                        hopped = True
                        self.key("jump", True, seconds=0.25, blocking=False)
                        anchor_time = now
                        continue
                    self._trace("walk_forward.blocked", position=result.get("position"), obstacle=obstacle)
                    raise MinecraftRemoteNavigationError(
                        f"I only walked {moved:.1f} of {distance:g} blocks. "
                        + (f"{short_name(obstacle)} is in the way." if obstacle else "Something is in the way.")
                    )
            result = self._wait_until_still(deadline=time.monotonic() + 0.8)
            if abs(distance - along(result)) > max(0.1, tolerance):
                result = self._precise_walk(key, distance, along, deadline, state=result, attempts=2)
            return result
        finally:
            self._trace("walk_forward.cleanup", key=key, sprint=sprint)
            self._movement_cleanup()

    def _wait_until_still(
        self,
        deadline: float,
        state: dict[str, Any] | None = None,
        slack: float = 0.0,
    ) -> dict[str, Any]:
        """Poll until the player stands still (or will slide less than ``slack``)."""

        previous = state
        previous_time = time.monotonic()
        while True:
            if previous is not None and time.monotonic() >= deadline:
                return previous
            if previous is not None:
                time.sleep(max(0.0, 0.05 - (time.monotonic() - previous_time)))
            asked = time.monotonic()
            current = self.state()
            self._raise_if_paused(current)
            if previous is not None:
                a, b = previous["position"], current["position"]
                step = math.hypot(float(a["x"]) - float(b["x"]), float(a["z"]) - float(b["z"]))
                ticks = max(1.0, (asked - previous_time) / 0.05)
                if abs(float(a["y"]) - float(b["y"])) < 1e-4 and (step < 1e-4 or step / ticks * 1.2 < slack):
                    return current
            previous, previous_time = current, asked

    # A tick of acceleration a moves the player a / (1 - 0.546) in all,
    # whenever it happens (the slide is linear), so a walk is a sum of
    # walking ticks and sneaking ticks.
    WALK_TICK_DISTANCE = 0.098 / (1.0 - 0.546)
    SNEAK_TICK_DISTANCE = WALK_TICK_DISTANCE * 0.3

    @classmethod
    def _pulse_ticks(cls, distance: float) -> tuple[int, int]:
        """Walking and sneaking ticks that add up to ``distance`` (> 0)."""

        walk = max(0, int((distance + 0.03) / cls.WALK_TICK_DISTANCE))
        rest = distance - walk * cls.WALK_TICK_DISTANCE
        sneak = max(0, round(rest / cls.SNEAK_TICK_DISTANCE))
        return walk, sneak

    def _pulse_blocked(self, key: str, seconds: float, along: Any, before: float) -> bool:
        """Watch a long key press; let go early when the player stops moving."""

        started = time.monotonic()
        anchor, anchor_time = before, started
        while time.monotonic() - started < seconds - 0.1:
            time.sleep(0.1)
            state = self.state()
            self._raise_if_paused(state)
            now = time.monotonic()
            moved = along(state)
            if abs(moved - anchor) >= 0.05:
                anchor, anchor_time = moved, now
            elif now - anchor_time >= 0.35:
                self.key(key, False)
                return True
        time.sleep(max(0.0, seconds - (time.monotonic() - started)))
        return False

    def _settled_state(self, deadline: float) -> dict[str, Any]:
        """The state once two reads 50 ms apart show the same position."""

        previous = self.state()
        self._raise_if_paused(previous)
        while True:
            time.sleep(0.05)
            current = self.state()
            self._raise_if_paused(current)
            a, b = previous["position"], current["position"]
            if (
                abs(float(a["x"]) - float(b["x"])) < 1e-4
                and abs(float(a["z"]) - float(b["z"])) < 1e-4
                and abs(float(a["y"]) - float(b["y"])) < 1e-4
            ) or time.monotonic() >= deadline:
                return current
            previous = current

    def _precise_walk(
        self,
        key: str,
        distance: float,
        along: Any,
        deadline: float,
        *,
        state: dict[str, Any] | None = None,
        attempts: int = 4,
    ) -> dict[str, Any]:
        """Walk ``distance`` along the start heading within a few hundredths of a block.

        One try holds the key for an exact number of walking ticks and then
        sneaking ticks (the mod lets go on time, so network delays do not
        matter), waits until the player stands still, and measures what is
        left. Usually one try is enough.
        """

        result = self.state() if state is None else state
        self._raise_if_paused(result)
        opposite = "back" if key == "forward" else "forward"
        hopped = False
        for _ in range(attempts):
            error = distance - along(result)
            if abs(error) <= 0.06:
                break
            if time.monotonic() >= deadline:
                if abs(error) <= 0.1:
                    break
                raise MinecraftRemoteTimeoutError(
                    f"I only walked {max(0.0, along(result)):.1f} of {distance:g} blocks because it took too long. "
                    "Something may be in the way."
                )
            walk, sneak = self._pulse_ticks(abs(error))
            if walk == 0 and sneak == 0:
                break
            expected = walk * self.WALK_TICK_DISTANCE + sneak * self.SNEAK_TICK_DISTANCE
            pulse_key = key if error > 0 else opposite
            before = along(result)
            self._trace("walk_forward.pulse", key=pulse_key, ticks=walk, sneak_ticks=sneak, error=round(error, 4))
            watched = walk > 8
            blocked = False
            if walk:
                self.key(pulse_key, True, seconds=walk * 0.05, blocking=False)
                if watched:
                    blocked = self._pulse_blocked(pulse_key, walk * 0.05, along, before)
            if blocked:
                pass  # pressed against something: find out what below
            elif sneak:
                # Sneaking ticks start once the walking ticks are over.
                time.sleep(0.08 if watched else walk * 0.05 + 0.08 if walk else 0.0)
                # Minecraft only slows the player one tick after the sneak key
                # goes down, so sneak has to be held a moment before walking.
                self.key("sneak", True, seconds=sneak * 0.05 + 0.4, blocking=False)
                time.sleep(0.12)
                self.key(pulse_key, True, seconds=sneak * 0.05, blocking=False)
                time.sleep(sneak * 0.05 + 0.2)  # the slide after sneaking is short
            else:
                time.sleep((0.0 if watched else walk * 0.05) + 0.36)  # the slide: about 7 ticks
            result = self._settled_state(min(deadline + 0.5, time.monotonic() + 1.0))
            progress = (along(result) - before) * (1.0 if error > 0 else -1.0)
            if progress < 0.5 * expected and abs(error) > 0.2:
                moved = max(0.0, along(result))
                obstacle, can_hop = self._obstacle_ahead(result, backward=pulse_key == "back")
                if can_hop and not hopped:
                    self._trace("walk_forward.hop", position=result.get("position"), obstacle=obstacle)
                    hopped = True
                    self.key("jump", True, seconds=0.25, blocking=False)
                    self.key(pulse_key, True, seconds=0.5, blocking=False)
                    time.sleep(0.5)
                    result = self._wait_until_still(deadline=time.monotonic() + 0.8)
                    continue
                self._trace("walk_forward.blocked", position=result.get("position"), obstacle=obstacle)
                raise MinecraftRemoteNavigationError(
                    f"I only walked {moved:.1f} of {distance:g} blocks. "
                    + (f"{short_name(obstacle)} is in the way." if obstacle else "Something is in the way.")
                )
        return result

    @staticmethod
    def _stop_lead(speed: float, latency: float) -> float:
        """How far the player still moves after we decide to let go of a key.

        Minecraft keeps ~1.2 ticks of walking speed as slide (ground friction
        0.546 per tick), plus the distance covered while the release travels
        to the game: half of the measured round trip. (Counting the whole
        round trip stopped walks up to a block early in the real game.)
        """

        per_tick = speed / 20.0
        return per_tick * 0.546 / (1.0 - 0.546) + speed * latency * 0.5

    def _obstacle_ahead(self, state: dict[str, Any], backward: bool = False) -> tuple[str | None, bool]:
        """Name the block in front of the player and say whether one hop clears it."""

        try:
            grid = self._navigation_grid(2, state, {"avoid_cliffs": False}, set(), [True])
        except MinecraftRemoteCommandError as error:
            if isinstance(error, MinecraftRemotePauseError):
                raise
            return None, False
        position = state["position"]
        yaw = math.radians(float(state.get("yaw", 0.0)) + (180.0 if backward else 0.0))
        here = grid.resolve_start(position)
        for reach in (0.5, 0.8, 1.1):
            ahead = (
                math.floor(float(position["x"]) - math.sin(yaw) * reach),
                here[1],
                math.floor(float(position["z"]) + math.cos(yaw) * reach),
            )
            if (ahead[0], ahead[2]) != (here[0], here[2]):
                break
        x, y, z = ahead
        feet, head = grid.info(ahead), grid.info((x, y + 1, z))
        obstacle = None
        for info in (feet, head):
            if info.collides and info.kind != "floor":
                obstacle = info.id
                break
        can_hop = (
            obstacle is not None
            and feet.kind == "solid"
            and grid.floor((x, y + 1, z)) is not None
            and not grid.info((here[0], here[1] + 2, here[2])).collides
        )
        return obstacle, can_hop

    def walk_to_block(
        self,
        x: int | Mapping[str, Any],
        y: int | None = None,
        z: int | None = None,
        stop_distance: float = 1.25,
        tolerance: float = 0.25,
        sprint: bool = False,
        timeout: float = 20.0,
        step_seconds: float = 0.35,
        blocking: bool = True,
        async_: bool = False,
        pathfinding: bool = True,
        scan_radius: int = 12,
        max_drop: int = 2,
        avoid_cliffs: bool = True,
        avoid_water: bool = True,
        avoid_hazards: bool = True,
        avoid_caves: bool = True,
        break_leaves: bool = True,
        dig_earth: bool = True,
        place_blocks: bool = True,
        can_break: Iterable[str] | None = None,
        scaffold_blocks: Iterable[str] | None = None,
    ) -> dict[str, Any]:
        """Walk smoothly toward a block, using safe local pathfinding by default.

        Blocking mode delegates to :meth:`navigate_to_block` unless
        ``pathfinding`` is false. The navigator scans nearby terrain, avoids
        unsafe drops, water, and hazards, prefers open terrain over cave-like
        covered routes, and replans when needed. Forward input stays held for
        the whole walk, so movement does not stop at corners.

        Non-blocking mode cannot observe or replan safely. It keeps the legacy
        behavior of aiming once and scheduling one estimated movement interval.

        Args:
            x: Target block X coordinate, or a :class:`Block` or
                :class:`Entity` to walk to instead of three numbers.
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
            avoid_cliffs: Keep a one-cell safety margin from drops deeper
                than three blocks and from drops into lava or fire.
            avoid_water: Treat water as blocked terrain.
            avoid_hazards: Avoid lava, fire, cactus, magma, and similar blocks.
            avoid_caves: Add a soft cost to routes under natural rock and
                to descending routes.
            break_leaves: Break leaves that are in the way when that is
                much shorter than walking around them.
            dig_earth: Dig through dirt, grass, mud, clay and snow blocks
                when that is much shorter, or the only way (never stone,
                ores, wood, or digging straight down).
            place_blocks: Put down cheap blocks from your inventory (dirt,
                cobblestone, ...) to climb a ledge, get out of a pit, or
                cross a gap, when that is much shorter or the only way.
            can_break: Advanced: exactly which blocks may be broken, such as
                ``["*_leaves", "dirt"]``. Replaces ``break_leaves`` and
                ``dig_earth``.
            scaffold_blocks: Advanced: which blocks may be placed, in the
                order they are used. Defaults to dirt, cobblestone,
                cobbled_deepslate, netherrack, stone, sandstone, and planks.

        Returns:
            The player state on arrival, with ``blocks_placed`` and
            ``blocks_broken`` (how many blocks the walk put down or broke).
            When the target is far above or below where the player could
            get, the walk ends at the closest reachable spot and
            ``result["navigation_note"]`` explains it, for example
            ``"target is 6 blocks below"``.

        Raises:
            MinecraftRemoteError: If the target is not approached before the
                deadline or a state/input command fails.
        """

        x, y, z = block_coordinates(x, y, z)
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
                **self._smart_walk_options(break_leaves, dig_earth, place_blocks, can_break, scaffold_blocks),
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
        x: int | Mapping[str, Any],
        y: int | None = None,
        z: int | None = None,
        stop_distance: float = 1.25,
        tolerance: float = 0.25,
        sprint: bool = False,
        timeout: float = 30.0,
        steering_seconds: float = 0.1,
        scan_radius: int = 12,
        max_drop: int = 2,
        avoid_cliffs: bool = True,
        avoid_water: bool = True,
        avoid_hazards: bool = True,
        avoid_caves: bool = True,
        cave_penalty: float = 4.0,
        waypoint_tolerance: float = 0.6,
        stuck_seconds: float = 1.5,
        break_leaves: bool = True,
        dig_earth: bool = True,
        place_blocks: bool = True,
        can_break: Iterable[str] | None = None,
        scaffold_blocks: Iterable[str] | None = None,
    ) -> dict[str, Any]:
        """Navigate smoothly using a local terrain map and A*.

        The helper reads nearby terrain with the mod's ``nav_scan`` command
        (real collision shapes, so slabs, paths, open doors and gates are
        understood) or, with older mods, with ``scan_blocks()`` and block
        names. A standing cell has solid support and room for the player.
        Routes move in eight directions, step or jump up one block, and
        descend no farther than ``max_drop``. Water and dangerous blocks are
        excluded by default. Cave avoidance is a soft cost for routes under
        natural rock.

        Forward stays held for the whole walk, including corners and new
        scans. The player steers toward a point a little ahead on the route,
        jumps where the route climbs, and lets go of the key early enough to
        stop at ``stop_distance``.

        Args:
            x: Target block X coordinate, or a :class:`Block` or
                :class:`Entity` to navigate to instead of three numbers.
            y: Target block Y coordinate. Route completion is horizontal, as
                with :meth:`walk_to_block`.
            z: Target block Z coordinate.
            stop_distance: Desired horizontal distance from the block center.
                When the target is a solid block nobody can stand on or in,
                such as a tree trunk, the walk ends next to it instead.
            tolerance: Additional distance accepted as complete.
            sprint: Hold sprint along the route.
            timeout: Maximum total navigation duration.
            steering_seconds: Interval between steering updates.
            scan_radius: Half-size of each terrain scan, clamped to ``2..16``.
            max_drop: Largest downward block transition. Zero refuses all
                downward steps.
            avoid_cliffs: Keep planned standing cells away from drops deeper
                than three blocks and drops into lava or fire.
            avoid_water: Treat water and bubble columns as blocked.
            avoid_hazards: Reject cells next to lava, fire, cactus, magma,
                powder snow, berry bushes, wither roses, and campfires.
            avoid_caves: Prefer cells without a natural rock roof and
                penalize descent below the current planning height.
            cave_penalty: Extra A* cost for a cell under natural rock.
            waypoint_tolerance: Kept for compatibility; steering now follows
                a look-ahead point instead of single waypoints.
            stuck_seconds: Time without progress along the route before the
                way ahead is marked blocked and a new route is planned. A
                player pressed against a wall is detected sooner.
            break_leaves: Break leaves in the way (about 0.3 s each) when
                that is much shorter than walking around, or the only way.
            dig_earth: Dig through dirt, grass, mud, clay and snow blocks the
                same way: a short tunnel through a bank, a step cut into a
                2-high ledge, or steps out of a pit. Never straight down, never
                next to water or lava, and never under something that is not
                natural ground cover. A shovel is used when you have one.
            place_blocks: Place cheap blocks from your inventory to get on:
                a step block before a 2-high ledge, a pillar out of a pit or
                up a wall (jump and place under yourself), or a bridge over a
                gap 1-3 blocks wide (fully placed before stepping onto it).
                Only used when it saves more than about 8 blocks of walking,
                or when there is no other way, and never with more blocks
                than you have.
            can_break: Advanced: exactly which blocks may be broken (names
                with ``*`` wildcards). Replaces ``break_leaves`` and
                ``dig_earth``; an empty list breaks nothing.
            scaffold_blocks: Advanced: which blocks may be placed, in the
                order they are used. Default: dirt, cobblestone,
                cobbled_deepslate, netherrack, stone, sandstone, ``*_planks``.
                Falling blocks such as sand and gravel are not used.

        Returns:
            The player state on arrival, with ``blocks_placed`` and
            ``blocks_broken`` (counts for this walk), and ``navigation_note`` added when
            the target is far above or below the end point.

        Raises:
            MinecraftRemoteNavigationError: If no safe route exists or the
                player gets stuck three times.
            MinecraftRemoteTimeoutError: If the navigation deadline expires.
            MinecraftRemotePauseError: If the Game Menu is opened while walking.
        """

        _ = waypoint_tolerance
        x, y, z = block_coordinates(x, y, z)
        scan_radius = max(2, min(16, int(scan_radius)))
        max_drop = max(0, int(max_drop))
        target: Node = (int(x), int(y), int(z))
        target_position = {"x": x + 0.5, "y": y + 0.5, "z": z + 0.5}
        where = f"({x}, {y}, {z})"
        goal = max(0.0, stop_distance)
        deadline = time.monotonic() + timeout
        options = {
            "max_drop": max_drop,
            "avoid_cliffs": avoid_cliffs,
            "avoid_water": avoid_water,
            "avoid_hazards": avoid_hazards,
            "avoid_caves": avoid_caves,
            "cave_penalty": max(0.0, cave_penalty),
        }
        rules = self._break_rules(break_leaves, dig_earth, can_break)
        scaffold_names: tuple[str, ...] = ()
        if place_blocks:
            scaffold_names = (
                (scaffold_blocks,) if isinstance(scaffold_blocks, str)
                else tuple(scaffold_blocks) if scaffold_blocks is not None
                else DEFAULT_SCAFFOLD_BLOCKS
            )
        blocked: set[Node] = set()
        stall_cells: list[Node] = []
        stuck_at: dict[Node, int] = {}
        last_outcome: str | None = None
        no_break: set[Node] = set()
        no_build: set[Node] = set()
        trusted: set[Node] = set()
        work = {"placed": 0, "broken": 0, "actions": 0, "failures": 0}
        # Arriving means being near the target's height too, when some way
        # (walking, digging or building) gets there.
        level = (target[1] - 1, target[1] + 2)  # until a scan shows whether it is a block
        level_route = False
        level_checked = False

        def on_level(state: dict[str, Any]) -> bool:
            feet = math.floor(float(state["position"]["y"]) + 1e-3)
            return feet <= level[1]  # below the target is fine: the note says so

        use_nav_scan = [True]
        held: dict[str, bool] = {}
        stalls = 0
        best_distance = math.inf
        best_at_last_stall = math.inf
        previous_endpoint_distance = math.inf
        unproductive_plans = 0
        grid: NavigationGrid | None = None
        self._trace(
            "navigation.started",
            target={"x": x, "y": y, "z": z},
            stop_distance=stop_distance + tolerance,
            scan_radius=scan_radius,
            break_rules=repr(rules),
            scaffold_blocks=scaffold_names,
            **options,
        )

        def finish(state: dict[str, Any], force: bool = False) -> dict[str, Any]:
            state = self._settle_arrival(state, target_position, goal, tolerance, held, grid, deadline)
            state = dict(self._with_navigation_note(state, target, force=force))
            state["blocks_placed"] = work["placed"]
            state["blocks_broken"] = work["broken"]
            return state

        try:
            result = self.state()
            while time.monotonic() < deadline:
                self._raise_if_paused(result)
                distance = self._horizontal_distance(result["position"], target_position)
                best_distance = min(best_distance, distance)
                if distance <= goal + tolerance and (on_level(result) or (level_checked and not level_route)):
                    self._trace("navigation.completed", distance=distance, reason="within_distance")
                    return finish(result)

                planning_started = time.monotonic()
                facts = self._walk_inventory(scaffold_names, rules)
                grid_rules = rules
                if rules is not None and facts["shovel_speed"] > 1.0:
                    grid_rules = BreakRules(rules.leaves, rules.earth, rules.custom, facts["shovel_speed"])
                grid_options = dict(
                    options,
                    breaking=grid_rules,
                    scaffold=facts["scaffold"],
                    no_break=no_break,
                    no_build=no_build,
                    trusted=trusted,
                )
                grid = self._navigation_grid(scan_radius, result, grid_options, blocked, use_nav_scan)
                start = grid.resolve_start(result["position"])
                # Standing height at the target: on top of it when it is a block.
                if grid.contains(target):
                    block = grid.info(target)
                    # Beside an air cell: at its height (or one lower, on a
                    # slab). A block may also be one under the surface.
                    if block.collides and not block.fluid:
                        level = (target[1], target[1] + 2)
                    else:
                        level = (target[1] - 1, target[1])
                plan, level_route = self._plan_route(grid, start, target, stop_distance, level)
                level_checked = True
                if plan is not None:
                    goal = plan.goal_distance
                self._trace(
                    "navigation.plan",
                    start=start,
                    target=target,
                    collision_data=grid.uses_collision_data,
                    planning_duration=round(time.monotonic() - planning_started, 6),
                    reaches_target=plan is not None and plan.reaches_target,
                    endpoint_distance=None if plan is None else round(plan.endpoint_distance, 4),
                    waypoints=None if plan is None else plan.path,
                    scaffold=facts["scaffold"],
                    action=None if plan is None or plan.first_action() is None else repr(plan.first_action()),
                    level_route=level_route,
                )
                if distance <= goal + tolerance and (on_level(result) or not level_route):
                    return finish(result)

                if plan is None or not plan.reaches_target:
                    endpoint = start if plan is None else plan.nodes[-1]
                    endpoint_distance = horizontal_distance(endpoint, target)
                    if endpoint_distance >= previous_endpoint_distance - 0.25 and last_outcome in (None, "replan"):
                        unproductive_plans += 1  # walked a route to its end and got no closer
                    else:
                        unproductive_plans = 0
                    previous_endpoint_distance = min(previous_endpoint_distance, endpoint_distance)
                    stuck_here = plan is None or endpoint_distance >= horizontal_distance(start, target) - 0.75
                    if stuck_here and (grid.breaking is not None or grid.scaffold > 0):
                        # A dead end for this plan: another kind of route
                        # (with or without breaking and building) may still
                        # go on from here. Placing blocks must never make a
                        # walk fail that works without it.
                        other = self._other_plan(grid, start, target, stop_distance, plan)
                        if other is not None:
                            plan = other
                            stuck_here = False
                            if not plan.reaches_target:
                                endpoint_distance = plan.endpoint_distance
                                previous_endpoint_distance = min(previous_endpoint_distance, endpoint_distance)
                    no_progress = stuck_here or (
                        plan is not None and not plan.reaches_target and unproductive_plans >= 2
                    )
                    if no_progress and stall_cells and stalls < 3:
                        # Marking where the player got stuck left no way on:
                        # it may only have been a bad approach, so try again.
                        self._trace("navigation.retry_stalled_cells", cells=list(stall_cells))
                        blocked.difference_update(stall_cells)
                        stall_cells.clear()
                        continue
                    if no_progress:
                        floor_y = math.floor(float(result["position"]["y"]) + 1e-3)
                        if abs(y - floor_y) >= 2 and distance <= goal + tolerance + 2.5:
                            self._trace("navigation.completed", distance=distance, reason="closest_reachable")
                            return finish(result, force=True)
                        reason = grid.describe_obstacle(endpoint, target)
                        hint = self._build_hint(grid, start, target, stop_distance, facts["scaffold"], scaffold_names)
                        self._trace("navigation.no_route", start=start, target=target, reason=reason, hint=hint)
                        raise MinecraftRemoteNavigationError(
                            f"I could not find a safe way to walk to {where}. "
                            + (
                                f"The way is blocked by {reason.replace('minecraft:', '')}. "
                                if reason
                                else "It may be too far away, behind a wall, or across a cliff. "
                            )
                            + hint
                            + "Try walking closer yourself first."
                        )

                first = plan.first_action()
                if first is not None:
                    index, action = first
                    result, outcome, stuck_cell = self._navigation_action(
                        plan,
                        index,
                        action,
                        grid=grid,
                        state=result,
                        held=held,
                        deadline=deadline,
                        steering_seconds=max(0.02, steering_seconds),
                        stuck_seconds=max(0.4, stuck_seconds),
                        rules=rules,
                        scaffold_names=scaffold_names,
                        facts=facts,
                        work=work,
                    )
                    if outcome == "acted":
                        trusted.update(action.trusted)
                        continue
                    if outcome == "action_failed":
                        if action.kind == "break":
                            no_break.update(action.cells)
                        else:
                            no_build.add(plan.nodes[index - 1])
                            no_build.add(action.stand)
                        if work["failures"] >= 3:
                            raise MinecraftRemoteNavigationError(
                                f"I tried to {'break' if action.kind == 'break' else 'build'} a way to {where}, "
                                f"but it did not work. {work['last_failure']} Walk around it and try again."
                            )
                        continue
                elif level_route:
                    # The route passes close to the target at another height
                    # (over a wall, say): follow it to its end, then look again.
                    end = plan.nodes[-1]
                    result, outcome, stuck_cell = self._follow_navigation_path(
                        plan,
                        {"x": end[0] + 0.5, "y": float(end[1]), "z": end[2] + 0.5},
                        accepted_distance=0.35,
                        stop_distance=0.0,
                        tolerance=0.3,
                        sprint=sprint,
                        steering_seconds=max(0.02, steering_seconds),
                        stuck_seconds=max(0.4, stuck_seconds),
                        deadline=deadline,
                        state=result,
                        held=held,
                        grid=grid,
                    )
                    if outcome == "arrived":
                        outcome = "replan"
                else:
                    result, outcome, stuck_cell = self._follow_navigation_path(
                        plan,
                        target_position,
                        accepted_distance=goal + tolerance,
                        stop_distance=goal,
                        tolerance=tolerance,
                        sprint=sprint,
                        steering_seconds=max(0.02, steering_seconds),
                        stuck_seconds=max(0.4, stuck_seconds),
                        deadline=deadline,
                        state=result,
                        held=held,
                        grid=grid,
                    )
                last_outcome = outcome
                if outcome == "arrived":
                    self._trace("navigation.completed", reason="target_reached")
                    return finish(result)
                if outcome == "stalled":
                    distance = self._horizontal_distance(result["position"], target_position)
                    if best_distance < best_at_last_stall - 3.0:
                        stalls = 0
                    best_at_last_stall = min(best_distance, distance)
                    stalls += 1
                    step_up = False
                    if stuck_cell is not None and stuck_cell not in blocked:
                        # A missed jump onto a step is tried once more from
                        # the middle of the block; anything else is avoided.
                        stuck_at[stuck_cell] = stuck_at.get(stuck_cell, 0) + 1
                        step_up = stuck_cell[1] > math.floor(float(result["position"]["y"]) + 1e-6)
                        if stuck_at[stuck_cell] >= 2 or not step_up:
                            blocked.add(stuck_cell)
                            stall_cells.append(stuck_cell)
                    self._trace("navigation.stalled", cell=stuck_cell, stalls=stalls)
                    previous_endpoint_distance = math.inf  # what is reachable has changed
                    if stalls >= 3:
                        name = self._blocker_name(grid, stuck_cell)
                        raise MinecraftRemoteNavigationError(
                            f"I got stuck on the way to {where}, blocked by {name.replace('minecraft:', '')}. "
                            "Walk around it and try again."
                        )
                    # Pressed into a corner or the side of a step: start again
                    # from the middle of the block the player stands on.
                    spot = result["position"]
                    off_center = max(abs(float(spot["x"]) % 1.0 - 0.5), abs(float(spot["z"]) % 1.0 - 0.5))
                    if off_center <= 0.25 and not step_up:
                        continue  # already in the middle: just go another way
                    self.release_all()
                    for key in ("forward", "sprint", "jump", "sneak"):
                        held[key] = False
                    result = self._wait_until_still(deadline=min(deadline, time.monotonic() + 1.0))
                    if grid is not None and result.get("on_ground", True):
                        spot = result["position"]
                        here = grid.resolve_start(spot)
                        # Prefer the route's own block when the player hangs
                        # over its edge (after overshooting a step, say).
                        near = [
                            node for node in (plan.nodes if plan is not None else ())
                            if abs(node[1] - float(spot["y"])) < 0.6
                            and math.hypot(node[0] + 0.5 - float(spot["x"]), node[2] + 0.5 - float(spot["z"])) < 0.85
                        ]
                        if near:
                            here = min(near, key=lambda node: math.hypot(
                                node[0] + 0.5 - float(spot["x"]), node[2] + 0.5 - float(spot["z"])))
                        try:
                            self._center_on(here, 0.15, deadline)
                        except MinecraftRemoteNavigationError:
                            pass
                        result = self.state()
                else:
                    self._trace("navigation.replanning", reason=outcome, position=result.get("position"))
                    if outcome == "deviated" and grid is not None and result.get("on_ground", True):
                        # Off the route and hanging over an edge: sneak back
                        # onto the middle of the block first (sneaking cannot
                        # fall off), so the next turn does not walk off it.
                        spot = result["position"]
                        here = grid.resolve_start(spot)
                        off = math.hypot(here[0] + 0.5 - float(spot["x"]), here[2] + 0.5 - float(spot["z"]))
                        if off > 0.45 and grid.contains(here) and not grid.standable(here, virtual=False):
                            self.release_all()
                            for key in ("forward", "sprint", "jump", "sneak"):
                                held[key] = False
                            try:
                                self._center_on(here, 0.15, deadline)
                            except MinecraftRemoteNavigationError:
                                pass
                            result = self.state()

            final_state = self.state()
            self._raise_if_paused(final_state)
            final_distance = self._horizontal_distance(final_state["position"], target_position)
            self._trace("navigation.timeout", distance=final_distance, target=target)
            raise MinecraftRemoteTimeoutError(
                f"I stopped {final_distance:.1f} blocks away from {where} because it took too long. "
                "Something may be in the way."
            )
        finally:
            self._trace("navigation.finished", blocks_placed=work["placed"], blocks_broken=work["broken"])
            self._movement_cleanup()

    # --- smart walking: breaking and building on the way -------------------------
    @staticmethod
    def _smart_walk_options(
        break_leaves: bool,
        dig_earth: bool,
        place_blocks: bool,
        can_break: Iterable[str] | None,
        scaffold_blocks: Iterable[str] | None,
    ) -> dict[str, Any]:
        """The breaking and building options that differ from the defaults."""

        options: dict[str, Any] = {}
        if not break_leaves:
            options["break_leaves"] = False
        if not dig_earth:
            options["dig_earth"] = False
        if not place_blocks:
            options["place_blocks"] = False
        if can_break is not None:
            options["can_break"] = can_break
        if scaffold_blocks is not None:
            options["scaffold_blocks"] = scaffold_blocks
        return options

    @staticmethod
    def _break_rules(break_leaves: bool, dig_earth: bool, can_break: Iterable[str] | None) -> BreakRules | None:
        if can_break is not None:
            names = [can_break] if isinstance(can_break, str) else list(can_break)
            return BreakRules(custom=name_matcher(names)) if names else None
        if not break_leaves and not dig_earth:
            return None
        return BreakRules(leaves=break_leaves, earth=dig_earth)

    def _walk_inventory(self, scaffold_names: tuple[str, ...], rules: BreakRules | None) -> dict[str, Any]:
        """Scaffold blocks and the best shovel, from one inventory() call."""

        facts: dict[str, Any] = {"scaffold": 0, "shovel_speed": 1.0, "shovel_slot": None, "selected": None}
        if not scaffold_names and (rules is None or not (rules.earth or rules.custom)):
            return facts
        try:
            inventory = self.inventory()
        except MinecraftRemotePauseError:
            raise
        except MinecraftRemoteError as error:
            self._trace("navigation.inventory_unavailable", error=repr(error))
            return facts
        facts["selected"] = inventory.get("selected_hotbar")
        slots = [
            slot for slot in inventory.get("slots", [])
            if not slot.get("empty") and 0 <= int(slot.get("slot", -1)) <= 35
        ]
        if scaffold_names:
            matches = self._scaffold_matcher(scaffold_names)
            facts["scaffold"] = sum(int(slot.get("count", 0)) for slot in slots if matches(slot.get("item")))
        shovels = [slot for slot in slots if str(slot.get("item", "")).endswith("_shovel")]
        if shovels:
            shovels.sort(key=lambda slot: (tool_rank(str(slot["item"])), int(slot["slot"]) > 8))
            best = shovels[0]
            material = short_name(str(best["item"])).split("_")[0]
            facts["shovel_speed"] = float(SHOVEL_SPEEDS.get(material, 1.0))
            facts["shovel_slot"] = int(best["slot"])
        return facts

    def _plan_route(
        self,
        grid: NavigationGrid,
        start: Node,
        target: Node,
        stop_distance: float,
        level: tuple[int, int] | None = None,
    ) -> tuple[NavigationPlan | None, bool]:
        """Plan a plain walk first; break or build only when walking does not
        get there within a generous detour (kids' worlds should not get
        holes). A partial route (target beyond the scan) is a plain one
        whenever walking makes progress.

        Also returns True when the route had to be planned to the target's
        height (the plain route ended on top of something above it).
        """

        can_work = grid.breaking is not None or grid.scaffold > 0
        here = horizontal_distance(start, target)

        def plan(work: bool, at_level: bool = False) -> NavigationPlan | None:
            levels = level if at_level else None
            if work:
                return plan_path(grid, start, target, stop_distance, level=levels)
            saved = grid.breaking, grid.scaffold
            grid.breaking, grid.scaffold = None, 0
            try:
                return plan_path(grid, start, target, stop_distance, level=levels)
            finally:
                grid.breaking, grid.scaffold = saved

        def on_level(candidate: NavigationPlan) -> bool:
            # Only ending too high counts: climbing or building up to a
            # target above (a tree top, say) is not worth it; the note says so.
            return level is None or candidate.nodes[-1][1] <= level[1]

        def fine_walk(candidate: NavigationPlan | None) -> bool:
            return (
                candidate is not None
                and candidate.reaches_target
                and (not can_work or self._route_length(candidate) <= 3.0 * here + 20.0)
            )

        plain = plan(False)
        if fine_walk(plain) and on_level(plain):  # type: ignore[arg-type]
            return plain, False
        if plain is not None and plain.reaches_target and level is not None and not on_level(plain):
            down = plan(False, at_level=True)
            if fine_walk(down):
                return down, True
        if not can_work:
            return plain, False
        if plain is not None and not plain.reaches_target and plain.endpoint_distance < here - 0.75:
            return plain, False  # walking gets closer: look again from there
        full = plan(True)
        if full is not None and full.reaches_target and not on_level(full):
            down = plan(True, at_level=True)
            if down is not None and down.reaches_target:
                return down, True
        if full is None or (not full.reaches_target and full.endpoint_distance >= here - 0.75):
            return plain, False
        if plain is not None and plain.reaches_target and not full.reaches_target:
            return plain, False
        return full, False

    @staticmethod
    def _route_length(plan: NavigationPlan) -> float:
        return sum(
            math.dist((a[0], a[2]), (b[0], b[2])) for a, b in zip(plan.nodes, plan.nodes[1:])
        )

    def _other_plan(
        self,
        grid: NavigationGrid,
        start: Node,
        target: Node,
        stop_distance: float,
        plan: NavigationPlan | None,
    ) -> NavigationPlan | None:
        """When ``plan`` gets nowhere: the plan with breaking and building, or
        the plain one, whichever makes progress (closest to the target)."""

        here = horizontal_distance(start, target)
        candidates = [plan_path(grid, start, target, stop_distance)]
        saved = grid.breaking, grid.scaffold
        grid.breaking, grid.scaffold = None, 0
        try:
            candidates.append(plan_path(grid, start, target, stop_distance))
        finally:
            grid.breaking, grid.scaffold = saved
        useful = [
            candidate for candidate in candidates
            if candidate is not None
            and candidate is not plan
            and (candidate.reaches_target or candidate.endpoint_distance < here - 0.75)
            and (plan is None or candidate.nodes != plan.nodes)
        ]
        if not useful:
            return None
        best = min(useful, key=lambda candidate: (not candidate.reaches_target, candidate.endpoint_distance))
        self._trace("navigation.other_plan", endpoint_distance=best.endpoint_distance, action=repr(best.first_action()))
        return best

    def _plan_partial(
        self,
        grid: NavigationGrid,
        start: Node,
        target: Node,
        stop_distance: float,
        plan: NavigationPlan | None,
    ) -> NavigationPlan | None:
        if plan is None or plan.reaches_target or plan.first_action() is None:
            return plan
        saved = grid.breaking, grid.scaffold
        grid.breaking, grid.scaffold = None, 0
        try:
            plain = plan_path(grid, start, target, stop_distance)
        finally:
            grid.breaking, grid.scaffold = saved
        here = horizontal_distance(start, target)
        if (
            plain is not None
            and plain.endpoint_distance <= plan.endpoint_distance + 4.0
            and plain.endpoint_distance < here - 2.0
        ):
            return plain  # walking gets about as far: build or dig later, if at all
        return plan

    @staticmethod
    def _build_hint(
        grid: NavigationGrid,
        start: Node,
        target: Node,
        stop_distance: float,
        have: int,
        scaffold_names: tuple[str, ...],
    ) -> str:
        """Say so when blocks would have made a way, but only when that is
        the reason: the player has none, or fewer than the way needs."""

        if not scaffold_names:
            return ""
        saved = grid.scaffold
        grid.scaffold = 64
        try:
            plan = plan_path(grid, start, target, stop_distance)
        finally:
            grid.scaffold = saved
        if plan is None or plan.blocks_to_place == 0:
            return ""
        if not plan.reaches_target and plan.endpoint_distance > horizontal_distance(start, target) - 3.0:
            return ""
        need = plan.blocks_to_place
        if 0 < have and need <= have:
            return ""  # enough blocks: building is not what went wrong
        amount = "a few blocks" if need <= 4 else f"{need} blocks"
        if have <= 0:
            if tuple(scaffold_names) == DEFAULT_SCAFFOLD_BLOCKS:
                what = "dirt or cobblestone"
            else:
                what = " or ".join(short_name(name) for name in scaffold_names[:2])
            return f"I could build a way with {amount}, but you have no {what} to place. "
        return f"I could build a way with {_blocks(need)}, but you only have {have}. "

    def _navigation_action(
        self,
        plan: NavigationPlan,
        index: int,
        action: NavAction,
        *,
        grid: NavigationGrid,
        state: dict[str, Any],
        held: dict[str, bool],
        deadline: float,
        steering_seconds: float,
        stuck_seconds: float,
        rules: BreakRules | None,
        scaffold_names: tuple[str, ...],
        facts: dict[str, Any],
        work: dict[str, Any],
    ) -> tuple[dict[str, Any], str, Node | None]:
        """Walk to where the work happens, stop, break or build, and report.

        Returns the latest state and ``"acted"``, ``"action_failed"``, or a
        follower outcome when the player did not get there.
        """

        stand = action.stand
        sx, sz = stand[0] + 0.5, stand[2] + 0.5
        first_cell = action.cells[0]
        ux, uz = first_cell[0] - stand[0], first_cell[2] - stand[2]
        if action.kind in ("bridge", "step_block") and (ux or uz):
            # Stand a little back from the edge of the gap.
            length = math.hypot(ux, uz)
            sx, sz = sx - 0.2 * ux / length, sz - 0.2 * uz / length
        # The edge of a deep drop: walk to the cell before it, then the last
        # block slowly (the end of a walk slides too far for an edge).
        from_edge = (
            action.kind == "landing"
            and index > 0
            and plan.nodes[index - 1] != stand
            and not grid.standable(stand, virtual=False)
        )
        walk_to = plan.nodes[index - 1] if from_edge else stand
        if from_edge:
            sx, sz = walk_to[0] + 0.5, walk_to[2] + 0.5
        point = {"x": sx, "y": float(walk_to[1]), "z": sz}
        position = state["position"]
        here = grid.resolve_start(position)
        result = state
        self._trace("navigation.action", kind=action.kind, stand=stand, cells=action.cells)
        if held.get("sprint"):
            self._stop_sprinting(held)
        if here != walk_to or self._horizontal_distance(position, point) > 0.45:
            nodes = list(plan.nodes[:index])
            floors = list(plan.floors[:index])
            jumps = list(plan.jumps[:index])
            if not nodes or nodes[-1] != walk_to:
                nodes.append(walk_to)
                floors.append(grid.floor(walk_to, virtual=False) or float(walk_to[1]))
                jumps.append(False)
            approach = NavigationPlan(
                path=smooth_path(grid, nodes, floors),
                reaches_target=True,
                endpoint_distance=0.0,
                nodes=tuple(nodes),
                floors=tuple(floors),
                jumps=tuple(jumps),
                goal_distance=0.0,
            )
            result, outcome, cell = self._follow_navigation_path(
                approach,
                point,
                accepted_distance=0.3,
                stop_distance=0.0,
                creep=1.6 if action.kind in ("careful_drop", "landing") else 0.0,
                tolerance=0.3,
                sprint=False,
                steering_seconds=steering_seconds,
                stuck_seconds=stuck_seconds,
                deadline=deadline,
                state=result,
                held=held,
                grid=grid,
            )
            if outcome != "arrived":
                return result, outcome, cell
        self.release_all()
        for key in ("forward", "sprint", "jump", "sneak"):
            held[key] = False
        result = self._wait_until_still(deadline=min(deadline, time.monotonic() + 1.5), slack=0.005)
        try:
            if grid.resolve_start(result["position"]) != walk_to:
                raise _NavigationActionFailed("I could not stop at the right spot.")
            if action.kind == "break":
                result = self._break_on_the_way(action, rules, facts, work, deadline)
            elif action.kind == "careful_drop":
                result = self._careful_drop(action, grid, deadline)
            else:
                result = self._build_on_the_way(action, scaffold_names, facts, work, deadline)
        except _NavigationActionFailed as failure:
            work["failures"] += 1
            work["last_failure"] = str(failure)
            self._trace("navigation.action_failed", kind=action.kind, reason=str(failure))
            self.release_all()
            return self.state(), "action_failed", None
        work["actions"] += 1
        return result, "acted", None

    def _stop_sprinting(self, held: dict[str, bool]) -> None:
        """Let go of sprint; a one-tick sneak ends the sprint Minecraft keeps going."""

        self._hold_key(held, "sprint", False)
        self.key("sneak", True, seconds=0.06, blocking=False)

    def _select_slot(self, slot: int, selected: int | None) -> int:
        """Bring an inventory slot into the hand without changing other hotbar slots.

        An item further back is swapped into an empty hotbar slot (or the
        last one that is not in use). Returns the hotbar slot now selected.
        """

        if 0 <= slot <= 8:
            self.select_hotbar(slot)
            return slot
        inventory = self.inventory()
        used = {
            int(entry["slot"]) for entry in inventory.get("slots", [])
            if not entry.get("empty") and 0 <= int(entry.get("slot", -1)) <= 8
        }
        free = [number for number in range(9) if number not in used and number != selected]
        hotbar = free[0] if free else (8 if selected != 8 else 7)
        self.click_slot(slot, button=hotbar, click_type="swap")
        self.select_hotbar(hotbar)
        return hotbar

    @staticmethod
    def _scaffold_matcher(scaffold_names: tuple[str, ...]) -> Any:
        """Match scaffold items; blocks that fall (sand, gravel, powder) never count."""

        matches = name_matcher(list(scaffold_names))
        return lambda item: (
            matches(item) and item not in FALLING_IDS and not str(item).endswith("_concrete_powder")
        )

    def _hold_scaffold(self, scaffold_names: tuple[str, ...], selected: int | None) -> bool:
        inventory = self.inventory()
        matches = self._scaffold_matcher(scaffold_names)
        order = [name_matcher(name) for name in scaffold_names]
        slots = [
            slot for slot in inventory.get("slots", [])
            if not slot.get("empty") and 0 <= int(slot.get("slot", -1)) <= 35 and matches(slot.get("item"))
        ]
        if not slots:
            return False

        def preference(slot: Mapping[str, Any]) -> tuple[int, bool]:
            item = slot.get("item")
            rank = next((number for number, test in enumerate(order) if test(item)), len(order))
            return rank, int(slot["slot"]) > 8

        slots.sort(key=preference)
        self._select_slot(int(slots[0]["slot"]), selected)
        return True

    def _restore_hotbar(self, selected: int | None) -> None:
        if selected is None:
            return
        try:
            current = self.state()
            if current.get("selected_hotbar") != selected:
                self.select_hotbar(int(selected))
        except MinecraftRemotePauseError:
            if sys.exc_info()[0] is None:
                raise

    def _break_on_the_way(
        self,
        action: NavAction,
        rules: BreakRules | None,
        facts: dict[str, Any],
        work: dict[str, Any],
        deadline: float,
    ) -> dict[str, Any]:
        if rules is None:
            raise _NavigationActionFailed("Breaking blocks is switched off.")
        selected = self.state().get("selected_hotbar")
        changed = False
        try:
            for cell in action.cells:
                state = self.state()
                self._raise_if_paused(state)
                try:
                    block_id = str(self.call("block_at", x=cell[0], y=cell[1], z=cell[2]).get("id") or "")
                except MinecraftRemotePauseError:
                    raise
                except MinecraftRemoteError:
                    block_id = ""
                if block_id in ("", "minecraft:air", "minecraft:cave_air", "minecraft:void_air"):
                    if block_id:
                        continue
                    raise _NavigationActionFailed("I could not check which block is in the way.")
                if not rules.allows(block_id):
                    raise _NavigationActionFailed(
                        f"{short_name(block_id)} at {cell[0]}, {cell[1]}, {cell[2]} is not a block I may break."
                    )
                if facts.get("shovel_slot") is not None and block_id in EARTH_IDS and not changed:
                    self._select_slot(int(facts["shovel_slot"]), selected)
                    facts["shovel_slot"] = int(self.state().get("selected_hotbar", 0))
                    changed = True
                seconds = breaking_seconds(block_id, float(facts.get("shovel_speed", 1.0)))
                try:
                    self.mine_block(*cell, timeout=max(3.0, min(deadline - time.monotonic(), seconds * 4 + 2.0)))
                except (MinecraftRemoteTargetError, MinecraftRemoteTimeoutError) as error:
                    raise _NavigationActionFailed(str(error)) from None
                work["broken"] += 1
            return self.state()
        finally:
            if changed:
                self._restore_hotbar(selected)

    def _build_on_the_way(
        self,
        action: NavAction,
        scaffold_names: tuple[str, ...],
        facts: dict[str, Any],
        work: dict[str, Any],
        deadline: float,
    ) -> dict[str, Any]:
        if not scaffold_names:
            raise _NavigationActionFailed("Placing blocks is switched off.")
        state = self.state()
        self._raise_if_paused(state)
        selected = state.get("selected_hotbar")
        if not self._hold_scaffold(scaffold_names, selected):
            raise _NavigationActionFailed("You have no blocks left to build with.")
        try:
            if action.kind in ("pillar", "step_block", "landing"):
                self._center_on(action.stand, 0.12 if action.kind == "step_block" else 0.2, deadline)
            for cell in action.cells:
                if action.kind == "pillar":
                    self._pillar_once(cell, scaffold_names, selected, work, deadline)
                else:
                    self._place_on_the_way(cell, scaffold_names, selected, work)
            return self._wait_until_still(deadline=min(deadline, time.monotonic() + 1.0))
        finally:
            self._restore_hotbar(selected)

    def _place_on_the_way(
        self,
        cell: Node,
        scaffold_names: tuple[str, ...],
        selected: int | None,
        work: dict[str, Any],
    ) -> bool:
        """Place one scaffold block; True when it is there now."""

        self._raise_if_paused(self.state())
        for _ in range(2):
            outcome = self.call("place_block", x=cell[0], y=cell[1], z=cell[2])
            if outcome.get("placed"):
                work["placed"] += 1
                return True
            reason = outcome.get("reason")
            if reason == "not_holding_block" and self._hold_scaffold(scaffold_names, selected):
                continue
            break
        raise _NavigationActionFailed(self._place_failure(outcome, cell))

    def _careful_drop(self, action: NavAction, grid: NavigationGrid, deadline: float) -> dict[str, Any]:
        """Step off an edge slowly onto a narrow landing below.

        Walking off at full speed carries the player past a one-block
        landing and down the next drop, so: stand still close to the edge,
        then take one tiny step so the fall starts with almost no speed.
        """

        landing = action.cells[0]
        stand = action.stand
        ux, uz = landing[0] - stand[0], landing[2] - stand[2]
        self._center_on(stand, 0.15, deadline)
        yaw = math.degrees(math.atan2(-ux, uz))
        state = self.set_look(yaw, 0.0, seconds=0.12)
        self._raise_if_paused(state)
        origin = state["position"]

        def along(current: dict[str, Any]) -> float:
            spot = current["position"]
            return (float(spot["x"]) - stand[0] - 0.5) * ux + (float(spot["z"]) - stand[2] - 0.5) * uz

        # The edge is 0.8 from the middle of the block (half a block plus
        # half the player's width); stop just before it.
        edge = 0.72 - along(state)
        if edge > 0.05:
            state = self._precise_walk("forward", edge, along, min(deadline, time.monotonic() + 3.0), state=state, attempts=3)
        start_y = float(origin["y"])
        for ticks in (1, 1, 2):
            self.key("forward", True, seconds=ticks * 0.05)
            time.sleep(ticks * 0.05 + 0.02)
            state = self.state()
            self._raise_if_paused(state)
            if float(state["position"]["y"]) < start_y - 0.05 or not state.get("on_ground", True):
                break
        state = self._wait_until_still(deadline=min(deadline, time.monotonic() + 2.0))
        if grid.resolve_start(state["position"])[1] >= stand[1]:
            raise _NavigationActionFailed("I could not step down from the edge.")
        return state

    def _center_on(self, cell: Node, max_offset: float, deadline: float) -> None:
        """Move to the middle of a cell, sneaking, when the player is off by more than ``max_offset``."""

        state = self._wait_until_still(deadline=min(deadline, time.monotonic() + 0.8))
        position = state["position"]
        dx = cell[0] + 0.5 - float(position["x"])
        dz = cell[2] + 0.5 - float(position["z"])
        offset = math.hypot(dx, dz)
        if offset <= max_offset:
            return
        yaw = math.degrees(math.atan2(-dx, dz))
        state = self.set_look(yaw, 0.0, seconds=0.15)
        self._raise_if_paused(state)
        origin = state["position"]
        unit = (dx / offset, dz / offset)

        def along(current: dict[str, Any]) -> float:
            spot = current["position"]
            return (float(spot["x"]) - float(origin["x"])) * unit[0] + (float(spot["z"]) - float(origin["z"])) * unit[1]

        self._precise_walk("forward", offset, along, min(deadline, time.monotonic() + 3.0), state=state, attempts=3)

    def _pillar_once(
        self,
        cell: Node,
        scaffold_names: tuple[str, ...],
        selected: int | None,
        work: dict[str, Any],
        deadline: float,
    ) -> None:
        """Jump and put a block into the cell the feet just left."""

        base = cell[1]
        for _ in range(3):
            state = self._wait_until_still(deadline=min(deadline, time.monotonic() + 1.0))
            if float(state["position"]["y"]) >= base + 1.0 - 1e-3:
                return  # already standing on it
            turn = max(0.0, float(self.place_seconds)) * 0.7
            if turn > 0 and float(state.get("pitch", 0.0)) < 80.0:
                # Look down at the spot first, like a player building a pillar.
                self.set_look(float(state["yaw"]), 88.0, seconds=turn)
            if self._mod_jump_places:
                # The mod watches every game tick itself. Asking from here
                # for the right moment is too slow when the game draws slowly.
                try:
                    outcome = self.call("jump_place", x=cell[0], y=cell[1], z=cell[2])
                except MinecraftRemoteCommandError as error:
                    if error.code != "mod_too_old":
                        raise
                    self._mod_jump_places = False
                else:
                    reason = outcome.get("reason")
                    if outcome.get("placed"):
                        work["placed"] += 1
                        self._wait_until_still(deadline=min(deadline, time.monotonic() + 1.0))
                        return
                    if reason == "occupied":
                        return
                    if reason == "not_holding_block" and self._hold_scaffold(scaffold_names, selected):
                        continue
                    if reason in ("no_jump", "blocked"):
                        continue  # try the jump again
                    raise _NavigationActionFailed(self._place_failure(outcome, cell))
            self.key("jump", True, seconds=0.15, blocking=False)
            jumped = time.monotonic()
            while time.monotonic() - jumped < 1.0:
                state = self.state()
                self._raise_if_paused(state)
                height = float(state["position"]["y"])
                if height >= base + 1.0 - 1e-3:
                    outcome = self.call("place_block", x=cell[0], y=cell[1], z=cell[2])
                    if outcome.get("placed"):
                        work["placed"] += 1
                        self._wait_until_still(deadline=min(deadline, time.monotonic() + 1.0))
                        return
                    reason = outcome.get("reason")
                    if reason == "blocked":
                        continue  # still inside the cell for a moment
                    if reason == "not_holding_block" and self._hold_scaffold(scaffold_names, selected):
                        continue
                    if reason == "occupied":
                        return
                    raise _NavigationActionFailed(self._place_failure(outcome, cell))
                if state.get("on_ground") and time.monotonic() - jumped > 0.3:
                    break  # landed again without placing
                time.sleep(0.01)
        raise _NavigationActionFailed("I could not jump high enough to put a block under me.")

    def _settle_arrival(
        self,
        state: dict[str, Any],
        target: dict[str, float],
        goal: float,
        tolerance: float,
        held: dict[str, bool],
        grid: NavigationGrid | None,
        deadline: float,
    ) -> dict[str, Any]:
        """Let the player stop, then walk the last bit if the stop came too early."""

        if held.get("sprint"):
            self._hold_key(held, "sprint", False)
        if held.get("forward"):
            self._hold_key(held, "forward", False)
        if held.get("jump"):
            self._hold_key(held, "jump", False)
        state = self._wait_until_still(deadline=time.monotonic() + 1.0, slack=0.04)
        position = state["position"]
        distance = self._horizontal_distance(position, target)
        short = distance - goal
        if short <= max(0.3, tolerance) or short > 3.0 or grid is None or time.monotonic() >= deadline:
            return state
        here = grid.resolve_start(position)
        floor = grid.floor(here, virtual=False)
        px, pz = float(position["x"]), float(position["z"])
        tx, tz = float(target["x"]), float(target["z"])
        creep = short - 0.1
        end = (px + (tx - px) / distance * creep, pz + (tz - pz) / distance * creep)
        if floor is None or not grid.segment_clear((px, pz), end, here[1], floor, allow_roof=True):
            return state
        self._trace("navigation.final_creep", distance=distance, creep=creep)
        yaw = math.degrees(math.atan2(-(tx - px), tz - pz))
        state = self.set_look(yaw, 0.0, seconds=0.15)
        self._raise_if_paused(state)
        origin = state["position"]
        unit = ((tx - px) / distance, (tz - pz) / distance)

        def along(current: dict[str, Any]) -> float:
            spot = current["position"]
            return (float(spot["x"]) - float(origin["x"])) * unit[0] + (float(spot["z"]) - float(origin["z"])) * unit[1]

        return self._precise_walk("forward", creep, along, min(deadline + 2.0, time.monotonic() + 3.0), state=state, attempts=3)

    def _navigation_grid(
        self,
        radius: int,
        state: dict[str, Any],
        options: dict[str, Any],
        blocked: set[Node],
        use_nav_scan: list[bool],
    ) -> NavigationGrid:
        """Scan terrain with ``nav_scan``, or ``scan_blocks`` on older mods."""

        if use_nav_scan[0]:
            try:
                payload = self.call("nav_scan", radius=radius)
                return NavigationGrid.from_nav_scan(payload, blocked=blocked, **options)
            except MinecraftRemoteCommandError as error:
                if error.code != "mod_too_old":
                    raise
                use_nav_scan[0] = False
            except (KeyError, TypeError, ValueError, AttributeError) as error:
                self._trace("navigation.nav_scan_unusable", error=repr(error))
                use_nav_scan[0] = False
        blocks = self.scan_blocks(radius=radius)
        return NavigationGrid.from_scan(self._state_block_node(state), radius, blocks, blocked=blocked, **options)

    @staticmethod
    def _blocker_name(grid: NavigationGrid, cell: Node | None) -> str:
        if cell is None:
            return "something"
        x, y, z = cell
        for level in (y, y + 1):
            block_id = grid.info((x, level, z)).id
            if block_id and block_id not in ("minecraft:air", "minecraft:cave_air", "minecraft:void_air"):
                return f"{block_id} at {x}, {level}, {z}"
        return f"something at {x}, {y}, {z}"

    @staticmethod
    def _with_navigation_note(state: dict[str, Any], target: Node, force: bool = False) -> dict[str, Any]:
        position = state.get("position") or {}
        if "y" not in position:
            return state
        difference = target[1] - math.floor(float(position["y"]) + 1e-3)
        if abs(difference) >= 3 or (force and difference):
            state = dict(state)
            word = "above" if difference > 0 else "below"
            count = abs(difference)
            state["navigation_note"] = f"target is {count} block{'s' if count != 1 else ''} {word}"
        return state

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
                self._steer_toward(desired_yaw, float(result.get("pitch", 0.0)), steering_seconds, result)

            final_state = self.state()
            self._raise_if_paused(final_state)
            final_distance = self._horizontal_distance(final_state["position"], target)
            self._trace("direct_walk.timeout", distance=final_distance)
            raise MinecraftRemoteTimeoutError(
                f"I stopped {final_distance:.1f} blocks away from ({x}, {y}, {z}) because it took too long. "
                "Something may be in the way."
            )
        finally:
            self._trace("direct_walk.cleanup")
            self._movement_cleanup()

    def _hold_key(self, held: dict[str, bool], key: str, down: bool, seconds: float = 0.0) -> None:
        """Send a key change only when it changes what is held."""

        if held.get(key, False) == down and not (down and seconds > 0):
            return
        if seconds > 0:
            self.key(key, down, seconds=seconds, blocking=False)
        else:
            self.key(key, down, blocking=False)
        held[key] = down

    def _follow_navigation_path(
        self,
        plan: NavigationPlan,
        target: dict[str, float],
        *,
        accepted_distance: float,
        stop_distance: float | None = None,
        tolerance: float = 0.25,
        sprint: bool = False,
        steering_seconds: float = 0.1,
        stuck_seconds: float = 1.5,
        deadline: float,
        state: dict[str, Any] | None = None,
        held: dict[str, bool] | None = None,
        grid: NavigationGrid | None = None,
        look_ahead: float = 2.0,
        creep: float = 0.0,
    ) -> tuple[dict[str, Any], str, Node | None]:
        """Follow one planned route; keys stay held for the caller to release.

        ``held`` tracks which keys are down (and one walk-wide flag) across
        the routes of one walk, so nothing is pressed or released twice.

        Returns the latest state, an outcome (``"arrived"``, ``"replan"``,
        ``"deviated"``, ``"stalled"`` or ``"timeout"``) and, for a stall,
        the cell the player could not enter.
        """

        held = {} if held is None else held
        result = self.state() if state is None else state
        stop_distance = accepted_distance - tolerance if stop_distance is None else stop_distance
        final = plan.reaches_target
        route = Route.from_plan(
            plan,
            (float(target["x"]), float(target["z"])) if final else None,
            start=(float(result["position"]["x"]), float(result["position"]["z"])),
        )
        auto_jump = bool(result.get("auto_jump"))
        segment = 0
        rise_index = 0
        drop_index = 0
        now = time.monotonic()
        samples: list[tuple[float, float, float]] = []
        fresh = state is None
        velocity = (0.0, 0.0)
        latency = 0.03
        best_arc, progress_time = -math.inf, now
        anchor, anchor_time = result["position"], now
        direct = False  # heading straight for the target over open ground
        jump_since = -math.inf
        sneak_since = -math.inf
        next_command = now
        self._trace("navigation.segment_started", waypoints=plan.path, final=final, sprint=sprint)

        while True:
            now = time.monotonic()
            if now >= deadline:
                return result, "timeout", None
            self._raise_if_paused(result)
            position = result["position"]
            px, pz, py = float(position["x"]), float(position["z"]), float(position["y"])
            # Positions change once per game tick, so measure over >= 0.15 s.
            # The state handed in may predate a terrain scan: skip it.
            if fresh:
                samples.append((now, px, pz))
            fresh = True
            while len(samples) > 2 and now - samples[1][0] >= 0.15:
                samples.pop(0)
            if samples and now - samples[0][0] > 0.04:
                velocity = (
                    (px - samples[0][1]) / (now - samples[0][0]),
                    (pz - samples[0][2]) / (now - samples[0][0]),
                )
            speed = math.hypot(*velocity)
            distance = math.hypot(px - float(target["x"]), pz - float(target["z"]))
            if distance <= accepted_distance:
                return result, "arrived", None

            arc, segment, lateral = route.project(px, pz, max(0, segment - 1))
            remaining = route.length - arc
            if lateral > 1.5:
                self._trace("navigation.segment_deviated", position=position, lateral_distance=lateral)
                return result, "deviated", None
            if not final:
                if route.length > 4.0 and remaining < 2.5:
                    # Rescan while still walking: the planned route goes on
                    # for longer than the player moves during a scan.
                    return result, "replan", None
                if remaining <= self._stop_lead(speed, latency) + 0.2:
                    # The end of a short route may be the edge of something:
                    # stop there before looking again.
                    self._hold_key(held, "forward", False)
                    self._hold_key(held, "sprint", False)
                    return result, "replan", None

            period = steering_seconds
            if final and held.get("forward"):
                # Only the part of the velocity that points at the target closes the gap.
                closing = 0.0
                if distance > 1e-6:
                    closing = max(0.0, (velocity[0] * (float(target["x"]) - px) + velocity[1] * (float(target["z"]) - pz)) / distance)
                # Positions change once per tick, so a short sample can show
                # more than the real top speed; never assume more than it.
                closing = min(closing, 5.7 if held.get("sprint") else 4.4)
                slack = distance - self._stop_lead(closing, latency) - (stop_distance + tolerance * 0.5)
                if slack <= closing * period:
                    if slack > 0 and closing > 0.5:
                        time.sleep(slack / closing)
                    self._trace("navigation.stopping", distance=distance, speed=speed)
                    return result, "arrived", None
                if slack < closing * period * 2.5:
                    period = min(period, 0.05)

            # Jumps come from the route's geometry: the next rise ahead.
            while rise_index < len(route.rises) and py >= route.rises[rise_index][2] - 0.05:
                rise_index += 1
            # Drops ahead: the player has passed one once it is below the edge.
            while drop_index < len(route.drops) and py <= route.drops[drop_index][2] + 0.5:
                drop_index += 1
            drop_distance = math.inf
            if drop_index < len(route.drops):
                ex, ez, _ = route.drops[drop_index]
                drop_distance = math.hypot(ex - px, ez - pz)
            climbing = False
            face_distance = math.inf
            if rise_index < len(route.rises):
                fx, fz, _ = route.rises[rise_index]
                face_distance = math.hypot(fx - px, fz - pz)
                if face_distance < 2.5:
                    period = min(period, 0.05)
                face_yaw = math.degrees(math.atan2(-(fx - px), fz - pz))
                facing = abs(self._shortest_angle_delta(float(result["yaw"]), face_yaw)) <= 30.0 or face_distance < 0.5
                climbing = face_distance <= 1.3 + speed * latency and facing
            # Never jump toward a drop: a jump adds its height to the fall.
            near_drop = drop_distance < 1.6 and drop_distance < face_distance
            if near_drop:
                climbing = False
            # Sprint only on the open way: not before a drop and not for the stop.
            want_sprint = (
                sprint
                and drop_distance >= 3.0
                and not (final and distance < stop_distance + 4.0)
                and route.turn_ahead(arc, 2.5) <= 60.0  # no sprinting into a sharp corner
            )
            if held.get("forward"):
                if held.get("sprint") and not want_sprint:
                    self._trace("navigation.sprint_off", drop_distance=drop_distance, distance=distance)
                    self._stop_sprinting(held)
                elif want_sprint and not held.get("sprint"):
                    self._hold_key(held, "sprint", True)

            ahead = look_ahead
            if route.turn_ahead(arc, look_ahead) > 45.0 or rise_index < len(route.rises):
                ahead = min(ahead, 0.8)
            lx, lz = route.point_at(arc + ahead)
            if final and remaining <= ahead:
                lx, lz = float(target["x"]), float(target["z"])
            elif grid is not None and not route.rises and route.turn_ahead(arc, remaining) < 20.0:
                # On open ground head straight for the target instead of the
                # cell-rounded route; this removes small left-right wobbles.
                lx, lz = self._open_ground_aim(grid, result, target, (lx, lz), plan, sticky=direct)
                direct = (lx, lz) == (float(target["x"]), float(target["z"]))
            if math.hypot(lx - px, lz - pz) < 0.05:
                desired_yaw = float(result["yaw"])
            else:
                desired_yaw = math.degrees(math.atan2(-(lx - px), lz - pz))
            heading_error = abs(self._shortest_angle_delta(float(result["yaw"]), desired_yaw))

            if not held.get("forward"):
                result = self._align_heading(desired_yaw, result, steering_seconds=steering_seconds, deadline=deadline)
                if want_sprint:
                    self._hold_key(held, "sprint", True)
                self._hold_key(held, "forward", True)
                anchor, anchor_time, progress_time = result["position"], time.monotonic(), time.monotonic()
                next_command = time.monotonic()
                continue
            if heading_error >= 90.0:
                reverse = heading_error >= 135.0
                self._trace("navigation.corner_alignment", heading_error=heading_error, action="stop" if reverse else "sneak")
                self._hold_key(held, "forward" if reverse else "sneak", not reverse)
                result = self._align_heading(desired_yaw, result, steering_seconds=steering_seconds, deadline=deadline)
                self._hold_key(held, "forward" if reverse else "sneak", reverse)
                anchor, anchor_time, progress_time = result["position"], time.monotonic(), time.monotonic()
                next_command = time.monotonic()
                continue

            # Slow down for a sharp corner so the slide does not carry the
            # player past it (sneaking also ends a sprint).
            sharp = speed > 2.0 and route.turn_ahead(arc, 0.35 + speed * (0.12 + period)) > 60.0
            # The last bit to a spot by an edge is walked sneaking.
            sharp = sharp or (final and distance < creep)
            if sharp and not held.get("sneak"):
                self._trace("navigation.corner_slowdown", speed=speed)
                self._hold_key(held, "sneak", True)
                held["sprint"] = False
                sneak_since = now
            elif (
                held.get("sneak")
                and not sharp
                and route.turn_ahead(arc, 0.6) <= 60.0
                and (heading_error < 30.0 or now - sneak_since > 0.25)
            ):
                self._hold_key(held, "sneak", False)

            if not auto_jump:
                if climbing and (not held.get("jump") or now - jump_since > 0.45):
                    self._hold_key(held, "jump", True, seconds=0.6)
                    jump_since = now
                elif not climbing and held.get("jump"):
                    self._hold_key(held, "jump", False)

            if arc > best_arc + 0.1:
                best_arc, progress_time = arc, now
            if math.hypot(px - float(anchor["x"]), pz - float(anchor["z"])) >= 0.15:
                anchor, anchor_time = position, now
            # No progress along the route for a moment: pressed against
            # something. Sliding sideways along a wall does not count.
            # (Coming back to the route after overshooting a corner is not
            # progress along it yet, so that only counts once on the route.)
            # Turning a corner slowly is not being stuck: wait a bit longer then.
            patience = 0.45 if heading_error < 30.0 else 0.8
            pressed = now - anchor_time >= 0.45 or (now - progress_time >= patience and lateral < 0.6)
            if pressed or now - progress_time >= stuck_seconds:
                if not climbing and not near_drop and not held.get("_stall_hop_used"):
                    # One hop per walk, in case a low block is in the way.
                    held["_stall_hop_used"] = True
                    self._trace("navigation.segment_recovery", position=position, action="jump")
                    self.key("jump", True, seconds=0.25, blocking=False)
                    anchor_time = progress_time = now
                else:
                    cell = self._stuck_cell(plan, result, grid)
                    self._trace("navigation.segment_stalled", position=position, cell=cell)
                    self._hold_key(held, "jump", False)
                    return result, "stalled", cell

            pause = next_command - time.monotonic()
            if pause > 0:
                time.sleep(pause)
            asked = time.monotonic()
            settling = final and distance < stop_distance + 2.0 and heading_error < 10.0
            if heading_error < 2.5 or settling:
                steered = self.state()  # close enough: leave the camera alone
            else:
                if heading_error < 10.0:
                    # Small corrections: turn part of the way. The body's motion
                    # lags the camera, so a full correction would overshoot.
                    current = float(result["yaw"])
                    desired_yaw = current + 0.6 * self._shortest_angle_delta(current, desired_yaw)
                pitch = float(result.get("pitch", 0.0))
                steered = self._steer_toward(desired_yaw, pitch, period, result, wait=False, overlap=1.25)
            answered = time.monotonic()
            latency = 0.5 * latency + 0.5 * (answered - asked)
            next_command = asked + period
            result = steered if isinstance(steered, dict) and "position" in steered else self.state()

    @staticmethod
    def _open_ground_aim(
        grid: NavigationGrid,
        state: dict[str, Any],
        target: dict[str, float],
        aim: tuple[float, float],
        plan: NavigationPlan,
        sticky: bool = False,
    ) -> tuple[float, float]:
        """Aim at the target itself while the ground ahead is open and flat.

        Once chosen (``sticky``), this stays until something is in the way,
        so the camera does not swap between two aim points.
        """

        position = state["position"]
        px, pz = float(position["x"]), float(position["z"])
        tx, tz = float(target["x"]), float(target["z"])
        to_target = math.hypot(tx - px, tz - pz)
        to_aim = math.hypot(aim[0] - px, aim[1] - pz)
        if to_target < 1e-6 or to_aim < 1e-6:
            return aim
        cosine = ((tx - px) * (aim[0] - px) + (tz - pz) * (aim[1] - pz)) / (to_target * to_aim)
        if not sticky and cosine < math.cos(math.radians(40.0)):
            return aim
        here = grid.resolve_start(position)
        floor = grid.floor(here)
        if floor is None or not plan.floors or any(abs(f - floor) > 1e-6 for f in plan.floors):
            return aim
        # Look up to 4 blocks ahead, but not past the edge of the scanned area.
        reach = min(to_target, 4.0)
        ux, uz = (tx - px) / to_target, (tz - pz) / to_target
        for axis_position, axis_center, step in ((px, grid.center[0], ux), (pz, grid.center[2], uz)):
            if abs(step) > 1e-6:
                edge = axis_center + (grid.radius + 0.5 if step > 0 else -grid.radius + 0.5) - 0.5
                reach = min(reach, max(0.0, (edge - axis_position) / step - 0.5))
        if reach < 1.0:
            # At the edge of the scan: keep going straight if already doing so;
            # a fresh scan comes before the player leaves the planned area.
            return (tx, tz) if sticky else aim
        probe = (px + (tx - px) / to_target * reach, pz + (tz - pz) / to_target * reach)
        if grid.segment_clear((px, pz), probe, here[1], floor, allow_roof=grid.roofed(here)):
            return tx, tz
        return aim

    def _stuck_cell(self, plan: NavigationPlan, state: dict[str, Any], grid: NavigationGrid | None) -> Node | None:
        """The cell the player failed to walk into."""

        position = state["position"]
        px, pz = float(position["x"]), float(position["z"])
        here = grid.resolve_start(position) if grid is not None else self._state_block_node(state)
        yaw = math.radians(float(state.get("yaw", 0.0)))
        ahead: Node | None = None
        for reach in (0.5, 0.8, 1.1):
            cell = (math.floor(px - math.sin(yaw) * reach), here[1], math.floor(pz + math.cos(yaw) * reach))
            if (cell[0], cell[2]) != (here[0], here[2]):
                ahead = cell
                break
        if ahead is not None and (grid is None or grid.standable(ahead)):
            return ahead
        # The cell in front is a known obstacle (we brushed a corner); block the
        # next route cell instead, which the planner believed was open.
        nodes = plan.nodes or plan.path
        if not nodes:
            return ahead
        nearest = min(range(len(nodes)), key=lambda i: math.hypot(nodes[i][0] + 0.5 - px, nodes[i][2] + 0.5 - pz))
        for node in nodes[nearest:]:
            if (node[0], node[2]) != (here[0], here[2]):
                return node
        return ahead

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

    def walk_to(
        self,
        target: int | Mapping[str, Any],
        y: int | None = None,
        z: int | None = None,
        *,
        stop_distance: float = 2.0,
        **options: Any,
    ) -> dict[str, Any]:
        """Walk to a block, an entity, or a position and stop just in front of it.

        This is the easy way to call :meth:`walk_to_block`::

            mc.walk_to(mc.nearest_block("oak_log"))
            mc.walk_to(10, 64, -3)

        Args:
            target: A :class:`Block`, an :class:`Entity`, or the X coordinate
                when ``y`` and ``z`` are given too.
            y: Y coordinate when ``target`` is a number.
            z: Z coordinate when ``target`` is a number.
            stop_distance: How many blocks before the target to stop. The
                default of 2 leaves the target within reach.
            **options: Any other :meth:`walk_to_block` option, such as
                ``sprint=True`` or ``timeout=10``.
        """

        if target is None:
            raise TypeError(
                "walk_to() got None instead of a block. A search such as nearest_block() "
                "returns None when it finds nothing, so check the result first."
            )
        return self.walk_to_block(target, y, z, stop_distance=stop_distance, **options)

    def walk_back(self, blocks: float, **options: Any) -> dict[str, Any]:
        """Walk backward by a number of blocks without turning around.

        Args:
            blocks: Distance to walk backward.
            **options: Any other :meth:`walk_forward` option.
        """

        return self.walk_forward(-abs(blocks), **options)

    def turn_right(self, degrees: float = 90.0, seconds: float = 0.25) -> dict[str, Any]:
        """Turn the player to the right. The default is a quarter turn.

        Args:
            degrees: How far to turn. 90 is a quarter turn, 180 is half.
            seconds: Animation duration.
        """

        return self.look(yaw=degrees, seconds=seconds)

    def turn_left(self, degrees: float = 90.0, seconds: float = 0.25) -> dict[str, Any]:
        """Turn the player to the left. The default is a quarter turn.

        Args:
            degrees: How far to turn. 90 is a quarter turn, 180 is half.
            seconds: Animation duration.
        """

        return self.look(yaw=-degrees, seconds=seconds)

    def turn_around(self, seconds: float = 0.4) -> dict[str, Any]:
        """Turn the player to face the opposite direction."""

        return self.look(yaw=180.0, seconds=seconds)

    def look_up(self, degrees: float = 30.0, seconds: float = 0.25) -> dict[str, Any]:
        """Tilt the camera up. Straight up is the limit."""

        return self.look(pitch=-degrees, seconds=seconds)

    def look_down(self, degrees: float = 30.0, seconds: float = 0.25) -> dict[str, Any]:
        """Tilt the camera down. Straight down is the limit."""

        return self.look(pitch=degrees, seconds=seconds)

    def look_straight(self, seconds: float = 0.25) -> dict[str, Any]:
        """Level the camera so it looks at the horizon, keeping the direction."""

        state = self.state()
        return self._animate_look(float(state["yaw"]), 0.0, seconds=seconds, steps=None, start_state=state)

    def sneak(self, seconds: float = 1.0, blocking: bool = True) -> dict[str, Any]:
        """Hold the sneak key for a number of seconds."""

        return self.press("sneak", seconds=seconds, blocking=blocking)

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
        x: float | Mapping[str, Any],
        y: float | None = None,
        z: float | None = None,
        seconds: float = 0.4,
        center: bool = True,
        eye_height: float = 1.62,
        steps: int | None = None,
    ) -> dict[str, Any]:
        """Aim at a world coordinate or the center of a block.

        Args:
            x: Target X coordinate, or a :class:`Block` or :class:`Entity` to
                look at instead of three numbers. A block is aimed at its
                center and an entity at its body.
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

        if isinstance(x, Mapping):
            if y is not None or z is not None:
                raise TypeError("pass either one block/entity or three x, y, z numbers, not both")
            place = x.get("position")
            if "x" not in x and isinstance(place, Mapping):
                # An entity: aim at its body instead of the block corner at its feet.
                x, y, z = float(place["x"]), float(place["y"]) + 0.5, float(place["z"])
                center = False
            else:
                x, y, z = block_coordinates(x)
                center = True
        elif y is None and z is None and not isinstance(x, (int, float)):
            # A position such as the result of position_ahead().
            x, y, z = block_coordinates(x)
            center = True
        elif y is None or z is None:
            raise TypeError("give a block, or all three x, y, z numbers")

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
        x: int | Mapping[str, Any] | None = None,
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
            x: Optional block X coordinate, or a :class:`Block` to mine
                instead of three numbers.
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

        if x is not None and not isinstance(x, (int, float)):
            # A Block, or a position such as the result of position_ahead().
            x, y, z = block_coordinates(x, y, z)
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
                raise MinecraftRemoteTargetError("You are not looking at a block. Look at a block first, or tell mine_block() which block to mine.")
            target_coordinates = (
                int(visible["x"]),
                int(visible["y"]),
                int(visible["z"]),
            )

        visible = state.get("looking_at", {})
        for _ in range(4):
            # Leaves in front of the block (a log inside a tree, for example)
            # are quick to break, so clear them instead of giving up.
            if (
                not all(supplied)
                or self._is_block_target(visible, target_coordinates)
                or not isinstance(visible, dict)
                or visible.get("type") != "block"
                or not str(visible.get("id", "")).endswith("_leaves")
            ):
                break
            self._trace("mining.clear_leaves", leaf={k: visible.get(k) for k in ("x", "y", "z")})
            self.mine_block(timeout=min(timeout, 5.0), poll_seconds=poll_seconds, look_seconds=look_seconds)
            state = self.look_at(*target_coordinates, seconds=look_seconds)
            visible = state.get("looking_at", {})
        if not self._is_block_target(visible, target_coordinates):
            tx, ty, tz = target_coordinates
            raise MinecraftRemoteTargetError(
                f"I could not aim at the block at ({tx}, {ty}, {tz}). "
                "Something is in front of it, or it is too far away. Walk closer first."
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
            while True:
                if not self._is_block_target(state.get("looking_at", {}), target_coordinates):
                    # The crosshair left the block. That usually means it broke,
                    # but the aim can also slip, so check before saying "done".
                    if not self._block_still_there(target_coordinates, visible.get("id")):
                        break
                    self._trace("mining.reaim", target=target_record)
                    state = self.look_at(*target_coordinates, seconds=look_seconds)
                    if not self._is_block_target(state.get("looking_at", {}), target_coordinates):
                        tx, ty, tz = target_coordinates
                        raise MinecraftRemoteTargetError(
                            f"I lost sight of the block at ({tx}, {ty}, {tz}) before it broke. "
                            "Stand still, a little closer, and try again."
                        )
                    self.key("attack", True, blocking=False)
                if state.get("pause_screen"):
                    raise MinecraftRemotePauseError("Game is paused")
                if time.monotonic() >= deadline:
                    self._trace("mining.timeout", target=target_record)
                    raise MinecraftRemoteTimeoutError(
                        f"Breaking the block at ({target_coordinates[0]}, {target_coordinates[1]}, "
                        f"{target_coordinates[2]}) took too long. Try holding a better tool."
                    )
                time.sleep(poll_seconds)
                state = self.state()
            self._trace("mining.completed", target=target_record)
            return state
        finally:
            self._trace("mining.cleanup")
            self._movement_cleanup()

    def _block_still_there(self, coordinates: tuple[int, int, int], block_id: Any) -> bool:
        """Return true when the block being mined is verifiably still in place."""

        if not block_id:
            return False
        try:
            found = self.call("block_at", x=coordinates[0], y=coordinates[1], z=coordinates[2])
        except MinecraftRemotePauseError:
            raise
        except MinecraftRemoteError:
            return False  # An older mod cannot say; trust the crosshair.
        return isinstance(found, Mapping) and found.get("id") == block_id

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

    def offset(
        self,
        position: Any,
        forward: int = 0,
        up: int = 0,
        right: int = 0,
    ) -> Position:
        """Move a position, counted the way you face: forward, up and to the right.

        Like :meth:`position_ahead`, but starting from any position instead of
        from your feet::

            door = mc.position_ahead(3)
            window = mc.offset(door, up=1, right=2)

        The direction is snapped to north, east, south, or west, whichever you
        face most. To move along the compass instead, use ``door.north(2)``,
        ``door.east(1)`` or ``door + (1, 0, 0)``.

        Args:
            position: A position, a block, or an entity.
            forward: Blocks further away from you. Negative is toward you.
            up: Blocks higher. Negative is lower.
            right: Blocks to your right. Negative is to the left.
        """

        steps = ((0, 1), (-1, 0), (0, -1), (1, 0))  # south, west, north, east
        _, facing = self._ahead_frame(self.state())
        forward_x, forward_z = steps[facing]
        right_x, right_z = steps[(facing + 1) % 4]
        return Position(position) + (
            forward_x * int(forward) + right_x * int(right),
            int(up),
            forward_z * int(forward) + right_z * int(right),
        )

    def position_ahead(self, forward: int = 1, up: int = 0, right: int = 0) -> Position:
        """Return the block position a few steps in front of the player.

        The direction is snapped to north, east, south, or west, whichever the
        player faces most. ``up=0`` is the level of the player's feet::

            spot = mc.position_ahead(2)          # two blocks in front
            mc.place_block(spot, block="oak_planks")

        Placing blocks does not change what "ahead" means. While a program
        only places blocks, every ``position_ahead()`` counts from the spot
        and the direction of the first one, even when placing made the player
        turn or walk a little. Walk or turn yourself and it counts from the
        new place.

        Args:
            forward: Blocks in front of the player. Negative is behind.
            up: Blocks above feet level. Negative is below.
            right: Blocks to the player's right. Negative is to the left.

        Returns:
            Block coordinates ``(x, y, z)`` as a :class:`Position`, which you
            can calculate with: ``spot.up(2)``, ``spot + (1, 0, 0)``.
        """

        (x, y, z), facing = self._ahead_frame(self.state())
        steps = ((0, 1), (-1, 0), (0, -1), (1, 0))  # south, west, north, east
        forward_x, forward_z = steps[facing]
        right_x, right_z = steps[(facing + 1) % 4]
        return Position(
            x + forward_x * int(forward) + right_x * int(right),
            y + int(up),
            z + forward_z * int(forward) + right_z * int(right),
        )

    def _ahead_frame(self, state: Mapping[str, Any]) -> tuple[Node, int]:
        """The block and the direction (0 south, 1 west, 2 north, 3 east) that "ahead" counts from.

        Normally that is where the player stands and looks. After placing
        blocks it stays what it was before the first block, as long as the
        player is still where placing left them: see :meth:`_keep_ahead`.
        """

        here = self._state_block_node(state)
        looking = round(float(state["yaw"]) / 90.0) % 4
        kept = self._ahead_kept
        if kept is not None and kept[2] == here and kept[3] == looking:
            return kept[0], kept[1]
        self._ahead_kept = None
        return here, looking

    def _ahead_before(self) -> tuple[Node, int] | None:
        """What "ahead" means right now, to keep with :meth:`_keep_ahead` after placing."""

        try:
            return self._ahead_frame(self.state())
        except (MinecraftRemoteError, KeyError, TypeError, ValueError):
            return None

    def _keep_ahead(self, frame: tuple[Node, int] | None) -> None:
        """Remember what "ahead" meant before placing, and where placing left the player.

        Placing turns the player toward the block and may walk closer. A
        loop that asks for ``position_ahead()`` again must still count from
        the same block in the same direction, or the build falls apart.
        """

        if frame is None:
            return  # Nothing turned or moved the player.
        try:
            state = self.state()
            self._ahead_kept = (frame[0], frame[1], self._state_block_node(state), round(float(state["yaw"]) / 90.0) % 4)
        except (MinecraftRemoteError, KeyError, TypeError, ValueError):
            self._ahead_kept = None

    def _walk_into_reach(self, x: int, y: int, z: int) -> bool:
        """Walk closer to a spot that is too far away to place a block on."""

        try:
            feet = self._state_block_node(self.state())[1]
            if not -1 <= y - feet <= 4:
                return False  # Too high or too low: walking closer does not help.
            self.walk_to(x, feet, z, stop_distance=2.5)
        except (MinecraftRemoteError, KeyError, TypeError, ValueError):
            return False
        return True

    def place_block(
        self,
        x: int | Mapping[str, Any] | tuple[int, int, int],
        y: int | None = None,
        z: int | None = None,
        *,
        block: str | None = None,
        replace: bool = False,
    ) -> dict[str, Any]:
        """Place a block from your hand at a position.

        The position must be empty and touch a block that is already there
        (the ground, a wall, or a block you placed before). When it is too far
        away, your player walks closer first.
        In survival mode this uses up one block from your inventory::

            mc.place_block(mc.position_ahead(2), block="oak_planks")
            mc.place_block(10, 64, -3)   # uses whatever block you are holding

        Args:
            x: X coordinate, or a position such as the result of
                :meth:`position_ahead`.
            y: Y coordinate when ``x`` is a number.
            z: Z coordinate when ``x`` is a number.
            block: Name of the block to hold first, such as ``"oak_planks"``.
                Leave it out to place the block already in your hand.
            replace: When there is already a different block at the position,
                mine it first and then place yours. Without this, a taken
                position is an error.

        Returns:
            A dictionary with ``placed`` (always true here) and the ``id`` of
            the new block.

        Raises:
            MinecraftRemoteTargetError: If the block could not be placed. The
                message explains why.
        """

        x, y, z = block_coordinates(x, y, z)
        if replace and block is not None:
            there = self._filled_with(int(x), int(y), int(z))
            if there == full_id(block):
                # Already the right block: nothing to do, even with none left to hold.
                return {"placed": True, "id": there, "already_there": True}
        if block is not None:
            self.hold(block)
        # Placing turns the player (unless place_seconds is 0) and may walk closer.
        facing: tuple[float, float] | None = None
        frame: tuple[Node, int] | None = None
        if float(self.place_seconds) > 0:
            state = self.state()
            facing = float(state["yaw"]), float(state["pitch"])
            try:
                frame = self._ahead_frame(state)
            except (KeyError, TypeError, ValueError):
                frame = None
        try:
            result = self._place_looking(int(x), int(y), int(z), pause=False)
            if result.get("reason") == "too_far":
                frame = frame or self._ahead_before()
                if self._walk_into_reach(int(x), int(y), int(z)):
                    result = self._place_looking(int(x), int(y), int(z), pause=False)
            if replace and result.get("reason") == "occupied":
                if block is not None and full_id(block) == str(result.get("id")):
                    return {"placed": True, "id": result.get("id"), "already_there": True}
                self._mine_for_replace(int(x), int(y), int(z), block)
                result = self._place_looking(int(x), int(y), int(z), pause=False)
            if result.get("reason") == "blocked" and self._step_back_from(int(x), int(y), int(z)):
                # The player was standing partly inside that spot.
                result = self._place_looking(int(x), int(y), int(z), pause=False)
        finally:
            self._face_again(facing)
            self._keep_ahead(frame)
        if result.get("placed"):
            return result
        raise MinecraftRemoteTargetError(self._place_failure(result, (x, y, z)))

    def _place_looking(self, x: int, y: int, z: int, pause: bool = True) -> dict[str, Any]:
        """Turn to the spot, place the block, and wait a moment, like a player would.

        ``place_seconds`` is how long one block takes. Set it to ``0`` to place
        instantly without turning. Callers turn the player back afterwards
        with :meth:`_face_again`; ``pause=False`` leaves the waiting to that.
        """

        seconds = max(0.0, float(self.place_seconds))
        if seconds > 0:
            self.look_at(x, y, z, seconds=seconds * 0.7)
        result = dict(self.call("place_block", x=x, y=y, z=z))
        if pause and seconds > 0 and result.get("placed"):
            time.sleep(seconds * 0.3)
        return result

    def _facing_now(self) -> tuple[float, float] | None:
        """Where the player looks, to turn back to later. None when placing does not turn the player."""

        if float(self.place_seconds) <= 0:
            return None
        state = self.state()
        return float(state["yaw"]), float(state["pitch"])

    def _face_again(self, facing: tuple[float, float] | None) -> None:
        """Turn back to where the player looked before building.

        Building turns the player toward each block. Without turning back,
        the next ``position_ahead()`` in a loop would count from a new
        direction and the blocks would end up in the wrong places.
        """

        if facing is None:
            return
        try:
            self.set_look(facing[0], facing[1], seconds=max(0.0, float(self.place_seconds)) * 0.3)
        except MinecraftRemoteError:
            pass  # The real error, if any, is already on its way to the user.

    def _mine_for_replace(self, x: int, y: int, z: int, block: str | None) -> None:
        """Mine the block that is in the way, then hold the building block again."""

        held = None
        if block is None:
            hand = self.state().get("held_item")
            held = hand.get("item") if isinstance(hand, Mapping) else None
        self.mine_block(x, y, z)
        if block is not None:
            self.hold(block)
        elif isinstance(held, str):
            self.hold(held)

    def _filled_with(self, x: int, y: int, z: int) -> str | None:
        """The id of the real block at a position, or None for air, water or grass you can build into."""

        try:
            found = self.call("block_at", x=x, y=y, z=z)
        except MinecraftRemoteCommandError:
            return None
        name = short_name(str(found.get("id", "air")))
        soft = {
            "air", "cave_air", "void_air", "water", "lava", "short_grass", "tall_grass", "fern", "large_fern",
            "snow", "dead_bush", "vine", "seagrass", "tall_seagrass", "fire", "light",
        }
        return None if (found.get("air") or name in soft) else str(found.get("id"))

    def _step_back_from(self, x: int, y: int, z: int) -> bool:
        """Step back when the player's body pokes into the block in front."""

        state = self.state()
        position = state.get("position")
        if not isinstance(position, Mapping):
            return False
        px, py, pz = float(position["x"]), float(position["y"]), float(position["z"])
        if (math.floor(px), math.floor(pz)) == (x, z):
            return False  # Standing right on the spot: the caller must move.
        reach = 0.35
        overlaps = (
            x - reach < px < x + 1 + reach
            and z - reach < pz < z + 1 + reach
            and y - 1.8 < py < y + 1
        )
        yaw = math.radians(float(state.get("yaw", 0.0)))
        ahead = (x + 0.5 - px) * -math.sin(yaw) + (z + 0.5 - pz) * math.cos(yaw)
        if not overlaps or ahead <= 0:
            return False
        try:
            self.walk_back(0.5)
        except (MinecraftRemoteNavigationError, MinecraftRemoteTimeoutError):
            return False
        return True

    @staticmethod
    def _place_failure(result: Mapping[str, Any], position: tuple[int, int, int]) -> str:
        x, y, z = position
        where = f"({x}, {y}, {z})"
        reasons = {
            "not_holding_block": "You are not holding a block. Pick one with hold(), or pass block=\"oak_planks\".",
            "occupied": f"There is already a block at {where}: {short_name(str(result.get('id', 'something')))}.",
            "too_far": f"The position {where} is too far away. Walk closer first.",
            "no_support": f"A new block at {where} would float. It must touch a block that is already there.",
            "blocked": f"Minecraft did not place the block at {where}. Is something standing there, maybe you?",
        }
        reason = str(result.get("reason", "blocked"))
        return reasons.get(reason, f"The block could not be placed at {where} ({reason}).")

    def pillar_up(
        self,
        height: int = 1,
        block: str | Iterable[str] | None = None,
        *,
        timeout: float | None = None,
    ) -> int:
        """Jump and place a block under your feet, again and again, to go straight up.

        This is how players build a quick tower to stand on::

            mc.pillar_up(5, block="cobblestone")
            mc.pillar_up(3)          # uses dirt, cobblestone, stone or planks

        In survival mode each step uses up one block. You need free air above
        your head, and you end up standing on top of the pillar.

        Args:
            height: How many blocks to go up.
            block: Name of the block to build with, or several names. Leave it
                out to use a common building block from your inventory. Sand
                and gravel are never used, because they fall.
            timeout: Stop after this many seconds. The normal limit grows with
                the height.

        Returns:
            How many blocks were placed. This is ``height`` when all went well.

        Raises:
            MinecraftRemoteTargetError: If you carry no fitting block, run out
                of blocks, or something is in the way above you. The message
                says how far the pillar got.
        """

        height = int(height)
        if height < 1:
            raise ValueError("height must be 1 or more")
        if block is None:
            names = tuple(DEFAULT_SCAFFOLD_BLOCKS)
        else:
            names = (block,) if isinstance(block, str) else tuple(block)
        deadline = time.monotonic() + (float(timeout) if timeout is not None else 5.0 + 3.0 * height)
        state = self.state()
        self._raise_if_paused(state)
        selected = state.get("selected_hotbar")
        work = {"placed": 0}
        facing = self._facing_now()  # the pillar looks down; turn back afterwards

        def stopped(why: str) -> MinecraftRemoteTargetError:
            done = work["placed"]
            so_far = f"I placed {done} of {height} blocks. " if done else ""
            return MinecraftRemoteTargetError(so_far + why)

        try:
            for _ in range(height):
                if time.monotonic() >= deadline:
                    raise MinecraftRemoteTimeoutError(
                        f"Building the pillar took too long. I placed {work['placed']} of {height} blocks."
                    )
                if not self._hold_scaffold(names, selected):
                    wanted = ", ".join(short_name(str(name)) for name in names[:4])
                    raise stopped(
                        "You have no blocks left to build with." if work["placed"]
                        else f"You carry no block to build the pillar with. I looked for: {wanted}."
                    )
                state = self._wait_until_still(deadline=min(deadline, time.monotonic() + 1.0))
                cell = self._state_block_node(state)
                above = self._filled_with(cell[0], cell[1] + 2, cell[2])
                if above is not None:
                    raise stopped(f"There is {short_name(above)} above your head, so you cannot jump here.")
                self._center_on(cell, 0.2, deadline)
                before = work["placed"]
                try:
                    self._pillar_once(cell, names, selected, work, deadline)
                except _NavigationActionFailed as error:
                    raise stopped(str(error)) from None
                if work["placed"] == before:
                    raise stopped("Minecraft did not let me place a block under you.")
        finally:
            self._restore_hotbar(selected)
            self._face_again(facing)
        return work["placed"]

    def place_nearby(self, block: str | None = None, *, radius: int = 2) -> Position:
        """Place a block on a free spot of ground close to you, and say where.

        Handy when the ground is bumpy and the spot right in front of you
        might be taken, for example for a crafting table::

            spot = mc.place_nearby("crafting_table")

        Args:
            block: Name of the block to hold first. Leave it out to use the
                block already in your hand.
            radius: How many blocks away to look for a free spot, at most 3.

        Returns:
            The position ``(x, y, z)`` where the block was placed.

        Raises:
            MinecraftRemoteTargetError: If no free spot is close by.
        """

        if block is not None:
            self.hold(block)
        radius = max(1, min(3, int(radius)))
        px, py, pz = self._state_block_node(self.state())
        filled = {(found.x, found.y, found.z) for found in self.scan_blocks(radius=radius + 2)}
        spots = [
            (px + dx, py + dy, pz + dz)
            for dy in (0, -1, 1)
            for dx in range(-radius, radius + 1)
            for dz in range(-radius, radius + 1)
            if (dx, dz) != (0, 0)
        ]
        spots = [
            spot for spot in spots
            if spot not in filled and (spot[0], spot[1] - 1, spot[2]) in filled
        ]
        spots.sort(key=lambda spot: (abs(spot[1] - py), (spot[0] - px) ** 2 + (spot[2] - pz) ** 2))
        facing = self._facing_now()
        try:
            for x, y, z in spots:
                result = self._place_looking(x, y, z)
                if result.get("placed"):
                    return Position(x, y, z)
                if result.get("reason") == "not_holding_block":
                    raise MinecraftRemoteTargetError(self._place_failure(result, (x, y, z)))
        finally:
            self._face_again(facing)
        raise MinecraftRemoteTargetError(
            "I could not find a free spot on the ground near you. Walk to a more open place and try again."
        )

    def build(
        self,
        positions: Iterable[Any],
        *,
        block: str | None = None,
        replace: bool = False,
    ) -> int:
        """Place blocks at many positions, working out a possible order.

        A block can only be placed where it touches a block that is already
        there. ``build()`` keeps trying the positions that are not possible
        yet, so you can list them in any order. Positions that already hold a
        block are skipped, which makes it safe to run a program twice::

            wall = [mc.position_ahead(2, up=row, right=column)
                    for row in range(3) for column in range(4)]
            mc.build(wall, block="cobblestone")

        When a position is too far away, your player walks closer first.

        Args:
            positions: Positions such as results of :meth:`position_ahead`,
                ``(x, y, z)`` tuples, or blocks.
            block: Name of the block to hold first. Leave it out to use the
                block already in your hand.
            replace: Mine blocks that are in the way and put yours there.
                Give ``block`` too, so blocks that are already right stay.

        Returns:
            How many blocks were placed.

        Raises:
            MinecraftRemoteTargetError: If some positions could not be built.
                The message says how many were placed and why the rest failed.
        """

        pending = [block_coordinates(position) for position in positions]
        if block is not None and pending:
            self.hold(block)
        placed = 0
        failures: dict[tuple[int, int, int], Mapping[str, Any]] = {}
        progress = True
        facing = self._facing_now()
        frame = self._ahead_before() if facing is not None else None
        try:
            while pending and progress:
                progress = False
                waiting = []
                for position in pending:
                    x, y, z = position
                    there = self._filled_with(int(x), int(y), int(z)) if (replace or self.place_seconds > 0) else None
                    if there is not None and replace and (block is None or there != full_id(block)):
                        self._mine_for_replace(int(x), int(y), int(z), block)
                    elif there is not None:
                        progress = True  # Already built: no need to turn and look.
                        continue
                    result = self._place_looking(int(x), int(y), int(z))
                    if result.get("reason") == "too_far":
                        frame = frame or self._ahead_before()
                        if self._walk_into_reach(int(x), int(y), int(z)):
                            result = self._place_looking(int(x), int(y), int(z))
                    reason = result.get("reason")
                    if result.get("placed"):
                        placed += 1
                        progress = True
                    elif reason == "occupied":
                        progress = True
                    elif reason == "not_holding_block" and block is not None and self.has(block):
                        # The stack in your hand ran out; pick up the next one.
                        self.hold(block)
                        waiting.append(position)
                        progress = True
                    elif reason == "not_holding_block":
                        raise MinecraftRemoteTargetError(
                            f"I placed {_blocks(placed)} and then ran out. "
                            + self._place_failure(result, position)
                        )
                    else:
                        failures[position] = result
                        waiting.append(position)
                pending = waiting
        finally:
            self._face_again(facing)
            self._keep_ahead(frame)
        if pending:
            first = pending[0]
            raise MinecraftRemoteTargetError(
                f"I placed {_blocks(placed)}, but {len(pending)} could not be placed. "
                f"The first problem: {self._place_failure(failures[first], first)}"
            )
        return placed

    def block_at(
        self,
        x: int | Mapping[str, Any] | tuple[int, int, int],
        y: int | None = None,
        z: int | None = None,
    ) -> Block:
        """Return the block at a position, including air.

        Use it to check a spot before building or walking::

            spot = mc.position_ahead(2)
            if mc.block_at(spot).is_air:
                mc.place_block(spot, block="oak_planks")

        The result also carries block details in ``block.properties``, for
        example how far a crop has grown (``block.is_fully_grown``).

        Args:
            x: X coordinate, or a position such as the result of
                :meth:`position_ahead`.
            y: Y coordinate when ``x`` is a number.
            z: Z coordinate when ``x`` is a number.
        """

        x, y, z = (int(value) for value in block_coordinates(x, y, z))
        try:
            return Block(self.call("block_at", x=x, y=y, z=z))
        except MinecraftRemoteCommandError as error:
            if error.code != "mod_too_old":
                raise
        # Older mods have no block_at command: look the block up in a scan.
        px, py, pz = self._state_block_node(self.state())
        radius = max(abs(x - px), abs(y - py), abs(z - pz), 1)
        if radius > 16:
            raise MinecraftRemoteTargetError(
                f"({x}, {y}, {z}) is too far away to look up with the mod in your game. "
                "Update it with: uv run minecraft-remote install"
            ) from None
        for found in self.scan_blocks(radius=radius):
            if (found.x, found.y, found.z) == (x, y, z):
                return found
        return Block({"id": "minecraft:air", "x": x, "y": y, "z": z, "air": True})

    def wait(self, seconds: float) -> dict[str, Any]:
        """Pause the program for a while, and stop if the pause menu opens.

        Use this instead of ``time.sleep()`` so that pressing Escape in
        Minecraft still stops a program that is only waiting.

        Args:
            seconds: How long to wait.

        Returns:
            The player state at the end of the wait.

        Raises:
            MinecraftRemotePauseError: If the pause menu is opened.
        """

        deadline = time.monotonic() + max(0.0, seconds)
        while True:
            state = self.state()
            self._raise_if_paused(state)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return state
            time.sleep(min(0.25, remaining))

    def interact_block(
        self,
        x: int | Mapping[str, Any],
        y: int | None = None,
        z: int | None = None,
    ) -> dict[str, Any]:
        """Use the selected item on a block position.

        Args:
            x: Block X coordinate, or a :class:`Block` instead of three numbers.
            y: Block Y coordinate.
            z: Block Z coordinate.
        """

        x, y, z = block_coordinates(x, y, z)
        return self.call("interact_block", x=x, y=y, z=z)

    def interact_entity(self, entity_id: int | Mapping[str, Any]) -> dict[str, Any]:
        """Interact with an entity returned by :meth:`scan_entities`.

        Args:
            entity_id: An :class:`Entity`, or its live runtime entity ID. IDs
                can become stale when an entity unloads or the world changes.
        """

        if isinstance(entity_id, Mapping):
            entity_id = int(entity_id["id"])
        return self.call("interact_entity", id=entity_id)

    def select_hotbar(self, slot: int) -> dict[str, Any]:
        """Select a zero-based hotbar slot; the server clamps it to 0 through 8."""

        return self.call("select_hotbar", slot=slot)

    def find_inventory_item(self, item_id: str | Iterable[str]) -> list[dict[str, Any]]:
        """Return inventory slots containing an item.

        Args:
            item_id: Item name such as ``"oak_log"`` or ``"minecraft:oak_log"``.
                Use ``*`` as a wildcard (``"*_planks"``), or pass several names.
        """

        matches = name_matcher(item_id)
        return [
            slot for slot in self.inventory()["slots"]
            if not slot.get("empty") and matches(slot.get("item"))
        ]

    def count(self, item_id: str | Iterable[str]) -> int:
        """Count how many of an item are in your inventory.

        Args:
            item_id: Item name such as ``"oak_log"``. Wildcards (``"*_log"``)
                and several names are allowed.
        """

        return sum(int(slot.get("count", 0)) for slot in self.find_inventory_item(item_id))

    def has(self, item_id: str | Iterable[str], count: int = 1) -> bool:
        """Return true when your inventory holds at least ``count`` of an item.

        Args:
            item_id: Item name such as ``"oak_planks"``.
            count: How many you need.
        """

        return self.count(item_id) >= count

    def hold(self, item_id: str | Iterable[str]) -> dict[str, Any]:
        """Put an item from your inventory into your hand.

        An item on the hotbar is selected. An item further back in the
        inventory is swapped into the hotbar slot you are using. Close chests
        and other screens first. When several items match, such as with
        ``"*_pickaxe"``, the best material wins: netherite, diamond, iron,
        stone, golden, then wooden.

        Args:
            item_id: Item name such as ``"diamond_pickaxe"``. Wildcards
                (``"*_pickaxe"``) and several names are allowed.

        Returns:
            The inventory slot that is now in your hand.

        Raises:
            MinecraftRemoteTargetError: If you do not have the item, or a
                screen is open and the item is not on the hotbar.
        """

        slots = self.find_inventory_item(item_id)
        wanted = item_id if isinstance(item_id, str) else " or ".join(item_id)
        if not slots:
            if "*" in wanted:
                raise MinecraftRemoteTargetError(
                    f"You have nothing matching {wanted} in your inventory." + similar_items_hint(item_id, self._owned())
                )
            raise MinecraftRemoteTargetError(
                f"You have no {wanted} in your inventory." + similar_items_hint(item_id, self._owned())
            )
        # With several matches, such as "*_pickaxe", prefer the best material,
        # then an item that is already on the hotbar.
        slots.sort(key=lambda slot: (tool_rank(str(slot.get("item", ""))), int(slot["slot"]) > 8))
        best = tool_rank(str(slots[0].get("item", "")))
        slots = [slot for slot in slots if tool_rank(str(slot.get("item", ""))) == best]
        for slot in slots:
            if 0 <= int(slot["slot"]) <= 8:
                self.select_hotbar(int(slot["slot"]))
                return slot
        storage = [slot for slot in slots if 9 <= int(slot["slot"]) <= 35]
        if not storage:
            raise MinecraftRemoteTargetError(
                f"Your {wanted} is in an armor or off-hand slot. Move it into your inventory first."
            )
        state = self.state()
        if state.get("screen"):
            raise MinecraftRemoteTargetError(
                f"Close the open screen before calling hold(). Your {wanted} is not on the hotbar."
            )
        # With no screen open, menu slots 9-35 are the same inventory slots,
        # and a "swap" click exchanges one with the selected hotbar slot.
        source = storage[0]
        self.click_slot(int(source["slot"]), button=int(state.get("selected_hotbar", 0)), click_type="swap")
        return source

    def command(self, command: str, *, answer_seconds: float = 0.6) -> dict[str, Any]:
        """Run a Minecraft command, as if you typed it into the chat with ``/``.

        Commands only work in worlds where cheats are allowed::

            mc.command("give @s oak_planks 64")
            result = mc.command("give @s torch 16")
            print(result["answer"])

        Args:
            command: The command, with or without the leading ``/``.
            answer_seconds: How long to wait for Minecraft's answer in the chat.

        Returns:
            A dictionary. ``result["answer"]`` is what Minecraft wrote into the
            chat, or ``""`` when it wrote nothing in time.
        """

        self._chat_new_lines()
        result = dict(self.call("command", command=str(command)))
        lines: list[str] = []
        deadline = time.monotonic() + max(0.0, answer_seconds)
        while not lines and time.monotonic() < deadline:
            time.sleep(0.05)
            lines = self._chat_new_lines()
        result["answer"] = "\n".join(lines)
        return result

    def _chat_new_lines(self, quiet: bool = True) -> list[str]:
        """Return chat lines that appeared since the last look, oldest first."""

        try:
            if self._chat_seen is None:
                # First look: only remember where the chat ends right now.
                self._chat_seen = int(self.call("chat_log", since=2**62).get("last_id", 0))
                return []
            result = self.call("chat_log", since=self._chat_seen)
        except MinecraftRemoteCommandError as error:
            if error.code == "mod_too_old" and quiet:
                return []
            raise
        self._chat_seen = max(self._chat_seen, int(result.get("last_id", self._chat_seen)))
        return [str(entry.get("text", "")) for entry in result.get("messages", [])]

    def read_chat(self) -> list[str]:
        """Return the chat lines that are new since you last asked.

        The first call returns an empty list and starts listening. Lines the
        player typed look like ``"<Alex> hello"``. Messages your own program
        sent with :meth:`chat` are in the list too.
        """

        return self._chat_new_lines(quiet=False)

    def ask(self, question: object, *more: object, timeout: float = 60.0) -> str | None:
        """Ask the player something in the chat and wait for a typed answer::

            answer = mc.ask("What should I build? tower or wall")
            if answer == "tower":
                ...

        The player presses T, types, and presses Enter.

        Args:
            question: The question to show. More values are joined like in
                :meth:`chat`.
            timeout: How many seconds to wait for an answer.

        Returns:
            The typed text, or ``None`` when nobody answered in time.

        Raises:
            MinecraftRemotePauseError: If the pause menu is opened.
        """

        self._chat_new_lines(quiet=False)
        self.chat(question, *more)
        self._chat_new_lines()  # Skip the question itself.
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for line in self._chat_new_lines():
                if line.startswith("<") and "> " in line:
                    return line.split("> ", 1)[1].strip()
            self._raise_if_paused(self.state())
            time.sleep(0.2)
        return None

    def open_chest(self, chest: Any = None, *, timeout: float = 3.0) -> list[dict[str, Any]]:
        """Open a chest (or barrel) and return what is inside.

        With no argument, the nearest chest within 4 blocks is opened::

            for stack in mc.open_chest():
                print(stack["item"], stack["count"])
            mc.close_screen()

        Args:
            chest: A block from a search, or a position. Leave it out for the
                nearest chest.
            timeout: How long to wait for the chest to open.

        Raises:
            MinecraftRemoteTargetError: If there is no chest or it does not open.
        """

        if chest is None:
            chest = self.nearest_block(["chest", "trapped_chest", "barrel", "*shulker_box"], radius=4)
            if chest is None:
                raise MinecraftRemoteTargetError("There is no chest within 4 blocks. Walk to one first.")
        before = int(self.container().get("container_id", 0))
        self.interact_block(chest)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            container = self.container()
            if int(container.get("container_id", 0)) != before and len(container.get("slots", [])) > 36:
                return self._chest_stacks(container)
            self._raise_if_paused(self.state())
            time.sleep(0.05)
        raise MinecraftRemoteTargetError("The chest did not open. Stand closer, with nothing in between, and try again.")

    @staticmethod
    def _chest_stacks(container: Mapping[str, Any], *, player: bool = False) -> list[dict[str, Any]]:
        slots = list(container.get("slots", []))
        split = len(slots) - 36
        part = slots[split:] if player else slots[:split]
        return [dict(slot) for slot in part if not slot.get("empty") and slot.get("item")]

    def _open_chest_container(self) -> dict[str, Any]:
        container = self.container()
        if int(container.get("container_id", 0)) == 0 or len(container.get("slots", [])) <= 36:
            raise MinecraftRemoteTargetError("No chest is open. Call mc.open_chest() first.")
        return container

    def chest_items(self) -> list[dict[str, Any]]:
        """Return the stacks in the chest that is open right now."""

        return self._chest_stacks(self._open_chest_container())

    def _move_chest_stacks(self, item: str | Iterable[str], *, player: bool) -> int:
        matches = name_matcher(item)
        moved = 0
        for stack in self._chest_stacks(self._open_chest_container(), player=player):
            if not matches(str(stack["item"])):
                continue
            after = self.call("click_slot", slot=int(stack["slot"]), button=0, click_type="quick_move")
            left = next(
                (int(slot.get("count", 0)) for slot in after.get("slots", [])
                 if slot.get("slot") == stack["slot"] and not slot.get("empty")),
                0,
            )
            moved += int(stack.get("count", 0)) - left
        return moved

    def put_in_chest(self, item: str | Iterable[str] = "*") -> int:
        """Move items from your inventory into the open chest.

        ``mc.put_in_chest("cobblestone")`` moves all your cobblestone.
        ``mc.put_in_chest("*_log")`` moves every kind of log. With no name,
        everything you carry is moved.

        Returns:
            How many items were moved. Less than you expected means the chest
            is full.
        """

        return self._move_chest_stacks(item, player=True)

    def take_from_chest(self, item: str | Iterable[str] = "*") -> int:
        """Move items from the open chest into your inventory.

        Returns:
            How many items were moved. Less than you expected means your
            inventory is full.
        """

        return self._move_chest_stacks(item, player=False)

    def pick_up_items(
        self,
        item: str | Iterable[str] | float | None = None,
        radius: float = 6,
        *,
        timeout: float = 20.0,
    ) -> int:
        """Walk to the items lying on the ground nearby so you pick them up.

        Useful after mining, because broken blocks drop as items that you
        only collect when you are close::

            mc.mine_block(log)
            mc.pick_up_items()

        Give an item name to pick up only that kind and leave the rest::

            mc.pick_up_items("diamond")
            mc.pick_up_items("*_log", radius=10)
            mc.pick_up_items(["wheat", "wheat_seeds"])

        Args:
            item: Item name such as ``"diamond"``. Use ``*`` as a wildcard, or
                pass several names. Leave it out to pick up everything.
            radius: How far away to look for items.
            timeout: Stop after this many seconds.

        Returns:
            How many item piles were reached.
        """

        if isinstance(item, (int, float)) and not isinstance(item, bool):
            # The old way of writing it: pick_up_items(8) meant radius 8.
            item, radius = None, float(item)
        wanted = name_matcher(item) if item is not None else None
        deadline = time.monotonic() + timeout
        reached = 0
        skipped: set[int] = set()
        while time.monotonic() < deadline:
            items = [
                found for found in self.scan_entities(radius=radius)
                if found.type == "minecraft:item" and found.entity_id not in skipped
            ]
            if wanted is not None:
                if any("item" not in found for found in items):
                    raise MinecraftRemoteCommandError(
                        "The Minecraft Remote mod in your game is too old to tell which items lie on the ground. "
                        "Close Minecraft, run: uv run minecraft-remote install, then start Minecraft again.",
                        code="mod_too_old",
                    )
                items = [found for found in items if wanted(found.get("item"))]
            if not items:
                break
            item = min(items, key=lambda found: found.distance)
            skipped.add(item.entity_id)
            try:
                self.walk_to(
                    (math.floor(item.x), math.floor(item.y + 0.3), math.floor(item.z)),
                    stop_distance=0.7,
                    timeout=max(1.0, min(8.0, deadline - time.monotonic())),
                )
            except (MinecraftRemoteNavigationError, MinecraftRemoteTimeoutError, MinecraftRemoteTargetError):
                continue  # That one cannot be reached; try the next.
            reached += 1
            self.wait(0.3)
        return reached

    def close_screen(self) -> dict[str, Any]:
        """Close an open chest, crafting table, or inventory screen.

        The pause menu is left alone, because opening it is how you stop a
        program.

        Returns:
            The player state after closing.
        """

        return self.call("close_screen")

    def craft(self, item: str, count: int = 1) -> dict[str, Any]:
        """Craft an item from what is in your inventory::

            mc.craft("oak_planks")
            mc.craft("stick", count=2)

        Small recipes use the 2x2 grid of your own inventory. Bigger ones,
        such as ``"chest"`` or ``"wooden_pickaxe"``, need a crafting table:
        an open one is used, otherwise the nearest one within 4 blocks is
        opened and closed again afterwards.

        Args:
            item: What to make, such as ``"oak_planks"``. ``"planks"`` uses
                whatever logs you have. :meth:`recipes` lists every name.
            count: How many times to craft. ``mc.craft("stick", count=2)``
                crafts twice and gives 8 sticks.

        Returns:
            ``{"item": "minecraft:stick", "crafted": 2, "count": 8}``:
            what was made, how many crafts worked, and how many of that item
            you have now.

        Raises:
            MinecraftRemoteTargetError: If the recipe is unknown, an
                ingredient or the crafting table is missing, or Minecraft did
                not make the item. Nothing is left in the crafting grid.
        """

        from .crafting import craft

        return craft(self, item, count)

    def recipes(self, pattern: str | None = None) -> list[str]:
        """Return the sorted names of everything :meth:`craft` can make.

        Give a pattern to see only some of them::

            mc.recipes("iron_*")     # iron_pickaxe, iron_helmet, ...
            mc.recipes("*_boat")
        """

        from .crafting import recipe_names

        return recipe_names(pattern)

    def craftable_now(self, pattern: str | None = None) -> list[str]:
        """Return what you could craft right now with the items you carry.

        Recipes that need a crafting table are included, so stand near one::

            print(mc.craftable_now())
        """

        from .crafting import craftable_now

        return craftable_now(self.inventory(), pattern)

    def find_nearby_blocks(self, block_id: str | Iterable[str], radius: int = 8) -> list[Block]:
        """Return nearby blocks with a given name, nearest first.

        Args:
            block_id: Block name such as ``"oak_log"`` or
                ``"minecraft:oak_log"``. Use ``*`` as a wildcard (``"*_log"``
                finds the log of every tree), or pass several names.
            radius: How far to look in every direction, from ``1`` to ``256``
                blocks. A bigger number counts as 256. Only the part of the
                world that your game has loaded is searched: that reaches
                about as far as your render distance (12 chunks are 192
                blocks). An older mod that lacks this search looks at
                most 16 blocks far.

        Returns:
            :class:`Block` values, nearest first. When a huge number of blocks
            match (all the stone around you), only the nearest 4096 come back.
        """

        matches = name_matcher(block_id)
        names = [block_id] if isinstance(block_id, str) else list(block_id)
        found: list[Block] | None = None
        if self._mod_finds_blocks:
            try:
                reply = self.call("find_blocks", ids=[full_id(name) for name in names], radius=int(radius))
                found = [Block(block) for block in reply["blocks"]]
            except MinecraftRemoteCommandError as error:
                if error.code != "mod_too_old":
                    raise
                # An older mod: it sends every block nearby and Python picks.
                self._mod_finds_blocks = False
        if found is None:
            found = self.scan_blocks(radius=min(int(radius), 16))
        found = [block for block in found if matches(block.get("id"))]
        found.sort(key=lambda block: block.distance)
        return found

    def nearest_block(self, block_id: str | Iterable[str], radius: int = 8) -> Block | None:
        """Return the closest block with a given name, or ``None`` when there is none.

        The search sees through walls, so the block may be hidden or out of
        reach::

            log = mc.nearest_block("oak_log")
            if log is None:
                mc.chat("No oak log nearby")
            else:
                mc.walk_to(log)

        Args:
            block_id: Block name such as ``"oak_log"``. Wildcards and several
                names work as in :meth:`find_nearby_blocks`.
            radius: How far to look in every direction, from ``1`` to ``256``
                blocks (16 with an older mod). See :meth:`find_nearby_blocks`.
        """

        found = self.find_nearby_blocks(block_id, radius=radius)
        return found[0] if found else None

    def find_nearby_entities(
        self,
        entity_type: str | Iterable[str] | None = None,
        radius: float = 16.0,
    ) -> list[Entity]:
        """Return nearby entities, nearest first.

        Args:
            entity_type: Type name such as ``"cow"`` or ``"minecraft:cow"``.
                Wildcards and several names are allowed. Leave it out to get
                every nearby entity.
            radius: Search distance, clamped by the server to ``1..64``.
        """

        found = self.scan_entities(radius=radius)
        if entity_type is not None:
            matches = name_matcher(entity_type)
            found = [entity for entity in found if matches(entity.get("type"))]
        found.sort(key=lambda entity: entity.distance)
        return found

    def nearest_entity(
        self,
        entity_type: str | Iterable[str] | None = None,
        radius: float = 16.0,
    ) -> Entity | None:
        """Return the closest entity of a type, or ``None`` when there is none.

        Args:
            entity_type: Type name such as ``"cow"``. Leave it out to get the
                closest entity of any type.
            radius: Search distance, clamped by the server to ``1..64``.
        """

        found = self.find_nearby_entities(entity_type, radius=radius)
        return found[0] if found else None

    def find_animals(self, radius: float = 16.0) -> list[Entity]:
        """Return nearby animals, nearest first.

        Animals are creatures such as cows, sheep, chickens, fish, and bats.
        Dropped items, arrows, monsters, and villagers are left out.

        Args:
            radius: Search distance, clamped by the server to ``1..64``.
        """

        return [entity for entity in self.find_nearby_entities(radius=radius) if entity.is_animal]

    def nearest_animal(self, radius: float = 16.0) -> Entity | None:
        """Return the closest animal, or ``None`` when there is none nearby."""

        found = self.find_animals(radius=radius)
        return found[0] if found else None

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
        wait: bool = True,
        overlap: float = 1.0,
    ) -> dict[str, Any]:
        """Rate-limit one steering update instead of sending animation frames.

        The mod eases the turn linearly (older mods ignore ``easing`` and use
        their smooth curve), so consecutive updates join into one steady turn.
        The returned value is the mod's fresh player state.
        """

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
        result = self.call("set_look", yaw=next_yaw, pitch=next_pitch, seconds=seconds * overlap, easing="linear")
        remaining = seconds - (time.monotonic() - started)
        if wait and remaining > 0:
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
