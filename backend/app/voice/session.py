from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from app.safety.dark_humor import DarkHumorSafetyFilter
from app.schemas import SafetyDecision, SafetySeverity, SessionState
from app.voice.system import VoiceSystem, voice_provider_for

if TYPE_CHECKING:
    from app.repository import StreamRepository


class SessionSpeechService:
    def __init__(
        self,
        provider_factory: Callable[[str], object] = voice_provider_for,
        repository: "StreamRepository | None" = None,
        safety_filter: DarkHumorSafetyFilter | None = None,
    ):
        self.provider_factory = provider_factory
        self.repository = repository
        self.safety_filter = safety_filter or DarkHumorSafetyFilter()

    async def speak(
        self,
        session: SessionState,
        text: str,
        provider_name: str,
    ):
        voice = VoiceSystem(
            provider=self.provider_factory(provider_name),
            safety_filter=self.safety_filter,
        )
        result = await voice.speak(text)
        session.recent_commentary = result.text
        if self.repository is not None:
            decision = SafetyDecision(
                approved=result.approved,
                text=result.text,
                reasons=result.blocked_reasons,
                severity=SafetySeverity(result.severity),
            )
            self.repository.record_safety_event(
                session_id=session.session_id,
                source="voice",
                input_text=text,
                decision=decision,
            )
            self.repository.record_speech(
                session_id=session.session_id,
                personality=session.locked_personality.key,
                text=result.text,
                provider=result.provider,
            )
        return result
