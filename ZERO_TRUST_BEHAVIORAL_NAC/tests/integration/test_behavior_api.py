import sys
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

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


def test_local_demo_mode_is_server_controlled_and_excluded_from_training():
    source = (Path(__file__).parents[2] / "services" / "api" / "app" / "main.py").read_text()
    assert "synthetic=cfg.local_demo_mode" in source
    assert "not window.synthetic" in source
    assert "enrollment.usable_windows += 1" in source
