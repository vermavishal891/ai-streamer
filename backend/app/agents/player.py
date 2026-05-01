from __future__ import annotations

from app.schemas import ActionPlan, GameplayObservation


class GamePlayerAgent:
    def __init__(self):
        self._exploration_cycle = ["ArrowRight", "Space", "ArrowLeft", "ArrowUp"]
        self._step = 0

    def plan_action(
        self,
        observation: GameplayObservation,
        learned_controls: dict[str, str] | None = None,
    ) -> ActionPlan:
        learned_controls = learned_controls or {}
        detected = set(observation.detected_ui)
        if "start_button" in detected:
            return ActionPlan(
                action_type="click",
                target="start_button",
                confidence=0.92,
                reason="start button detected",
                cooldown=0.5,
            )
        if "game_over" in detected or observation.deaths > 0:
            return ActionPlan(
                action_type="keypress",
                target="Space",
                confidence=0.9,
                reason="respawn after game over",
                cooldown=1.0,
            )
        if "score_label" in detected and observation.progress >= 0.5:
            if learned_controls.get("move_right"):
                return ActionPlan(
                    action_type="keypress",
                    target=learned_controls["move_right"],
                    confidence=0.82,
                    reason="use learned move_right control while progressing",
                    cooldown=0.2,
                )
            return ActionPlan(
                action_type="keypress",
                target="ArrowRight",
                confidence=0.72,
                reason="maintain forward momentum while scoring",
                cooldown=0.2,
            )
        return self._explore()

    def _explore(self) -> ActionPlan:
        target = self._exploration_cycle[self._step % len(self._exploration_cycle)]
        self._step += 1
        return ActionPlan(
            action_type="keypress",
            target=target,
            confidence=0.45,
            reason="explore controls deterministically",
            cooldown=0.25,
        )
