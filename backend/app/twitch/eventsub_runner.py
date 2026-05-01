from __future__ import annotations

import json
from collections.abc import Awaitable, Callable

from app.schemas import ChatMessage
from app.twitch.eventsub import (
    EventSubMessageParser,
    build_chat_message_subscription_payload,
)


ChatHandler = Callable[[ChatMessage], Awaitable[dict]]
WelcomeHandler = Callable[[dict], Awaitable[dict]]


class EventSubWebSocketRunner:
    def __init__(
        self,
        broadcaster_user_id: str,
        bot_user_id: str,
        on_chat_message: ChatHandler | None = None,
        on_welcome: WelcomeHandler | None = None,
        parser: EventSubMessageParser | None = None,
    ):
        self.broadcaster_user_id = broadcaster_user_id
        self.bot_user_id = bot_user_id
        self.on_chat_message = on_chat_message
        self.on_welcome = on_welcome
        self.parser = parser or EventSubMessageParser()
        self.session_id: str | None = None

    async def handle_raw(self, raw: str) -> dict:
        message = json.loads(raw)
        metadata = message.get("metadata", {})
        message_type = metadata.get("message_type")
        if message_type == "session_welcome":
            self.session_id = message.get("payload", {}).get("session", {}).get("id")
            subscription = build_chat_message_subscription_payload(
                session_id=self.session_id or "",
                broadcaster_user_id=self.broadcaster_user_id,
                bot_user_id=self.bot_user_id,
            )
            subscription_result = None
            if self.on_welcome is not None:
                subscription_result = await self.on_welcome(subscription)
            return {
                "type": "welcome",
                "session_id": self.session_id,
                "subscription": subscription,
                "subscription_result": subscription_result,
            }
        if message_type == "session_keepalive":
            return {"type": "keepalive"}

        chat_message = self.parser.parse(message)
        if chat_message is None:
            return {"type": "ignored"}
        if self.on_chat_message is None:
            return {"type": "chat", "handled": False}
        result = await self.on_chat_message(chat_message)
        return {"type": "chat", **result}

    async def run_forever(self, websocket_url: str) -> None:
        import websockets

        async with websockets.connect(websocket_url) as websocket:
            async for raw in websocket:
                await self.handle_raw(raw)
