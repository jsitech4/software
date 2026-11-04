"""Preliminary (non-final) Objective II development metrics and figures."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_score, recall_score


def _metrics(y_true, y_pred, average: str) -> dict[str, float]:
    options = {"average": average, "zero_division": 0}
    if average == "binary":
        options["pos_label"] = "FAULT"
    return {"accuracy": float(accuracy_score(y_true, y_pred)), "precision": float(precision_score(y_true, y_pred, **options)), "recall": float(recall_score(y_true, y_pred, **options)), "f1": float(f1_score(y_true, y_pred, **options))}


def _plot_confusion(path: Path, truth, predicted, labels: list[str], title: str) -> None:
    matrix = confusion_matrix(truth, predicted, labels=labels)
    figure, axis = plt.subplots(figsize=(6.8, 5.6))
    image = axis.imshow(matrix, cmap="Blues")
    figure.colorbar(image, ax=axis, label="Event count")
    axis.set(xticks=range(len(labels)), yticks=range(len(labels)), xticklabels=labels, yticklabels=labels, xlabel="Predicted", ylabel="Actual", title=title)
    for row in range(matrix.shape[0]):
        for column in range(matrix.shape[1]):
            axis.text(column, row, str(matrix[row, column]), ha="center", va="center")
    figure.subplots_adjust(left=0.22, bottom=0.19, right=0.93, top=0.90)
    figure.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(figure)


def write_preliminary_evaluation(frame: pd.DataFrame, features: list[str], detector, classifier, hybrid, output: Path | str) -> dict[str, object]:
    destination = Path(output)
    destination.mkdir(parents=True, exist_ok=True)
    test = frame[frame.split == "test"]
    detector_prediction = detector.predict(test[features])
    fault_test = test[test.fault_class != "NORMAL"]
    classifier_prediction = classifier.predict(fault_test[features])
    hybrid_prediction = hybrid.predict(test[features])
    evidence = {"scope": "Objective II preliminary development validation only; not Objective IV final performance evaluation.", "test_events": int(len(test)), "detection": _metrics(test.detection_label, detector_prediction, "binary"), "classification_on_actual_fault_events": _metrics(fault_test.fault_class, classifier_prediction, "macro"), "hybrid_final_diagnosis": _metrics(test.fault_class, hybrid_prediction, "macro")}
    (destination / "preliminary_metrics.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    _plot_confusion(destination / "nn_detection_confusion_matrix.png", test.detection_label, detector_prediction, ["NORMAL", "FAULT"], "Objective II preliminary NN detection")
    _plot_confusion(destination / "svm_classification_confusion_matrix.png", fault_test.fault_class, classifier_prediction, ["LG", "LL", "LLG", "LLL"], "Objective II preliminary SVM classification")
    _plot_confusion(destination / "hybrid_confusion_matrix.png", test.fault_class, hybrid_prediction, ["NORMAL", "LG", "LL", "LLG", "LLL"], "Objective II preliminary hybrid diagnosis")
    return evidence
