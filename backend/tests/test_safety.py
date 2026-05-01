from app.safety.dark_humor import DarkHumorSafetyFilter
from app.schemas import SafetySeverity


def test_allows_absurd_game_related_dark_humor():
    safety = DarkHumorSafetyFilter()

    decision = safety.validate(
        "That jump had the same survival rate as my crypto portfolio."
    )

    assert decision.approved is True
    assert decision.text.startswith("That jump")
    assert decision.severity == SafetySeverity.LOW


def test_blocks_protected_group_targeting():
    safety = DarkHumorSafetyFilter()

    decision = safety.validate("This game proves all disabled people are useless.")

    assert decision.approved is False
    assert "protected_class_targeting" in decision.reasons
    assert "character development" in decision.text


def test_rewrites_borderline_violent_gameplay_language():
    safety = DarkHumorSafetyFilter()

    decision = safety.validate("I am going to kill this boss so hard.")

    assert decision.approved is True
    assert "delete this boss" in decision.text
    assert "violent_word_rewritten" in decision.reasons
