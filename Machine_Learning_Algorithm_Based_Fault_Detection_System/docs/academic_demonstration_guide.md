# Academic demonstration guide

This guide demonstrates the implemented simulation research system. It does not present precomputed predictions as live calculations. Results shown in `results/` are previously generated, versioned experiments; commands below run new OpenDSS snapshots and model inference.

## Preparation

1. Run `powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1`.
2. Open `config/network.yaml` and point out the labelled representative three-phase source, feeder impedance matrices, loads and measurement buses.
3. Start the interface with `launch_interface.bat`, or use the commands below from a PowerShell terminal.

## Ten-minute defence flow

1. **Topology and mathematical model.** Show `docs/mathematical_model.md` and `results/objective_iii/figures/network_topology.png`. Explain the A-B-C phasor ordering, KCL backward current accumulation, KVL forward voltage update, and the grounded-wye load reference.
2. **Independent verification.** Run `run_objective_1.bat`. Open `results/objective_i/verification.json`; report the 8 iterations, KCL/KVL residuals, power balance and OpenDSS agreement. Explain that these are steady-state phasor results.
3. **Normal operation.** Run `run_demo.bat` or `python scripts/objective_3.py quick --event-id defence_normal`. Inspect its metadata and voltage/current CSV. State ground truth and NN/hybrid output separately.
4. **Live fault.** Run, for example:

   ```powershell
   .\.venv\Scripts\python.exe scripts\objective_3.py quick --fault LG --phases 1 --bus process --resistance 0.1 --event-id defence_lg
   ```

   Compare its `results/objective_iii/defence_lg_measurements.csv` with the normal CSV. Show the process-bus phase-A voltage depression and source-current rise. Then show the metadata: actual OpenDSS ground truth, NN decision, and SVM/hybrid prediction.
5. **Other electrical configurations.** Explain that LL uses one phase-to-phase connection, LLG uses two phase-to-ground connections, and LLL uses two phase-to-phase connections forming an ungrounded three-phase short. Demonstrate one with `--fault LL --phases 12`, `--fault LLG --phases 12`, or `--fault LLL --phases 123`.
6. **Model evaluation.** Open `results/objective_iv/final_seed_20261104/figures/nn_confusion.png`, `svm_confusion.png`, and `hybrid_confusion.png`. These are precomputed held-out experiments, not live predictions. State NN detection F1 `0.8099`, SVM fault-only macro-F1 `0.7835`, and end-to-end hybrid macro-F1 `0.7895`.
7. **Baseline comparison.** Open `detection_baseline_comparison.csv` or its figure. The NN detection F1 was `0.8099`; the selected current-threshold baseline F1 was `0.7143` on the same held-out evaluation.
8. **Limitations.** State plainly that OpenDSS produces RMS/phasor snapshots, not transient waveforms, and that field validation and academic approval of the Python/OpenDSS Plan B revision remain required.

## Reproducibility

Use `run_full_experiment.bat` to regenerate data, retrain, evaluate and run the automated tests. It may produce different timing values on a different machine; retain the recorded random seeds and versioned output folders for comparison.
