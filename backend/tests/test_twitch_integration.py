from app.twitch.auth import TwitchOAuthConfig, required_chat_scopes
from app.twitch.eventsub import (
    EventSubMessageParser,
    build_chat_message_subscription_payload,
)
from app.twitch.service import TwitchService


def test_oauth_url_contains_required_chat_scopes_redirect_and_state():
    config = TwitchOAuthConfig(
        client_id="client-123",
        redirect_uri="http://localhost:8000/api/twitch/oauth/callback",
    )

    url = config.authorization_url(state="state-abc")

    assert "client_id=client-123" in url
    assert "redirect_uri=http%3A%2F%2Flocalhost%3A8000%2Fapi%2Ftwitch%2Foauth%2Fcallback" in url
    assert "response_type=code" in url
    assert "state=state-abc" in url
    for scope in required_chat_scopes():
        assert scope.replace(":", "%3A") in url


def test_oauth_config_builds_token_exchange_and_refresh_payloads():
    config = TwitchOAuthConfig(
        client_id="client-123",
        redirect_uri="http://localhost:8000/api/twitch/oauth/callback",
    )

    exchange = config.token_exchange_payload(code="code-abc", client_secret="secret-xyz")
    refresh = config.refresh_payload(refresh_token="refresh-abc", client_secret="secret-xyz")

    assert exchange["grant_type"] == "authorization_code"
    assert exchange["code"] == "code-abc"
    assert exchange["client_secret"] == "secret-xyz"
    assert refresh["grant_type"] == "refresh_token"
    assert refresh["refresh_token"] == "refresh-abc"


def test_builds_eventsub_channel_chat_message_websocket_subscription():
    payload = build_chat_message_subscription_payload(
        session_id="session-123",
        broadcaster_user_id="broadcaster-1",
        bot_user_id="bot-1",
    )

    assert payload == {
        "type": "channel.chat.message",
        "version": "1",
        "condition": {
            "broadcaster_user_id": "broadcaster-1",
            "user_id": "bot-1",
        },
        "transport": {
            "method": "websocket",
            "session_id": "session-123",
        },
    }


def test_eventsub_parser_extracts_chat_messages_and_dedupes_message_ids():
    parser = EventSubMessageParser()
    raw = {
        "metadata": {
            "message_id": "msg-1",
            "message_type": "notification",
            "subscription_type": "channel.chat.message",
        },
        "payload": {
            "event": {
                "message_id": "chat-msg-1",
                "chatter_user_login": "viewer32",
                "message": {"text": "!game"},
            }
        },
    }

    first = parser.parse(raw)
    second = parser.parse(raw)

    assert first is not None
    assert first.message_id == "chat-msg-1"
    assert first.user_login == "viewer32"
    assert first.text == "!game"
    assert second is None


def test_twitch_service_skips_chat_send_until_enabled():
    service = TwitchService(
        client_id="client-1",
        access_token="token-1",
        broadcaster_id="broadcaster-1",
        bot_user_id="bot-1",
        chat_send_enabled=False,
    )

    import asyncio

    result = asyncio.run(service.maybe_send_chat_message("hello chat"))

    assert result["is_sent"] is False
    assert result["drop_reason"]["code"] == "chat_send_disabled"
