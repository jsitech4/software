"""Versioned Objective IV final evaluation using genuine OpenDSS phasor events."""

from __future__ import annotations

import json
from pathlib import Path
import platform
import time
import tracemalloc
import ctypes

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_score, recall_score

from three_phase_fault_detection.data.preprocessing import feature_columns, split_events, validate_dataset
from three_phase_fault_detection.features.extraction import extract_features
from three_phase_fault_detection.ml.hybrid_inference import HybridFaultDiagnoser
from three_phase_fault_detection.ml.neural_network import save_detector, train_detector
from three_phase_fault_detection.ml.svm_classifier import save_classifier, train_classifier
from three_phase_fault_detection.network.parameters import NetworkModel
from three_phase_fault_detection.simulation.engine import SimulationRequest, simulate


def _environment() -> dict[str, object]:
    import dss, sklearn
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("memory_load", ctypes.c_ulong), ("total_phys", ctypes.c_ulonglong), ("avail_phys", ctypes.c_ulonglong), ("total_page", ctypes.c_ulonglong), ("avail_page", ctypes.c_ulonglong), ("total_virtual", ctypes.c_ulonglong), ("avail_virtual", ctypes.c_ulonglong), ("avail_extended_virtual", ctypes.c_ulonglong)]
    status = MemoryStatus(); status.length = ctypes.sizeof(MemoryStatus); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return {"platform": platform.platform(), "python": platform.python_version(), "processor": platform.processor(), "physical_memory_bytes": int(status.total_phys), "numpy": np.__version__, "pandas": pd.__version__, "scikit_learn": sklearn.__version__, "dss_python": dss.__version__}


def _phases(kind: str) -> tuple[str, ...]:
    return {"LG": ("1", "2", "3"), "LL": ("12", "23", "31"), "LLG": ("12", "23", "31"), "LLL": ("123",)}[kind]


def generate_final_dataset(model: NetworkModel, output: Path, per_fault_class: int = 120, seed: int = 20261104) -> pd.DataFrame:
    """Generate a balanced detection dataset exclusively from OpenDSS snapshots."""
    rng = np.random.default_rng(seed); records: list[dict[str, object]] = []; index = 0
    balanced = (0.951, 1.060, 0.995)
    for kind, count in [("NORMAL", 4 * per_fault_class), *((value, per_fault_class) for value in ("LG", "LL", "LLG", "LLL"))]:
        for item in range(count):
            operating = "balanced" if item % 2 == 0 else "unbalanced"
            phases = balanced if operating == "balanced" else tuple(float(value) for value in rng.uniform(.75, 1.25, 3))
            fault_phases = "NONE" if kind == "NORMAL" else _phases(kind)[item % len(_phases(kind))]
            bus = "NONE" if kind == "NORMAL" else model.measurement_buses[item % len(model.measurement_buses)]
            resistance = None if kind == "NORMAL" else float(10 ** rng.uniform(-2, 1))
            request = SimulationRequest(kind, fault_phases, bus, resistance, float(rng.uniform(.6, 1.35)), float(rng.uniform(.95, 1.05)), float(rng.uniform(0, 1)), phases, seed + index, f"final_{index:05d}")
            outcome = simulate(model, request)
            record: dict[str, object] = {"event_id": request.event_id, "detection_label": "NORMAL" if kind == "NORMAL" else "FAULT", "fault_class": kind, "fault_phases": fault_phases, "fault_bus": bus, "fault_resistance_ohm": resistance, "load_scale": request.load_scale, "source_pu": request.source_pu, "phase_load_scales": ";".join(f"{value:.5f}" for value in phases), "measurement_noise_percent": request.measurement_noise_percent, "operating_condition": operating, "seed": request.seed}
            record.update(outcome.features); records.append(record); index += 1
    frame = split_events(pd.DataFrame(records), seed); validate_dataset(frame); output.mkdir(parents=True, exist_ok=True); frame.to_csv(output / "final_dataset.csv", index=False)
    return frame


