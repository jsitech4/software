"""RBF SVC electrical fault-category classifier and persistence."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


@dataclass(frozen=True)
class ClassifierTrainingResult:
    pipeline: Pipeline
    c: float
    gamma: str
    validation_macro_f1: float


def train_classifier(frame: pd.DataFrame, features: list[str], seed: int = 20261103) -> ClassifierTrainingResult:
    train = frame[(frame.split == "train") & (frame.fault_class != "NORMAL")]
    validation = frame[(frame.split == "validation") & (frame.fault_class != "NORMAL")]
    best: ClassifierTrainingResult | None = None
    for c in (1.0, 10.0, 50.0):
        for gamma in ("scale", "auto"):
            pipeline = Pipeline([("scaler", StandardScaler()), ("svc", SVC(kernel="rbf", C=c, gamma=gamma, decision_function_shape="ovr", random_state=seed))])
            pipeline.fit(train[features], train.fault_class)
            score = float(f1_score(validation.fault_class, pipeline.predict(validation[features]), average="macro", zero_division=0))
            candidate = ClassifierTrainingResult(pipeline, c, gamma, score)
            if best is None or candidate.validation_macro_f1 > best.validation_macro_f1:
                best = candidate
    assert best is not None
    return best


def save_classifier(result: ClassifierTrainingResult, path: Path | str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": result.pipeline, "C": result.c, "gamma": result.gamma, "validation_macro_f1": result.validation_macro_f1}, path)


def load_classifier(path: Path | str) -> Pipeline:
    return joblib.load(path)["pipeline"]
