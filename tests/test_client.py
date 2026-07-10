from __future__ import annotations

import json
import threading
import time
import unittest
from collections import deque
from unittest.mock import patch

from minecraft_remote import MinecraftRemote, MinecraftRemoteError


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
            with self.assertRaisesRegex(MinecraftRemoteError, "command_failed: Game is paused"):
                MinecraftRemote().key("forward")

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


if __name__ == "__main__":
    unittest.main()
