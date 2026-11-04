# Final acceptance and handover report

## Release decision

**FINAL VERIFIED — simulation-research client handover.** All four objectives satisfy their implemented, testable acceptance conditions. This decision does not assert field deployment readiness or academic approval of the proposed Python/OpenDSS replacement for MATLAB/Simulink in Objective III.

## Independent acceptance evidence

| Area | Executed result |
| --- | --- |
| Electrical model | Objective I rerun passed all checks: 8 iterations, KCL `2.8422e-14 A`, KVL `0 V`, power-balance residual `6.1808e-10 %`, and voltage/current/loss comparison to OpenDSS within configured tolerance. |
| Fault simulations | Representative LG, LL, LLG and LLL cases each solved successfully. Maximum source current rose from `320.410 A` normal to `1657.009`, `2080.222`, `1826.502`, and `6453.951 A` respectively; the corresponding minimum process voltage changed from `220.375 V` to `140.632`, `124.696`, `214.005`, and `200.552 V`. |
| Held-out ML replay | 960 events, 29 features and disjoint 672/144/144 event splits. Replayed saved models exactly matched stored metrics and confusion matrices. No label or scenario-metadata field was a predictive feature. |
| NN detection | TP 49, TN 72, FP 0, FN 23; accuracy `0.8403`, precision `1.0000`, recall `0.6806`, F1 `0.8099`. |
| SVM classification | Fault-only accuracy `0.7778`, macro-precision `0.8125`, macro-recall `0.7778`, macro-F1 `0.7835`. |
| Sequential hybrid | Accuracy `0.8264`, macro-precision `0.9208`, macro-recall `0.7222`, macro-F1 `0.7895`. |
| Baseline and complexity | Current-threshold detection F1 `0.7143`; NN has 2,041 parameters, SVM 168 support vectors. Recorded hybrid inference was `0.9722 ms` per single sample on the measured environment; this is not a real-time protection claim. |

The representative LL and LLG acceptance examples were detected as faults but their SVM stage predicted LLL. This is an observed model limitation, not a hidden error; it is consistent with the held-out SVM/hybrid results above. Ground truth and predictions remain separately recorded in each metadata JSON.

## Clean-install acceptance procedure

The latest ZIP was clean-extracted into a separate sibling directory, with no virtual environment or installed project files copied from the development workspace. The executed commands were:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_environment.ps1
cmd.exe /c run_demo.bat
.\.venv\Scripts\python.exe scripts\objective_3.py quick --fault LL --phases 12 --bus process --resistance 0.1 --event-id prompt6_ll
.\.venv\Scripts\python.exe scripts\objective_3.py quick --fault LLG --phases 12 --bus utility --resistance 0.1 --event-id prompt6_llg
.\.venv\Scripts\python.exe scripts\objective_3.py quick --fault LLL --phases 123 --bus main --resistance 0.1 --event-id prompt6_lll
cmd.exe /c run_full_experiment.bat
```

`setup_environment.ps1` created a new local environment and verified DSS-Python `0.15.7` and scikit-learn `1.9.1`. The packaged quick demo executed real normal and LG OpenDSS cases and exported CSV/JSON/figures. The LL, LLG and LLL commands also each solved successfully and loaded the supplied NN/SVM models. All five metadata records distinguish OpenDSS ground truth from the model output.

The delivered Streamlit launcher returned HTTP 200 with its headless project configuration. Its packaged automated suite passed **19 tests in 19.23 s**. The complete extracted workflow (`run_full_experiment.bat`) regenerated the datasets/models/evaluation outputs in the isolated directory and finished with **19 passed in 19.10 s**. A first installation needs internet or an approved package cache/mirror.

## Remaining limitations

- Representative network parameters are assumptions, not field measurements.
- OpenDSS snapshots are RMS/phasor-domain; no transient waveforms, arc physics, protection timing or field performance is established.
- ML performance is scenario-specific, includes false negatives/misclassifications, and needs field validation before operational use.
- The Plan B Python/OpenDSS methodology revision requires the appropriate academic approval.
