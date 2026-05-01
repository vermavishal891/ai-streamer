from app.monitoring.metrics import snapshot_to_prometheus


def test_snapshot_to_prometheus_exports_known_counts():
    text = snapshot_to_prometheus({"sessions": 2, "games": 4})

    assert "# TYPE ai_streamer_sessions_total gauge" in text
    assert "ai_streamer_sessions_total 2" in text
    assert "ai_streamer_games_total 4" in text
