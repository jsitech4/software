"""Electrical phasor feature vectors derived only from OpenDSS measurements."""

from __future__ import annotations

import numpy as np

from three_phase_fault_detection.network.parameters import NetworkModel
from three_phase_fault_detection.opendss.engine import OpenDSSResult
from three_phase_fault_detection.power_flow.recursive_solver import sequence_components, voltage_imbalance_percent


def feature_names(model: NetworkModel) -> list[str]:
    names: list[str] = []
    for bus in model.measurement_buses:
        names.extend(f"v_{bus}_{phase}_v" for phase in "abc")
        names.extend((f"v_{bus}_imbalance_pct", f"v_{bus}_zero_seq_v", f"v_{bus}_negative_seq_v"))
    for branch in model.branches:
        names.extend(f"i_{branch.name}_{phase}_a" for phase in "abc")
    names.extend(("network_loss_kw", "network_loss_kvar"))
    return names


def extract_features(model: NetworkModel, result: OpenDSSResult) -> dict[str, float]:
    """Extract RMS magnitude, unbalance, sequence, branch-current and loss features."""
    values: dict[str, float] = {}
    for bus in model.measurement_buses:
        voltage = result.bus_voltages_v[bus]
        sequence = sequence_components(voltage)
        for phase, phasor in zip("abc", voltage, strict=True):
            values[f"v_{bus}_{phase}_v"] = float(abs(phasor))
        values[f"v_{bus}_imbalance_pct"] = voltage_imbalance_percent(voltage)
        values[f"v_{bus}_zero_seq_v"] = float(abs(sequence[0]))
        values[f"v_{bus}_negative_seq_v"] = float(abs(sequence[2]))
    for branch in model.branches:
        for phase, phasor in zip("abc", result.branch_currents_a[branch.name], strict=True):
            values[f"i_{branch.name}_{phase}_a"] = float(abs(phasor))
    values["network_loss_kw"] = float(result.total_losses_va.real / 1000.0)
    values["network_loss_kvar"] = float(result.total_losses_va.imag / 1000.0)
    return values
