# Objective I technical test report

## Executed environment

- Python 3.14.3 on Windows.
- DSS-Python 0.15.7 (DSS C-API backend 0.14.5), NumPy 2.5.4, SciPy 1.18.1, pandas 3.1.0, Matplotlib 3.11.2, PyYAML 6.0.3, pytest 9.2.0.

## Actual baseline calculation

The explicitly assumed representative 400 V line-to-line network converged in 8 backward/forward iterations with a final maximum voltage update of `6.9361e-09 V`. Its total constant-PQ load is 194.000 kW + j65.000 kvar. The independent solution calculated source input of 198.7739 kW + j67.9751 kvar and total feeder loss of 4.7739 kW + j2.9751 kvar.

The process-bus phase-to-neutral voltage magnitudes are 220.3888 V (A), 223.0795 V (B), and 221.7365 V (C); the utility-bus values are 226.7102 V, 225.8992 V, and 227.3624 V. The unbalanced profile is expected because phasewise loads are deliberately unequal.

## Verification evidence

`results/objective_i/verification.json` records all acceptance checks as passing:

- KCL maximum residual: `2.8422e-14 A`.
- KVL maximum residual: `0 V`.
- Complex power-balance residual: `6.1808e-10 %` of source apparent power.
- Maximum recursive/OpenDSS bus-voltage magnitude difference: `0.006439 %`.
- Maximum recursive/OpenDSS bus-voltage angle difference: `0.005345 deg`.
- Maximum recursive/OpenDSS branch-current magnitude difference: `0.005648 %`.
- Maximum recursive/OpenDSS branch-current angle difference: `0.005322 deg`.
- Maximum recursive/OpenDSS total-loss magnitude difference is verified within the 2% acceptance tolerance.

## Automated tests

The command below passed all 7 tests in 1.41 s:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml=results\objective_i\pytest-results.xml --cov=three_phase_fault_detection --cov-report=xml:results\objective_i\coverage.xml
```

The tests cover ABC source sequence, radial connectivity and ordering, KCL/KVL, convergence, power balance, unbalanced loading, a no-load independently calculable circuit, invalid zero impedance and isolated topology, and an external-process OpenDSS equivalence run. The latter is intentionally launched in a subprocess: importing the native DSS backend directly under pytest emitted a handled Windows native exception trace even though the test passed; the standalone Objective I process runs cleanly.

## Limitations and status

This is a grounded-wye, radial, steady-state phasor model with constant-PQ loads and no shunt line capacitance or transformer. It does not represent transient waveforms, arcs, protection timing, or field measurements. Facility data must replace the labelled representative assumptions before use for a site-specific study. Objective I is validated; the corresponding Objective II-IV implementation and final held-out evaluation evidence are documented in `docs/objective_ii.md`, `docs/objective_iii.md`, `docs/objective_iv_results.md`, and `docs/final_validation_report.md`.
