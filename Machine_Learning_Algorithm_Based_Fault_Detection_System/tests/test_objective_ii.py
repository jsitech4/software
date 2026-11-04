from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import pandas as pd
import pytest

from three_phase_fault_detection.data.preprocessing import feature_columns, validate_dataset
from three_phase_fault_detection.faults.scenario_generator import generate_scenarios
from three_phase_fault_detection.ml.hybrid_inference import HybridFaultDiagnoser
from three_phase_fault_detection.ml.neural_network import save_detector, train_detector
from three_phase_fault_detection.ml.svm_classifier import save_classifier, train_classifier
from three_phase_fault_detection.network.parameters import load_network


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def electrical_dataset(tmp_path_factory: pytest.TempPathFactory) -> pd.DataFrame:
    output = tmp_path_factory.mktemp("objective_ii")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "objective_2.py"), "--normal-count", "20", "--per-fault-class", "12", "--data-dir", str(output / "data"), "--model-dir", str(output / "models"), "--result-dir", str(output / "results")], cwd=ROOT, check=True, capture_output=True, text=True)
    return pd.read_csv(output / "data" / "objective_ii_dataset.csv")


def test_actual_opendss_dataset_has_valid_labels_features_and_event_splits(electrical_dataset: pd.DataFrame) -> None:
    validate_dataset(electrical_dataset)
    assert set(electrical_dataset.fault_class) == {"NORMAL", "LG", "LL", "LLG", "LLL"}
    assert electrical_dataset.event_id.nunique() == len(electrical_dataset)
    assert electrical_dataset.groupby("event_id").split.nunique().max() == 1
    assert electrical_dataset[feature_columns(electrical_dataset)].notna().all().all()


def test_scenario_generation_is_reproducible_and_covers_phase_combinations() -> None:
    model = load_network(ROOT / "config" / "network.yaml")
    first = generate_scenarios(model, 20, 12, 17)
    second = generate_scenarios(model, 20, 12, 17)
    assert first == second
    assert {item.phases for item in first if item.fault_class == "LG"} == {"1", "2", "3"}
    assert {item.phases for item in first if item.fault_class == "LLG"} == {"12", "23", "31"}


def test_nn_svm_persistence_and_hybrid_inference(electrical_dataset: pd.DataFrame, tmp_path: Path) -> None:
    features = feature_columns(electrical_dataset)
    detector = train_detector(electrical_dataset, features)
    classifier = train_classifier(electrical_dataset, features)
    detector_path = tmp_path / "detector.joblib"
    classifier_path = tmp_path / "classifier.joblib"
    save_detector(detector, detector_path)
    save_classifier(classifier, classifier_path)
    hybrid = HybridFaultDiagnoser(detector_path, classifier_path, features)
    sample = electrical_dataset[electrical_dataset.split == "test"].head(4)
    prediction = hybrid.predict(sample[features])
    assert len(prediction) == len(sample)
    assert set(prediction) <= {"NORMAL", "LG", "LL", "LLG", "LLL", "UNCLASSIFIED"}
    with pytest.raises(ValueError, match="requires every saved electrical feature"):
        hybrid.predict(sample[features[:-1]])
