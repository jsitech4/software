"""Scientific RMS phasor plots for actual simulation outcomes."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from three_phase_fault_detection.simulation.engine import SimulationOutcome


def plot_outcome(outcome: SimulationOutcome, output_directory: Path | str) -> list[Path]:
    """Export voltage/current comparison and sequence plots for one actual outcome."""
    destination = Path(output_directory)
    destination.mkdir(parents=True, exist_ok=True)
    event = outcome.request.event_id or "simulation"
    output_paths: list[Path] = []
    for name, mapping, unit in (("bus_voltages", outcome.measured.bus_voltages_v, "V RMS"), ("branch_currents", outcome.measured.branch_currents_a, "A RMS")):
        figure, axis = plt.subplots(figsize=(8, 4.5))
        labels = list(mapping)
        x = np.arange(len(labels))
        for index, phase in enumerate(("A", "B", "C")):
            axis.plot(x, [abs(mapping[item][index]) for item in labels], marker="o", label=f"Phase {phase}")
        axis.set(xticks=x, xticklabels=labels, xlabel="Measurement location", ylabel=f"Magnitude ({unit})", title=f"{event}: three-phase {name.replace('_', ' ')}")
        axis.grid(True, alpha=0.3)
        axis.legend()
        figure.tight_layout()
        path = destination / f"{event}_{name}.png"
        figure.savefig(path, dpi=160)
        plt.close(figure)
        output_paths.append(path)
    return output_paths


def topology_figure(output_path: Path | str | None = None):
    """Return a simple labelled topology figure; optionally persist it."""
    figure, axis = plt.subplots(figsize=(7, 3.2))
    points = {"source": (0, 0.5), "main": (1, 0.5), "process": (2, 0.85), "utility": (2, 0.15)}
    for start, end in (("source", "main"), ("main", "process"), ("main", "utility")):
        axis.plot([points[start][0], points[end][0]], [points[start][1], points[end][1]], color="black")
    for name, (x, y) in points.items():
        axis.scatter(x, y, s=240, color="#1f77b4")
        axis.text(x, y - 0.13, name, ha="center")
    axis.set_title("Three-phase radial network topology (all feeder branches A-B-C)")
    axis.axis("off")
    figure.tight_layout()
    if output_path:
        figure.savefig(output_path, dpi=160)
    return figure
