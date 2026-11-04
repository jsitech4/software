# Figures and tables index

Only use repository-generated evidence. Captions should identify the results as simulation outputs and should not be redrawn with invented values.

## Proposed figures

| ID | Proposed caption | Verified source / generator | Status |
|---|---|---|---|
| Figure 4.1 | Recursive feeder voltage profile for Objective I verification | `results/objective_i/figures/recursive_voltage_profile.png`; `scripts/objective_1.py` | Verified |
| Figure 4.2 | Three-phase feeder topology and monitored buses | `config/network.yaml`; render from `scripts/objective_1.py` if the topology image is regenerated | Configuration verified; regenerate only from source |
| Figure 4.3 | Normal-operation voltage and current response | `results/objective_iii/` output plots; `scripts/objective_3.py` | Verified result family |
| Figure 4.4 | Representative LG, LL, LLG and LLL responses | `results/objective_iii/`; `scripts/objective_3.py` | Verified result family |
| Figure 4.5 | NN held-out Normal/Fault confusion matrix | `results/objective_iv/final_seed_20261104/` confusion-matrix artifact | Verified |
| Figure 4.6 | SVM held-out fault-type confusion matrix | `results/objective_iv/final_seed_20261104/` confusion-matrix artifact | Verified |
| Figure 4.7 | Hybrid held-out five-class confusion matrix | `results/objective_iv/final_seed_20261104/` confusion-matrix artifact | Verified |
| Figure 4.8 | Detection metric comparison: NN and current threshold | `results/objective_iv/final_seed_20261104/`; `docs/objective_iv_results.md` | Verified |
| Figure 4.9 | Measured feature/inference/training timing comparison | `results/objective_iv/final_seed_20261104/` timing artifact | Verified |
| Figure 4.10 | Sensitivity by fault resistance, bus, and noise band | `results/objective_iv/final_seed_20261104/` sensitivity artifact | Verified |

## Proposed tables

| ID | Proposed caption | Primary evidence | Status |
|---|---|---|---|
| Table 4.1 | Objective I solver and OpenDSS verification | `results/objective_i/verification.json` | Verified |
| Table 4.2 | Network configuration and model assumptions | `config/network.yaml`, `docs/mathematical_model.md` | Verified |
| Table 4.3 | Objective II dataset composition and event split | `datasets/processed/objective_ii_dataset.csv`, `docs/objective_ii.md` | Verified |
| Table 4.4 | Objective III acceptance-scenario current and voltage response | `results/objective_iii/` and documented acceptance values | Verified |
| Table 4.5 | Final held-out NN, threshold, SVM and hybrid metrics | `results/objective_iv/final_seed_20261104/evaluation_summary.json` | Verified |
| Table 4.6 | NN Normal/Fault confusion matrix | Final evaluation confusion-matrix artifact | Verified |
| Table 4.7 | SVM fault-type confusion matrix | Final evaluation confusion-matrix artifact | Verified |
| Table 4.8 | Hybrid five-class confusion matrix | Final evaluation confusion-matrix artifact | Verified |
| Table 4.9 | Repeatability, timing, model size, and memory results | Final evaluation repeat/timing artifacts | Verified |
| Table 4.10 | Sensitivity results and identified weak conditions | Final evaluation sensitivity artifact | Verified |
| Table 5.1 | Objective-level conclusions and evidence status | `RESEARCH_EVIDENCE_TRACEABILITY.md` | Verified |
| Table 5.2 | Limitations and future-work recommendations | `MISSING_RESULTS_AND_LIMITATIONS.md` | Verified as a gap register |

## Caption rules

State the scenario, monitoring location, units, fault resistance where applicable, and whether the output comes from the held-out test set. Do not label an OpenDSS numerical cross-check as laboratory validation, and do not call any figure a field measurement.
