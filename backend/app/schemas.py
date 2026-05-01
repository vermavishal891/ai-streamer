from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class PersonalityMode(str, Enum):
    DAILY = "daily"
    DYNAMIC = "dynamic"
    MANUAL = "manual"


class HumorLevel(str, Enum):
    MAX_EDGE_SAFE = "max_edge_safe"
    TWITCH_SAFE_EDGY = "twitch_safe_edgy"
    CONSERVATIVE = "conservative"


class SafetyMode(str, Enum):
    STRICT = "strict"
    BALANCED = "balanced"


class GameCandidateSafety(str, Enum):
    ALLOWED = "allowed"
    BLOCKED = "blocked"
    REVIEW = "review"


class SessionStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    STOPPED = "stopped"


class SafetySeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class DailyPersonalitySchedule:
    monday: str = "tryhard_coach"
    tuesday: str = "chill_philosopher"
    wednesday: str = "rage_lite_comedian"
    thursday: str = "overconfident_noob"
    friday: str = "speedrunner_goblin"
    saturday: str = "random"
    sunday: str = "random"

    def for_weekday_name(self, weekday_name: str) -> str:
        return getattr(self, weekday_name.lower())


@dataclass(slots=True)
class StreamConfig:
    total_stream_time: int = 10800
    number_of_games: int = 6
    time_per_game: int = 1800
    discovery_mode: str = "broad"
    allowed_websites: list[str] = field(default_factory=list)
    blocked_websites: list[str] = field(default_factory=list)
    game_categories: list[str] = field(
        default_factory=lambda: ["arcade", "puzzle", "platformer"]
    )
    personality_mode: PersonalityMode = PersonalityMode.DAILY
    daily_personality_schedule: DailyPersonalitySchedule = field(
        default_factory=DailyPersonalitySchedule
    )
    manual_personality: str | None = None
    voice_provider: str = "elevenlabs"
    twitch_channel: str = ""
    obs_scene: str = "AI Stream"
    humor_level: HumorLevel = HumorLevel.MAX_EDGE_SAFE
    safety_mode: SafetyMode = SafetyMode.STRICT
    timezone: str = "Asia/Kolkata"

    def validate(self) -> None:
        if self.total_stream_time <= 0:
            raise ValueError("total_stream_time must be greater than zero")
        if self.number_of_games <= 0:
            raise ValueError("number_of_games must be greater than zero")
        if self.time_per_game <= 0:
            raise ValueError("time_per_game must be greater than zero")
        if not self.game_categories:
            raise ValueError("game_categories must include at least one category")
        if not self.timezone:
            raise ValueError("timezone must be set")

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["personality_mode"] = self.personality_mode.value
        payload["humor_level"] = self.humor_level.value
        payload["safety_mode"] = self.safety_mode.value
        return payload


@dataclass(slots=True)
class PersonalityProfile:
    key: str
    name: str
    voice_style: str
    speaking_pattern: str
    catchphrases: list[str]
    behavior_traits: list[str]
    trigger_conditions: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class SafetyDecision:
    approved: bool
    text: str
    reasons: list[str] = field(default_factory=list)
    severity: SafetySeverity = SafetySeverity.LOW

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["severity"] = self.severity.value
        return payload


@dataclass(slots=True)
class GameSafetyDecision:
    status: GameCandidateSafety
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["status"] = self.status.value
        return payload


@dataclass(slots=True)
class GameCandidate:
    url: str
    title: str
    source: str
    category: str
    novelty_score: float
    difficulty_estimate: float
    safety: GameSafetyDecision
    learned_controls: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["safety"]["status"] = self.safety.status.value
        return payload


@dataclass(slots=True)
class GameplayObservation:
    screenshot_ref: str
    ocr_text: str
    detected_ui: list[str]
    score: int
    deaths: int
    progress: float
    timestamp: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class ActionPlan:
    action_type: str
    target: str | None
    confidence: float
    reason: str
    cooldown: float


@dataclass(slots=True)
class CommentaryCandidate:
    text: str
    personality_key: str
    humor_level: HumorLevel
    event_source: str
    urgency: int


@dataclass(slots=True)
class PerformanceLog:
    score: int
    deaths: int
    progress: float
    actions: int
    duration: int
    timestamp: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class StrategyNote:
    game_id: str
    controls_learned: str
    successful_patterns: str
    failure_modes: str
    next_run_plan: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class SessionState:
    session_id: str
    status: SessionStatus
    locked_personality: PersonalityProfile
    current_game: GameCandidate
    started_at: datetime
    config_snapshot: dict[str, Any]
    games_played: int = 1
    deaths: int = 0
    best_score: int = 0
    recent_commentary: str = ""
    chat_highlights: list[str] = field(default_factory=list)

    def to_overlay_payload(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "status": self.status.value,
            "personality": self.locked_personality.to_dict(),
            "game": self.current_game.to_dict(),
            "started_at": self.started_at.isoformat(),
            "games_played": self.games_played,
            "deaths": self.deaths,
            "best_score": self.best_score,
            "recent_commentary": self.recent_commentary,
            "chat_highlights": self.chat_highlights[-3:],
        }


@dataclass(slots=True)
class TwitchCommandResult:
    accepted: bool
    message: str
    action: str | None = None


@dataclass(slots=True)
class ChatMessage:
    message_id: str
    user_login: str
    text: str
