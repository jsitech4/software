"""OpenDSS-only Objective II electrical measurement dataset generation."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from three_phase_fault_detection.data.preprocessing import split_events, validate_dataset
from three_phase_fault_detection.faults.scenario_generator import generate_scenarios
from three_phase_fault_detection.features.extraction import extract_features, feature_names
from three_phase_fault_detection.network.parameters import NetworkModel
from three_phase_fault_detection.opendss.engine import OpenDSSExecutionError, solve_opendss


def generate_dataset(model: NetworkModel, output_directory: Path | str, normal_count: int = 288, per_fault_class: int = 72, seed: int = 20261103) -> pd.DataFrame:
    """Run configured normal/fault snapshots and persist only converged measurements."""
    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, object]] = []
    failures: list[dict[str, object]] = []
    for scenario in generate_scenarios(model, normal_count, per_fault_class, seed):
        try:
            result = solve_opendss(model, load_scale=scenario.load_scale, extra_commands=scenario.fault_commands)
            record: dict[str, object] = {
                "event_id": scenario.event_id,
                "detection_label": scenario.detection_label,
                "fault_class": scenario.fault_class,
                "fault_phases": scenario.phases,
                "fault_bus": scenario.bus,
                "fault_resistance_ohm": scenario.resistance_ohm,
                "load_scale": scenario.load_scale,
                "seed": scenario.seed,
            }
            record.update(extract_features(model, result))
            records.append(record)
        except OpenDSSExecutionError as error:
            failures.append({"event_id": scenario.event_id, "error": str(error)})
    frame = pd.DataFrame.from_records(records)
    if frame.empty:
        raise RuntimeError("No OpenDSS scenarios converged; no ML dataset was created.")
    frame = split_events(frame, seed)
    validate_dataset(frame)
    frame.to_csv(output / "objective_ii_dataset.csv", index=False)
    (output / "objective_ii_manifest.json").write_text(json.dumps({"seed": seed, "requested_events": normal_count + 4 * per_fault_class, "successful_events": len(frame), "failed_events": len(failures), "feature_names": feature_names(model), "class_distribution": frame.fault_class.value_counts().to_dict(), "split_counts": frame.split.value_counts().to_dict(), "failures": failures}, indent=2) + "\n", encoding="utf-8")
    return frame
