from app.monitoring.readiness import build_readiness_snapshot


def test_readiness_snapshot_reports_missing_and_present_secret_names_without_values():
    snapshot = build_readiness_snapshot(
        env={
            "TWITCH_CLIENT_ID": "client-1",
            "OBS_WEBSOCKET_PASSWORD": "password-1",
            "TWITCH_ACCESS_TOKEN": "",
        }
    )

    assert snapshot["ready"] is False
    assert snapshot["checks"]["TWITCH_CLIENT_ID"]["ok"] is True
    assert snapshot["checks"]["TWITCH_ACCESS_TOKEN"]["ok"] is False
    assert snapshot["checks"]["OBS_WEBSOCKET_PASSWORD"]["ok"] is True
    assert "client-1" not in str(snapshot)


def test_readiness_snapshot_is_ready_when_required_runtime_values_exist():
    snapshot = build_readiness_snapshot(
        env={
            "OBS_WEBSOCKET_PASSWORD": "password-1",
            "TWITCH_CLIENT_ID": "client-1",
            "TWITCH_ACCESS_TOKEN": "token-1",
            "TWITCH_BROADCASTER_ID": "broadcaster-1",
            "TWITCH_BOT_USER_ID": "bot-1",
        }
    )

    assert snapshot["ready"] is True
    assert snapshot["missing"] == []
