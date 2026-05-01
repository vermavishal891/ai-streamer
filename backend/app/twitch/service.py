from __future__ import annotations

import os

from app.schemas import ChatMessage
from app.twitch.eventsub import build_chat_message_subscription_payload


class TwitchService:
    def __init__(
        self,
        client_id: str | None = None,
        access_token: str | None = None,
        broadcaster_id: str | None = None,
        bot_user_id: str | None = None,
        chat_send_enabled: bool | None = None,
    ):
        self.client_id = client_id or os.getenv("TWITCH_CLIENT_ID", "")
        self.access_token = access_token or os.getenv("TWITCH_ACCESS_TOKEN", "")
        self.broadcaster_id = broadcaster_id or os.getenv("TWITCH_BROADCASTER_ID", "")
        self.bot_user_id = bot_user_id or os.getenv("TWITCH_BOT_USER_ID", "")
        self.chat_send_enabled = (
            chat_send_enabled
            if chat_send_enabled is not None
            else os.getenv("TWITCH_CHAT_SEND_ENABLED", "false").lower() in {"1", "true", "yes"}
        )

    async def maybe_send_chat_message(self, message: str, reply_to: str | None = None) -> dict:
        if not self.chat_send_enabled:
            return {
                "is_sent": False,
                "drop_reason": {
                    "code": "chat_send_disabled",
                    "message": "Set TWITCH_CHAT_SEND_ENABLED=true to send live chat replies",
                },
            }
        return await self.send_chat_message(message, reply_to=reply_to)

    async def send_chat_message(self, message: str, reply_to: str | None = None) -> dict:
        if not all([self.client_id, self.access_token, self.broadcaster_id, self.bot_user_id]):
            return {
                "is_sent": False,
                "drop_reason": {"code": "missing_credentials", "message": "Twitch not configured"},
            }
        import httpx

        payload = {
            "broadcaster_id": self.broadcaster_id,
            "sender_id": self.bot_user_id,
            "message": message[:500],
        }
        if reply_to:
            payload["reply_parent_message_id"] = reply_to
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                "https://api.twitch.tv/helix/chat/messages",
                headers={
                    "Authorization": f"Bearer {self.access_token}",
                    "Client-Id": self.client_id,
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            return response.json()["data"][0]

    async def create_chat_message_subscription(self, eventsub_session_id: str) -> dict:
        payload = build_chat_message_subscription_payload(
            session_id=eventsub_session_id,
            broadcaster_user_id=self.broadcaster_id,
            bot_user_id=self.bot_user_id,
        )
        if not all([self.client_id, self.access_token, self.broadcaster_id, self.bot_user_id]):
            return {
                "created": False,
                "reason": "missing_credentials",
                "payload": payload,
            }
        import httpx

        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                "https://api.twitch.tv/helix/eventsub/subscriptions",
                headers={
                    "Authorization": f"Bearer {self.access_token}",
                    "Client-Id": self.client_id,
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            return response.json()

    async def eventsub_websocket_url(self) -> str:
        return "wss://eventsub.wss.twitch.tv/ws?keepalive_timeout_seconds=30"
