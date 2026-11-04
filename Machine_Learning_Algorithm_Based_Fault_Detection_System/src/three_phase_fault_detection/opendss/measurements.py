"""Comparison helpers for independent and OpenDSS Objective I phasor results."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from three_phase_fault_detection.opendss.engine import OpenDSSResult
from three_phase_fault_detection.power_flow.recursive_solver import PowerFlowResult


@dataclass(frozen=True)
class ComparisonResult:
    max_bus_voltage_magnitude_error_percent: float
    max_bus_voltage_angle_error_deg: float
    max_branch_current_magnitude_error_percent: float
    max_branch_current_angle_error_deg: float
    total_loss_magnitude_error_percent: float


def _relative_magnitude_error_percent(reference: np.ndarray, comparison: np.ndarray) -> float:
    return 100.0 * float(np.max(np.abs(np.abs(comparison) - np.abs(reference)) / np.maximum(np.abs(reference), 1e-9)))


def _angle_error_deg(reference: np.ndarray, comparison: np.ndarray) -> float:
    angle_difference = np.angle(comparison / reference, deg=True)
    return float(np.max(np.abs((angle_difference + 180.0) % 360.0 - 180.0)))


def compare_results(recursive: PowerFlowResult, opendss: OpenDSSResult) -> ComparisonResult:
    voltage_magnitude_errors = []
    voltage_angle_errors = []
    current_magnitude_errors = []
    current_angle_errors = []
    for name, voltage in recursive.voltages_v.items():
        voltage_magnitude_errors.append(_relative_magnitude_error_percent(voltage, opendss.bus_voltages_v[name]))
        voltage_angle_errors.append(_angle_error_deg(voltage, opendss.bus_voltages_v[name]))
    for name, current in recursive.branch_currents_a.items():
        current_magnitude_errors.append(_relative_magnitude_error_percent(current, opendss.branch_currents_a[name]))
        current_angle_errors.append(_angle_error_deg(current, opendss.branch_currents_a[name]))
    return ComparisonResult(
        max_bus_voltage_magnitude_error_percent=max(voltage_magnitude_errors),
        max_bus_voltage_angle_error_deg=max(voltage_angle_errors),
        max_branch_current_magnitude_error_percent=max(current_magnitude_errors),
        max_branch_current_angle_error_deg=max(current_angle_errors),
        total_loss_magnitude_error_percent=100.0 * abs(opendss.total_losses_va - recursive.total_losses_va) / max(abs(recursive.total_losses_va), 1e-9),
    )
