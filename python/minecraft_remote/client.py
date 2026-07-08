from __future__ import annotations

import itertools
import json
import math
import time
from dataclasses import dataclass, field
from typing import Any, Iterable, Iterator

from websocket import create_connection


class MinecraftRemoteError(RuntimeError):
    pass


@dataclass(slots=True)
class MinecraftRemote:
    url: str = "ws://127.0.0.1:8765"
    timeout: float = 10.0
    _ids: Iterator[int] = field(init=False, repr=False)
    _ws: Any | None = field(init=False, default=None, repr=False)

    def __post_init__(self) -> None:
        self._ids = itertools.count(1)

    def __enter__(self) -> "MinecraftRemote":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def connect(self) -> None:
        if self._ws is None:
            self._ws = create_connection(self.url, timeout=self.timeout)

    def close(self) -> None:
        if self._ws is not None:
            self._ws.close()
            self._ws = None

    def call(self, method: str, **params: Any) -> dict[str, Any]:
        self.connect()
        request_id = next(self._ids)
        payload = {"id": request_id, "method": method, "params": params}
        self._ws.send(json.dumps(payload))

        while True:
            response = json.loads(self._ws.recv())
            if response.get("id") != request_id:
                continue
            if "error" in response:
                error = response["error"]
                raise MinecraftRemoteError(f"{error.get('code')}: {error.get('message')}")
            return response.get("result", {})

    def ping(self) -> dict[str, Any]:
        return self.call("ping")

    def focus(self) -> dict[str, Any]:
        return self.call("focus")

    def chat(self, message: str) -> dict[str, Any]:
        return self.call("chat", message=message)

    def state(self) -> dict[str, Any]:
        return self.call("state")

    def scan_blocks(self, radius: int = 4) -> list[dict[str, Any]]:
        return self.call("scan_blocks", radius=radius)["blocks"]

    def scan_entities(self, radius: float = 8.0) -> list[dict[str, Any]]:
        return self.call("scan_entities", radius=radius)["entities"]

    def inventory(self) -> dict[str, Any]:
        return self.call("inventory")

    def container(self) -> dict[str, Any]:
        return self.call("container")

    def click_slot(self, slot: int, button: int = 0, click_type: str = "pickup") -> dict[str, Any]:
        return self.call("click_slot", slot=slot, button=button, click_type=click_type)

    def drag_slots(self, source: int, target: int, over: Iterable[int] = (), button: int = 0) -> dict[str, Any]:
        return self.call("drag_slots", source=source, target=target, over=list(over), button=button)

    def key(self, key: str, down: bool = True, seconds: float = 0.0) -> dict[str, Any]:
        return self.call("key", key=key, down=down, seconds=seconds)

    def press(self, key: str, seconds: float = 0.1) -> dict[str, Any]:
        result = self.key(key, True, seconds=seconds)
        time.sleep(seconds)
        return result

    def release(self, key: str) -> dict[str, Any]:
        return self.key(key, False)

    def release_all(self) -> dict[str, Any]:
        return self.call("release_all")

    def move_forward(self, seconds: float = 1.0, sprint: bool = False) -> None:
        if sprint:
            self.key("sprint", True)
        self.key("forward", True, seconds=seconds)
        time.sleep(seconds)
        if sprint:
            self.release("sprint")

    def jump(self, seconds: float = 0.2) -> dict[str, Any]:
        return self.press("jump", seconds=seconds)

    def look(
        self,
        yaw: float = 0.0,
        pitch: float = 0.0,
        seconds: float = 0.25,
        steps: int | None = None,
    ) -> dict[str, Any]:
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
        return self.call("attack")

    def use(self) -> dict[str, Any]:
        return self.call("use")

    def interact_block(self, x: int, y: int, z: int) -> dict[str, Any]:
        return self.call("interact_block", x=x, y=y, z=z)

    def interact_entity(self, entity_id: int) -> dict[str, Any]:
        return self.call("interact_entity", id=entity_id)

    def select_hotbar(self, slot: int) -> dict[str, Any]:
        return self.call("select_hotbar", slot=slot)

    def find_inventory_item(self, item_id: str) -> list[dict[str, Any]]:
        return [
            slot for slot in self.inventory()["slots"]
            if not slot.get("empty") and slot.get("item") == item_id
        ]

    def find_nearby_blocks(self, block_id: str, radius: int = 8) -> list[dict[str, Any]]:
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

    @staticmethod
    def _shortest_angle_delta(start: float, target: float) -> float:
        return (target - start + 180.0) % 360.0 - 180.0

    @staticmethod
    def _smoothstep(value: float) -> float:
        return value * value * (3.0 - 2.0 * value)

    @staticmethod
    def _clamp_pitch(pitch: float) -> float:
        return max(-90.0, min(90.0, pitch))
