from __future__ import annotations

import io
import itertools
import json
import threading
import time
import unittest
from collections import deque
from unittest.mock import call, patch

from minecraft_remote import (
    MinecraftRemote,
    MinecraftRemoteCommandError,
    MinecraftRemoteError,
    MinecraftRemoteNavigationError,
    MinecraftRemotePauseError,
    MinecraftRemoteTargetError,
    MinecraftRemoteTimeoutError,
    PlayerPosition,
)


class FakeWebSocket:
    def __init__(self) -> None:
        self.responses: deque[str] = deque()
        self.in_flight = 0
        self.concurrent_access = False
        self.closed = False

    def send(self, message: str) -> None:
        request = json.loads(message)
        self.in_flight += 1
        self.concurrent_access = self.concurrent_access or self.in_flight > 1
        time.sleep(0.01)
        self.responses.append(json.dumps({"id": request["id"], "result": {"method": request["method"]}}))

    def recv(self) -> str:
        response = self.responses.popleft()
        self.in_flight -= 1
        return response

    def close(self) -> None:
        self.closed = True


class MinecraftRemoteTests(unittest.TestCase):
    def test_readable_state_properties_return_fresh_values(self) -> None:
        state = {
            "position": {"x": 10.25, "y": 64.0, "z": -3.75},
            "looking_at": {"type": "block", "id": "minecraft:stone", "x": 10, "y": 63, "z": -4},
        }
        client = MinecraftRemote()

        with patch.object(MinecraftRemote, "state", return_value=state) as get_state:
            position = client.player_position
            x = client.player_x
            y = client.player_y
            z = client.player_z
            target = client.looking_at

        self.assertEqual(position, PlayerPosition(10.25, 64.0, -3.75))
        self.assertEqual(tuple(position), (10.25, 64.0, -3.75))
        self.assertEqual((x, y, z), (10.25, 64.0, -3.75))
        self.assertEqual(target["id"], "minecraft:stone")
        self.assertEqual(get_state.call_count, 5)

    def test_mine_block_holds_attack_until_crosshair_moves_off_target(self) -> None:
        target = {
            "type": "block",
            "id": "minecraft:stone",
            "x": 4,
            "y": 63,
            "z": -2,
        }
        initial = {"looking_at": target, "pause_screen": False}
        gone = {"looking_at": {"type": "miss"}, "pause_screen": False}
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "state", side_effect=[initial, gone]) as get_state,
            patch.object(MinecraftRemote, "key") as key,
            patch.object(MinecraftRemote, "attack", return_value=initial) as attack,
            patch.object(MinecraftRemote, "_movement_cleanup") as cleanup,
            patch("minecraft_remote.client.time.sleep") as sleep,
        ):
            result = client.mine_block()

        self.assertIs(result, gone)
        key.assert_called_once_with("attack", True, blocking=False)
        attack.assert_called_once_with()
        get_state.assert_has_calls([call(), call()])
        sleep.assert_called_once_with(0.1)
        cleanup.assert_called_once_with()

    def test_mine_block_aims_at_explicit_coordinates_and_rejects_obstruction(self) -> None:
        client = MinecraftRemote()
        obstructed = {
            "looking_at": {
                "type": "block",
                "id": "minecraft:dirt",
                "x": 3,
                "y": 64,
                "z": 5,
            }
        }

        with (
            patch.object(MinecraftRemote, "look_at", return_value=obstructed) as look_at,
            patch.object(MinecraftRemote, "key") as key,
        ):
            with self.assertRaisesRegex(MinecraftRemoteTargetError, "not reachable"):
                client.mine_block(4, 64, 5, look_seconds=0.3)

        look_at.assert_called_once_with(4, 64, 5, seconds=0.3)
        key.assert_not_called()

    def test_mine_block_releases_input_when_attack_fails(self) -> None:
        state = {
            "looking_at": {
                "type": "block",
                "id": "minecraft:stone",
                "x": 4,
                "y": 63,
                "z": -2,
            }
        }
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "state", return_value=state),
            patch.object(MinecraftRemote, "key"),
            patch.object(MinecraftRemote, "attack", side_effect=MinecraftRemoteError("failed")),
            patch.object(MinecraftRemote, "_movement_cleanup") as cleanup,
        ):
            with self.assertRaisesRegex(MinecraftRemoteError, "failed"):
                client.mine_block()

        cleanup.assert_called_once_with()

    def test_mine_block_requires_complete_coordinates(self) -> None:
        with self.assertRaisesRegex(ValueError, "supplied together"):
            MinecraftRemote().mine_block(1, 2)

    def test_debug_mode_traces_socket_messages_and_duration(self) -> None:
        stream = io.StringIO()
        client = MinecraftRemote(debug=True, debug_stream=stream)

        with patch("minecraft_remote.client.create_connection", return_value=FakeWebSocket()):
            result = client.ping()

        self.assertEqual(result, {"method": "ping"})
        records = [
            json.loads(line.removeprefix("[minecraft-remote] "))
            for line in stream.getvalue().splitlines()
        ]
        events = [record["event"] for record in records]
        self.assertIn("connection.opened", events)
        self.assertIn("socket.send", events)
        self.assertIn("socket.receive", events)
        self.assertIn("request.completed", events)
        sent = next(record for record in records if record["event"] == "socket.send")
        self.assertEqual(sent["message"], {"id": 1, "method": "ping", "params": {}})
        completed = next(record for record in records if record["event"] == "request.completed")
        self.assertGreaterEqual(completed["duration"], 0)

    def test_receive_failure_discards_connection_and_skips_second_cleanup_call(self) -> None:
        class TimeoutWebSocket(FakeWebSocket):
            def recv(self) -> str:
                raise TimeoutError("no response")

        websocket = TimeoutWebSocket()
        client = MinecraftRemote()
        with patch("minecraft_remote.client.create_connection", return_value=websocket):
            with self.assertRaisesRegex(MinecraftRemoteTimeoutError, "receive timed out") as raised:
                client.ping()

        self.assertIsInstance(raised.exception, TimeoutError)
        self.assertIsNone(client._ws)
        self.assertTrue(client._connection_failed)
        self.assertTrue(websocket.closed)
        with patch.object(MinecraftRemote, "release_all") as release_all:
            client._movement_cleanup()
        release_all.assert_not_called()

    def test_call_serializes_shared_connection(self) -> None:
        websocket = FakeWebSocket()
        client = MinecraftRemote()
        results: list[str] = []
        start = threading.Barrier(3)

        def call(method: str) -> None:
            start.wait()
            results.append(client.call(method)["method"])

        with patch("minecraft_remote.client.create_connection", return_value=websocket):
            threads = [threading.Thread(target=call, args=(method,)) for method in ("ping", "state")]
            for thread in threads:
                thread.start()
            start.wait()
            for thread in threads:
                thread.join(timeout=1)

        self.assertCountEqual(results, ["ping", "state"])
        self.assertFalse(websocket.concurrent_access)

    def test_call_turns_server_error_into_sdk_error(self) -> None:
        class ErrorWebSocket(FakeWebSocket):
            def send(self, message: str) -> None:
                request = json.loads(message)
                self.responses.append(json.dumps({
                    "id": request["id"],
                    "error": {"code": "command_failed", "message": "Game is paused"},
                }))

        with patch("minecraft_remote.client.create_connection", return_value=ErrorWebSocket()):
            with self.assertRaisesRegex(MinecraftRemotePauseError, "command_failed: Game is paused") as raised:
                MinecraftRemote().key("forward")

        self.assertIsInstance(raised.exception, MinecraftRemoteCommandError)
        self.assertIsInstance(raised.exception, MinecraftRemoteError)
        self.assertEqual(raised.exception.code, "command_failed")
        self.assertEqual(raised.exception.message, "Game is paused")

    def test_generic_server_rejection_preserves_code_and_message(self) -> None:
        class ErrorWebSocket(FakeWebSocket):
            def send(self, message: str) -> None:
                request = json.loads(message)
                self.responses.append(json.dumps({
                    "id": request["id"],
                    "error": {"code": "invalid_params", "message": "slot must be a number"},
                }))

        with patch("minecraft_remote.client.create_connection", return_value=ErrorWebSocket()):
            with self.assertRaises(MinecraftRemoteCommandError) as raised:
                MinecraftRemote().call("select_hotbar", slot="first")

        self.assertEqual(raised.exception.code, "invalid_params")
        self.assertEqual(raised.exception.message, "slot must be a number")
        self.assertEqual(str(raised.exception), "invalid_params: slot must be a number")

    def test_walk_forward_pause_is_not_reported_as_timeout(self) -> None:
        moving = {
            "position": {"x": 0.0, "y": 64.0, "z": 0.0},
            "pause_screen": False,
        }
        paused = {
            "position": {"x": 0.0, "y": 64.0, "z": 0.0},
            "pause_screen": True,
        }
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "state", side_effect=[moving, paused]),
            patch.object(MinecraftRemote, "key"),
            patch.object(MinecraftRemote, "_movement_cleanup") as cleanup,
            patch("minecraft_remote.client.time.sleep"),
        ):
            with self.assertRaises(MinecraftRemotePauseError) as raised:
                client.walk_forward(3, timeout=1)

        self.assertNotIsInstance(raised.exception, MinecraftRemoteTimeoutError)
        cleanup.assert_called_once_with()

    def test_walk_forward_deadline_has_specific_timeout_type(self) -> None:
        state = {
            "position": {"x": 0.0, "y": 64.0, "z": 0.0},
            "pause_screen": False,
        }
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "state", return_value=state),
            patch.object(MinecraftRemote, "key"),
            patch.object(MinecraftRemote, "_movement_cleanup"),
        ):
            with self.assertRaises(MinecraftRemoteTimeoutError) as raised:
                client.walk_forward(3, timeout=0)

        self.assertIsInstance(raised.exception, TimeoutError)

    def test_specialized_errors_remain_catchable_by_base_class(self) -> None:
        for error in (
            MinecraftRemoteTimeoutError("late"),
            MinecraftRemotePauseError("paused"),
            MinecraftRemoteNavigationError("blocked"),
            MinecraftRemoteTargetError("wrong target"),
        ):
            self.assertIsInstance(error, MinecraftRemoteError)

    def test_nonblocking_walk_does_not_move_inside_stop_distance(self) -> None:
        state = {"position": {"x": 10.5, "y": 64.0, "z": -2.5}}
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "state", return_value=state),
            patch.object(MinecraftRemote, "look_at") as look_at,
            patch.object(MinecraftRemote, "move_forward") as move_forward,
        ):
            result = client.walk_to_block(10, 64, -3, blocking=False)

        self.assertIs(result, state)
        look_at.assert_not_called()
        move_forward.assert_not_called()

    def test_walk_forward_ignores_distance_within_tolerance(self) -> None:
        state = {"position": {"x": 0.0, "y": 64.0, "z": 0.0}}
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "state", return_value=state),
            patch.object(MinecraftRemote, "key") as key,
        ):
            result = client.walk_forward(0.1, tolerance=0.15)

        self.assertIs(result, state)
        key.assert_not_called()

    def test_blocking_walk_to_block_uses_safe_navigator_by_default(self) -> None:
        result = {"position": {"x": 2.0, "y": 64.0, "z": 0.5}}
        client = MinecraftRemote()

        with patch.object(MinecraftRemote, "navigate_to_block", return_value=result) as navigate:
            actual = client.walk_to_block(2, 64, 0, scan_radius=9, max_drop=0)

        self.assertIs(actual, result)
        navigate.assert_called_once_with(
            2,
            64,
            0,
            stop_distance=1.25,
            tolerance=0.25,
            sprint=False,
            timeout=20.0,
            steering_seconds=0.11666666666666665,
            scan_radius=9,
            max_drop=0,
            avoid_cliffs=True,
            avoid_water=True,
            avoid_hazards=True,
            avoid_caves=True,
        )

    def test_direct_walk_holds_forward_across_steering_updates(self) -> None:
        states = [
            {"position": {"x": 0.5, "y": 64.0, "z": 0.5}, "yaw": 0.0, "pitch": 0.0},
            {"position": {"x": 0.5, "y": 64.0, "z": 0.5}, "yaw": 0.0, "pitch": 0.0},
            {"position": {"x": 1.3, "y": 64.0, "z": 0.5}, "yaw": -90.0, "pitch": 0.0},
            {"position": {"x": 2.0, "y": 64.0, "z": 0.5}, "yaw": -90.0, "pitch": 0.0},
        ]
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "state", side_effect=states),
            patch.object(MinecraftRemote, "key") as key,
            patch.object(MinecraftRemote, "release_all") as release_all,
            patch.object(MinecraftRemote, "_align_heading", side_effect=lambda yaw, state, **kwargs: state),
            patch.object(MinecraftRemote, "_steer_toward", return_value={}) as steer,
        ):
            result = client.walk_to_block(
                2,
                64,
                0,
                stop_distance=0.5,
                tolerance=0.1,
                pathfinding=False,
            )

        self.assertEqual(result["position"]["x"], 2.0)
        self.assertEqual(key.call_args_list.count(call("forward", True, blocking=False)), 1)
        self.assertGreaterEqual(steer.call_count, 2)
        release_all.assert_called_once_with()

    def test_navigation_path_slows_without_stopping_for_a_sharp_corner(self) -> None:
        states = [
            {"position": {"x": 0.5, "y": 64.0, "z": 0.5}, "yaw": 0.0, "pitch": 0.0},
            {"position": {"x": 0.5, "y": 64.0, "z": 0.5}, "yaw": 0.0, "pitch": 0.0},
            {"position": {"x": 1.5, "y": 64.0, "z": 0.5}, "yaw": -90.0, "pitch": 0.0},
            {"position": {"x": 2.2, "y": 64.0, "z": 0.5}, "yaw": -90.0, "pitch": 0.0},
            {"position": {"x": 2.5, "y": 64.0, "z": 1.5}, "yaw": 0.0, "pitch": 0.0},
            {"position": {"x": 2.5, "y": 64.0, "z": 2.2}, "yaw": 0.0, "pitch": 0.0},
        ]
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "state", side_effect=states),
            patch.object(MinecraftRemote, "key") as key,
            patch.object(MinecraftRemote, "_movement_cleanup") as cleanup,
            patch.object(MinecraftRemote, "_align_heading", side_effect=lambda yaw, state, **kwargs: state),
            patch.object(MinecraftRemote, "_steer_toward", return_value={}) as steer,
        ):
            _, finished = client._follow_navigation_path(
                ((0, 64, 0), (2, 64, 0), (2, 64, 2)),
                {"x": 10.5, "y": 64.5, "z": 10.5},
                accepted_distance=0.1,
                sprint=False,
                steering_seconds=0.05,
                waypoint_tolerance=0.4,
                stuck_seconds=1.0,
                deadline=time.monotonic() + 2.0,
            )

        self.assertTrue(finished)
        self.assertEqual(key.call_args_list.count(call("forward", True, blocking=False)), 1)
        self.assertNotIn(call("forward", False, blocking=False), key.call_args_list)
        key.assert_any_call("sneak", True, blocking=False)
        key.assert_any_call("sneak", False, blocking=False)
        self.assertGreaterEqual(steer.call_count, 3)
        cleanup.assert_called_once_with()

    def test_navigation_accepts_a_waypoint_passed_inside_corridor(self) -> None:
        self.assertTrue(
            MinecraftRemote._passed_waypoint(
                {"x": 2.8, "z": 0.6},
                (0, 64, 0),
                (2, 64, 0),
                tolerance=0.6,
            )
        )
        self.assertFalse(
            MinecraftRemote._passed_waypoint(
                {"x": 2.8, "z": 1.6},
                (0, 64, 0),
                (2, 64, 0),
                tolerance=0.6,
            )
        )
        self.assertFalse(
            MinecraftRemote._passed_waypoint(
                {"x": 2.3, "z": 0.5},
                (0, 64, 0),
                (2, 64, 0),
                tolerance=0.6,
            )
        )

    def test_navigation_sideways_motion_does_not_hide_a_stall(self) -> None:
        states = [
            {"position": {"x": 0.5, "y": 64.0, "z": 0.5}, "yaw": 0.0, "pitch": 0.0},
            {"position": {"x": 0.5, "y": 64.0, "z": 0.8}, "yaw": 0.0, "pitch": 0.0},
            {"position": {"x": 0.5, "y": 64.0, "z": 1.1}, "yaw": 0.0, "pitch": 0.0},
            {"position": {"x": 0.5, "y": 64.0, "z": 1.4}, "yaw": 0.0, "pitch": 0.0},
            {"position": {"x": 0.5, "y": 64.0, "z": 1.7}, "yaw": 0.0, "pitch": 0.0},
            {"position": {"x": 0.5, "y": 64.0, "z": 2.0}, "yaw": 0.0, "pitch": 0.0},
        ]
        clock = itertools.count()
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "state", side_effect=states),
            patch.object(MinecraftRemote, "key") as key,
            patch.object(MinecraftRemote, "_movement_cleanup") as cleanup,
            patch.object(MinecraftRemote, "_align_heading", side_effect=lambda yaw, state, **kwargs: state),
            patch.object(MinecraftRemote, "_steer_toward", return_value={}),
            patch("minecraft_remote.client.time.monotonic", side_effect=lambda: next(clock) * 0.1),
        ):
            _, finished = client._follow_navigation_path(
                ((0, 64, 0), (3, 64, 0)),
                {"x": 20.5, "y": 64.5, "z": 0.5},
                accepted_distance=0.1,
                sprint=False,
                steering_seconds=0.05,
                waypoint_tolerance=0.4,
                stuck_seconds=0.15,
                deadline=10.0,
            )

        self.assertFalse(finished)
        key.assert_any_call("jump", True, seconds=0.25, blocking=False)
        cleanup.assert_called_once_with()

    def test_navigation_replans_instead_of_chasing_a_missed_waypoint(self) -> None:
        states = [
            {"position": {"x": 0.5, "y": 64.0, "z": 0.5}, "yaw": -90.0, "pitch": 0.0},
            {"position": {"x": 1.8, "y": 64.0, "z": 2.0}, "yaw": -90.0, "pitch": 0.0},
        ]
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "state", side_effect=states),
            patch.object(MinecraftRemote, "key"),
            patch.object(MinecraftRemote, "_movement_cleanup") as cleanup,
            patch.object(MinecraftRemote, "_align_heading", side_effect=lambda yaw, state, **kwargs: state),
            patch.object(MinecraftRemote, "_steer_toward") as steer,
        ):
            result, finished = client._follow_navigation_path(
                ((0, 64, 0), (1, 64, 0)),
                {"x": 20.5, "y": 64.5, "z": 0.5},
                accepted_distance=0.1,
                sprint=False,
                steering_seconds=0.05,
                waypoint_tolerance=0.4,
                stuck_seconds=1.0,
                deadline=time.monotonic() + 2.0,
            )

        self.assertFalse(finished)
        self.assertEqual(result["position"]["z"], 2.0)
        steer.assert_not_called()
        cleanup.assert_called_once_with()

    def test_navigation_stops_forward_for_a_near_reversal(self) -> None:
        states = [
            {"position": {"x": 0.5, "y": 64.0, "z": 0.5}, "yaw": -90.0, "pitch": 0.0},
            {"position": {"x": 1.2, "y": 64.0, "z": 0.5}, "yaw": -90.0, "pitch": 0.0},
            {"position": {"x": 0.6, "y": 64.0, "z": 0.5}, "yaw": 90.0, "pitch": 0.0},
        ]
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "state", side_effect=states),
            patch.object(MinecraftRemote, "key") as key,
            patch.object(MinecraftRemote, "_movement_cleanup"),
            patch.object(MinecraftRemote, "_align_heading", side_effect=lambda yaw, state, **kwargs: state),
            patch.object(MinecraftRemote, "_steer_toward", return_value={}),
        ):
            _, finished = client._follow_navigation_path(
                ((0, 64, 0), (1, 64, 0), (0, 64, 0)),
                {"x": 20.5, "y": 64.5, "z": 0.5},
                accepted_distance=0.1,
                sprint=False,
                steering_seconds=0.05,
                waypoint_tolerance=0.4,
                stuck_seconds=1.0,
                deadline=time.monotonic() + 2.0,
            )

        self.assertTrue(finished)
        key.assert_any_call("forward", False, blocking=False)
        self.assertEqual(key.call_args_list.count(call("forward", True, blocking=False)), 2)

    def test_navigation_triggers_one_jump_per_uphill_waypoint(self) -> None:
        states = [
            {"position": {"x": 0.5, "y": 64.0, "z": 0.5}, "block_y": 64, "yaw": -90.0, "pitch": 0.0},
            {"position": {"x": 1.0, "y": 64.0, "z": 0.5}, "block_y": 64, "yaw": -90.0, "pitch": 0.0},
            {"position": {"x": 2.0, "y": 64.0, "z": 0.5}, "block_y": 64, "yaw": -90.0, "pitch": 0.0},
            {"position": {"x": 3.1, "y": 65.0, "z": 0.5}, "block_y": 65, "yaw": -90.0, "pitch": 0.0},
        ]
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "state", side_effect=states),
            patch.object(MinecraftRemote, "key") as key,
            patch.object(MinecraftRemote, "_movement_cleanup"),
            patch.object(MinecraftRemote, "_align_heading", side_effect=lambda yaw, state, **kwargs: state),
            patch.object(MinecraftRemote, "_steer_toward", return_value={}),
        ):
            _, finished = client._follow_navigation_path(
                ((0, 64, 0), (3, 65, 0)),
                {"x": 20.5, "y": 65.5, "z": 0.5},
                accepted_distance=0.1,
                sprint=False,
                steering_seconds=0.05,
                waypoint_tolerance=0.5,
                stuck_seconds=1.0,
                deadline=time.monotonic() + 2.0,
            )

        self.assertTrue(finished)
        self.assertEqual(key.call_args_list.count(call("jump", True, seconds=0.22, blocking=False)), 1)

    def test_large_heading_error_is_aligned_before_movement(self) -> None:
        state = {"position": {"x": 0.5, "y": 64.0, "z": 0.5}, "yaw": 0.0, "pitch": 0.0}
        aligned = {**state, "yaw": 90.0}
        client = MinecraftRemote()

        with patch.object(MinecraftRemote, "set_look", return_value=aligned) as set_look:
            result = client._align_heading(
                90.0,
                state,
                steering_seconds=0.1,
                deadline=time.monotonic() + 2.0,
            )

        self.assertIs(result, aligned)
        set_look.assert_called_once_with(90.0, 0.0, seconds=0.375)

    def test_smooth_steering_sends_one_socket_update(self) -> None:
        state = {"position": {"x": 0.5, "y": 64.0, "z": 0.5}, "yaw": 0.0, "pitch": 0.0}
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "call", return_value=state) as call_method,
            patch("minecraft_remote.client.time.sleep") as sleep,
        ):
            client._steer_toward(90.0, 0.0, 0.1, state)

        call_method.assert_called_once_with("set_look", yaw=24.0, pitch=0.0, seconds=0.1)
        sleep.assert_called_once()

    def test_animated_look_uses_one_mod_side_interpolation_request(self) -> None:
        state = {"position": {"x": 0.5, "y": 64.0, "z": 0.5}, "yaw": 90.0, "pitch": -10.0}
        client = MinecraftRemote()

        with (
            patch.object(MinecraftRemote, "call", return_value=state) as call_method,
            patch("minecraft_remote.client.time.sleep") as sleep,
        ):
            result = client.set_look(90.0, -10.0, seconds=0.4, steps=2)

        self.assertIs(result, state)
        self.assertEqual(
            call_method.call_args_list,
            [
                call("set_look", yaw=90.0, pitch=-10.0, seconds=0.4),
                call("state"),
            ],
        )
        sleep.assert_called_once()


if __name__ == "__main__":
    unittest.main()
