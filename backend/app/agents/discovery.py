from __future__ import annotations

from urllib.parse import urlparse

from app.schemas import GameCandidate, GameCandidateSafety, GameSafetyDecision


class GameAdmissionGate:
    _blocked_terms = (
        "login",
        "sign-in",
        "signin",
        "signup",
        "register",
        "payment",
        "pay-to-play",
        "checkout",
        "download",
        ".exe",
        ".msi",
        "adult",
        "porn",
        "casino",
        "gambling",
    )

    def __init__(self, blocked_websites: list[str], allowed_websites: list[str] | None = None):
        self.blocked_websites = {site.lower() for site in blocked_websites}
        self.allowed_websites = {site.lower() for site in allowed_websites or []}

    def evaluate(self, url: str, page_text: str = "") -> GameSafetyDecision:
        lowered_url = url.lower()
        lowered_text = page_text.lower()
        host = urlparse(url).netloc.lower()
        reasons: list[str] = []

        if host in self.blocked_websites:
            reasons.append("blocked_domain")
        if self.allowed_websites and host not in self.allowed_websites:
            reasons.append("domain_not_allowed")
        for term in self._blocked_terms:
            if term in lowered_url or term in lowered_text:
                reasons.append(f"blocked_term:{term}")

        if reasons:
            return GameSafetyDecision(GameCandidateSafety.BLOCKED, reasons)
        return GameSafetyDecision(GameCandidateSafety.ALLOWED, [])


class GameDiscoveryAgent:
    def __init__(self, gate: GameAdmissionGate, seed_urls: list[str] | None = None):
        self.gate = gate
        self.seed_urls = seed_urls or [
            "https://poki.com/en/g/subway-surfers",
            "https://itch.io/games/html5/tag-arcade",
            "https://www.crazygames.com/game/smash-karts",
        ]

    def discover(self, categories: list[str], limit: int) -> list[GameCandidate]:
        candidates: list[GameCandidate] = []
        for index, url in enumerate(self.seed_urls):
            safety = self.gate.evaluate(url)
            if safety.status != GameCandidateSafety.ALLOWED:
                continue
            category = categories[index % len(categories)] if categories else "arcade"
            candidates.append(
                GameCandidate(
                    url=url,
                    title=_title_from_url(url),
                    source=urlparse(url).netloc,
                    category=category,
                    novelty_score=max(0.1, 1.0 - index * 0.1),
                    difficulty_estimate=min(1.0, 0.35 + index * 0.1),
                    safety=safety,
                )
            )
            if len(candidates) >= limit:
                break
        return candidates


def _title_from_url(url: str) -> str:
    slug = urlparse(url).path.rstrip("/").split("/")[-1] or "browser-game"
    return slug.replace("-", " ").replace("_", " ").title()
