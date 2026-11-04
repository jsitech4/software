"""Command-line entry point for Objective I execution."""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path


def _load_workflow(filename: str, name: str):
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location(name, root / "scripts" / filename)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {filename} from the project source tree.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute Objective I three-phase network modelling and verification.")
    parser.add_argument("--config", type=Path, default=Path("config/network.yaml"))
    parser.add_argument("--output", type=Path, default=Path("results/objective_i"))
    args = parser.parse_args()
    outcome = _load_workflow("objective_1.py", "objective_1_workflow").run_objective_i(args.config, args.output)
    print(f"Objective I acceptance passed: {outcome['acceptance_passed']}")
    print(f"Verification evidence: {args.output / 'verification.json'}")


def main_objective_2() -> None:
    parser = argparse.ArgumentParser(description="Execute Objective II OpenDSS data generation and NN-SVM training.")
    parser.add_argument("--normal-count", type=int, default=288)
    parser.add_argument("--per-fault-class", type=int, default=72)
    args = parser.parse_args()
    outcome = _load_workflow("objective_2.py", "objective_2_workflow").run_objective_ii(normal_count=args.normal_count, per_fault_class=args.per_fault_class)
    print(f"Objective II preliminary results: {outcome}")


def main_objective_3() -> None:
    workflow = _load_workflow("objective_3.py", "objective_3_workflow")
    print("Use `python scripts/objective_3.py quick ...` or `python scripts/objective_3.py batch` for Objective III modes.")
    print(f"Workflow available at: {workflow.__file__}")