def _binary(truth, prediction) -> dict[str, float | int]:
    tn, fp, fn, tp = confusion_matrix(truth, prediction, labels=["NORMAL", "FAULT"]).ravel(); precision = tp / (tp + fp) if tp + fp else 0.; recall = tp / (tp + fn) if tp + fn else 0.; specificity = tn / (tn + fp) if tn + fp else 0.
    return {"tp": int(tp), "tn": int(tn), "fp": int(fp), "fn": int(fn), "accuracy": (tp+tn)/(tp+tn+fp+fn), "precision": precision, "recall": recall, "f1": 2*precision*recall/(precision+recall) if precision+recall else 0., "specificity": specificity, "false_positive_rate": 1-specificity, "false_negative_rate": 1-recall}


def _multi(truth, prediction, labels: list[str]) -> tuple[dict[str, float], pd.DataFrame]:
    report = classification_report(truth, prediction, labels=labels, output_dict=True, zero_division=0)
    table = pd.DataFrame([{"class": key, **value} for key, value in report.items() if isinstance(value, dict)])
    return {"accuracy": float(accuracy_score(truth, prediction)), "macro_precision": float(precision_score(truth, prediction, labels=labels, average="macro", zero_division=0)), "macro_recall": float(recall_score(truth, prediction, labels=labels, average="macro", zero_division=0)), "macro_f1": float(f1_score(truth, prediction, labels=labels, average="macro", zero_division=0))}, table


def _save(figure, path: Path) -> None:
    figure.savefig(path.with_suffix(".png"), dpi=180, bbox_inches="tight"); figure.savefig(path.with_suffix(".pdf"), bbox_inches="tight"); plt.close(figure)


def _confusion(truth, prediction, labels: list[str], title: str, path: Path) -> None:
    matrix = confusion_matrix(truth, prediction, labels=labels); figure, axis = plt.subplots(figsize=(6.4, 5.4)); image = axis.imshow(matrix, cmap="Blues"); figure.colorbar(image, ax=axis, label="Event count")
    axis.set(xticks=range(len(labels)), yticks=range(len(labels)), xticklabels=labels, yticklabels=labels, xlabel="Predicted", ylabel="Actual", title=title)
    for row in range(len(labels)):
        for col in range(len(labels)): axis.text(col, row, str(matrix[row, col]), ha="center", va="center")
    figure.subplots_adjust(left=.20, bottom=.18, right=.92, top=.90); _save(figure, path)


def _threshold(frame: pd.DataFrame, feature: str) -> tuple[float, np.ndarray]:
    train_normal = frame[(frame.split == "train") & (frame.detection_label == "NORMAL")][feature]; validation = frame[frame.split == "validation"]; candidates = np.quantile(train_normal, [.80, .85, .90, .95, .98])
    selected = max(candidates, key=lambda value: f1_score(validation.detection_label, np.where(validation[feature] >= value, "FAULT", "NORMAL"), pos_label="FAULT", zero_division=0))
    return float(selected), np.where(frame[feature] >= selected, "FAULT", "NORMAL")


def _sensitivity(test: pd.DataFrame, prediction: np.ndarray) -> pd.DataFrame:
    values = test.copy(); values["prediction"] = prediction; values["resistance_band_ohm"] = pd.cut(values.fault_resistance_ohm, [0, .1, 1., 10.1], labels=["<=0.1", "0.1-1", "1-10"]); values["noise_band_percent"] = pd.cut(values.measurement_noise_percent, [-.001, .33, .67, 1.01], labels=["0-0.33", "0.33-0.67", "0.67-1.0"]); rows = []
    for factor in ("fault_class", "fault_bus", "operating_condition", "resistance_band_ohm", "noise_band_percent"):
        subset = values if factor == "operating_condition" else values[values.fault_class != "NORMAL"]
        for level, group in subset.groupby(factor, observed=True): rows.append({"factor": factor, "level": str(level), "events": len(group), "hybrid_accuracy": float(accuracy_score(group.fault_class, group.prediction)), "hybrid_macro_f1": float(f1_score(group.fault_class, group.prediction, average="macro", zero_division=0))})
    return pd.DataFrame(rows)


