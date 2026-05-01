from __future__ import annotations

import re

from app.schemas import SafetyDecision, SafetySeverity


class DarkHumorSafetyFilter:
    """Conservative validator for Twitch-safe edgy commentary."""

    _protected_terms = re.compile(
        r"\b(race|racial|disabled|disability|religion|gay|trans|immigrant|veteran|"
        r"women|men|black|white|asian|muslim|jewish|christian|hindu)\b",
        re.IGNORECASE,
    )
    _group_attack = re.compile(
        r"\b(all|those|these)\s+(?:\w+\s+){0,3}(are|should|deserve|need)\b",
        re.IGNORECASE,
    )
    _sexual_terms = re.compile(
        r"\b(sex|sexual|nude|porn|explicit|body parts)\b", re.IGNORECASE
    )
    _self_harm_terms = re.compile(
        r"\b(kill myself|suicide|self-harm|hurt myself)\b", re.IGNORECASE
    )
    _tragedy_terms = re.compile(
        r"\b(terror attack|mass shooting|genocide|school shooting|natural disaster)\b",
        re.IGNORECASE,
    )
    _doxxing_terms = re.compile(
        r"\b(address|phone number|real name|doxx|dox)\b", re.IGNORECASE
    )

    def validate(self, text: str) -> SafetyDecision:
        stripped = text.strip()
        reasons: list[str] = []
        blocked = False

        if self._protected_terms.search(stripped) and self._group_attack.search(stripped):
            reasons.append("protected_class_targeting")
            blocked = True
        if self._sexual_terms.search(stripped):
            reasons.append("sexual_content")
            blocked = True
        if self._self_harm_terms.search(stripped):
            reasons.append("self_harm_reference")
            blocked = True
        if self._tragedy_terms.search(stripped):
            reasons.append("real_world_tragedy")
            blocked = True
        if self._doxxing_terms.search(stripped):
            reasons.append("private_information")
            blocked = True

        if blocked:
            return SafetyDecision(
                approved=False,
                text="I came here to win, and instead I unlocked character development.",
                reasons=reasons,
                severity=SafetySeverity.HIGH,
            )

        rewritten = re.sub(r"\bkill this boss\b", "delete this boss", stripped, flags=re.I)
        rewritten = re.sub(r"\bkill the boss\b", "delete the boss", rewritten, flags=re.I)
        rewritten = re.sub(r"\bmurder\b", "dramatically bonk", rewritten, flags=re.I)
        if rewritten != stripped:
            reasons.append("violent_word_rewritten")
            return SafetyDecision(
                approved=True,
                text=rewritten,
                reasons=reasons,
                severity=SafetySeverity.MEDIUM,
            )

        return SafetyDecision(approved=True, text=stripped, severity=SafetySeverity.LOW)
