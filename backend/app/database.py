from __future__ import annotations

import os
import time
from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg://ai_streamer:ai_streamer@postgres:5432/ai_streamer"
)


class Base(DeclarativeBase):
    pass


class Game(Base):
    __tablename__ = "games"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    url: Mapped[str] = mapped_column(Text, unique=True)
    title: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(80))
    source: Mapped[str] = mapped_column(String(255))
    safety_status: Mapped[str] = mapped_column(String(40))
    learned_controls: Mapped[dict] = mapped_column(JSON, default=dict)


class StreamSession(Base):
    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    status: Mapped[str] = mapped_column(String(40))
    locked_personality: Mapped[str] = mapped_column(String(80))
    current_game_url: Mapped[str] = mapped_column(Text)
    config_snapshot: Mapped[dict] = mapped_column(JSON)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PerformanceLog(Base):
    __tablename__ = "performance_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    game_url: Mapped[str] = mapped_column(Text)
    score: Mapped[int] = mapped_column(Integer)
    deaths: Mapped[int] = mapped_column(Integer)
    progress: Mapped[float] = mapped_column(Float)
    actions: Mapped[int] = mapped_column(Integer)
    duration: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PersonalityState(Base):
    __tablename__ = "personality_states"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    selected_personality: Mapped[str] = mapped_column(String(80))
    lock_reason: Mapped[str] = mapped_column(String(120))
    catchphrase_counters: Mapped[dict] = mapped_column(JSON, default=dict)


class ChatLog(Base):
    __tablename__ = "chat_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    user_login: Mapped[str] = mapped_column(String(80))
    message: Mapped[str] = mapped_column(Text)
    command: Mapped[str | None] = mapped_column(String(80), nullable=True)
    moderation_status: Mapped[str] = mapped_column(String(40))
    bot_reply: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Strategy(Base):
    __tablename__ = "strategies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    game_url: Mapped[str] = mapped_column(Text, index=True)
    controls: Mapped[dict] = mapped_column(JSON, default=dict)
    success_summary: Mapped[str] = mapped_column(Text)
    failure_summary: Mapped[str] = mapped_column(Text)
    next_run_plan: Mapped[str] = mapped_column(Text)


class SpeechLog(Base):
    __tablename__ = "speech_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    personality: Mapped[str] = mapped_column(String(80))
    text: Mapped[str] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SafetyEvent(Base):
    __tablename__ = "safety_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source: Mapped[str] = mapped_column(String(80))
    input_text: Mapped[str] = mapped_column(Text)
    output_text: Mapped[str] = mapped_column(Text)
    approved: Mapped[bool]
    reasons: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, autoflush=False, autocommit=False)


def create_tables() -> None:
    Base.metadata.create_all(engine)


def create_tables_with_retry(attempts: int = 12, delay_seconds: float = 1.5) -> None:
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            create_tables()
            return
        except OperationalError as exc:
            last_error = exc
            time.sleep(delay_seconds)
    if last_error:
        raise last_error
