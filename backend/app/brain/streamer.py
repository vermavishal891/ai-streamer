from __future__ import annotations

from app.safety.dark_humor import DarkHumorSafetyFilter
from app.schemas import (
    CommentaryCandidate,
    GameplayObservation,
    HumorLevel,
    PersonalityProfile,
    SafetyDecision,
)


class StreamerBrain:
    def __init__(self, safety_filter: DarkHumorSafetyFilter | None = None):
        self.safety_filter = safety_filter or DarkHumorSafetyFilter()

    def react(
        self,
        observation: GameplayObservation,
        personality: PersonalityProfile,
        humor_level: HumorLevel,
    ) -> SafetyDecision:
        raw = self._candidate_for_observation(observation, personality, humor_level)
        return self.safety_filter.validate(raw.text)

    def _candidate_for_observation(
        self,
        observation: GameplayObservation,
        personality: PersonalityProfile,
        humor_level: HumorLevel,
    ) -> CommentaryCandidate:
        if observation.deaths > 0:
            text = (
                f"{personality.catchphrases[0]} That respawn just turned my confidence "
                "into a clearance-bin side quest."
            )
        elif observation.score > 0:
            text = (
                f"{personality.catchphrases[0]} We found points, which is legally adjacent "
                "to competence."
            )
        else:
            text = (
                f"{personality.catchphrases[0]} I am reading the room, and the room is "
                "mostly buttons judging me."
            )
        return CommentaryCandidate(
            text=text,
            personality_key=personality.key,
            humor_level=humor_level,
            event_source="gameplay",
            urgency=5,
        )
