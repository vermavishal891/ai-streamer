import asyncio


async def _stop_if_running(main_module):
    try:
        await main_module.stop_session()
    except Exception:
        pass


def test_voice_speak_endpoint_filters_text_and_updates_overlay_commentary():
    try:
        from app import main
    except ModuleNotFoundError as exc:
        if exc.name == "fastapi":
            return
        raise

    async def exercise():
        original_provider = main.state.config_manager.config.voice_provider
        await _stop_if_running(main)
        await main.update_config({"voice_provider": "mock"})
        await main.start_session({"date": "2026-05-01"})
        try:
            result = await main.voice_speak(
                {"text": "I am going to kill this boss so hard."}
            )
            current = await main.current_session()
        finally:
            await _stop_if_running(main)
            await main.update_config({"voice_provider": original_provider})
        return result, current

    result, current = asyncio.run(exercise())

    assert result["provider"] == "mock"
    assert result["approved"] is True
    assert "delete this boss" in result["text"]
    assert current["recent_commentary"] == result["text"]
