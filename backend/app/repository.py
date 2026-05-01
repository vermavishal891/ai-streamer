from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import (
    ChatLog,
    Game,
    PerformanceLog,
    SafetyEvent,
    SessionLocal,
    SpeechLog,
    StreamSession,
    Strategy,
)
from app.schemas import PerformanceLog as PerformanceLogSchema
from app.schemas import SafetyDecision, SessionState, SessionStatus, StrategyNote


class StreamRepository:
    def __init__(self, session_factory: Callable[[], Session] = SessionLocal):
        self.session_factory = session_factory

    def record_session_start(self, session_state: SessionState) -> None:
        with self.session_factory() as db:
            self._upsert_game(db, session_state.current_game)
            existing = db.get(StreamSession, session_state.session_id)
            if existing is None:
                db.add(
                    StreamSession(
                        id=session_state.session_id,
                        status=session_state.status.value,
                        locked_personality=session_state.locked_personality.key,
                        current_game_url=session_state.current_game.url,
                        config_snapshot=session_state.config_snapshot,
                        started_at=session_state.started_at,
                        ended_at=None,
                    )
                )
            else:
                existing.status = session_state.status.value
                existing.current_game_url = session_state.current_game.url
            db.commit()

    def record_session_stop(self, session_state: SessionState) -> None:
        with self.session_factory() as db:
            existing = db.get(StreamSession, session_state.session_id)
            if existing:
                existing.status = SessionStatus.STOPPED.value
                existing.ended_at = datetime.now(timezone.utc)
                db.commit()

    def record_safety_event(
        self,
        session_id: str | None,
        source: str,
        input_text: str,
        decision: SafetyDecision,
    ) -> None:
        with self.session_factory() as db:
            db.add(
                SafetyEvent(
                    session_id=session_id,
                    source=source,
                    input_text=input_text,
                    output_text=decision.text,
                    approved=decision.approved,
                    reasons=decision.reasons,
                    created_at=datetime.now(timezone.utc),
                )
            )
            db.commit()

    def record_chat(
        self,
        session_id: str,
        user_login: str,
        message: str,
        command: str | None,
        moderation_status: str,
        bot_reply: str | None,
    ) -> None:
        with self.session_factory() as db:
            db.add(
                ChatLog(
                    session_id=session_id,
                    user_login=user_login,
                    message=message,
                    command=command,
                    moderation_status=moderation_status,
                    bot_reply=bot_reply,
                    created_at=datetime.now(timezone.utc),
                )
            )
            db.commit()

    def record_performance(
        self,
        session_id: str,
        game_url: str,
        performance: PerformanceLogSchema,
    ) -> None:
        with self.session_factory() as db:
            db.add(
                PerformanceLog(
                    session_id=session_id,
                    game_url=game_url,
                    score=performance.score,
                    deaths=performance.deaths,
                    progress=performance.progress,
                    actions=performance.actions,
                    duration=performance.duration,
                    created_at=performance.timestamp,
                )
            )
            db.commit()

    def record_strategy(self, game_url: str, note: StrategyNote) -> None:
        with self.session_factory() as db:
            db.add(
                Strategy(
                    game_url=game_url,
                    controls=_controls_from_text(note.controls_learned),
                    success_summary=note.successful_patterns,
                    failure_summary=note.failure_modes,
                    next_run_plan=note.next_run_plan,
                )
            )
            db.commit()

    def record_speech(
        self,
        session_id: str,
        personality: str,
        text: str,
        provider: str,
    ) -> None:
        with self.session_factory() as db:
            db.add(
                SpeechLog(
                    session_id=session_id,
                    personality=personality,
                    text=text,
                    provider=provider,
                    created_at=datetime.now(timezone.utc),
                )
            )
            db.commit()

    def snapshot(self) -> dict[str, int]:
        with self.session_factory() as db:
            return {
                "games": db.scalar(select(func.count()).select_from(Game)) or 0,
                "sessions": db.scalar(select(func.count()).select_from(StreamSession)) or 0,
                "safety_events": db.scalar(select(func.count()).select_from(SafetyEvent)) or 0,
                "chat_logs": db.scalar(select(func.count()).select_from(ChatLog)) or 0,
                "performance_logs": db.scalar(select(func.count()).select_from(PerformanceLog))
                or 0,
                "strategies": db.scalar(select(func.count()).select_from(Strategy)) or 0,
                "speech_logs": db.scalar(select(func.count()).select_from(SpeechLog)) or 0,
            }

    def _upsert_game(self, db: Session, game_candidate) -> None:
        existing = db.scalar(select(Game).where(Game.url == game_candidate.url))
        if existing is None:
            db.add(
                Game(
                    url=game_candidate.url,
                    title=game_candidate.title,
                    category=game_candidate.category,
                    source=game_candidate.source,
                    safety_status=game_candidate.safety.status.value,
                    learned_controls=game_candidate.learned_controls,
                )
            )
        else:
            existing.title = game_candidate.title
            existing.category = game_candidate.category
            existing.source = game_candidate.source
            existing.safety_status = game_candidate.safety.status.value
            existing.learned_controls = game_candidate.learned_controls


def _controls_from_text(controls_text: str) -> dict[str, str]:
    controls: dict[str, str] = {}
    for item in controls_text.split(","):
        if "=" not in item:
            continue
        action, key = item.split("=", 1)
        controls[action.strip()] = key.strip()
    return controls
