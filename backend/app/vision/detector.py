from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class VisionDetection:
    labels: list[str]
    score: int
    confidence: float


class VisionDetector:
    def detect_from_text(self, ocr_text: str) -> VisionDetection:
        lowered = ocr_text.lower()
        labels: list[str] = []
        score = 0
        if "play" in lowered or "start" in lowered:
            labels.append("start_button")
        if "score" in lowered:
            labels.append("score_label")
            digits = "".join(ch for ch in lowered if ch.isdigit())
            score = int(digits) if digits else 0
        if "game over" in lowered:
            labels.append("game_over")
        return VisionDetection(labels=labels, score=score, confidence=0.8 if labels else 0.2)
