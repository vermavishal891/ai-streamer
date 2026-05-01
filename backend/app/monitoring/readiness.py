from __future__ import annotations

from collections.abc import Mapping


REQUIRED_RUNTIME_ENV = [
    "OBS_WEBSOCKET_PASSWORD",
    "TWITCH_CLIENT_ID",
    "TWITCH_ACCESS_TOKEN",
    "TWITCH_BROADCASTER_ID",
    "TWITCH_BOT_USER_ID",
]


def build_readiness_snapshot(env: Mapping[str, str | None]) -> dict[str, object]:
    checks = {}
    missing = []
    for name in REQUIRED_RUNTIME_ENV:
        ok = bool((env.get(name) or "").strip())
        checks[name] = {
            "ok": ok,
            "source": "env",
        }
        if not ok:
            missing.append(name)
    return {
        "ready": not missing,
        "missing": missing,
        "checks": checks,
    }
