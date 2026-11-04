"""Client-side, non-destructive installation diagnostic for release handover."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
from pathlib import Path
from typing import Any, Callable

from three_phase_fault_detection.ml.hybrid_inference import HybridFaultDiagnoser
from three_phase_fault_detection.network.parameters import load_network
from three_phase_fault_detection.power_flow.recursive_solver import kcl_residuals, kvl_residuals, solve_backward_forward
from three_phase_fault_detection.opendss.engine import solve_opendss
from three_phase_fault_detection.simulation.engine import SimulationRequest, export_outcome, simulate


ROOT = Path(__file__).resolve().parents[1]


def _record(checks: list[dict[str, str]], name: str, action: Callable[[], str], blocked: bool = False) -> bool:
    try:
        checks.append({"check": name, "status": "PASS", "detail": action()})
        return True
    except Exception as error:  # Diagnostic must report failures rather than hide them.
        checks.append({"check": name, "status": "BLOCKED" if blocked else "FAIL", "detail": f"{type(error).__name__}: {error}"})
        return False


def run(report_path: Path) -> int:
    report_path = report_path if report_path.is_absolute() else ROOT / report_path
    checks: list[dict[str, str]] = []
    required = [
        "config/network.yaml", "config/simulation.yaml", "config/machine_learning.yaml", "config/evaluation.yaml",
        "trained_models/nn_fault_detector.joblib", "trained_models/svm_fault_classifier.joblib", "trained_models/feature_schema.json",
    ]
    files_ok = _record(checks, "Required project files", lambda: "All required configuration and supplied model files are present." if all((ROOT / item).is_file() for item in required) else (_ for _ in ()).throw(FileNotFoundError(", ".join(item for item in required if not (ROOT / item).is_file()))))
    dependencies_ok = _record(checks, "Python dependencies and DSS-Python", lambda: f"dss-python {importlib.metadata.version('dss-python')}; scikit-learn {importlib.metadata.version('scikit-learn')}; package {importlib.metadata.version('three-phase-fault-detection')}")
    model = None
    if files_ok:
        def load_configuration() -> str:
            nonlocal model
            model = load_network(ROOT / "config" / "network.yaml")
            return f"Loaded {len(model.buses)} buses and {len(model.branches)} three-phase branches."
        _record(checks, "Network configuration", load_configuration)
    else:
        checks.append({"check": "Network configuration", "status": "BLOCKED", "detail": "Required project files are unavailable."})
    if model is not None:
        def mathematical_solver() -> str:
            solution = solve_backward_forward(model)
            kcl = max(float(abs(values).max()) for values in kcl_residuals(model, solution).values())
            kvl = max(float(abs(values).max()) for values in kvl_residuals(model, solution).values())
            return f"Converged in {solution.iterations} iterations; max KCL={kcl:.3e} A, max KVL={kvl:.3e} V."
        _record(checks, "Kirchhoff recursive solver", mathematical_solver)
        _record(checks, "OpenDSS engine", lambda: "OpenDSS steady-state solve converged." if solve_opendss(model).converged else (_ for _ in ()).throw(RuntimeError("OpenDSS did not converge.")), blocked=not dependencies_ok)
    else:
        checks.extend([
            {"check": "Kirchhoff recursive solver", "status": "BLOCKED", "detail": "Network configuration was unavailable."},
            {"check": "OpenDSS engine", "status": "BLOCKED", "detail": "Network configuration was unavailable."},
        ])
    diagnoser = None
    if files_ok:
        def load_models() -> str:
            nonlocal diagnoser
            schema = json.loads((ROOT / "trained_models" / "feature_schema.json").read_text(encoding="utf-8"))
            diagnoser = HybridFaultDiagnoser(ROOT / "trained_models" / "nn_fault_detector.joblib", ROOT / "trained_models" / "svm_fault_classifier.joblib", schema["features"])
            return f"Loaded NN, SVM and {len(schema['features'])}-feature schema."
        _record(checks, "Supplied NN/SVM models", load_models)
    else:
        checks.append({"check": "Supplied NN/SVM models", "status": "BLOCKED", "detail": "Required model files are unavailable."})
    if model is not None and diagnoser is not None:
        outcomes: dict[str, Any] = {}
        def normal_case() -> str:
            outcomes["normal"] = simulate(model, SimulationRequest(event_id="client_diagnostic_normal"), diagnoser)
            metadata = outcomes["normal"].metadata()
            if metadata["simulation_status"] != "SUCCESS":
                raise RuntimeError(str(metadata))
            return f"Ground truth {metadata['fault_class_ground_truth']}; NN {metadata['nn_detection']}; hybrid {metadata['hybrid_diagnosis']}."
        def fault_case() -> str:
            outcomes["lg"] = simulate(model, SimulationRequest("LG", "1", "process", 0.1, event_id="client_diagnostic_lg"), diagnoser)
            metadata = outcomes["lg"].metadata()
            if metadata["simulation_status"] != "SUCCESS":
                raise RuntimeError(str(metadata))
            return f"Ground truth {metadata['fault_class_ground_truth']}; NN {metadata['nn_detection']}; hybrid {metadata['hybrid_diagnosis']}."
        normal_ok = _record(checks, "Normal OpenDSS simulation and inference", normal_case)
        fault_ok = _record(checks, "LG OpenDSS simulation and inference", fault_case)
        if normal_ok and fault_ok:
            def export_results() -> str:
                report_path.parent.mkdir(parents=True, exist_ok=True)
                export_outcome(outcomes["normal"], report_path.parent)
                export_outcome(outcomes["lg"], report_path.parent)
                expected = report_path.parent / "client_diagnostic_lg_metadata.json"
                if not expected.is_file():
                    raise FileNotFoundError(expected)
                return f"Exported normal and LG measurements/metadata under {report_path.parent.relative_to(ROOT)}."
            _record(checks, "Result export", export_results)
        else:
            checks.append({"check": "Result export", "status": "BLOCKED", "detail": "A required diagnostic simulation did not pass."})
    else:
        checks.extend([
            {"check": "Normal OpenDSS simulation and inference", "status": "BLOCKED", "detail": "Network or model load failed."},
            {"check": "LG OpenDSS simulation and inference", "status": "BLOCKED", "detail": "Network or model load failed."},
            {"check": "Result export", "status": "BLOCKED", "detail": "Network or model load failed."},
        ])
    report = {"diagnostic": "Three-Phase Fault Detection client diagnostic", "release_root": str(ROOT), "checks": checks, "summary": {"pass": sum(item["status"] == "PASS" for item in checks), "fail": sum(item["status"] == "FAIL" for item in checks), "blocked": sum(item["status"] == "BLOCKED" for item in checks)}}
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["summary"]["fail"] == 0 and report["summary"]["blocked"] == 0 else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run non-destructive client installation diagnostics.")
    parser.add_argument("--report", type=Path, default=ROOT / "results" / "uat" / "client_diagnostic_report.json")
    raise SystemExit(run(parser.parse_args().report))
