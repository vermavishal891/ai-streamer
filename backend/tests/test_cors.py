def test_backend_allows_dashboard_cors_preflight():
    try:
        from fastapi.testclient import TestClient
    except ModuleNotFoundError:
        return

    from app.main import app

    client = TestClient(app)

    response = client.options(
        "/api/sessions/start",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "content-type" in response.headers["access-control-allow-headers"].lower()
