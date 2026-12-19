import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))
from app.schemas import FEATURE_NAMES


def test_behavior_window_contract_has_numeric_only_schema():
    from app.schemas import BehaviorWindowIn

    item = BehaviorWindowIn(
        event_id=uuid4(),
        measured_at=datetime.now(timezone.utc),
        window_seconds=30,
        task="typing",
        feature_schema_version="behavior-v1",
        features={k: 1.0 for k in FEATURE_NAMES},
        counts={"key_events": 5, "pointer_events": 0},
        quality_flags=["ok"],
    )
    assert item.features["key_hold_mean_ms"] == 1


def valid_window(**changes):
    from app.schemas import BehaviorWindowIn

    value = dict(
        event_id=uuid4(),
        measured_at=datetime.now(timezone.utc),
        window_seconds=30,
        task="typing",
        feature_schema_version="behavior-v1",
        features={k: 1.0 for k in FEATURE_NAMES},
        counts={"key_events": 5, "pointer_events": 0},
        quality_flags=["ok"],
    )
    value.update(changes)
    return BehaviorWindowIn(**value)


def test_behavior_contract_rejects_unknown_or_sensitive_feature_fields():
    features = {k: 1.0 for k in FEATURE_NAMES}
    features["typed_text"] = 1.0
    with pytest.raises(ValidationError, match="feature schema must exactly match"):
        valid_window(features=features)


@pytest.mark.filterwarnings("ignore:\\s*on_event is deprecated.*:DeprecationWarning")
@pytest.mark.parametrize(
    "window, detail",
    [
        (lambda: valid_window(measured_at=datetime.now(timezone.utc) - timedelta(days=1)), "window timestamp outside accepted range"),
        (lambda: valid_window(quality_flags=["clock_invalid"]), "invalid client clock order"),
    ],
)
def test_behavior_intake_rejects_stale_or_invalid_clock_windows(window, detail):
    from app import main

    with pytest.raises(HTTPException, match=detail) as error:
        main.submit_window(window(), object(), object(), None, None, object())
    assert error.value.status_code == 422


def test_behavior_event_identifier_cannot_be_replayed():
    from app.models import Base, BehaviorWindow

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    event_id = str(uuid4())

    def row():
        return BehaviorWindow(
            event_id=event_id,
            user_id="test-user",
            session_id="test-session",
            task="typing",
            window_seconds=30,
            feature_schema_version="behavior-v1",
            features={key: 1.0 for key in FEATURE_NAMES},
            counts={"key_events": 5, "pointer_events": 0},
            quality_flags=["ok"],
            synthetic=True,
            measured_at=datetime.now(timezone.utc),
        )

    with Session(engine) as db:
        db.add(row())
        db.commit()
        db.add(row())
        with pytest.raises(IntegrityError):
            db.commit()


def test_local_demo_mode_is_server_controlled_and_excluded_from_training():
    source = (Path(__file__).parents[2] / "services" / "api" / "app" / "main.py").read_text()
    assert "synthetic=cfg.local_demo_mode" in source
    assert "not window.synthetic" in source
    assert "enrollment.usable_windows += 1" in source


def test_training_requires_research_consent_and_completed_non_demo_enrollment():
    source = (Path(__file__).parents[2] / "services" / "api" / "app" / "main.py").read_text()
    assert '"model training is disabled in local demo mode"' in source
    assert '"active behavioral research consent is required"' in source
    assert 'EnrollmentRun.non_research_test.is_(False)' in source
