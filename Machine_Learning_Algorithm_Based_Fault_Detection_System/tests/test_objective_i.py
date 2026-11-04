from __future__ import annotations

from pathlib import Path
import json
import subprocess
import sys

import numpy as np
import pytest

from three_phase_fault_detection.network.parameters import Branch, NetworkModel, NetworkValidationError, load_network
from three_phase_fault_detection.power_flow.recursive_solver import NonConvergenceError, kcl_residuals, kvl_residuals, solve_backward_forward, voltage_imbalance_percent


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def model() -> NetworkModel:
    return load_network(ROOT / "config" / "network.yaml")


@pytest.fixture(scope="module")
def result(model: NetworkModel):
    return solve_backward_forward(model)


def test_three_phase_source_has_abc_positive_sequence(model: NetworkModel) -> None:
    source = model.source_phase_voltages
    assert np.allclose(np.abs(source), model.nominal_line_voltage_v / np.sqrt(3.0))
    assert np.allclose(np.angle(source / source[0], deg=True), [0.0, -120.0, 120.0], atol=1e-10)


def test_radial_connectivity_and_branch_order(model: NetworkModel) -> None:
    assert [branch.name for branch in model.branch_order()] == ["source_main", "main_process", "main_utility"]
    assert set(model.incoming) == {"main", "process", "utility"}


def test_recursive_solver_converges_and_satisfies_kcl_kvl(model: NetworkModel, result) -> None:
    assert result.converged
    assert result.iterations < model.max_iterations
    assert max(np.max(np.abs(value)) for value in kcl_residuals(model, result).values()) < 1e-9
    assert max(np.max(np.abs(value)) for value in kvl_residuals(model, result).values()) < 1e-9
    assert abs(result.power_balance_residual_va) / abs(result.source_power_va) < 1e-7


def test_unbalanced_loads_produce_unbalanced_voltages(model: NetworkModel, result) -> None:
    assert voltage_imbalance_percent(result.voltages_v["process"]) > 0.1
    assert not np.allclose(result.branch_currents_a["main_process"], result.branch_currents_a["main_process"][0])


def test_balanced_loads_preserve_balanced_voltage_profile(model: NetworkModel) -> None:
    balanced_loads = {bus: np.full(3, np.mean(power)) for bus, power in model.load_powers_va.items()}
    balanced = NetworkModel(model.nominal_line_voltage_v, model.frequency_hz, model.source_bus, model.source_angle_deg, model.buses, model.branches, balanced_loads, model.measurement_buses, model.grounding, model.voltage_floor_v, model.tolerance_v, model.max_iterations)
    result = solve_backward_forward(balanced)
    assert voltage_imbalance_percent(result.voltages_v["process"]) < 1e-8


def test_solver_reports_nonconvergence() -> None:
    branch = Branch("source_end", "source", "end", np.diag([0.1 + 0.2j] * 3))
    hard_case = NetworkModel(400.0, 50.0, "source", 0.0, ("source", "end"), (branch,), {"end": np.array([40e3 + 10e3j] * 3)}, ("end",), "Test", 1.0, 1e-30, 1)
    with pytest.raises(NonConvergenceError):
        solve_backward_forward(hard_case)


def test_no_load_simple_circuit_matches_independent_closed_form() -> None:
    branch = Branch("source_end", "source", "end", np.diag([0.1 + 0.2j] * 3))
    simple = NetworkModel(400.0, 50.0, "source", 0.0, ("source", "end"), (branch,), {}, ("end",), "Test grounded reference", 1.0, 1e-9, 20)
    result = solve_backward_forward(simple)
    assert np.allclose(result.branch_currents_a["source_end"], 0.0)
    assert np.allclose(result.voltages_v["end"], simple.source_phase_voltages)


def test_invalid_zero_impedance_and_isolated_bus_are_rejected() -> None:
    with pytest.raises(NetworkValidationError, match="zero diagonal"):
        Branch("bad", "source", "end", np.zeros((3, 3), dtype=complex))
    disconnected = NetworkModel(400.0, 50.0, "source", 0.0, ("source", "connected", "isolated"), (Branch("one", "source", "connected", np.diag([0.1 + 0.1j] * 3)), Branch("loop", "isolated", "isolated", np.diag([0.1 + 0.1j] * 3))), {}, (), "Test grounded reference", 1.0, 1e-9, 20)
    with pytest.raises(NetworkValidationError):
        disconnected.validate()


def test_equivalent_opendss_steady_state_agrees_with_recursive_model(model: NetworkModel, result, tmp_path: Path) -> None:
    completed = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "objective_1.py"), "--output", str(tmp_path / "objective_i")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "acceptance passed: True" in completed.stdout
    verification = json.loads((tmp_path / "objective_i" / "verification.json").read_text(encoding="utf-8"))
    comparison = verification["opendss_comparison"]
    assert verification["acceptance_passed"]
    assert comparison["max_bus_voltage_magnitude_error_percent"] < 0.1
    assert comparison["max_bus_voltage_angle_error_deg"] < 0.1
    assert comparison["max_branch_current_magnitude_error_percent"] < 0.1
    assert comparison["max_branch_current_angle_error_deg"] < 0.1
    assert comparison["total_loss_magnitude_error_percent"] < 0.1
