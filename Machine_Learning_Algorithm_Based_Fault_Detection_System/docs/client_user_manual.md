# Client user manual

## Overview

This project demonstrates machine-learning-based fault detection in a three-phase distribution network. It uses an independent Kirchhoff backward/forward sweep model, OpenDSS RMS-phasor simulations, an MLP Neural Network (NORMAL/FAULT), and an RBF SVM (LG/LL/LLG/LLL).

## Requirements and installation

Use Windows 10/11 with Python 3.11 or later and internet access during the initial dependency installation. Extract the delivery ZIP, open PowerShell in the extracted folder, and run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\setup_environment.ps1
```

No administrator privileges are required. The setup creates `.venv`, installs pinned open-source dependencies, verifies DSS-Python, configurations, and the supplied Objective II trained models.

## Operating modes

- **Quick demonstration:** double-click `run_demo.bat`. It runs an actual normal OpenDSS snapshot and an A-G process-bus fault using saved models. Results are written below `results/objective_iii`.
- **Interactive interface:** double-click `launch_interface.bat`, then open the local address displayed in the terminal. The app is bound to `127.0.0.1`.
- **Full research experiment:** run `run_full_experiment.bat`. It regenerates datasets, retrains models, runs all objectives, final evaluation, and tests. Initial execution may require several minutes.
- **Individual objectives:** use `run_objective_1.bat` through `run_objective_4.bat`.

For the concise distinction between normal use, live fault demonstrations, and full reproduction, see `docs/operating_modes.md`.

## Interface operation

The topology panel shows the three-phase radial `source -> main -> {process, utility}` network. Select NORMAL or a fault category, then choose a valid phase combination and location. Set fault resistance, load scale, source voltage and measurement noise, then select **Run actual OpenDSS simulation**.

The interface displays three separate facts: ground-truth simulation configuration, NN NORMAL/FAULT decision, and final hybrid diagnosis. It also exports phasor measurement tables and voltage/current magnitude figures. LG means phase-to-ground; LL is phase-to-phase; LLG is two phases to ground; LLL is an ungrounded three-phase short.

## Configuration and outputs

Edit `config/network.yaml` for assumed source, feeder, and load parameters. Edit `config/simulation.yaml` or `config/evaluation.yaml` for documented operating ranges. Values are representative assumptions, not field measurements.

Datasets are in `datasets/processed`; trained models and preprocessing schemas are in `trained_models`; figures/tables/logs are under `results`. The final held-out evaluation is in `results/objective_iv/final_seed_20261104`.

## Interpreting results

Voltages and currents are RMS phasor magnitudes, not instantaneous waveforms. NN `FAULT` forwards the same electrical feature vector to the SVM; SVM prediction is not used when NN returns NORMAL. Accuracy, precision, recall, F1 and confusion matrices are described in `docs/objective_iv_results.md`.

## Troubleshooting

- Run `setup_environment.ps1` if `.venv` or package imports are missing.
- Check that no other process uses Streamlit's local port before launching the interface.
- Invalid fault phase/location combinations are rejected by the app and CLI.
- If dependencies cannot install, verify internet access and use a supported Python version.
- If OpenDSS reports failure, restore the supplied configuration or inspect the generated metadata file for the failed request.

## Limitations

The system is a simulation research tool. It does not model electromagnetic transients, nonlinear arcing, protection trip timing, motor starting or field communication. Experimental results are specific to the stated OpenDSS model and require site data and field validation before operational use. Python/OpenDSS replacing MATLAB/Simulink remains a methodology change that requires academic approval.
