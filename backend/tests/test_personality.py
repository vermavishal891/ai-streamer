from datetime import date

from app.personality.engine import PersonalityEngine
from app.schemas import DailyPersonalitySchedule, PersonalityMode


def test_daily_mode_uses_configured_weekday_personality():
    engine = PersonalityEngine(random_seed=7)
    schedule = DailyPersonalitySchedule(monday="tryhard_coach")

    selected = engine.resolve_for_session(
        mode=PersonalityMode.DAILY,
        today=date(2026, 5, 4),
        schedule=schedule,
        manual_override=None,
    )

    assert selected.key == "tryhard_coach"
    assert selected.name == "The Tryhard Coach"


def test_daily_mode_locks_manual_override_for_session():
    engine = PersonalityEngine(random_seed=7)

    selected = engine.resolve_for_session(
        mode=PersonalityMode.DAILY,
        today=date(2026, 5, 4),
        schedule=DailyPersonalitySchedule(),
        manual_override="speedrunner_goblin",
    )

    assert selected.key == "speedrunner_goblin"


def test_weekend_random_selection_is_deterministic_with_seed():
    first = PersonalityEngine(random_seed=123).resolve_for_session(
        mode=PersonalityMode.DAILY,
        today=date(2026, 5, 2),
        schedule=DailyPersonalitySchedule(saturday="random"),
        manual_override=None,
    )
    second = PersonalityEngine(random_seed=123).resolve_for_session(
        mode=PersonalityMode.DAILY,
        today=date(2026, 5, 2),
        schedule=DailyPersonalitySchedule(saturday="random"),
        manual_override=None,
    )

    assert first.key == second.key
    assert first.key in PersonalityEngine.PROFILES
