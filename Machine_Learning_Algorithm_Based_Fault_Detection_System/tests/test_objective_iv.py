from __future__ import annotations

import numpy as np
import pandas as pd

from three_phase_fault_detection.evaluation.final_experiment import _binary, _multi, _threshold


def test_binary_accuracy_precision_recall_f1_specificity_formulas() -> None:
    metrics = _binary(["NORMAL", "NORMAL", "FAULT", "FAULT"], ["NORMAL", "FAULT", "FAULT", "NORMAL"])
    assert metrics["tp"] == metrics["tn"] == metrics["fp"] == metrics["fn"] == 1
    assert metrics["accuracy"] == metrics["precision"] == metrics["recall"] == metrics["f1"] == metrics["specificity"] == 0.5


def test_multiclass_metrics_and_zero_division_are_defined() -> None:
    metrics, table = _multi(["LG", "LL", "LLG", "LLL"], ["LG", "LG", "LLG", "LLL"], ["LG", "LL", "LLG", "LLL"])
    assert metrics["accuracy"] == 0.75
    assert set(table["class"]) >= {"LG", "LL", "LLG", "LLL"}


def test_threshold_uses_only_training_normal_values_for_candidate_selection() -> None:
    frame = pd.DataFrame({"split": ["train"] * 4 + ["validation"] * 2 + ["test"] * 2, "detection_label": ["NORMAL"] * 4 + ["NORMAL", "FAULT", "NORMAL", "FAULT"], "i_source_main_a_a": [10., 12., 14., 16., 13., 30., 15., 40.]})
    threshold, predictions = _threshold(frame, "i_source_main_a_a")
    assert 10 <= threshold <= 16
    assert len(predictions) == len(frame)
