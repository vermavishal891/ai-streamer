import asyncio
from pathlib import Path
from uuid import uuid4

from app.safety.dark_humor import DarkHumorSafetyFilter
from app.voice.system import ElevenLabsVoiceProvider, SpeechResult, VoiceSystem


class CapturingVoiceProvider:
    provider = "capture"

    def __init__(self):
        self.spoken_texts = []

    async def speak(self, text: str) -> SpeechResult:
        self.spoken_texts.append(text)
        return SpeechResult(provider=self.provider, text=text, audio_path=None)


def test_voice_system_rewrites_borderline_language_before_speaking():
    provider = CapturingVoiceProvider()
    voice = VoiceSystem(provider=provider, safety_filter=DarkHumorSafetyFilter())

    result = asyncio.run(voice.speak("I am going to kill this boss so hard."))

    assert result.approved is True
    assert "delete this boss" in result.text
    assert provider.spoken_texts == [result.text]
    assert "kill" not in provider.spoken_texts[0].lower()


def test_voice_system_speaks_safe_fallback_when_text_is_blocked():
    provider = CapturingVoiceProvider()
    voice = VoiceSystem(provider=provider, safety_filter=DarkHumorSafetyFilter())

    result = asyncio.run(voice.speak("This game proves all disabled people are useless."))

    assert result.approved is False
    assert "protected_class_targeting" in result.blocked_reasons
    assert "character development" in result.text
    assert provider.spoken_texts == [result.text]


class FakeElevenLabsResponse:
    content = b"fake-mp3"

    def raise_for_status(self):
        return None


class FakeElevenLabsClient:
    def __init__(self):
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def post(self, url, headers, json):
        self.calls.append({"url": url, "headers": headers, "json": json})
        return FakeElevenLabsResponse()


def test_elevenlabs_provider_writes_audio_file_when_configured():
    client = FakeElevenLabsClient()
    output_dir = Path(".test-output") / "voice" / str(uuid4())
    provider = ElevenLabsVoiceProvider(
        api_key="api-key",
        voice_id="voice-1",
        output_dir=str(output_dir),
        http_client_factory=lambda: client,
    )

    result = asyncio.run(provider.speak("hello stream"))

    assert result.provider == "elevenlabs"
    assert result.audio_path is not None
    assert Path(result.audio_path).read_bytes() == b"fake-mp3"
    assert client.calls[0]["headers"]["xi-api-key"] == "api-key"
    assert client.calls[0]["json"]["text"] == "hello stream"
