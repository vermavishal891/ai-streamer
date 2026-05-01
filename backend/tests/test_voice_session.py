import asyncio
from datetime import datetime, timezone

from app.agents.discovery import GameAdmissionGate, GameDiscoveryAgent
from app.personality.engine import PersonalityEngine
from app.schemas import SessionState, SessionStatus
from app.voice.system import SpeechResult
from app.voice.session import SessionSpeechService


class CapturingProvider:
    provider = "capture"

    async def speak(self, text: str) -> SpeechResult:
        return SpeechResult(provider=self.provider, text=text, audio_path=None)


class CapturingRepository:
    def __init__(self):
        self.safety_events = []
        self.speech_logs = []

    def record_safety_event(self, session_id, source, input_text, decision):
        self.safety_events.append(
            {
                "session_id": session_id,
                "source": source,
                "input_text": input_text,
                "decision": decision,
            }
        )

    def record_speech(self, session_id, personality, text, provider):
        self.speech_logs.append(
            {
                "session_id": session_id,
                "personality": personality,
                "text": text,
                "provider": provider,
            }
        )


def test_session_speech_service_updates_overlay_state_and_audit_logs():
    game = GameDiscoveryAgent(
        gate=GameAdmissionGate(blocked_websites=[]),
        seed_urls=["https://games.example/arcade-runner"],
    ).discover(categories=["arcade"], limit=1)[0]
    session = SessionState(
        session_id="session-voice",
        status=SessionStatus.RUNNING,
        locked_personality=PersonalityEngine().get("speedrunner_goblin"),
        current_game=game,
        started_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
        config_snapshot={},
    )
    repository = CapturingRepository()
    service = SessionSpeechService(
        provider_factory=lambda _name: CapturingProvider(),
        repository=repository,
    )

    result = asyncio.run(
        service.speak(
            session=session,
            text="I am going to kill this boss so hard.",
            provider_name="mock",
        )
    )

    assert "delete this boss" in result.text
    assert session.recent_commentary == result.text
    assert repository.safety_events[0]["source"] == "voice"
    assert repository.safety_events[0]["decision"].text == result.text
    assert repository.speech_logs == [
        {
            "session_id": "session-voice",
            "personality": "speedrunner_goblin",
            "text": result.text,
            "provider": "capture",
        }
    ]
