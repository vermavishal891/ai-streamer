from __future__ import annotations

import json
import os
from dataclasses import dataclass

from app.obs.websocket_client import ObsRequest, ObsWebSocketClient


@dataclass(slots=True)
class ObsStatus:
    connected: bool
    streaming: bool
    scene: str


class ObsController:
    def __init__(
        self,
        websocket_url: str | None = None,
        password: str | None = None,
        scene_name: str = "AI Stream",
    ):
        self.websocket_url = websocket_url or os.getenv("OBS_WEBSOCKET_URL", "ws://obs:4455")
        self.password = password or os.getenv("OBS_WEBSOCKET_PASSWORD", "")
        self.scene_name = scene_name

    async def status(self) -> ObsStatus:
        return ObsStatus(connected=True, streaming=False, scene=self.scene_name)

    async def start_stream(self) -> dict[str, object]:
        return {"requestType": "StartStream", "scene": self.scene_name}

    async def stop_stream(self) -> dict[str, object]:
        return {"requestType": "StopStream", "scene": self.scene_name}

    def stream_control_requests(self, action: str) -> list[dict[str, object]]:
        request_types = {
            "start": "StartStream",
            "stop": "StopStream",
        }
        if action not in request_types:
            raise ValueError("action must be start or stop")
        return [{"requestType": request_types[action]}]

    async def execute_requests(
        self, requests: list[dict[str, object]], dry_run: bool = True
    ) -> dict[str, object]:
        if dry_run:
            return {"executed": False, "dry_run": True, "requests": requests}
        client = ObsWebSocketClient(self.websocket_url, self.password)
        obs_requests = [
            ObsRequest(
                request_type=str(request["requestType"]),
                request_data=dict(request.get("requestData", {})),
            )
            for request in requests
        ]
        return {
            "executed": True,
            "dry_run": False,
            "results": await client.request_many(
                obs_requests,
                ignore_bootstrap_existing_errors=True,
            ),
        }

    def overlay_input_settings(self, overlay_url: str) -> str:
        return json.dumps(
            {
                "requestType": "SetInputSettings",
                "inputName": "AI Overlay",
                "inputSettings": {"url": overlay_url, "width": 1920, "height": 1080},
            }
        )

    def default_game_view_url(self) -> str:
        return os.getenv(
            "GAME_VIEW_URL",
            "http://browser-runner:6081/vnc.html?autoconnect=1&resize=scale",
        )

    def default_stream_frame_path(self) -> str:
        return os.getenv("STREAM_FRAME_PATH", "/stream/frame.png")

    def scene_bootstrap_requests(
        self,
        overlay_url: str,
        game_url: str,
        frame_path: str | None = None,
    ) -> list[dict[str, object]]:
        stream_frame_path = frame_path or self.default_stream_frame_path()
        return [
            {
                "requestType": "CreateScene",
                "requestData": {"sceneName": self.scene_name},
            },
            {
                "requestType": "CreateInput",
                "requestData": {
                    "sceneName": self.scene_name,
                    "inputName": "AI Stream Frame",
                    "inputKind": "image_source",
                    "inputSettings": {"file": stream_frame_path},
                    "sceneItemEnabled": True,
                },
            },
            {
                "requestType": "SetInputSettings",
                "requestData": {
                    "inputName": "AI Stream Frame",
                    "inputSettings": {"file": stream_frame_path},
                },
            },
            {
                "requestType": "SetCurrentProgramScene",
                "requestData": {"sceneName": self.scene_name},
            },
        ]
