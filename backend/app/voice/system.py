from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from app.safety.dark_humor import DarkHumorSafetyFilter


@dataclass(slots=True)
class SpeechResult:
    provider: str
    text: str
    audio_path: str | None
    approved: bool = True
    blocked_reasons: list[str] = field(default_factory=list)
    severity: str = "low"

    def to_dict(self) -> dict[str, object]:
        return {
            "provider": self.provider,
            "text": self.text,
            "audio_path": self.audio_path,
            "approved": self.approved,
            "blocked_reasons": self.blocked_reasons,
            "severity": self.severity,
        }


class MockVoiceProvider:
    provider = "mock"

    async def speak(self, text: str) -> SpeechResult:
        return SpeechResult(provider=self.provider, text=text, audio_path=None)


class ElevenLabsVoiceProvider:
    provider = "elevenlabs"

    def __init__(
        self,
        api_key: str | None = None,
        voice_id: str | None = None,
        output_dir: str | None = None,
        http_client_factory=None,
    ):
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY")
        self.voice_id = voice_id or os.getenv("ELEVENLABS_VOICE_ID", "default")
        self.output_dir = Path(output_dir or os.getenv("VOICE_OUTPUT_DIR", "/tmp/ai-streamer-voice"))
        self.http_client_factory = http_client_factory
        self.network_enabled = os.getenv("VOICE_NETWORK_ENABLED", "false").lower() in {
            "1",
            "true",
            "yes",
        }

    async def speak(self, text: str) -> SpeechResult:
        if not self.api_key:
            return SpeechResult(provider="mock", text=text, audio_path=None)
        if not self.network_enabled and self.http_client_factory is None:
            return SpeechResult(provider="mock", text=text, audio_path=None)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        output_path = self.output_dir / f"{uuid4()}.mp3"
        if self.http_client_factory is None:
            import httpx

            client_factory = lambda: httpx.AsyncClient(timeout=30)
        else:
            client_factory = self.http_client_factory
        async with client_factory() as client:
            response = await client.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}",
                headers={
                    "xi-api-key": self.api_key,
                    "Accept": "audio/mpeg",
                    "Content-Type": "application/json",
                },
                json={
                    "text": text,
                    "model_id": os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2"),
                },
            )
            response.raise_for_status()
        output_path.write_bytes(response.content)
        return SpeechResult(provider=self.provider, text=text, audio_path=str(output_path))


class VoiceSystem:
    def __init__(
        self,
        provider=None,
        safety_filter: DarkHumorSafetyFilter | None = None,
    ):
        self.provider = provider or MockVoiceProvider()
        self.safety_filter = safety_filter or DarkHumorSafetyFilter()

    async def speak(self, text: str) -> SpeechResult:
        decision = self.safety_filter.validate(text)
        provider_result = await self.provider.speak(decision.text)
        return SpeechResult(
            provider=provider_result.provider,
            text=provider_result.text,
            audio_path=provider_result.audio_path,
            approved=decision.approved,
            blocked_reasons=decision.reasons,
            severity=decision.severity.value,
        )


def voice_provider_for(name: str):
    if name == "elevenlabs":
        return ElevenLabsVoiceProvider()
    return MockVoiceProvider()
