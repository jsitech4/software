# Research evidence traceability

## Evidence map

| Objective / claim | Implementation evidence | Result evidence | Status and boundary |
|---|---|---|---|
| I — three-phase feeder model | `config/network.yaml`, `simulation/`, `docs/mathematical_model.md` | `results/objective_i/verification.json` | Complete as a numerical model |
| I — solver correctness | Recursive sweep implementation and tests | Eight iterations; KCL `2.8422e-14 A`; KVL `0 V`; power residual `6.1808e-10 %` | Verified for recorded case |
| I — OpenDSS agreement | OpenDSS integration | Max voltage magnitude difference 0.00644%; loss difference 0.00668% | Software cross-check, not field validation |
| II — labelled dataset | `datasets/processed/objective_ii_dataset.csv`, feature pipeline | 576 development events; 29 features; event split 403/86/87 | Verified development evidence |
| III — normal/fault simulation | `faults/scenario_generator.py`, `simulation/engine.py`, `scripts/objective_3.py` | Normal and LG/LL/LLG/LLL scenarios solved | Complete in Python/OpenDSS scope |
| IV — NN detector | Saved NN and preprocessing pipeline | Held-out: TP49/TN72/FP0/FN23; F1 0.8099 | Verified simulated held-out result |
| IV — threshold comparison | Evaluation pipeline | Threshold F1 0.7143; NN F1 0.8099 | Same held-out simulated set |
| IV — SVM/hybrid fault typing | Saved SVM/hybrid pipeline | SVM macro-F1 0.7835; hybrid macro-F1 0.7895 | Verified; confusions remain |
| IV — repeatability/timing | Final evaluation artifacts | Detection F1 mean 0.8456 ± 0.0380; recorded timings | Environment-dependent |
| Release reproducibility | `FINAL_ACCEPTANCE_REPORT.md`, `CLIENT_UAT_CHECKLIST.md` | 19 pytest tests passed; clean-package diagnostic 9 PASS | Client UAT still pending |

## Primary result files

- `results/objective_i/verification.json`
- `results/objective_iv/final_seed_20261104/evaluation_summary.json`
- `docs/objective_ii.md`
- `docs/objective_iii.md`
- `docs/objective_iv_results.md`
- `docs/final_acceptance_report.md`

## Claim-control rules

1. Treat all performance metrics as simulated-data metrics unless an external dataset is explicitly named.
2. Treat OpenDSS comparisons as software-engine agreement, not experimental validation.
3. Report the test-set composition and task labels with each metric.
4. Pair positive results with their limitations: the NN missed 23 fault events and sensitivity falls markedly at higher resistance.
5. Do not describe the original Chapters One to Three as revised until the supervisor approves edits in an editable source.
