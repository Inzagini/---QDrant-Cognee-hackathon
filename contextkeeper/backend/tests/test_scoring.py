from app import models
from app.scoring import confidence, score_memory


def test_high_confidence():
    # Plan's worked example: 0.40*94 + 0.25*85 + 0.20*90 + 0.15*95 = 91.1
    assert confidence(94, 85, 90, 95) == 91.1


def test_low_agreement():
    assert confidence(10, 85, 90, 95) < confidence(94, 85, 90, 95)


def test_low_evidence():
    assert confidence(94, 10, 90, 95) < confidence(94, 85, 90, 95)


def test_old_memory():
    assert confidence(94, 85, 10, 95) < confidence(94, 85, 90, 95)


def test_score_range():
    assert confidence(0, 0, 0, 0) == 0.0
    assert confidence(100, 100, 100, 100) == 100.0


def test_score_memory_sets_field():
    m = models.Memory(id="m1", topic="db", claim="postgres", agreement=94,
                      evidence=85, recency=90, source_reliability=95)
    assert score_memory(m) == 91.1
    assert m.confidence == 91.1