def run_final_experiment(model: NetworkModel, output: Path, dataset_dir: Path, model_dir: Path, per_fault_class: int = 120, seed: int = 20261104) -> dict[str, object]:
    output.mkdir(parents=True, exist_ok=True); figures = output / "figures"; figures.mkdir(exist_ok=True); dataset = generate_final_dataset(model, dataset_dir, per_fault_class, seed); features = feature_columns(dataset)
    tracemalloc.start(); start = time.perf_counter(); detector = train_detector(dataset, features, seed); nn_train = time.perf_counter()-start; _, peak_nn = tracemalloc.get_traced_memory(); tracemalloc.stop()
    tracemalloc.start(); start = time.perf_counter(); classifier = train_classifier(dataset, features, seed); svm_train = time.perf_counter()-start; _, peak_svm = tracemalloc.get_traced_memory(); tracemalloc.stop()
    model_dir.mkdir(parents=True, exist_ok=True); detector_path = model_dir / "final_nn_detector.joblib"; classifier_path = model_dir / "final_svm_classifier.joblib"; save_detector(detector, detector_path); save_classifier(classifier, classifier_path)
    # Keep this descriptive reference portable. Model loading relies only on the
    # feature list, so an absolute development-machine path must not be embedded.
    (model_dir / "final_feature_schema.json").write_text(json.dumps({"features": features, "seed": seed, "dataset": "datasets/processed/objective_iv_final_seed_20261104/final_dataset.csv"}, indent=2) + "\n", encoding="utf-8")
    test = dataset[dataset.split == "test"].copy(); faults = test[test.fault_class != "NORMAL"]; nn_prediction = detector.pipeline.predict(test[features]); svm_prediction = classifier.pipeline.predict(faults[features]); hybrid = HybridFaultDiagnoser(detector_path, classifier_path, features); hybrid_prediction = np.asarray(hybrid.predict(test[features])
    )
    threshold, threshold_predictions = _threshold(dataset, "i_source_main_a_a"); threshold_prediction = threshold_predictions[dataset.split == "test"]
    nn_metrics = _binary(test.detection_label, nn_prediction); threshold_metrics = _binary(test.detection_label, threshold_prediction); svm_metrics, svm_table = _multi(faults.fault_class, svm_prediction, ["LG", "LL", "LLG", "LLL"]); hybrid_metrics, hybrid_table = _multi(test.fault_class, hybrid_prediction, ["NORMAL", "LG", "LL", "LLG", "LLL"])
    _confusion(test.detection_label, nn_prediction, ["NORMAL", "FAULT"], "Final NN detection confusion matrix", figures / "nn_confusion"); _confusion(faults.fault_class, svm_prediction, ["LG", "LL", "LLG", "LLL"], "Final SVM fault-only confusion matrix", figures / "svm_confusion"); _confusion(test.fault_class, hybrid_prediction, ["NORMAL", "LG", "LL", "LLG", "LLL"], "Final sequential NN-SVM confusion matrix", figures / "hybrid_confusion")
    comparison = pd.DataFrame([{"method": "NN detection", **{key: nn_metrics[key] for key in ("accuracy", "precision", "recall", "f1", "specificity")}}, {"method": "Current threshold", **{key: threshold_metrics[key] for key in ("accuracy", "precision", "recall", "f1", "specificity")}}]); comparison.to_csv(output / "detection_baseline_comparison.csv", index=False)
    figure, axis = plt.subplots(figsize=(8, 4.5)); comparison.set_index("method")[["accuracy", "precision", "recall", "f1"]].plot.bar(ax=axis); axis.set(ylabel="Score", ylim=(0, 1.05), title="Final held-out detection comparison"); axis.grid(axis="y", alpha=.3); figure.tight_layout(); _save(figure, figures / "detection_metrics_comparison")
    sample = test[features].iloc[:1]; repeats = 300; start = time.perf_counter(); [detector.pipeline.predict(sample) for _ in range(repeats)]; nn_ms = (time.perf_counter()-start)*1000/repeats; start = time.perf_counter(); [classifier.pipeline.predict(sample) for _ in range(repeats)]; svm_ms = (time.perf_counter()-start)*1000/repeats; start = time.perf_counter(); [hybrid.predict(sample) for _ in range(repeats)]; hybrid_ms = (time.perf_counter()-start)*1000/repeats
    raw = simulate(model, SimulationRequest(event_id="benchmark_raw")).raw; start = time.perf_counter(); [extract_features(model, raw) for _ in range(repeats)]; extract_ms = (time.perf_counter()-start)*1000/repeats
    timing = pd.DataFrame([{"operation": "NN training", "milliseconds": nn_train*1000}, {"operation": "SVM training", "milliseconds": svm_train*1000}, {"operation": "feature extraction", "milliseconds": extract_ms}, {"operation": "NN inference", "milliseconds": nn_ms}, {"operation": "SVM inference", "milliseconds": svm_ms}, {"operation": "sequential hybrid inference", "milliseconds": hybrid_ms}]); timing.to_csv(output / "computational_timing.csv", index=False)
    figure, axis = plt.subplots(figsize=(8, 4.5)); timing.plot.bar(x="operation", y="milliseconds", legend=False, ax=axis); axis.set(ylabel="Measured time (ms)", title="Computational timing"); axis.tick_params(axis="x", rotation=25); figure.tight_layout(); _save(figure, figures / "computational_timing")
    sensitivity = _sensitivity(test, hybrid_prediction); sensitivity.to_csv(output / "sensitivity_results.csv", index=False); figure, axis = plt.subplots(figsize=(9, 4.5)); sensitivity.pivot(index="level", columns="factor", values="hybrid_accuracy").plot.bar(ax=axis); axis.set(ylabel="Hybrid accuracy", ylim=(0,1.05), title="Held-out hybrid sensitivity"); axis.grid(axis="y", alpha=.3); figure.tight_layout(); _save(figure, figures / "sensitivity_hybrid_accuracy")
    svm_table.to_csv(output / "svm_per_class_metrics.csv", index=False); hybrid_table.to_csv(output / "hybrid_per_class_metrics.csv", index=False)
    repeat_rows = []
    for repeat_seed in (seed, seed + 1, seed + 2):
        repeat_detector = detector if repeat_seed == seed else train_detector(dataset, features, repeat_seed)
        repeat_classifier = classifier if repeat_seed == seed else train_classifier(dataset, features, repeat_seed)
        repeat_detected = repeat_detector.pipeline.predict(test[features]); repeat_final = np.full(len(test), "NORMAL", dtype=object); repeat_fault_indices = np.where(repeat_detected == "FAULT")[0]
        if len(repeat_fault_indices): repeat_final[repeat_fault_indices] = repeat_classifier.pipeline.predict(test[features].iloc[repeat_fault_indices])
        repeat_rows.append({"seed": repeat_seed, "detection_f1": _binary(test.detection_label, repeat_detected)["f1"], "hybrid_accuracy": accuracy_score(test.fault_class, repeat_final), "hybrid_macro_f1": f1_score(test.fault_class, repeat_final, average="macro", zero_division=0)})
    repeats = pd.DataFrame(repeat_rows); repeats.to_csv(output / "repeat_training_results.csv", index=False)
    complexity = {"feature_dimension": len(features), "nn_parameter_count": int(sum(value.size for value in detector.pipeline.named_steps["mlp"].coefs_) + sum(value.size for value in detector.pipeline.named_steps["mlp"].intercepts_)), "svm_support_vectors": int(classifier.pipeline.named_steps["svc"].support_vectors_.shape[0]), "nn_model_bytes": detector_path.stat().st_size, "svm_model_bytes": classifier_path.stat().st_size, "python_peak_memory_nn_bytes": int(peak_nn), "python_peak_memory_svm_bytes": int(peak_svm), "environment": _environment()}
    summary = {"experiment": "Objective IV final held-out evaluation", "seed": seed, "events": len(dataset), "split_counts": dataset.split.value_counts().to_dict(), "class_distribution": dataset.fault_class.value_counts().to_dict(), "nn_detection": nn_metrics, "threshold_baseline": {**threshold_metrics, "selected_threshold_a": threshold}, "svm_fault_only": svm_metrics, "hybrid_end_to_end": hybrid_metrics, "repeat_training": {"runs": repeat_rows, "mean": repeats.drop(columns="seed").mean().to_dict(), "std": repeats.drop(columns="seed").std().to_dict()}, "complexity": complexity, "timing_ms": timing.set_index("operation").milliseconds.to_dict(), "limitations": ["OpenDSS outputs are steady-state RMS phasor snapshots, not electromagnetic transients.", "Offline inference timing does not establish real-time protection performance.", "Results are simulation-specific and need field validation."]}
    (output / "evaluation_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8"); return summary
