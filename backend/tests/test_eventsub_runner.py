import asyncio
import json

from app.twitch.eventsub_runner import EventSubWebSocketRunner


def test_eventsub_runner_handles_welcome_and_builds_subscription():
    runner = EventSubWebSocketRunner(
        broadcaster_user_id="broadcaster-1",
        bot_user_id="bot-1",
    )
    raw = json.dumps(
        {
            "metadata": {"message_type": "session_welcome"},
            "payload": {"session": {"id": "session-abc"}},
        }
    )

    result = asyncio.run(runner.handle_raw(raw))

    assert result["type"] == "welcome"
    assert result["subscription"]["transport"]["session_id"] == "session-abc"
    assert result["subscription"]["condition"]["broadcaster_user_id"] == "broadcaster-1"


def test_eventsub_runner_routes_chat_notifications_to_callback():
    seen = []

    async def on_chat(message):
        seen.append((message.user_login, message.text))
        return {"handled": True}

    runner = EventSubWebSocketRunner(
        broadcaster_user_id="broadcaster-1",
        bot_user_id="bot-1",
        on_chat_message=on_chat,
    )
    raw = json.dumps(
        {
            "metadata": {
                "message_id": "msg-1",
                "message_type": "notification",
                "subscription_type": "channel.chat.message",
            },
            "payload": {
                "event": {
                    "message_id": "chat-msg-1",
                    "chatter_user_login": "viewer",
                    "message": {"text": "!stats"},
                }
            },
        }
    )

    result = asyncio.run(runner.handle_raw(raw))

    assert seen == [("viewer", "!stats")]
    assert result == {"type": "chat", "handled": True}


def test_eventsub_runner_can_create_subscription_on_welcome():
    seen = []

    async def on_welcome(subscription):
        seen.append(subscription)
        return {"created": True}

    runner = EventSubWebSocketRunner(
        broadcaster_user_id="broadcaster-1",
        bot_user_id="bot-1",
        on_welcome=on_welcome,
    )
    raw = json.dumps(
        {
            "metadata": {"message_type": "session_welcome"},
            "payload": {"session": {"id": "session-abc"}},
        }
    )

    result = asyncio.run(runner.handle_raw(raw))

    assert seen[0]["transport"]["session_id"] == "session-abc"
    assert result["subscription_result"] == {"created": True}
