from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlencode


TWITCH_AUTHORIZE_URL = "https://id.twitch.tv/oauth2/authorize"
TWITCH_TOKEN_URL = "https://id.twitch.tv/oauth2/token"


def required_chat_scopes() -> list[str]:
    return [
        "user:read:chat",
        "user:write:chat",
        "user:bot",
        "channel:bot",
    ]


@dataclass(slots=True)
class TwitchOAuthConfig:
    client_id: str
    redirect_uri: str
    scopes: list[str] | None = None

    def authorization_url(self, state: str) -> str:
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": " ".join(self.scopes or required_chat_scopes()),
            "state": state,
        }
        return f"{TWITCH_AUTHORIZE_URL}?{urlencode(params)}"

    def token_exchange_payload(self, code: str, client_secret: str) -> dict[str, str]:
        return {
            "client_id": self.client_id,
            "client_secret": client_secret,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": self.redirect_uri,
        }

    def refresh_payload(self, refresh_token: str, client_secret: str) -> dict[str, str]:
        return {
            "client_id": self.client_id,
            "client_secret": client_secret,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }
