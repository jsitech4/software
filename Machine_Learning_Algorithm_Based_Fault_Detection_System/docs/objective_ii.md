# Objective II: NN detection and SVM classification

## Scope

Objective II is implemented with Python, DSS-Python/OpenDSS and scikit-learn. The NN is solely the binary detector (`NORMAL` or `FAULT`); the SVM is solely the four-class fault classifier (`LG`, `LL`, `LLG`, `LLL`). The hybrid returns `NORMAL` when the NN says normal and otherwise invokes the SVM. These are RMS phasor snapshot experiments, not electromagnetic-transient waveforms.

## Actual electrical data

`datasets/processed/objective_ii_dataset.csv` contains deterministic OpenDSS events (seed 20261103): 288 normal operating points with load scales 0.55-1.35 and 72 events each for LG, LL, LLG and LLL with load scales 0.60-1.30. This balances `NORMAL` and combined `FAULT` training examples. Fault locations rotate across `main`, `process` and `utility`; LG rotates A/B/C, LL and LLG rotate AB/BC/CA, and LLL is an explicit ungrounded three-phase short made from A-B and B-C fault connections. Fault resistance is sampled log-uniformly from 0.01 to 5 ohm.

Normal events are load variations without a fault. The split is event-separated and stratified by fault class: 403 training, 86 validation, and 87 held-out test events. No label, fault setting, event ID, or random seed is used as an ML feature.

The 29 electrical features comprise phase RMS voltage magnitude, voltage imbalance, zero/negative voltage sequence magnitude at three measurement buses; phase RMS branch currents at three feeders; and actual OpenDSS network real/reactive loss. Feature names are saved with the models in `trained_models/feature_schema.json`.

## Models and persistence

The detector is a `StandardScaler` plus `MLPClassifier`. Validation selects from hidden-layer candidates `(24,)` and `(40, 20)` and alpha values 0.0001/0.001. It uses ReLU, Adam, `max_iter=600`, early stopping and a fixed seed. The selected pipeline is stored at `trained_models/nn_fault_detector.joblib`.

The classifier is a separate `StandardScaler` plus RBF-kernel `SVC` using one-vs-rest decisions. Validation selects `C` from 1, 10 and 50 and gamma from `scale`/`auto`; it is persisted at `trained_models/svm_fault_classifier.joblib`.

## Preliminary development validation

The held-out 87-event result is deliberately labelled **preliminary Objective II development validation**, not the final Objective IV evaluation. Actual values are in `results/objective_ii/preliminary_metrics.json`:

- NN detection: accuracy 0.9195, precision 1.0000, recall 0.8409, F1 0.9136.
- SVM classification on actual fault test events: accuracy 0.8182, macro precision 0.8564, macro recall 0.8182, macro F1 0.8201.
- End-to-end hybrid diagnosis: accuracy 0.8621, macro precision 0.8855, macro recall 0.7818, macro F1 0.8192.

The lower end-to-end score is retained as obtained; it reflects error propagation from the detector rather than being hidden by reporting only the SVM's true-fault performance.

## Reproduction

```powershell
.\.venv\Scripts\python.exe scripts\objective_1.py
.\.venv\Scripts\python.exe scripts\objective_2.py
.\.venv\Scripts\python.exe -m pytest -q
```

`run_objective_2.bat` provides the equivalent Windows workflow. Before any field or deployment claim, replace assumed parameters with approved facility values and complete Objective III/IV review.
