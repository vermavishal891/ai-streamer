from __future__ import annotations

from app.schemas import ChatMessage


def build_chat_message_subscription_payload(
    session_id: str,
    broadcaster_user_id: str,
    bot_user_id: str,
) -> dict:
    return {
        "type": "channel.chat.message",
        "version": "1",
        "condition": {
            "broadcaster_user_id": broadcaster_user_id,
            "user_id": bot_user_id,
        },
        "transport": {
            "method": "websocket",
            "session_id": session_id,
        },
    }


class EventSubMessageParser:
    def __init__(self):
        self._seen_message_ids: set[str] = set()

    def parse(self, raw: dict) -> ChatMessage | None:
        metadata = raw.get("metadata", {})
        message_id = metadata.get("message_id")
        if message_id in self._seen_message_ids:
            return None
        if message_id:
            self._seen_message_ids.add(message_id)

        if metadata.get("message_type") != "notification":
            return None
        if metadata.get("subscription_type") != "channel.chat.message":
            return None

        event = raw.get("payload", {}).get("event", {})
        message = event.get("message", {})
        text = message.get("text", "")
        user_login = event.get("chatter_user_login", "")
        chat_message_id = event.get("message_id") or message_id or ""
        if not text or not user_login:
            return None
        return ChatMessage(
            message_id=chat_message_id,
            user_login=user_login,
            text=text,
        )
