from app.learning.engine import LearningEngine
from app.schemas import PerformanceLog


def test_learning_engine_generates_strategy_notes_from_performance_logs():
    engine = LearningEngine()

    note = engine.generate_strategy_note(
        game_id="game-1",
        controls={"jump": "Space", "move_left": "ArrowLeft"},
        logs=[
            PerformanceLog(score=10, deaths=3, progress=0.2, actions=20, duration=60),
            PerformanceLog(score=40, deaths=1, progress=0.6, actions=45, duration=90),
        ],
    )

    assert note.game_id == "game-1"
    assert "Space" in note.controls_learned
    assert "score improved from 10 to 40" in note.successful_patterns
    assert "avoid repeating death-heavy openings" in note.next_run_plan
