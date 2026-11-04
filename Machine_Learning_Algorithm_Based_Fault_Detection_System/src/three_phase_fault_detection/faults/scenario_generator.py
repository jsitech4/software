"""Deterministic, explicit OpenDSS phasor fault scenarios for Objective II."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import cycle
from typing import Iterable

import numpy as np

from three_phase_fault_detection.network.parameters import NetworkModel


@dataclass(frozen=True)
class Scenario:
    event_id: str
    fault_class: str
    phases: str
    bus: str
    resistance_ohm: float | None
    load_scale: float
    seed: int

    @property
    def detection_label(self) -> str:
        return "NORMAL" if self.fault_class == "NORMAL" else "FAULT"

    @property
    def fault_commands(self) -> tuple[str, ...]:
        if self.fault_class == "NORMAL":
            return ()
        assert self.resistance_ohm is not None
        r = f"{self.resistance_ohm:.8g}"
        bus = self.bus
        if self.fault_class == "LG":
            return (f"New Fault.{self.event_id} phases=1 bus1={bus}.{self.phases} bus2={bus}.0 r={r}",)
        if self.fault_class == "LL":
            a, b = self.phases
            return (f"New Fault.{self.event_id} phases=1 bus1={bus}.{a} bus2={bus}.{b} r={r}",)
        if self.fault_class == "LLG":
            a, b = self.phases
            return (
                f"New Fault.{self.event_id}_a phases=1 bus1={bus}.{a} bus2={bus}.0 r={r}",
                f"New Fault.{self.event_id}_b phases=1 bus1={bus}.{b} bus2={bus}.0 r={r}",
            )
        if self.fault_class == "LLL":
            # Two line-to-line connections form an ungrounded A-B-C three-phase short.
            return (
                f"New Fault.{self.event_id}_ab phases=1 bus1={bus}.1 bus2={bus}.2 r={r}",
                f"New Fault.{self.event_id}_bc phases=1 bus1={bus}.2 bus2={bus}.3 r={r}",
            )
        raise ValueError(f"Unsupported fault class {self.fault_class}.")


def generate_scenarios(model: NetworkModel, normal_count: int = 288, per_fault_class: int = 72, seed: int = 20261103) -> list[Scenario]:
    """Generate deterministic normal and explicit fault events from real circuit settings."""
    if normal_count < 4 or per_fault_class < 12:
        raise ValueError("Use at least 4 normal and 12 events per fault class for event-separated ML splits.")
    rng = np.random.default_rng(seed)
    buses = tuple(model.measurement_buses)
    phase_options = {"LG": ("1", "2", "3"), "LL": ("12", "23", "31"), "LLG": ("12", "23", "31"), "LLL": ("123",)}
    scenarios: list[Scenario] = []
    index = 0
    for _ in range(normal_count):
        scenarios.append(Scenario(f"evt_{index:04d}", "NORMAL", "NONE", "NONE", None, float(rng.uniform(0.55, 1.35)), seed))
        index += 1
    for fault_class in ("LG", "LL", "LLG", "LLL"):
        phases = cycle(phase_options[fault_class])
        locations = cycle(buses)
        for _ in range(per_fault_class):
            # 0.01 to 5 ohm spans low and moderate-resistance snapshot faults.
            resistance = float(10.0 ** rng.uniform(-2.0, np.log10(5.0)))
            scenarios.append(Scenario(f"evt_{index:04d}", fault_class, next(phases), next(locations), resistance, float(rng.uniform(0.60, 1.30)), seed))
            index += 1
    return scenarios
