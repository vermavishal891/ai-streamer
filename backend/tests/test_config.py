from app.config.manager import ConfigManager
from app.schemas import PersonalityMode


def test_loads_default_stream_config_with_daily_personality_mode():
    config = ConfigManager.default().config

    assert config.total_stream_time == 10800
    assert config.number_of_games == 6
    assert config.personality_mode == PersonalityMode.DAILY
    assert config.daily_personality_schedule.friday == "speedrunner_goblin"


def test_rejects_invalid_time_per_game():
    manager = ConfigManager.default()

    try:
        manager.update({"time_per_game": 0})
    except ValueError as exc:
        assert "time_per_game" in str(exc)
    else:
        raise AssertionError("Expected invalid time_per_game to be rejected")
