"""MLPClassifier binary electrical-fault detector and persistence."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


@dataclass(frozen=True)
class DetectorTrainingResult:
    pipeline: Pipeline
    hidden_layer_sizes: tuple[int, ...]
    alpha: float
    validation_f1: float


def train_detector(frame: pd.DataFrame, features: list[str], seed: int = 20261103) -> DetectorTrainingResult:
    train = frame[frame.split == "train"]
    validation = frame[frame.split == "validation"]
    best: DetectorTrainingResult | None = None
    for hidden in ((24,), (40, 20)):
        for alpha in (1e-4, 1e-3):
            pipeline = Pipeline([("scaler", StandardScaler()), ("mlp", MLPClassifier(hidden_layer_sizes=hidden, activation="relu", solver="adam", alpha=alpha, learning_rate_init=0.001, max_iter=600, early_stopping=True, validation_fraction=0.18, n_iter_no_change=30, random_state=seed))])
            pipeline.fit(train[features], train.detection_label)
            score = float(f1_score(validation.detection_label, pipeline.predict(validation[features]), pos_label="FAULT", zero_division=0))
            candidate = DetectorTrainingResult(pipeline, hidden, alpha, score)
            if best is None or candidate.validation_f1 > best.validation_f1:
                best = candidate
    assert best is not None
    return best


def save_detector(result: DetectorTrainingResult, path: Path | str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": result.pipeline, "hidden_layer_sizes": result.hidden_layer_sizes, "alpha": result.alpha, "validation_f1": result.validation_f1}, path)


def load_detector(path: Path | str) -> Pipeline:
    return joblib.load(path)["pipeline"]
