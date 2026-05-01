from datetime import datetime, timezone


def test_repository_persists_session_game_safety_and_chat_records():
    try:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
    except ImportError:
        return

    from app.database import Base
    from app.repository import StreamRepository
    from app.schemas import (
        GameCandidate,
        GameCandidateSafety,
        GameSafetyDecision,
        PerformanceLog,
        SafetyDecision,
        SafetySeverity,
        SessionState,
        SessionStatus,
        StrategyNote,
    )
    from app.personality.engine import PersonalityEngine

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(engine)
    repository = StreamRepository(session_factory)
    game = GameCandidate(
        url="https://games.example/runner",
        title="Runner",
        source="games.example",
        category="arcade",
        novelty_score=0.9,
        difficulty_estimate=0.4,
        safety=GameSafetyDecision(GameCandidateSafety.ALLOWED),
        learned_controls={"jump": "Space"},
    )
    session = SessionState(
        session_id="session-1",
        status=SessionStatus.RUNNING,
        locked_personality=PersonalityEngine().get("speedrunner_goblin"),
        current_game=game,
        started_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
        config_snapshot={"personality_mode": "daily"},
    )

    repository.record_session_start(session)
    repository.record_safety_event(
        session_id="session-1",
        source="speech",
        input_text="bad idea",
        decision=SafetyDecision(
            approved=False,
            text="safe fallback",
            reasons=["blocked"],
            severity=SafetySeverity.HIGH,
        ),
    )
    repository.record_chat(
        session_id="session-1",
        user_login="viewer",
        message="!game",
        command="!game",
        moderation_status="approved",
        bot_reply="Current game: Runner.",
    )
    repository.record_performance(
        session_id="session-1",
        game_url=game.url,
        performance=PerformanceLog(score=25, deaths=1, progress=0.4, actions=50, duration=90),
    )
    repository.record_strategy(
        game_url=game.url,
        note=StrategyNote(
            game_id="game-1",
            controls_learned="jump=Space",
            successful_patterns="score improved",
            failure_modes="avoid spikes",
            next_run_plan="jump later",
        ),
    )
    repository.record_speech(
        session_id="session-1",
        personality="speedrunner_goblin",
        text="I am legally adjacent to competence.",
        provider="mock",
    )

    snapshot = repository.snapshot()

    assert snapshot["games"] == 1
    assert snapshot["sessions"] == 1
    assert snapshot["safety_events"] == 1
    assert snapshot["chat_logs"] == 1
    assert snapshot["performance_logs"] == 1
    assert snapshot["strategies"] == 1
    assert snapshot["speech_logs"] == 1
