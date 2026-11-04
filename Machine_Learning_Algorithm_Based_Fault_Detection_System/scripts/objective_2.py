"""Generate actual OpenDSS snapshots, train Objective II models, and validate inference."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from three_phase_fault_detection.data.acquisition import generate_dataset
from three_phase_fault_detection.data.preprocessing import feature_columns
from three_phase_fault_detection.evaluation.metrics import write_preliminary_evaluation
from three_phase_fault_detection.ml.hybrid_inference import HybridFaultDiagnoser
from three_phase_fault_detection.ml.neural_network import save_detector, train_detector
from three_phase_fault_detection.ml.svm_classifier import save_classifier, train_classifier
from three_phase_fault_detection.network.parameters import load_network


def run_objective_ii(config: Path = Path("config/network.yaml"), data_dir: Path = Path("datasets/processed"), model_dir: Path = Path("trained_models"), result_dir: Path = Path("results/objective_ii"), normal_count: int = 288, per_fault_class: int = 72, seed: int = 20261103) -> dict[str, object]:
    model = load_network(config)
    frame = generate_dataset(model, data_dir, normal_count, per_fault_class, seed)
    features = feature_columns(frame)
    detector = train_detector(frame, features, seed)
    classifier = train_classifier(frame, features, seed)
    model_dir.mkdir(parents=True, exist_ok=True)
    save_detector(detector, model_dir / "nn_fault_detector.joblib")
    save_classifier(classifier, model_dir / "svm_fault_classifier.joblib")
    (model_dir / "feature_schema.json").write_text(json.dumps({"features": features, "detector": {"hidden_layers": detector.hidden_layer_sizes, "activation": "relu", "solver": "adam", "alpha": detector.alpha, "max_iter": 600, "early_stopping": True, "validation_f1": detector.validation_f1}, "classifier": {"kernel": "rbf", "C": classifier.c, "gamma": classifier.gamma, "decision_function_shape": "ovr", "validation_macro_f1": classifier.validation_macro_f1}, "seed": seed}, indent=2) + "\n", encoding="utf-8")
    hybrid = HybridFaultDiagnoser(model_dir / "nn_fault_detector.joblib", model_dir / "svm_fault_classifier.joblib", features)
    evidence = write_preliminary_evaluation(frame, features, detector.pipeline, classifier.pipeline, hybrid, result_dir)
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Objective II: actual OpenDSS dataset and NN-SVM training.")
    parser.add_argument("--normal-count", type=int, default=288)
    parser.add_argument("--per-fault-class", type=int, default=72)
    parser.add_argument("--data-dir", type=Path, default=Path("datasets/processed"))
    parser.add_argument("--model-dir", type=Path, default=Path("trained_models"))
    parser.add_argument("--result-dir", type=Path, default=Path("results/objective_ii"))
    arguments = parser.parse_args()
    result = run_objective_ii(data_dir=arguments.data_dir, model_dir=arguments.model_dir, result_dir=arguments.result_dir, normal_count=arguments.normal_count, per_fault_class=arguments.per_fault_class)
    print(json.dumps(result, indent=2))
