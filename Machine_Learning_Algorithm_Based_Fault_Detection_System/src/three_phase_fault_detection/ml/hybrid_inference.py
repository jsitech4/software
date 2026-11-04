"""Sequential NN detection then SVM fault-category inference."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from three_phase_fault_detection.ml.neural_network import load_detector
from three_phase_fault_detection.ml.svm_classifier import load_classifier


class HybridFaultDiagnoser:
    def __init__(self, detector_path: Path | str, classifier_path: Path | str, features: list[str]) -> None:
        self.detector = load_detector(detector_path)
        self.classifier = load_classifier(classifier_path)
        self.features = features

    def predict(self, measurements: pd.DataFrame) -> list[str]:
        if list(measurements.columns) != self.features:
            measurements = measurements.reindex(columns=self.features)
        if measurements.isna().any().any():
            raise ValueError("Inference requires every saved electrical feature.")
        detected = self.detector.predict(measurements)
        final = ["NORMAL" if label == "NORMAL" else "UNCLASSIFIED" for label in detected]
        fault_indices = [index for index, label in enumerate(detected) if label == "FAULT"]
        if fault_indices:
            fault_predictions = self.classifier.predict(measurements.iloc[fault_indices])
            for index, category in zip(fault_indices, fault_predictions, strict=True):
                final[index] = str(category)
        return final
