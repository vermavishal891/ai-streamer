from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from app.schemas import TwitchCommandResult


class TwitchCommandRouter:
    def __init__(
        self,
        clock: Callable[[], datetime] | None = None,
        cooldown_seconds: int = 30,
    ):
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.cooldown_seconds = cooldown_seconds
        self._last_used: dict[tuple[str, str], datetime] = {}

    def handle(
        self, message: str, user_login: str, state: dict[str, object]
    ) -> TwitchCommandResult:
        command = message.strip().split(" ", 1)[0].lower()
        if command == "!game":
            return TwitchCommandResult(
                accepted=True,
                message=f"Current game: {state.get('game_title', 'unknown')}.",
            )
        if command == "!personality":
            return TwitchCommandResult(
                accepted=True,
                message=f"Today I am locked as {state.get('personality_name', 'unknown')}.",
            )
        if command == "!stats":
            stats = state.get("stats", {})
            if not isinstance(stats, dict):
                stats = {}
            return TwitchCommandResult(
                accepted=True,
                message=(
                    f"{stats.get('games_played', 0)} games, "
                    f"{stats.get('deaths', 0)} deaths, "
                    f"best score {stats.get('best_score', 0)}."
                ),
            )
        if command in {"!next", "!chaos"}:
            limited = self._rate_limited(command, user_login)
            if limited:
                return TwitchCommandResult(
                    accepted=False,
                    message=f"{command} is on cooldown. The chaos has paperwork.",
                )
            action = "request_next_game" if command == "!next" else "request_chaos"
            message_text = (
                "Next-game request queued for streamer judgment."
                if command == "!next"
                else "Safe chaos queued. No policy crimes, just questionable routing."
            )
            return TwitchCommandResult(True, message_text, action)
        return TwitchCommandResult(False, "Unknown command.")

    def _rate_limited(self, command: str, user_login: str) -> bool:
        now = self.clock()
        key = (command, user_login.lower())
        last = self._last_used.get(key)
        if last and (now - last).total_seconds() < self.cooldown_seconds:
            return True
        self._last_used[key] = now
        return False
