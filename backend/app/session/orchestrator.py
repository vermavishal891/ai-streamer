from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from uuid import uuid4

from app.agents.discovery import GameDiscoveryAgent
from app.personality.engine import PersonalityEngine
from app.schemas import SessionState, SessionStatus, StreamConfig, utc_now


class SessionOrchestrator:
    def __init__(
        self,
        config: StreamConfig,
        discovery: GameDiscoveryAgent,
        random_seed: int | None = None,
        clock: Callable[[], datetime] | None = None,
    ):
        self.config = config
        self.discovery = discovery
        self.personality_engine = PersonalityEngine(random_seed=random_seed)
        self.clock = clock or utc_now
        self._current: SessionState | None = None

    def start(self, today: date | None = None) -> SessionState:
        if self._current and self._current.status == SessionStatus.RUNNING:
            return self._current
        today = today or self.clock().astimezone(_zoneinfo_for(self.config.timezone)).date()
        personality = self.personality_engine.resolve_for_session(
            mode=self.config.personality_mode,
            today=today,
            schedule=self.config.daily_personality_schedule,
            manual_override=self.config.manual_personality,
        )
        games = self.discovery.discover(
            categories=self.config.game_categories,
            limit=max(1, self.config.number_of_games),
        )
        if not games:
            raise RuntimeError("No safe browser games available")
        self._current = SessionState(
            session_id=str(uuid4()),
            status=SessionStatus.RUNNING,
            locked_personality=personality,
            current_game=games[0],
            started_at=self.clock(),
            config_snapshot=self.config.to_dict(),
        )
        return self._current

    def current(self) -> SessionState:
        if not self._current:
            raise RuntimeError("No active session")
        self._apply_time_rules()
        return self._current

    def stop(self) -> SessionState:
        session = self.current()
        session.status = SessionStatus.STOPPED
        return session

    def next_game(self) -> SessionState:
        session = self.current()
        if session.status != SessionStatus.RUNNING:
            raise RuntimeError("Stream session is not running")
        return self._advance_game(session)

    def _advance_game(self, session: SessionState) -> SessionState:
        games = self.discovery.discover(
            categories=self.config.game_categories,
            limit=session.games_played + 1,
        )
        if len(games) <= session.games_played:
            raise RuntimeError("No additional safe games available")
        session.current_game = games[session.games_played]
        session.games_played += 1
        return session

    def _apply_time_rules(self) -> None:
        session = self._current
        if not session or session.status != SessionStatus.RUNNING:
            return
        elapsed = max(0.0, (self.clock() - session.started_at).total_seconds())
        if elapsed >= self.config.total_stream_time:
            session.status = SessionStatus.STOPPED
            return
        expected_games_played = min(
            self.config.number_of_games,
            int(elapsed // self.config.time_per_game) + 1,
        )
        while session.games_played < expected_games_played:
            try:
                self._advance_game(session)
            except RuntimeError:
                break

    def override_personality(self, personality_key: str) -> None:
        if self._current and self._current.status == SessionStatus.RUNNING:
            raise RuntimeError("Personality is locked for the active session")
        self.config.manual_personality = personality_key


def _zoneinfo_for(name: str):
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        if name in {"Asia/Kolkata", "Asia/Calcutta"}:
            return timezone(timedelta(hours=5, minutes=30))
        if name in {"UTC", "Etc/UTC"}:
            return timezone.utc
        raise
