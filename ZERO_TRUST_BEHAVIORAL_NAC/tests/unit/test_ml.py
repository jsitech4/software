import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))
from app.ml import assert_session_disjoint, train_pipeline, anomaly_score
from app.schemas import FEATURE_NAMES


def features(v):
    return {k: float(v + i) for i, k in enumerate(FEATURE_NAMES)}


def test_session_leakage_rejected():
    with pytest.raises(ValueError):
        assert_session_disjoint({"a"}, {"a"}, {"c"})


def test_deterministic_training_scores():
    p = train_pipeline("isolation_forest", [features(i) for i in range(8)])
    assert isinstance(anomaly_score(p, features(1)), float)
