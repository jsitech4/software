# Operating modes quick reference

## Normal client use

You do not need to retrain the models to demonstrate the project.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_environment.ps1
cmd.exe /c run_demo.bat
```

The setup is required once for a newly extracted project. The demo runs real normal and LG OpenDSS cases with the supplied trained models and writes outputs to `results/objective_iii/`.

## Live defence fault demonstrations

Run these only when you want to show additional live fault types. They execute actual OpenDSS snapshots and saved NN/SVM inference; they do not retrain the system.

```powershell
.\.venv\Scripts\python.exe scripts\objective_3.py quick --fault LL --phases 12 --bus process --resistance 0.1 --event-id defence_ll
.\.venv\Scripts\python.exe scripts\objective_3.py quick --fault LLG --phases 12 --bus utility --resistance 0.1 --event-id defence_llg
.\.venv\Scripts\python.exe scripts\objective_3.py quick --fault LLL --phases 123 --bus main --resistance 0.1 --event-id defence_lll
```

Read each generated `*_metadata.json` beside its measurement CSV. The file records OpenDSS ground truth separately from NN detection and hybrid prediction.

## Full research reproduction

Run this only when regenerating data, retraining the NN/SVM, recreating evaluation outputs, and executing tests is intentional:

```powershell
cmd.exe /c run_full_experiment.bat
```

It may take several minutes and updates the generated dataset, model, result, and test-output files. It is not needed for ordinary demonstrations.
