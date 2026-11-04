# Objective III: Python/OpenDSS simulation and integrated diagnosis

## Implemented modes

All modes use the same `SimulationRequest` and `simulate` logic in `src/three_phase_fault_detection/simulation/engine.py`.

- **Quick demonstration:** runs one selected NORMAL/LG/LL/LLG/LLL OpenDSS snapshot with source voltage, load-scale, fault-resistance and measurement-noise controls, then loads the saved NN/SVM pipelines for diagnosis.
- **Batch simulation:** runs one normal condition and 12 fault conditions, covering LG, LL, LLG and ungrounded LLL at `main`, `process`, and `utility`, with 0.01, 0.1 and 1 ohm resistance plus 0.75, 1.00 and 1.25 load scale.
- **Interactive interface:** `app.py` is a Streamlit UI which exposes topology, condition/fault-phase/location controls, load/source/noise controls, actual phasor measurements, ground truth, NN output, hybrid result, and scientific figures.

## Electrical scope and fault connections

The retained network is the validated three-phase radial topology `source -> main -> {process, utility}`, with explicit source/service impedance, mutually coupled feeders, grounded-wye loads, measurement buses, and source voltage variation. All outputs are RMS phasor snapshots.

LG uses a phase-to-ground OpenDSS `Fault`. LL uses an explicit phase-to-phase `Fault`. LLG uses two phase-to-ground faults. LLL intentionally uses A-B and B-C fault connections, forming an **ungrounded** three-phase short; it is not represented as a three-phase-to-ground fault. No OpenDSS FaultStudy mode is used as a substitute for these inserted fault objects.

Ground-truth fault metadata remains in exported metadata files and batch tables; only voltage, current, sequence, imbalance, and loss measurements reach the saved ML pipelines.

## Actual validation run

The Objective III batch completed 13 OpenDSS scenarios with status `SUCCESS`. The normal snapshot produced NN `NORMAL` and hybrid `NORMAL`. All 12 batch fault snapshots produced NN `FAULT`; their SVM category predictions are retained exactly in `results/objective_iii/batch_diagnoses.csv`, including classifications that differ from the ground truth. A manually selected A-G process fault at 0.1 ohm, 1.1 load scale, 0.98 pu source and 0.5% measurement noise produced NN `FAULT` and hybrid `LG`.

`results/objective_iii/` contains per-event CSV measurements, metadata JSON, topology, and three-phase voltage/current figures. All figures are labelled as RMS magnitude outputs rather than transient waveforms.

## Commands

```powershell
# Quick normal snapshot
.\.venv\Scripts\python.exe scripts\objective_3.py quick --event-id quick_normal

# Quick A-G snapshot at the process bus
.\.venv\Scripts\python.exe scripts\objective_3.py quick --fault LG --phases 1 --bus process --resistance 0.1 --load-scale 1.1 --source-pu 0.98 --noise-percent 0.5 --event-id quick_lg

# Reproducible batch and interface
.\run_objective_3.bat
.\launch_interface.bat
```

The launcher binds the interface to `127.0.0.1`; it does not publish the simulation interface externally.

## Verification and limitations

The full suite reports 19 passing tests, including Objective I/II regression checks, explicit NORMAL/LG simulation, batch export, invalid scenario rejection, model loading, and Streamlit control loading. Objective III does not claim electromagnetic transients, nonlinear arcs, protection trip timing, motor-starting behaviour, or sub-cycle detection. Objective IV's final held-out evaluation and client-release packaging have been verified; see `docs/objective_iv_results.md` and `docs/final_acceptance_report.md`.
