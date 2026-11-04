"""Single reproducible Objective IV final evaluation command."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from three_phase_fault_detection.evaluation.final_experiment import run_final_experiment
from three_phase_fault_detection.network.parameters import load_network


ROOT = Path(__file__).resolve().parents[1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Objective IV: final held-out NN/SVM evaluation and research outputs.")
    parser.add_argument("--per-fault-class", type=int, default=120)
    parser.add_argument("--seed", type=int, default=20261104)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "objective_iv" / "final_seed_20261104")
    arguments = parser.parse_args()
    result = run_final_experiment(load_network(ROOT / "config" / "network.yaml"), arguments.output, ROOT / "datasets" / "processed" / "objective_iv_final_seed_20261104", ROOT / "trained_models" / "objective_iv_final_seed_20261104", arguments.per_fault_class, arguments.seed)
    print(json.dumps(result, indent=2))
