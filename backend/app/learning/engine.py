from __future__ import annotations

from app.schemas import PerformanceLog, StrategyNote


class LearningEngine:
    def generate_strategy_note(
        self,
        game_id: str,
        controls: dict[str, str],
        logs: list[PerformanceLog],
    ) -> StrategyNote:
        controls_text = ", ".join(f"{action}={key}" for action, key in sorted(controls.items()))
        if not logs:
            return StrategyNote(
                game_id=game_id,
                controls_learned=controls_text or "no controls learned yet",
                successful_patterns="no performance trend available yet",
                failure_modes="no failures recorded yet",
                next_run_plan="start with safe exploration and map controls first",
            )

        first, last = logs[0], logs[-1]
        successful_patterns = (
            f"score improved from {first.score} to {last.score}"
            if last.score >= first.score
            else f"score dropped from {first.score} to {last.score}"
        )
        failure_modes = (
            "avoid repeating death-heavy openings"
            if max(log.deaths for log in logs) > 1
            else "keep the current low-risk route"
        )
        next_run_plan = (
            f"{failure_modes}; prioritize progress above {last.progress:.0%} before taking risky skips"
        )

        return StrategyNote(
            game_id=game_id,
            controls_learned=controls_text,
            successful_patterns=successful_patterns,
            failure_modes=failure_modes,
            next_run_plan=next_run_plan,
        )
