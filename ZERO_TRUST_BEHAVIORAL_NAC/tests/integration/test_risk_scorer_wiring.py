import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))


def behavior_window():
    from app.schemas import BehaviorWindowIn, FEATURE_NAMES

    return BehaviorWindowIn(
        event_id=uuid4(),
        measured_at=datetime.now(timezone.utc),
        window_seconds=30,
        task="typing",
        feature_schema_version="behavior-v1",
        features={name: 1.0 for name in FEATURE_NAMES},
        counts={"key_events": 5, "pointer_events": 0},
        quality_flags=["ok"],
    )


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
@pytest.mark.parametrize(
    ("score", "expected_band", "expected_state"),
    [
        (0.1, "low", "enrolled-allowed"),
        (0.3, "challenge", "challenge-required"),
        (0.6, "restrict", "restricted"),
        (0.9, "revoke", "revoked"),
    ],
)
def test_approved_model_scores_drive_server_side_risk_state(score, expected_band, expected_state, monkeypatch):
    from app import main
    from app.domain import SessionState

    model = SimpleNamespace(
        id="test-model",
        artifact_name="trusted-model.joblib",
        artifact_hash="test-hash",
        validation_summary={
            "challenge_threshold": 0.3,
            "restrict_threshold": 0.6,
            "revoke_threshold": 0.9,
        },
    )
    db = Mock()
    db.scalar.side_effect = [model, None]
    db.get.return_value = SimpleNamespace(enrollment_state="active")
    actor = SimpleNamespace(
        id="test-session",
        user_id="test-user",
        state=SessionState.ENROLLED_ALLOWED,
        state_version=0,
        revoked_at=None,
        revoked_reason=None,
    )
    monkeypatch.setattr(main.cfg, "local_demo_mode", False)
    monkeypatch.setattr(main, "load_trusted_model", lambda *_: {"pipeline": object()})
    monkeypatch.setattr(main, "anomaly_score", lambda *_: score)

    result = main.submit_window(
        behavior_window(),
        SimpleNamespace(headers={}),
        actor,
        None,
        None,
        db,
    )

    assert result["risk_band"] == expected_band
    assert result["session_state"] == expected_state
    assert result["training_eligible"] is True
    assert actor.state == expected_state
    if expected_state == SessionState.REVOKED:
        assert actor.revoked_reason == "extreme_correlated_risk"
    else:
        assert actor.revoked_reason is None
    db.commit.assert_called_once()
