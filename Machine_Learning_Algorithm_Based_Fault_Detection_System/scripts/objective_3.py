"""Objective III quick-demo, batch, and integrated OpenDSS simulation modes."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from three_phase_fault_detection.ml.hybrid_inference import HybridFaultDiagnoser
from three_phase_fault_detection.network.parameters import load_network
from three_phase_fault_detection.reporting.visualisations import plot_outcome, topology_figure
from three_phase_fault_detection.simulation.engine import SimulationRequest, batch_requests, export_outcome, simulate


ROOT = Path(__file__).resolve().parents[1]


def _diagnoser() -> HybridFaultDiagnoser:
    schema = json.loads((ROOT / "trained_models" / "feature_schema.json").read_text(encoding="utf-8"))
    return HybridFaultDiagnoser(ROOT / "trained_models" / "nn_fault_detector.joblib", ROOT / "trained_models" / "svm_fault_classifier.joblib", schema["features"])


def run_request(request: SimulationRequest, output: Path = ROOT / "results" / "objective_iii") -> dict[str, object]:
    model = load_network(ROOT / "config" / "network.yaml")
    outcome = simulate(model, request, _diagnoser())
    export_outcome(outcome, output)
    plot_outcome(outcome, output / "figures")
    return outcome.metadata()


def run_batch(output: Path = ROOT / "results" / "objective_iii") -> pd.DataFrame:
    model = load_network(ROOT / "config" / "network.yaml")
    diagnoser = _diagnoser()
    records = []
    for request in batch_requests(model):
        outcome = simulate(model, request, diagnoser)
        export_outcome(outcome, output / "events")
        plot_outcome(outcome, output / "figures")
        records.append(outcome.metadata())
    frame = pd.DataFrame(records)
    output.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output / "batch_diagnoses.csv", index=False)
    topology_figure(output / "figures" / "network_topology.png")
    return frame


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Objective III actual OpenDSS simulation and NN-SVM diagnosis.")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "objective_iii")
    subparsers = parser.add_subparsers(dest="mode", required=True)
    quick = subparsers.add_parser("quick", help="Run an actual manually selected snapshot.")
    quick.add_argument("--fault", choices=["NORMAL", "LG", "LL", "LLG", "LLL"], default="NORMAL")
    quick.add_argument("--phases", default="NONE")
    quick.add_argument("--bus", default="NONE")
    quick.add_argument("--resistance", type=float, default=None)
    quick.add_argument("--load-scale", type=float, default=1.0)
    quick.add_argument("--source-pu", type=float, default=1.0)
    quick.add_argument("--noise-percent", type=float, default=0.0)
    quick.add_argument("--event-id", default="quick_demo")
    subparsers.add_parser("batch", help="Run the reproducible multi-condition scenario batch.")
    args = parser.parse_args()
    if args.mode == "quick":
        request = SimulationRequest(args.fault, args.phases, args.bus, args.resistance, args.load_scale, args.source_pu, args.noise_percent, event_id=args.event_id)
        print(json.dumps(run_request(request, args.output), indent=2))
    else:
        print(run_batch(args.output).to_string(index=False))
