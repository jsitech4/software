from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pandas as pd
import pytest

from three_phase_fault_detection.simulation.engine import SimulationRequest


ROOT = Path(__file__).resolve().parents[1]


def _run(tmp_path: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "objective_3.py"), "--output", str(tmp_path), *arguments], cwd=ROOT, check=True, capture_output=True, text=True)


def test_invalid_scenario_parameters_are_rejected_before_simulation() -> None:
    from three_phase_fault_detection.network.parameters import load_network
    model = load_network(ROOT / "config" / "network.yaml")
    with pytest.raises(ValueError):
        SimulationRequest("LG", "12", "process", 0.1).validate(model)
    with pytest.raises(ValueError):
        SimulationRequest("LL", "12", "process", -1.0).validate(model)


def test_quick_mode_runs_actual_normal_and_lg_inference(tmp_path: Path) -> None:
    normal = _run(tmp_path, "quick", "--event-id", "test_normal")
    normal_data = json.loads(normal.stdout)
    assert normal_data["simulation_status"] == "SUCCESS"
    assert normal_data["nn_detection"] == "NORMAL"
    fault = _run(tmp_path, "quick", "--fault", "LG", "--phases", "1", "--bus", "process", "--resistance", "0.1", "--event-id", "test_lg")
    fault_data = json.loads(fault.stdout)
    assert fault_data["simulation_status"] == "SUCCESS"
    assert fault_data["nn_detection"] == "FAULT"
    assert (tmp_path / "test_lg_metadata.json").exists()
    assert (tmp_path / "figures" / "test_lg_bus_voltages.png").exists()


def test_batch_mode_exports_reproducible_integrated_diagnoses(tmp_path: Path) -> None:
    _run(tmp_path, "batch")
    frame = pd.read_csv(tmp_path / "batch_diagnoses.csv")
    assert len(frame) == 13
    assert set(frame.fault_class_ground_truth) == {"NORMAL", "LG", "LL", "LLG", "LLL"}
    assert set(frame.simulation_status) == {"SUCCESS"}
    assert frame.event_id.nunique() == len(frame)


def test_streamlit_interface_loads_controls() -> None:
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(ROOT / "app.py"))
    app.run(timeout=30)
    assert not app.exception
    assert len(app.button) == 1
    assert "OpenDSS" in app.title[0].value
