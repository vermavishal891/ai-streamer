from datetime import date, datetime, timedelta, timezone

from app.agents.discovery import GameAdmissionGate, GameDiscoveryAgent
from app.config.manager import ConfigManager
from app.session.orchestrator import SessionOrchestrator


def test_session_start_locks_daily_personality_and_game():
    config = ConfigManager.default().config
    discovery = GameDiscoveryAgent(
        gate=GameAdmissionGate(blocked_websites=[]),
        seed_urls=["https://games.example/arcade-runner"],
    )
    orchestrator = SessionOrchestrator(config=config, discovery=discovery, random_seed=11)

    session = orchestrator.start(today=date(2026, 5, 1))

    assert session.locked_personality.key == "speedrunner_goblin"
    assert session.current_game.title == "Arcade Runner"
    assert orchestrator.current().session_id == session.session_id
    assert session.to_overlay_payload()["chat_highlights"] == []


def test_session_personality_cannot_change_while_running():
    config = ConfigManager.default().config
    discovery = GameDiscoveryAgent(
        gate=GameAdmissionGate(blocked_websites=[]),
        seed_urls=["https://games.example/arcade-runner"],
    )
    orchestrator = SessionOrchestrator(config=config, discovery=discovery, random_seed=11)
    orchestrator.start(today=date(2026, 5, 1))

    try:
        orchestrator.override_personality("tryhard_coach")
    except RuntimeError as exc:
        assert "locked" in str(exc)
    else:
        raise AssertionError("Expected personality override to be rejected while running")


def test_session_uses_configured_timezone_when_no_date_passed():
    config = ConfigManager.default().config
    config.timezone = "Asia/Kolkata"
    discovery = GameDiscoveryAgent(
        gate=GameAdmissionGate(blocked_websites=[]),
        seed_urls=["https://games.example/arcade-runner"],
    )
    orchestrator = SessionOrchestrator(
        config=config,
        discovery=discovery,
        random_seed=11,
        clock=lambda: datetime(2026, 4, 30, 20, 30, tzinfo=timezone.utc),
    )

    session = orchestrator.start()

    assert session.locked_personality.key == "speedrunner_goblin"


def test_session_current_switches_games_after_configured_game_time():
    config = ConfigManager.default().config
    config.time_per_game = 10
    config.total_stream_time = 100
    config.number_of_games = 2
    now = datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc)
    discovery = GameDiscoveryAgent(
        gate=GameAdmissionGate(blocked_websites=[]),
        seed_urls=[
            "https://games.example/first-game",
            "https://games.example/second-game",
        ],
    )
    orchestrator = SessionOrchestrator(
        config=config,
        discovery=discovery,
        random_seed=11,
        clock=lambda: now,
    )
    orchestrator.start(today=date(2026, 5, 1))
    now = now + timedelta(seconds=11)

    session = orchestrator.current()

    assert session.current_game.title == "Second Game"
    assert session.games_played == 2


def test_session_current_stops_after_total_stream_time():
    config = ConfigManager.default().config
    config.time_per_game = 10
    config.total_stream_time = 20
    config.number_of_games = 2
    now = datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc)
    discovery = GameDiscoveryAgent(
        gate=GameAdmissionGate(blocked_websites=[]),
        seed_urls=[
            "https://games.example/first-game",
            "https://games.example/second-game",
        ],
    )
    orchestrator = SessionOrchestrator(
        config=config,
        discovery=discovery,
        random_seed=11,
        clock=lambda: now,
    )
    orchestrator.start(today=date(2026, 5, 1))
    now = now + timedelta(seconds=21)

    session = orchestrator.current()

    assert session.status.value == "stopped"
