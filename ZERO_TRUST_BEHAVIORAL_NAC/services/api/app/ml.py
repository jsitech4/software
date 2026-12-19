"""Trusted local behavioural model training and inference primitives."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json
import joblib
import numpy as np
from random import Random
from uuid import uuid4
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler
from sklearn.svm import OneClassSVM
from .schemas import FEATURE_NAMES, FEATURE_SCHEMA_VERSION


ARTIFACT_DIR = Path(__file__).resolve().parents[1] / "model-artifacts"


@dataclass
class Evaluation:
    precision: float | None
    recall: float | None
    f1: float | None
    far: float | None
    frr: float | None
    coverage: int


@dataclass(frozen=True)
class SessionSplit:
    train: tuple[str, ...]
    validation: tuple[str, ...]
    test: tuple[str, ...]

    def manifest(self) -> dict[str, list[str]]:
        return {
            "train_sessions": list(self.train),
            "validation_sessions": list(self.validation),
            "test_sessions": list(self.test),
        }


def assert_session_disjoint(
    train_sessions: set[str], validation_sessions: set[str], test_sessions: set[str]
) -> None:
    if (
        train_sessions & validation_sessions
        or train_sessions & test_sessions
        or validation_sessions & test_sessions
    ):
        raise ValueError("session leakage detected between train/validation/test")


def session_grouped_split(session_ids: set[str], seed: int = 42) -> SessionSplit:
    """Create a deterministic three-way split with no shared session identifiers."""
    if len(session_ids) < 3:
        raise ValueError("at least three distinct sessions are required for evaluation")
    ordered = sorted(session_ids)
    Random(seed).shuffle(ordered)
    held_out = max(1, len(ordered) // 5)
    validation = tuple(ordered[:held_out])
    test = tuple(ordered[held_out : held_out * 2])
    train = tuple(ordered[held_out * 2 :])
    if not train or not validation or not test:
        raise ValueError("session split must contain train, validation, and test sessions")
    assert_session_disjoint(set(train), set(validation), set(test))
    return SessionSplit(train=train, validation=validation, test=test)


def vectors(rows: list[dict]) -> np.ndarray:
    return np.array([[r[name] for name in FEATURE_NAMES] for r in rows], dtype=float)


def train_pipeline(kind: str, genuine_train: list[dict], seed: int = 42) -> Pipeline:
    if len(genuine_train) < 5:
        raise ValueError(
            "at least five genuine windows are required for a candidate model"
        )
    x = vectors(genuine_train)
    if kind == "isolation_forest":
        estimator = IsolationForest(
            random_state=seed, contamination="auto", n_estimators=150
        )
    elif kind == "one_class_svm":
        estimator = OneClassSVM(kernel="rbf", gamma="scale", nu=0.1)
    elif kind == "robust_distance":
        # Isolation Forest is retained as a deterministic pipeline wrapper; distance is scored separately.
        estimator = IsolationForest(
            random_state=seed, contamination="auto", n_estimators=100
        )
    else:
        raise ValueError("unsupported unsupervised model kind")
    return Pipeline([("scaler", RobustScaler()), ("model", estimator)]).fit(x)


def anomaly_score(pipeline: Pipeline, features: dict[str, float]) -> float:
    x = vectors([features])
    model = pipeline.named_steps["model"]
    scaled = pipeline.named_steps["scaler"].transform(x)
    # Higher always means more anomalous; this is not a probability.
    return float(-model.decision_function(scaled)[0])


def score_distribution(pipeline: Pipeline, rows: list[dict]) -> dict[str, float | int]:
    """Describe held-out anomaly scores without misrepresenting them as probabilities."""
    if not rows:
        raise ValueError("at least one held-out window is required")
    scores = np.array([anomaly_score(pipeline, row) for row in rows], dtype=float)
    return {
        "count": int(scores.size),
        "minimum": float(np.min(scores)),
        "median": float(np.median(scores)),
        "maximum": float(np.max(scores)),
    }


def save_trusted_model(pipeline: Pipeline, user_id: str, kind: str) -> dict[str, str]:
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": FEATURE_SCHEMA_VERSION,
        "feature_names": FEATURE_NAMES,
        "kind": kind,
        "user_id": user_id,
        "pipeline": pipeline,
    }
    # Never overwrite an artifact referenced by an already active candidate/model.
    safe_id = sha256(f"{user_id}:{kind}:{uuid4()}".encode()).hexdigest()[:16]
    path = ARTIFACT_DIR / f"{safe_id}.joblib"
    joblib.dump(payload, path)
    digest = sha256(path.read_bytes()).hexdigest()
    (path.with_suffix(".json")).write_text(
        json.dumps(
            {k: v for k, v in payload.items() if k != "pipeline"} | {"sha256": digest},
            indent=2,
        ),
        encoding="utf-8",
    )
    return {"artifact": path.name, "sha256": digest, "schema": FEATURE_SCHEMA_VERSION}


def load_trusted_model(filename: str, expected_hash: str) -> dict:
    path = (ARTIFACT_DIR / filename).resolve()
    if ARTIFACT_DIR.resolve() not in path.parents or not path.is_file():
        raise ValueError("model artifact is not from trusted registry")
    if sha256(path.read_bytes()).hexdigest() != expected_hash:
        raise ValueError("model artifact integrity verification failed")
    model = joblib.load(
        path
    )  # only locally generated, hash-verified artifacts are loaded
    if (
        model.get("schema") != FEATURE_SCHEMA_VERSION
        or tuple(model.get("feature_names", ())) != FEATURE_NAMES
    ):
        raise ValueError("model feature schema mismatch")
    return model
