"""Run Objective I and export real calculation and verification evidence."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from three_phase_fault_detection.network.parameters import PHASES, load_network
from three_phase_fault_detection.opendss.engine import solve_opendss
from three_phase_fault_detection.opendss.measurements import compare_results
from three_phase_fault_detection.power_flow.recursive_solver import sequence_components, solve_backward_forward, voltage_imbalance_percent
from three_phase_fault_detection.power_flow.verification import objective_i_verification, write_verification_json


def _angle_deg(value: complex) -> float:
    return float(np.angle(value, deg=True))


def _write_bus_voltages(path: Path, voltages: dict[str, np.ndarray]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["bus", "phase", "magnitude_v", "angle_deg", "voltage_imbalance_percent", "v0_magnitude_v", "v1_magnitude_v", "v2_magnitude_v"])
        writer.writeheader()
        for bus, vector in voltages.items():
            sequences = sequence_components(vector)
            imbalance = voltage_imbalance_percent(vector)
            for phase, phasor in zip(PHASES, vector, strict=True):
                writer.writerow({"bus": bus, "phase": phase, "magnitude_v": abs(phasor), "angle_deg": _angle_deg(phasor), "voltage_imbalance_percent": imbalance, "v0_magnitude_v": abs(sequences[0]), "v1_magnitude_v": abs(sequences[1]), "v2_magnitude_v": abs(sequences[2])})


def _write_branch_currents(path: Path, currents: dict[str, np.ndarray]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["branch", "phase", "magnitude_a", "angle_deg"])
        writer.writeheader()
        for branch, vector in currents.items():
            for phase, phasor in zip(PHASES, vector, strict=True):
                writer.writerow({"branch": branch, "phase": phase, "magnitude_a": abs(phasor), "angle_deg": _angle_deg(phasor)})


def _write_line_to_line_voltages(path: Path, voltages: dict[str, np.ndarray]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["bus", "vab_v", "vbc_v", "vca_v"])
        writer.writeheader()
        for bus, vector in voltages.items():
            writer.writerow({"bus": bus, "vab_v": abs(vector[0] - vector[1]), "vbc_v": abs(vector[1] - vector[2]), "vca_v": abs(vector[2] - vector[0])})


def _write_power_summary(path: Path, recursive, opendss) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["quantity", "active_kw", "reactive_kvar", "apparent_kva", "power_factor"])
        writer.writeheader()
        for name, power in [("source", recursive.source_power_va), ("total_load", recursive.total_load_power_va), ("recursive_total_loss", recursive.total_losses_va), ("opendss_total_loss", opendss.total_losses_va)]:
            apparent = abs(power)
            writer.writerow({"quantity": name, "active_kw": power.real / 1000.0, "reactive_kvar": power.imag / 1000.0, "apparent_kva": apparent / 1000.0, "power_factor": power.real / apparent if apparent else 1.0})


def _write_comparison(path: Path, recursive: dict[str, np.ndarray], opendss: dict[str, np.ndarray]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["bus", "phase", "recursive_magnitude_v", "opendss_magnitude_v", "magnitude_error_percent", "recursive_angle_deg", "opendss_angle_deg", "angle_error_deg"])
        writer.writeheader()
        for bus in recursive:
            for phase, calculated, simulated in zip(PHASES, recursive[bus], opendss[bus], strict=True):
                error = 100.0 * abs(abs(simulated) - abs(calculated)) / abs(calculated)
                angle_error = float(np.angle(simulated / calculated, deg=True))
                writer.writerow({"bus": bus, "phase": phase, "recursive_magnitude_v": abs(calculated), "opendss_magnitude_v": abs(simulated), "magnitude_error_percent": error, "recursive_angle_deg": _angle_deg(calculated), "opendss_angle_deg": _angle_deg(simulated), "angle_error_deg": angle_error})


def _plot_voltage_profile(path: Path, voltages: dict[str, np.ndarray]) -> None:
    buses = list(voltages)
    x_axis = np.arange(len(buses))
    figure, axis = plt.subplots(figsize=(8, 4.5))
    for phase_index, phase in enumerate(PHASES):
        axis.plot(x_axis, [abs(voltages[bus][phase_index]) for bus in buses], marker="o", label=f"Phase {phase}")
    axis.set_xticks(x_axis, buses)
    axis.set_ylabel("Phase-to-neutral voltage magnitude (V RMS)")
    axis.set_xlabel("Bus")
    axis.set_title("Objective I: independent recursive-solver voltage profile")
    axis.grid(True, alpha=0.35)
    axis.legend()
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def run_objective_i(config_path: Path | str = Path("config/network.yaml"), output_directory: Path | str = Path("results/objective_i")) -> dict[str, Any]:
    """Execute independent and OpenDSS calculations, exporting only actual results."""
    model = load_network(config_path)
    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=True)
    (output / "figures").mkdir(exist_ok=True)
    recursive = solve_backward_forward(model)
    opendss = solve_opendss(model, Path("opendss_models/objective_i_network.dss"))
    comparison = compare_results(recursive, opendss)
    verification = objective_i_verification(model, recursive, comparison)
    _write_bus_voltages(output / "recursive_bus_voltages.csv", recursive.voltages_v)
    _write_branch_currents(output / "recursive_branch_currents.csv", recursive.branch_currents_a)
    _write_bus_voltages(output / "opendss_bus_voltages.csv", opendss.bus_voltages_v)
    _write_branch_currents(output / "opendss_branch_currents.csv", opendss.branch_currents_a)
    _write_line_to_line_voltages(output / "line_to_line_voltages.csv", recursive.voltages_v)
    _write_power_summary(output / "power_summary.csv", recursive, opendss)
    _write_comparison(output / "opendss_comparison.csv", recursive.voltages_v, opendss.bus_voltages_v)
    _plot_voltage_profile(output / "figures" / "recursive_voltage_profile.png", recursive.voltages_v)
    write_verification_json(verification, output / "verification.json")
    return verification


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute Objective I calculations and OpenDSS validation.")
    parser.add_argument("--config", type=Path, default=Path("config/network.yaml"))
    parser.add_argument("--output", type=Path, default=Path("results/objective_i"))
    arguments = parser.parse_args()
    result = run_objective_i(arguments.config, arguments.output)
    print(f"Objective I acceptance passed: {result['acceptance_passed']}")
