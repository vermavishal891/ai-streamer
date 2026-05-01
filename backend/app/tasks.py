from __future__ import annotations

from app.celery_app import celery_app
from app.safety.dark_humor import DarkHumorSafetyFilter
from app.twitch.eventsub_runner import EventSubWebSocketRunner
from app.twitch.service import TwitchService


@celery_app.task(name="app.tasks.heartbeat")
def heartbeat() -> dict[str, str]:
    return {"status": "alive"}


@celery_app.task(name="app.tasks.validate_speech")
def validate_speech(text: str) -> dict:
    return DarkHumorSafetyFilter().validate(text).to_dict()


@celery_app.task(name="app.tasks.eventsub_runner_config")
def eventsub_runner_config() -> dict:
    service = TwitchService()
    runner = EventSubWebSocketRunner(
        broadcaster_user_id=service.broadcaster_id,
        bot_user_id=service.bot_user_id,
    )
    return {
        "websocket_url": "wss://eventsub.wss.twitch.tv/ws?keepalive_timeout_seconds=30",
        "broadcaster_user_id_set": bool(runner.broadcaster_user_id),
        "bot_user_id_set": bool(runner.bot_user_id),
    }
