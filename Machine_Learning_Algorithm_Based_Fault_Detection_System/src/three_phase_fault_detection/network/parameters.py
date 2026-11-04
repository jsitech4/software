"""Editable three-phase network parameters and radial-topology validation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import yaml


PHASES = ("A", "B", "C")


class NetworkValidationError(ValueError):
    """Raised when a radial three-phase network is physically or topologically invalid."""


@dataclass(frozen=True)
class Branch:
    name: str
    from_bus: str
    to_bus: str
    impedance_ohm: np.ndarray
    description: str = ""

    def __post_init__(self) -> None:
        if self.impedance_ohm.shape != (3, 3):
            raise NetworkValidationError(f"Branch {self.name} impedance must be a 3x3 matrix.")
        if not np.all(np.isfinite(self.impedance_ohm)):
            raise NetworkValidationError(f"Branch {self.name} impedance contains non-finite values.")
        if np.any(np.abs(np.diag(self.impedance_ohm)) < 1e-12):
            raise NetworkValidationError(f"Branch {self.name} has a zero diagonal impedance.")
        if not np.allclose(self.impedance_ohm, self.impedance_ohm.T, atol=1e-12):
            raise NetworkValidationError(f"Branch {self.name} impedance matrix must be symmetric.")
        if np.any(np.real(np.diag(self.impedance_ohm)) <= 0):
            raise NetworkValidationError(f"Branch {self.name} must have positive diagonal resistance.")


@dataclass(frozen=True)
class NetworkModel:
    nominal_line_voltage_v: float
    frequency_hz: float
    source_bus: str
    source_angle_deg: float
    buses: tuple[str, ...]
    branches: tuple[Branch, ...]
    load_powers_va: dict[str, np.ndarray]
    measurement_buses: tuple[str, ...]
    grounding: str
    voltage_floor_v: float
    tolerance_v: float
    max_iterations: int

    @property
    def source_phase_voltages(self) -> np.ndarray:
        """Balanced phase-to-neutral source phasors in A-B-C order."""
        magnitude = self.nominal_line_voltage_v / np.sqrt(3.0)
        angles = np.deg2rad(np.array([self.source_angle_deg, self.source_angle_deg - 120.0, self.source_angle_deg + 120.0]))
        return magnitude * np.exp(1j * angles)

    @property
    def children(self) -> dict[str, tuple[Branch, ...]]:
        mapping: dict[str, list[Branch]] = {bus: [] for bus in self.buses}
        for branch in self.branches:
            mapping[branch.from_bus].append(branch)
        return {bus: tuple(items) for bus, items in mapping.items()}

    @property
    def incoming(self) -> dict[str, Branch]:
        return {branch.to_bus: branch for branch in self.branches}

    def branch_order(self) -> tuple[Branch, ...]:
        """Return a parent-before-child ordering for forward voltage propagation."""
        ordered: list[Branch] = []
        queue = [self.source_bus]
        while queue:
            bus = queue.pop(0)
            for branch in self.children[bus]:
                ordered.append(branch)
                queue.append(branch.to_bus)
        return tuple(ordered)

    def validate(self) -> None:
        if len(set(self.buses)) != len(self.buses):
            raise NetworkValidationError("Bus names must be unique.")
        if self.source_bus not in self.buses:
            raise NetworkValidationError("The source bus is not declared.")
        if len(self.branches) != len(self.buses) - 1:
            raise NetworkValidationError("A radial connected network must contain exactly buses - 1 branches.")
        to_buses = [branch.to_bus for branch in self.branches]
        if self.source_bus in to_buses:
            raise NetworkValidationError("The source bus must not have an incoming branch.")
        if len(set(to_buses)) != len(to_buses):
            raise NetworkValidationError("Every non-source bus must have exactly one incoming branch.")
        for branch in self.branches:
            if branch.from_bus not in self.buses or branch.to_bus not in self.buses:
                raise NetworkValidationError(f"Branch {branch.name} references an unknown bus.")
            if branch.from_bus == branch.to_bus:
                raise NetworkValidationError(f"Branch {branch.name} is a self-loop.")
        reachable = {self.source_bus}
        frontier = [self.source_bus]
        while frontier:
            current = frontier.pop()
            for branch in self.children[current]:
                if branch.to_bus not in reachable:
                    reachable.add(branch.to_bus)
                    frontier.append(branch.to_bus)
        if set(self.buses) != reachable:
            missing = sorted(set(self.buses) - reachable)
            raise NetworkValidationError(f"Disconnected or cyclic buses: {missing}")
        for bus, power in self.load_powers_va.items():
            if bus not in self.buses:
                raise NetworkValidationError(f"Load references unknown bus {bus}.")
            if power.shape != (3,) or not np.all(np.isfinite(power)):
                raise NetworkValidationError(f"Load at {bus} must have three finite phase powers.")
        if self.nominal_line_voltage_v <= 0 or self.frequency_hz <= 0:
            raise NetworkValidationError("Nominal voltage and frequency must be positive.")
        if self.voltage_floor_v <= 0 or self.tolerance_v <= 0 or self.max_iterations < 1:
            raise NetworkValidationError("Solver safeguards must be positive.")


def _complex_matrix(raw: dict[str, object]) -> np.ndarray:
    resistance = np.asarray(raw["r_ohm"], dtype=float)
    reactance = np.asarray(raw["x_ohm"], dtype=float)
    return resistance + 1j * reactance


def load_network(path: Path | str) -> NetworkModel:
    """Load the editable YAML parameter file into a validated radial network model."""
    with Path(path).open("r", encoding="utf-8") as stream:
        raw = yaml.safe_load(stream)
    base = raw["base"]
    source = raw["source"]
    buses = tuple(item["name"] for item in raw["buses"])
    branches = tuple(
        Branch(
            name=item["name"],
            from_bus=item["from_bus"],
            to_bus=item["to_bus"],
            impedance_ohm=_complex_matrix(item),
            description=item.get("description", ""),
        )
        for item in raw["branches"]
    )
    loads = {
        item["bus"]: (np.asarray(item["p_kw"], dtype=float) + 1j * np.asarray(item["q_kvar"], dtype=float)) * 1000.0
        for item in raw["loads"]
    }
    model = NetworkModel(
        nominal_line_voltage_v=float(base["nominal_line_voltage_v"]),
        frequency_hz=float(base["frequency_hz"]),
        source_bus=str(source["bus"]),
        source_angle_deg=float(source.get("angle_deg", 0.0)),
        buses=buses,
        branches=branches,
        load_powers_va=loads,
        measurement_buses=tuple(raw.get("measurement_buses", ())),
        grounding=str(base["grounding"]),
        voltage_floor_v=float(base["voltage_floor_v"]),
        tolerance_v=float(base["tolerance_v"]),
        max_iterations=int(base["max_iterations"]),
    )
    model.validate()
    return model


def total_load_power(model: NetworkModel) -> complex:
    """Return total three-phase constant complex-power demand in VA."""
    return sum((np.sum(power) for power in model.load_powers_va.values()), 0.0 + 0.0j)
