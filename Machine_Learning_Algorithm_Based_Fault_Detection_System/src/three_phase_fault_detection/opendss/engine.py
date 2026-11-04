"""DSS-Python execution of an equivalent Objective I OpenDSS circuit."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from three_phase_fault_detection.network.parameters import Branch, NetworkModel


class OpenDSSExecutionError(RuntimeError):
    """Raised when the OpenDSS equivalent circuit cannot be built or solved."""


@dataclass(frozen=True)
class OpenDSSResult:
    bus_voltages_v: dict[str, np.ndarray]
    branch_currents_a: dict[str, np.ndarray]
    converged: bool
    total_losses_va: complex


def _matrix_lower_triangle(matrix: np.ndarray) -> str:
    rows = []
    for row_index in range(3):
        rows.append(" ".join(f"{float(matrix[row_index, col_index]):.10g}" for col_index in range(row_index + 1)))
    return "[" + " | ".join(rows) + "]"


def build_dss_text(model: NetworkModel, load_scale: float = 1.0, source_pu: float = 1.0, phase_load_scale: tuple[float, float, float] = (1.0, 1.0, 1.0), extra_commands: tuple[str, ...] = ()) -> str:
    """Create a native OpenDSS circuit matching the phase-domain Python model.

    Each line uses a full 3x3 primitive impedance (Rmatrix/Xmatrix) with a unit
    length in kilometres; therefore values in the YAML are direct branch ohms.
    Wye loads are explicitly tied to node 0, preserving the stated ground
    reference. This is a steady-state phasor model, not a transient model.
    """
    if load_scale <= 0 or not 0.5 <= source_pu <= 1.5 or len(phase_load_scale) != 3 or any(value <= 0 for value in phase_load_scale):
        raise ValueError("load_scale must be positive and source_pu must be between 0.5 and 1.5.")
    lines = [
        "Clear",
        "Set DefaultBaseFrequency=" + f"{model.frequency_hz:.10g}",
        f"New Circuit.ObjectiveI bus1={model.source_bus}.1.2.3 basekV={model.nominal_line_voltage_v / 1000.0:.10g} pu={source_pu:.10g} phases=3 angle={model.source_angle_deg:.10g}",
        "Set VoltageBases=[" + f"{model.nominal_line_voltage_v / 1000.0:.10g}" + "]",
    ]
    for branch in model.branches:
        resistance = _matrix_lower_triangle(np.real(branch.impedance_ohm))
        reactance = _matrix_lower_triangle(np.imag(branch.impedance_ohm))
        lines.append(
            f"New Line.{branch.name} phases=3 bus1={branch.from_bus}.1.2.3 bus2={branch.to_bus}.1.2.3 "
            f"units=km length=1 Rmatrix={resistance} Xmatrix={reactance} Cmatrix=[0 | 0 0 | 0 0 0]"
        )
    for bus, powers in model.load_powers_va.items():
        for phase_index, power in enumerate(powers, start=1):
            lines.append(
                f"New Load.{bus}_{phase_index} phases=1 bus1={bus}.{phase_index}.0 conn=wye model=1 "
                f"kV={model.nominal_line_voltage_v / np.sqrt(3.0) / 1000.0:.10g} kW={load_scale * phase_load_scale[phase_index - 1] * power.real / 1000.0:.10g} kvar={load_scale * phase_load_scale[phase_index - 1] * power.imag / 1000.0:.10g}"
            )
    lines.extend(extra_commands)
    # CalcVoltageBases resets the circuit solution; it must precede the final
    # snapshot solve so extracted currents and voltages represent the loads.
    lines.extend(["Set Mode=Snap", "Set ControlMode=Static", "CalcVoltageBases", "Solve"])
    return "\n".join(lines) + "\n"


def write_dss_model(model: NetworkModel, output_path: Path | str) -> Path:
    """Write the generated native circuit file using a project-relative caller path."""
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build_dss_text(model), encoding="utf-8")
    return output


def _complex_vector(values: object) -> np.ndarray:
    raw = np.asarray(values, dtype=float)
    return raw[0::2] + 1j * raw[1::2]


def solve_opendss(
    model: NetworkModel,
    dss_path: Path | str | None = None,
    load_scale: float = 1.0,
    source_pu: float = 1.0,
    phase_load_scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    extra_commands: tuple[str, ...] = (),
) -> OpenDSSResult:
    """Solve the equivalent circuit via DSS-Python and extract A-B-C phasors."""
    try:
        import dss
    except ImportError as error:  # pragma: no cover - only when optional integration is unavailable
        raise OpenDSSExecutionError("DSS-Python is not installed; install requirements.txt to run OpenDSS verification.") from error

    dss_text = build_dss_text(model, load_scale=load_scale, source_pu=source_pu, phase_load_scale=phase_load_scale, extra_commands=extra_commands)
    if dss_path is not None:
        write_dss_model(model, dss_path)
    engine = dss.DSS
    engine.Text.Command = "Clear"
    for command in dss_text.splitlines():
        if command.strip() and command.strip().lower() != "clear":
            engine.Text.Command = command
            if engine.Error.Number:
                description = engine.Error.Description
                raise OpenDSSExecutionError(f"OpenDSS command failed: {command}\n{description}")
    circuit = engine.ActiveCircuit
    if not circuit.Solution.Converged:
        raise OpenDSSExecutionError("OpenDSS reported a non-converged solution.")

    bus_voltages: dict[str, np.ndarray] = {}
    for bus_name in model.buses:
        circuit.SetActiveBus(bus_name)
        bus = circuit.ActiveBus
        nodes = list(bus.Nodes)
        phasors = _complex_vector(bus.Voltages)
        by_node = {node: phasor for node, phasor in zip(nodes, phasors, strict=True)}
        if not all(node in by_node for node in (1, 2, 3)):
            raise OpenDSSExecutionError(f"OpenDSS bus {bus_name} does not expose nodes 1, 2, 3.")
        bus_voltages[bus_name] = np.array([by_node[1], by_node[2], by_node[3]], dtype=complex)

    branch_currents: dict[str, np.ndarray] = {}
    for branch in model.branches:
        if not circuit.SetActiveElement(f"Line.{branch.name}"):
            raise OpenDSSExecutionError(f"OpenDSS line {branch.name} could not be activated.")
        currents = _complex_vector(circuit.ActiveCktElement.Currents)
        if currents.size < 3:
            raise OpenDSSExecutionError(f"OpenDSS line {branch.name} returned too few terminal-current values.")
        branch_currents[branch.name] = currents[:3]

    losses_w_var = np.asarray(circuit.Losses, dtype=float)
    return OpenDSSResult(
        bus_voltages_v=bus_voltages,
        branch_currents_a=branch_currents,
        converged=True,
        total_losses_va=complex(losses_w_var[0], losses_w_var[1]),
    )
