"""Validated manual, batch and integrated three-phase OpenDSS scenarios."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import uuid

import numpy as np
import pandas as pd

from three_phase_fault_detection.features.extraction import extract_features, feature_names
from three_phase_fault_detection.faults.scenario_generator import Scenario
from three_phase_fault_detection.ml.hybrid_inference import HybridFaultDiagnoser
from three_phase_fault_detection.network.parameters import NetworkModel
from three_phase_fault_detection.opendss.engine import OpenDSSResult, solve_opendss


_PHASES = {"LG": {"1", "2", "3"}, "LL": {"12", "23", "31"}, "LLG": {"12", "23", "31"}, "LLL": {"123"}}


@dataclass(frozen=True)
class SimulationRequest:
    fault_class: str = "NORMAL"
    phases: str = "NONE"
    bus: str = "NONE"
    fault_resistance_ohm: float | None = None
    load_scale: float = 1.0
    source_pu: float = 1.0
    measurement_noise_percent: float = 0.0
    phase_load_scales: tuple[float, float, float] = (1.0, 1.0, 1.0)
    seed: int = 20261103
    event_id: str | None = None

    def validate(self, model: NetworkModel) -> None:
        if self.fault_class not in {"NORMAL", "LG", "LL", "LLG", "LLL"}:
            raise ValueError("fault_class must be NORMAL, LG, LL, LLG or LLL.")
        if not 0.4 <= self.load_scale <= 1.6 or not 0.85 <= self.source_pu <= 1.15:
            raise ValueError("load_scale must be 0.4-1.6 and source_pu must be 0.85-1.15.")
        if not 0.0 <= self.measurement_noise_percent <= 5.0 or len(self.phase_load_scales) != 3 or any(value <= 0 for value in self.phase_load_scales):
            raise ValueError("measurement_noise_percent must be 0-5.")
        if self.fault_class == "NORMAL":
            return
        if self.bus not in model.measurement_buses or self.phases not in _PHASES[self.fault_class]:
            raise ValueError("Invalid fault location or phase combination for the selected fault class.")
        if self.fault_resistance_ohm is None or not 0.001 <= self.fault_resistance_ohm <= 100.0:
            raise ValueError("Fault resistance must be between 0.001 and 100 ohm.")


@dataclass(frozen=True)
class SimulationOutcome:
    request: SimulationRequest
    raw: OpenDSSResult
    measured: OpenDSSResult
    features: dict[str, float]
    detector_output: str | None
    diagnosis: str | None

    def metadata(self) -> dict[str, object]:
        return {"event_id": self.request.event_id, "fault_class_ground_truth": self.request.fault_class, "fault_phases_ground_truth": self.request.phases, "fault_bus_ground_truth": self.request.bus, "fault_resistance_ohm_ground_truth": self.request.fault_resistance_ohm, "load_scale": self.request.load_scale, "source_pu": self.request.source_pu, "phase_load_scales": self.request.phase_load_scales, "measurement_noise_percent": self.request.measurement_noise_percent, "seed": self.request.seed, "simulation_status": "SUCCESS", "nn_detection": self.detector_output, "hybrid_diagnosis": self.diagnosis}


def _noise_result(result: OpenDSSResult, percent: float, seed: int) -> OpenDSSResult:
    if percent == 0:
        return result
    rng = np.random.default_rng(seed)
    factor = lambda values: values * (1.0 + rng.normal(0.0, percent / 100.0, values.shape))
    return OpenDSSResult({bus: factor(values) for bus, values in result.bus_voltages_v.items()}, {branch: factor(values) for branch, values in result.branch_currents_a.items()}, result.converged, result.total_losses_va * (1.0 + rng.normal(0.0, percent / 100.0)))


def simulate(model: NetworkModel, request: SimulationRequest, diagnoser: HybridFaultDiagnoser | None = None) -> SimulationOutcome:
    """Execute one explicit fault/no-fault OpenDSS snapshot and optional saved-model inference."""
    request.validate(model)
    event_id = request.event_id or f"manual_{uuid.uuid4().hex[:12]}"
    request = SimulationRequest(**{**request.__dict__, "event_id": event_id})
    scenario = Scenario(event_id, request.fault_class, request.phases, request.bus, request.fault_resistance_ohm, request.load_scale, request.seed)
    raw = solve_opendss(model, load_scale=request.load_scale, source_pu=request.source_pu, phase_load_scale=request.phase_load_scales, extra_commands=scenario.fault_commands)
    measured = _noise_result(raw, request.measurement_noise_percent, request.seed)
    features = extract_features(model, measured)
    detection = diagnosis = None
    if diagnoser:
        measurements = pd.DataFrame([features])
        detection = str(diagnoser.detector.predict(measurements[diagnoser.features])[0])
        diagnosis = diagnoser.predict(measurements)[0]
    return SimulationOutcome(request, raw, measured, features, detection, diagnosis)


def export_outcome(outcome: SimulationOutcome, output_directory: Path | str) -> Path:
    destination = Path(output_directory)
    destination.mkdir(parents=True, exist_ok=True)
    stem = outcome.request.event_id or "simulation"
    rows = []
    for kind, values in (("voltage_v", outcome.measured.bus_voltages_v), ("current_a", outcome.measured.branch_currents_a)):
        for location, vector in values.items():
            for phase, phasor in zip(("A", "B", "C"), vector, strict=True):
                rows.append({"measurement": kind, "location": location, "phase": phase, "magnitude": abs(phasor), "angle_deg": float(np.angle(phasor, deg=True))})
    pd.DataFrame(rows).to_csv(destination / f"{stem}_measurements.csv", index=False)
    (destination / f"{stem}_metadata.json").write_text(json.dumps({**outcome.metadata(), "features": outcome.features}, indent=2) + "\n", encoding="utf-8")
    return destination


def batch_requests(model: NetworkModel, resistances: tuple[float, ...] = (0.01, 0.1, 1.0), load_scales: tuple[float, ...] = (0.75, 1.0, 1.25)) -> list[SimulationRequest]:
    """A compact reproducible batch spanning fault classes, locations, Rf and load."""
    requests = [SimulationRequest(event_id="batch_normal", load_scale=1.0)]
    index = 0
    for fault_class, phase in (("LG", "1"), ("LL", "12"), ("LLG", "12"), ("LLL", "123")):
        for bus, resistance, load in zip(model.measurement_buses, resistances, load_scales, strict=True):
            requests.append(SimulationRequest(fault_class, phase, bus, resistance, load, event_id=f"batch_{index:03d}_{fault_class}_{bus}"))
            index += 1
    return requests
