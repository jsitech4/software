"""Objective I numerical verification and machine-readable evidence generation."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import json

import numpy as np

from three_phase_fault_detection.network.parameters import NetworkModel
from three_phase_fault_detection.opendss.measurements import ComparisonResult
from three_phase_fault_detection.power_flow.recursive_solver import PowerFlowResult, kcl_residuals, kvl_residuals


def objective_i_verification(model: NetworkModel, result: PowerFlowResult, comparison: ComparisonResult | None) -> dict[str, object]:
    """Evaluate KCL, KVL, convergence, power balance and optional OpenDSS tolerances."""
    kcl = kcl_residuals(model, result)
    kvl = kvl_residuals(model, result)
    max_kcl = max(float(np.max(np.abs(value))) for value in kcl.values())
    max_kvl = max(float(np.max(np.abs(value))) for value in kvl.values())
    source_magnitude = max(abs(result.source_power_va), 1.0)
    balance_percent = 100.0 * abs(result.power_balance_residual_va) / source_magnitude
    checks: dict[str, bool] = {
        "converged": bool(result.converged),
        "kcl_residual_within_1e-9_a": bool(max_kcl <= 1e-9),
        "kvl_residual_within_1e-9_v": bool(max_kvl <= 1e-9),
        "power_balance_within_1e-5_percent": bool(balance_percent <= 1e-5),
    }
    if comparison is not None:
        checks.update(
            {
                "opendss_voltage_magnitude_within_1_percent": bool(comparison.max_bus_voltage_magnitude_error_percent <= 1.0),
                "opendss_voltage_angle_within_1_degree": bool(comparison.max_bus_voltage_angle_error_deg <= 1.0),
                "opendss_current_magnitude_within_2_percent": bool(comparison.max_branch_current_magnitude_error_percent <= 2.0),
                "opendss_current_angle_within_2_degrees": bool(comparison.max_branch_current_angle_error_deg <= 2.0),
                "opendss_total_loss_within_2_percent": bool(comparison.total_loss_magnitude_error_percent <= 2.0),
            }
        )
    return {
        "acceptance_passed": all(checks.values()),
        "checks": checks,
        "iterations": result.iterations,
        "max_voltage_change_v": result.max_voltage_change_v,
        "max_kcl_residual_a": max_kcl,
        "max_kvl_residual_v": max_kvl,
        "power_balance_residual_va": {"real": result.power_balance_residual_va.real, "imag": result.power_balance_residual_va.imag},
        "power_balance_residual_percent": balance_percent,
        "opendss_comparison": asdict(comparison) if comparison else None,
    }


def write_verification_json(verification: dict[str, object], output_path: Path | str) -> Path:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(verification, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return output
