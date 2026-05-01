from app.agents.player import GamePlayerAgent
from app.schemas import GameplayObservation


def test_player_clicks_start_button_when_detected():
    agent = GamePlayerAgent()

    action = agent.plan_action(
        GameplayObservation(
            screenshot_ref="shot-1",
            ocr_text="Play",
            detected_ui=["start_button"],
            score=0,
            deaths=0,
            progress=0,
        )
    )

    assert action.action_type == "click"
    assert action.target == "start_button"
    assert action.confidence > 0.8


def test_player_respawns_after_game_over():
    agent = GamePlayerAgent()

    action = agent.plan_action(
        GameplayObservation(
            screenshot_ref="shot-2",
            ocr_text="Game Over",
            detected_ui=["game_over"],
            score=10,
            deaths=1,
            progress=0.2,
        )
    )

    assert action.action_type == "keypress"
    assert action.target == "Space"
    assert "respawn" in action.reason


def test_player_explores_controls_in_deterministic_cycle():
    agent = GamePlayerAgent()

    actions = [
        agent.plan_action(
            GameplayObservation(
                screenshot_ref=f"shot-{index}",
                ocr_text="",
                detected_ui=[],
                score=0,
                deaths=0,
                progress=0,
            )
        ).target
        for index in range(4)
    ]

    assert actions == ["ArrowRight", "Space", "ArrowLeft", "ArrowUp"]


def test_player_prefers_learned_controls_when_progressing():
    agent = GamePlayerAgent()

    action = agent.plan_action(
        GameplayObservation(
            screenshot_ref="shot-3",
            ocr_text="Score 30",
            detected_ui=["score_label"],
            score=30,
            deaths=0,
            progress=0.7,
        ),
        learned_controls={"move_right": "KeyD"},
    )

    assert action.target == "KeyD"
    assert "learned" in action.reason
