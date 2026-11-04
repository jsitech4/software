# Development of Machine Learning Algorithm-Based Fault Detection in a Three-Phase Power Distribution Network

This delivery implements a three-phase, steady-state distribution-network study with an independently implemented Kirchhoff backward/forward sweep solver, native OpenDSS simulations, a neural-network NORMAL/FAULT detector, and an SVM fault-type classifier (LG, LL, LLG and LLL).

## Requirements

Use 64-bit Windows with Python 3.11 or newer and internet access for the first dependency installation. No administrator rights are required. The bundled models, datasets and result exports permit demonstrations without retraining.

## Set up and run

1. From this folder, run `powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1`.
2. Run `run_demo.bat` for one normal and one LG OpenDSS simulation using the supplied models.
3. Run `launch_interface.bat` to use the Streamlit interactive interface.
4. Run `run_full_experiment.bat` to regenerate data, train models, execute evaluation and run the test suite.

The `run_objective_1.bat` through `run_objective_4.bat` launch each research objective independently.

## Locations

- Editable network and evaluation settings: `config/`
- OpenDSS circuit definitions: `opendss_models/`
- Python source: `src/three_phase_fault_detection/`
- Representative processed datasets: `datasets/processed/`
- Supplied NN, SVM and preprocessing artefacts: `trained_models/`
- Generated measurements, tables and figures: `results/`
- Operating instructions and technical evidence: `docs/client_user_manual.md`, `docs/objective_traceability_matrix.md`, and `docs/final_validation_report.md`

## Scope and limitations

This is a radial, steady-state phasor study, not an electromagnetic-transient, protection-coordination, arc, or field-deployment system. Network values are labelled representative assumptions and must be replaced and revalidated for a particular installation. The Python/OpenDSS implementation is the Plan B replacement for MATLAB/Simulink wording in Objective III and requires appropriate academic approval.
