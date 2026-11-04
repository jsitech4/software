"""Independent three-phase backward/forward distribution-flow solver.

The implementation uses phase-to-neutral phasors in A-B-C order. Branch currents
are positive from ``from_bus`` to ``to_bus`` and loads consume positive complex
power. The solver is intentionally independent of OpenDSS.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from three_phase_fault_detection.network.parameters import Branch, NetworkModel, total_load_power


class PowerFlowError(RuntimeError):
    """Base exception for Objective I numerical-solver failures."""


class NonConvergenceError(PowerFlowError):
    """Raised when the configured backward/forward sweep does not converge."""


@dataclass(frozen=True)
class PowerFlowResult:
    voltages_v: dict[str, np.ndarray]
    branch_currents_a: dict[str, np.ndarray]
    load_currents_a: dict[str, np.ndarray]
    branch_losses_va: dict[str, complex]
    source_power_va: complex
    total_load_power_va: complex
    total_losses_va: complex
    iterations: int
    max_voltage_change_v: float
    converged: bool

    @property
    def power_balance_residual_va(self) -> complex:
        return self.source_power_va - self.total_load_power_va - self.total_losses_va


def _load_current(power_va: np.ndarray, voltage_v: np.ndarray, voltage_floor_v: float) -> np.ndarray:
    if np.any(np.abs(voltage_v) < voltage_floor_v):
        raise PowerFlowError(
            f"Voltage magnitude fell below the numerical safety floor of {voltage_floor_v:g} V while evaluating a constant-power load."
        )
    return np.conj(power_va / voltage_v)


def _backward_sweep(model: NetworkModel, voltages_v: dict[str, np.ndarray]) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Apply KCL from leaves to the source: I_ij = I_load,j + sum(I_jk)."""
    load_currents = {
        bus: _load_current(model.load_powers_va.get(bus, np.zeros(3, dtype=complex)), voltages_v[bus], model.voltage_floor_v)
        for bus in model.buses
    }
    branch_currents: dict[str, np.ndarray] = {}
    for branch in reversed(model.branch_order()):
        downstream = sum((branch_currents[child.name] for child in model.children[branch.to_bus]), np.zeros(3, dtype=complex))
        branch_currents[branch.name] = load_currents[branch.to_bus] + downstream
    return branch_currents, load_currents


def _forward_sweep(model: NetworkModel, branch_currents_a: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Apply KVL from source to leaves: V_j = V_i - Z_ij I_ij."""
    voltages = {model.source_bus: model.source_phase_voltages.copy()}
    for branch in model.branch_order():
        voltages[branch.to_bus] = voltages[branch.from_bus] - branch.impedance_ohm @ branch_currents_a[branch.name]
    return voltages


def solve_backward_forward(model: NetworkModel) -> PowerFlowResult:
    """Solve a balanced or unbalanced radial three-phase constant-PQ network.

    The fixed-point iteration starts at nominal balanced voltage, forms currents
    using the previous voltage estimate, performs a KCL backward sweep, then a
    KVL forward sweep. It raises rather than fabricating a converged solution.
    """
    model.validate()
    voltages = {bus: model.source_phase_voltages.copy() for bus in model.buses}
    voltages[model.source_bus] = model.source_phase_voltages.copy()
    max_change = float("inf")

    for iteration in range(1, model.max_iterations + 1):
        branch_currents, load_currents = _backward_sweep(model, voltages)
        updated = _forward_sweep(model, branch_currents)
        max_change = max(float(np.max(np.abs(updated[bus] - voltages[bus]))) for bus in model.buses)
        voltages = updated
        if max_change <= model.tolerance_v:
            losses = {
                branch.name: np.vdot(branch_currents[branch.name], branch.impedance_ohm @ branch_currents[branch.name])
                for branch in model.branches
            }
            total_losses = sum(losses.values(), 0.0 + 0.0j)
            source_current = sum(
                (branch_currents[branch.name] for branch in model.children[model.source_bus]), np.zeros(3, dtype=complex)
            )
            source_power = np.vdot(source_current, model.source_phase_voltages)
            return PowerFlowResult(
                voltages_v=voltages,
                branch_currents_a=branch_currents,
                load_currents_a=load_currents,
                branch_losses_va=losses,
                source_power_va=source_power,
                total_load_power_va=total_load_power(model),
                total_losses_va=total_losses,
                iterations=iteration,
                max_voltage_change_v=max_change,
                converged=True,
            )
    raise NonConvergenceError(
        f"Backward/forward sweep did not converge in {model.max_iterations} iterations; final maximum voltage change was {max_change:.6g} V."
    )


def kcl_residuals(model: NetworkModel, result: PowerFlowResult) -> dict[str, np.ndarray]:
    """Return phasewise KCL residuals at each downstream branch receiving bus."""
    residuals: dict[str, np.ndarray] = {}
    for branch in model.branches:
        downstream = sum(
            (result.branch_currents_a[child.name] for child in model.children[branch.to_bus]), np.zeros(3, dtype=complex)
        )
        residuals[branch.name] = result.branch_currents_a[branch.name] - result.load_currents_a[branch.to_bus] - downstream
    return residuals


def kvl_residuals(model: NetworkModel, result: PowerFlowResult) -> dict[str, np.ndarray]:
    """Return phasewise KVL residuals V_i - Z_ij I_ij - V_j for each branch."""
    return {
        branch.name: result.voltages_v[branch.from_bus] - branch.impedance_ohm @ result.branch_currents_a[branch.name] - result.voltages_v[branch.to_bus]
        for branch in model.branches
    }


def sequence_components(phasors: np.ndarray) -> np.ndarray:
    """Return [zero, positive, negative] sequence components of an A-B-C vector."""
    a = np.exp(2j * np.pi / 3.0)
    transform = np.array([[1, 1, 1], [1, a, a**2], [1, a**2, a]], dtype=complex) / 3.0
    return transform @ phasors


def voltage_imbalance_percent(phasors: np.ndarray) -> float:
    """Maximum phase-magnitude deviation from the mean phase magnitude, in percent."""
    magnitudes = np.abs(phasors)
    average = float(np.mean(magnitudes))
    return 100.0 * float(np.max(np.abs(magnitudes - average))) / average
