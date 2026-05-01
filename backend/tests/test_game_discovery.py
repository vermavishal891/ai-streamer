from app.agents.discovery import GameAdmissionGate, GameDiscoveryAgent
from app.schemas import GameCandidateSafety


def test_admission_gate_rejects_login_payment_and_download_pages():
    gate = GameAdmissionGate(blocked_websites=[])

    for url in [
        "https://example.com/login",
        "https://example.com/pay-to-play",
        "https://example.com/download/game.exe",
    ]:
        decision = gate.evaluate(url=url, page_text="play now")
        assert decision.status == GameCandidateSafety.BLOCKED


def test_admission_gate_rejects_domains_outside_configured_allow_list():
    gate = GameAdmissionGate(blocked_websites=[], allowed_websites=["games.example"])

    allowed = gate.evaluate(url="https://games.example/runner")
    blocked = gate.evaluate(url="https://other.example/runner")

    assert allowed.status == GameCandidateSafety.ALLOWED
    assert blocked.status == GameCandidateSafety.BLOCKED
    assert "domain_not_allowed" in blocked.reasons


def test_discovery_returns_only_safe_candidates():
    agent = GameDiscoveryAgent(
        gate=GameAdmissionGate(blocked_websites=["unsafe.example"]),
        seed_urls=[
            "https://games.example/arcade-runner",
            "https://unsafe.example/arcade",
            "https://games.example/download-client",
        ],
    )

    candidates = agent.discover(categories=["arcade"], limit=5)

    assert [candidate.url for candidate in candidates] == [
        "https://games.example/arcade-runner"
    ]
    assert candidates[0].safety.status == GameCandidateSafety.ALLOWED
