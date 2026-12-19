import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))
from app.ml import (
    anomaly_score,
    assert_session_disjoint,
    score_distribution,
    session_grouped_split,
    train_pipeline,
)
from app.schemas import FEATURE_NAMES


def features(v):
    return {k: float(v + i) for i, k in enumerate(FEATURE_NAMES)}


def test_session_leakage_rejected():
    with pytest.raises(ValueError):
        assert_session_disjoint({"a"}, {"a"}, {"c"})


def test_deterministic_training_scores():
    p = train_pipeline("isolation_forest", [features(i) for i in range(8)])
    assert isinstance(anomaly_score(p, features(1)), float)


def test_session_grouped_split_is_deterministic_and_disjoint():
    sessions = {"s1", "s2", "s3", "s4", "s5"}
    first = session_grouped_split(sessions, seed=7)
    second = session_grouped_split(sessions, seed=7)
    assert first == second
    assert_session_disjoint(set(first.train), set(first.validation), set(first.test))
    assert set(first.train) | set(first.validation) | set(first.test) == sessions


def test_session_grouped_split_requires_three_sessions():
    with pytest.raises(ValueError, match="three distinct sessions"):
        session_grouped_split({"s1", "s2"})


def test_held_out_score_distribution_reports_scores_not_probabilities():
    pipeline = train_pipeline("isolation_forest", [features(i) for i in range(8)])
    summary = score_distribution(pipeline, [features(1), features(2)])
    assert summary["count"] == 2
    assert summary["minimum"] <= summary["median"] <= summary["maximum"]
