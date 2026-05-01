from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass, field
from uuid import uuid4


@dataclass(slots=True)
class ObsRequest:
    request_type: str
    request_data: dict = field(default_factory=dict)
    request_id: str = field(default_factory=lambda: str(uuid4()))


class ObsWebSocketProtocol:
    @staticmethod
    def identify_message(password: str, hello: dict) -> dict:
        payload = {"rpcVersion": 1}
        auth = ObsWebSocketProtocol.authentication_response(password, hello)
        if auth:
            payload["authentication"] = auth
        return {"op": 1, "d": payload}

    @staticmethod
    def authentication_response(password: str, hello: dict) -> str | None:
        authentication = hello.get("d", {}).get("authentication")
        if not password or not authentication:
            return None
        salt = authentication["salt"]
        challenge = authentication["challenge"]
        secret = base64.b64encode(
            hashlib.sha256((password + salt).encode("utf-8")).digest()
        ).decode("utf-8")
        return base64.b64encode(
            hashlib.sha256((secret + challenge).encode("utf-8")).digest()
        ).decode("utf-8")

    @staticmethod
    def request_message(request: ObsRequest) -> dict:
        return {
            "op": 6,
            "d": {
                "requestType": request.request_type,
                "requestId": request.request_id,
                "requestData": request.request_data,
            },
        }


class ObsWebSocketClient:
    def __init__(self, websocket_url: str, password: str):
        self.websocket_url = websocket_url
        self.password = password

    async def request(self, request: ObsRequest) -> dict:
        import websockets

        async with websockets.connect(self.websocket_url) as websocket:
            hello = json.loads(await websocket.recv())
            await websocket.send(
                json.dumps(ObsWebSocketProtocol.identify_message(self.password, hello))
            )
            identified = json.loads(await websocket.recv())
            if identified.get("op") != 2:
                raise RuntimeError(f"OBS identify failed: {identified}")
            await websocket.send(json.dumps(ObsWebSocketProtocol.request_message(request)))
            response = json.loads(await websocket.recv())
            data = response.get("d", {})
            status = data.get("requestStatus", {})
            if status and not status.get("result", False):
                raise RuntimeError(status.get("comment", "OBS request failed"))
            return data

    async def request_many(
        self,
        requests: list[ObsRequest],
        ignore_bootstrap_existing_errors: bool = False,
    ) -> list[dict]:
        results = []
        for request in requests:
            try:
                results.append(await self.request(request))
            except RuntimeError as exc:
                if ignore_bootstrap_existing_errors and is_ignorable_obs_bootstrap_error(exc):
                    results.append(
                        {
                            "requestType": request.request_type,
                            "ignored": True,
                            "reason": str(exc),
                        }
                    )
                    continue
                raise
        return results


def is_ignorable_obs_bootstrap_error(exc: RuntimeError) -> bool:
    lowered = str(exc).lower()
    return "already exists" in lowered and ("scene" in lowered or "input" in lowered)
