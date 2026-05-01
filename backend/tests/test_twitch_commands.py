from datetime import datetime, timezone
import asyncio

from app.twitch.commands import TwitchCommandRouter
from app.twitch.influence import ChatInfluenceQueue


def test_twitch_commands_report_current_game_and_personality():
    router = TwitchCommandRouter(clock=lambda: datetime(2026, 5, 1, tzinfo=timezone.utc))
    state = {
        "game_title": "Neon Runner",
        "personality_name": "The Tryhard Coach",
        "stats": {"games_played": 2, "deaths": 8, "best_score": 120},
    }

    assert "Neon Runner" in router.handle("!game", "viewer", state).message
    assert "The Tryhard Coach" in router.handle("!personality", "viewer", state).message
    assert "2 games" in router.handle("!stats", "viewer", state).message


def test_next_and_chaos_commands_are_rate_limited():
    router = TwitchCommandRouter(clock=lambda: datetime(2026, 5, 1, tzinfo=timezone.utc))
    state = {"game_title": "Neon Runner", "personality_name": "The Tryhard Coach"}

    first = router.handle("!next", "viewer", state)
    second = router.handle("!next", "viewer", state)
    chaos = router.handle("!chaos", "viewer", state)

    assert first.accepted is True
    assert second.accepted is False
    assert "cooldown" in second.message
    assert chaos.accepted is True


def test_chat_influence_queue_returns_actions_in_order_and_tracks_depth():
    queue = ChatInfluenceQueue(max_size=3, clock=lambda: datetime(2026, 5, 1, tzinfo=timezone.utc))

    first = queue.enqueue("request_next_game", "viewer1")
    second = queue.enqueue("request_chaos", "viewer2")

    assert first is not None
    assert second is not None
    assert queue.snapshot()["queued_actions"] == 2
    assert queue.pop_next()["action"] == "request_next_game"
    assert queue.pop_next()["action"] == "request_chaos"
    assert queue.pop_next()["action"] is None


def test_chat_influence_queue_rejects_unknown_actions():
    queue = ChatInfluenceQueue()

    assert queue.enqueue("unsafe_action", "viewer") is None
    assert queue.snapshot()["queued_actions"] == 0


def test_chat_command_adds_safe_overlay_highlight():
    try:
        from app import main
    except ModuleNotFoundError as exc:
        if exc.name == "fastapi":
            return
        raise

    async def exercise():
        try:
            await main.stop_session()
        except Exception:
            pass
        await main.start_session({"date": "2026-05-01"})
        try:
            await main.chat_command({"message": "!game", "user_login": "viewer"})
            return await main.current_session()
        finally:
            try:
                await main.stop_session()
            except Exception:
                pass

    current = asyncio.run(exercise())

    assert current["chat_highlights"][-1] == "viewer: !game"
